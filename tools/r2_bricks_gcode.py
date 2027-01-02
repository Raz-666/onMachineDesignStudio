"""Direct bounded FDM paths from original LDraw surfaces, not native-code substitutes.

Horizontal section contours -> inset bead paths and solid core hatch. GEOS via
Shapely handles 2-D offsets/holes, NOT 3-D healing. Open/ambiguous sections,
unanchored overhangs, long bridges and unseparated face colors fail closed.
No external/manual slicer, model handoff, heater action or print autostart.
"""
from collections import defaultdict
from copy import deepcopy
import ast
import fcntl
import os
import tempfile
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
from r2_catalog import CatalogError, atomic
from r2_plate_layout import pack_rectangles

JOIN_MM=.0001
MAX_TRIANGLES=20000
MAX_WORK=8000000
MAX_LAYERS=800
MAX_INSTANCES=32
MAX_MOVES=350000
MAX_BRIDGE_MM=15.
BRIM_MM=1.5


def geometry_api():
    try:
        from shapely.geometry import Polygon,LineString,MultiPolygon,box
        from shapely.ops import unary_union
        return Polygon,LineString,MultiPolygon,box,unary_union
    except ImportError:
        raise CatalogError('Bricks G-Code braucht python3-shapely (2D-Geometrie, kein externer Slicer)') from None


def polygons(shape):
    if shape.is_empty:return []
    if shape.geom_type=='Polygon':return [shape]
    if shape.geom_type=='MultiPolygon':return list(shape.geoms)
    if shape.geom_type=='GeometryCollection':
        result=[]
        for child in shape.geoms:
            if child.geom_type in ('Polygon','MultiPolygon','GeometryCollection'):result.extend(polygons(child))
            elif child.geom_type not in ('Point','MultiPoint','LineString','MultiLineString'):
                raise CatalogError('Bricks: ungueltige Schnittflaeche')
        return result
    raise CatalogError('Bricks: ungueltige Schnittflaeche')


def lines(shape):
    if shape.is_empty:return []
    if shape.geom_type=='LineString':return [shape]
    if shape.geom_type in ('MultiLineString','GeometryCollection'):
        return [line for child in shape.geoms for line in lines(child)]
    if shape.geom_type in ('Point','MultiPoint'):return []
    raise CatalogError('Bricks: ungueltige Bahngeometrie')


def section(mesh,z,tick=lambda:None,join=JOIN_MM,seams=None,phase='section'):
    if type(join) not in (int,float) or not 0<join<=JOIN_MM:
        raise CatalogError('Bricks: ungueltige Schnitt-Join-Toleranz')
    if seams is not None and getattr(seams,'local_material_cells',False):
        from r2_bricks_material_cells import section as material_cells
        return material_cells(mesh,z,tick,seams,phase)
    Polygon,LineString,MultiPolygon,box,union=geometry_api()
    points=[];grid=defaultdict(list);edges=set();adj=defaultdict(list);directed=[];duplicate=False
    def node(p):
        cell=tuple(math.floor(v/join) for v in p)
        for dx in (-1,0,1):
            for dy in (-1,0,1):
                for i in grid[(cell[0]+dx,cell[1]+dy)]:
                    if math.dist(points[i],p)<=join:return i
        i=len(points);points.append(p);grid[cell].append(i);return i
    for index,tri in enumerate(mesh):
        if index%128==0:tick()
        cuts=[]
        for a,b in zip(tri,tri[1:]+tri[:1]):
            if (a[2]<=z<b[2]) or (b[2]<=z<a[2]):
                t=(z-a[2])/(b[2]-a[2]);cuts.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
        if not cuts:continue
        if len(cuts)!=2:raise CatalogError('Bricks: mehrdeutiger Dreiecksschnitt')
        a,b=map(node,cuts)
        if a==b:continue
        # BFC-correct source triangle normal determines contour direction:
        # Z cross outward-normal keeps material to the left of the path.
        u=[tri[1][i]-tri[0][i] for i in range(3)];v=[tri[2][i]-tri[0][i] for i in range(3)]
        nx=u[1]*v[2]-u[2]*v[1];ny=u[2]*v[0]-u[0]*v[2]
        alignment=(points[b][0]-points[a][0])*(-ny)+(points[b][1]-points[a][1])*nx
        directed.append((a,b) if alignment>0 else (b,a))
        edge=tuple(sorted((a,b)))
        if edge in edges:duplicate=True;continue
        edges.add(edge);adj[a].append(b);adj[b].append(a)
    if not edges:return Polygon()
    if seams is not None:
        from r2_bricks_seams import stitch
        try:corrected=stitch(points,directed,seams)
        except CatalogError as error:
            # A free seam still fails. Only an already source-covered exact
            # internal primitive interface may instead resolve as a 2-D union.
            if 'budget' in str(error).lower():raise
            from r2_bricks_interfaces import resolve
            resolved_interface=resolve(points,directed,seams,join)
            if resolved_interface is None:raise
            result,interfaces=resolved_interface
            seams.add_interfaces(z,phase,interfaces)
            return result
        if corrected:
            from r2_bricks_sections import oriented_union
            corrected_points,corrected_edges,corrections=corrected
            result=oriented_union(corrected_points,corrected_edges,tick,join)
            seams.add(z,phase,corrections)
            return result
    from r2_bricks_sections import oriented_union
    def resolved():return oriented_union(points,directed,tick,join)
    if len(directed)>2048:raise CatalogError('Bricks: Quellschnitt-Kantenbudget ueberschritten')
    if duplicate or any(len(ns)!=2 for ns in adj.values()):return resolved()
    loops=[];loop_signs=[];remaining=set(edges)
    while remaining:
        tick();a,b=min(remaining);loop=[a];previous=a;current=b;remaining.remove((a,b))
        while current!=a:
            loop.append(current)
            nxt=next(n for n in adj[current] if n!=previous)
            edge=tuple(sorted((current,nxt)))
            if edge not in remaining:raise CatalogError('Bricks: inkonsistenter Schichtschnitt')
            remaining.remove(edge);previous,current=current,nxt
        poly=Polygon([points[n] for n in loop])
        if not poly.is_valid or poly.area<=1e-9:return resolved()
        members=set(loop)
        loop_signs.append(sum(points[a][0]*points[b][1]-points[b][0]*points[a][1]
                              for a,b in directed if a in members and b in members))
        loops.append(poly)
    result=Polygon()
    for i,p in enumerate(loops):
        for j,q in enumerate(loops[:i]):
            if p.boundary.intersects(q.boundary):return resolved()
            # Same-oriented nested solids are material, not a fabricated hole.
            if (p.contains(q) or q.contains(p)) and loop_signs[i]*loop_signs[j]>0:return resolved()
        result=result.symmetric_difference(p)
    for i,p in enumerate(loops):
        expected=1 if sum(q.contains(p) for j,q in enumerate(loops) if i!=j)%2==0 else -1
        if loop_signs[i]*expected<=0:return resolved()
    if not result.is_valid:raise CatalogError('Bricks: ungueltige Materialflaeche')
    return result


def hatch(region,width,vertical=False):
    Polygon,LineString,MultiPolygon,box,union=geometry_api()
    if region.is_empty:return []
    x0,y0,x1,y1=region.bounds;lo,hi=(x0,x1) if vertical else (y0,y1)
    # At least one hatch when the printable core is narrower than one spacing.
    count=max(1,int(math.ceil((hi-lo)/width)))
    if count>2048:raise CatalogError('Bricks: Fuellbahn-Budget ueberschritten')
    paths=[]
    for i in range(count):
        t=lo+(i+.5)*(hi-lo)/count
        ray=LineString([(t,y0-1),(t,y1+1)] if vertical else [(x0-1,t),(x1+1,t)])
        for line in lines(region.intersection(ray)):
            if line.length>=.15:
                coords=list(line.coords)
                paths.append(coords[::-1] if i%2 else coords)
    return paths


def supported(paths,previous,height,first=False,same_layer=None):
    """Every unsupported extrusion span needs two real, already printed anchors.

    <=45 degree outward stepping allowed. Longer free spans are real bridges,
    capped at 15mm, never guessed support columns. Caller selects safest axis.
    Optional same_layer is ACTUAL material already printed by the caller, not
    a planned future path. It gets no 45-degree/height expansion.
    """
    if first:return 0.
    Polygon,LineString,MultiPolygon,box,union=geometry_api()
    substrate=previous.buffer(height+JOIN_MM)
    if same_layer is not None:substrate=substrate.union(same_layer)
    worst=0.
    for path in paths:
        line=LineString(path)
        for gap in lines(line.difference(substrate)):
            if gap.length<.02:continue
            coords=list(gap.coords)
            if gap.length>math.dist(coords[0],coords[-1])+.02:
                raise CatalogError('Bricks: gekruemmte freie Bahn braucht Supports')
            # GEOS returns NaN for distance(empty, point) in Shapely 2;
            # NaN > tolerance is false and cannot establish an anchor.
            if substrate.is_empty or any(substrate.distance(__point(p))>JOIN_MM*2 for p in (coords[0],coords[-1])):
                raise CatalogError('Bricks: freier Ueberhang ohne zwei Anker - Supports noch nicht erzeugt')
            if gap.length>MAX_BRIDGE_MM:raise CatalogError('Bricks: Bruecke ueber 15mm - Supports noch nicht erzeugt')
            worst=max(worst,gap.length)
    return worst


def __point(p):
    from shapely.geometry import Point
    return Point(p)


def validate_caps(mesh,tick,seams=None,seam_surfaces=()):
    """A slicer must not manufacture a cap where the source has no surface.

    At every source vertex height, section-area changes need actual source
    surfaces in that event slab. Clip all triangles to the slab before XY
    projection; shallow caps are real surfaces too, not missing flat faces.
    """
    Polygon,LineString,MultiPolygon,box,union=geometry_api()
    events=sorted({round(p[2],8) for tri in mesh for p in tri})
    if len(events)>2048:raise CatalogError('Bricks: Z-Ereignisbudget ueberschritten')
    for i,z in enumerate(events):
        tick()
        step=min([.000001]+[(events[j+1]-events[j])/4 for j in (i-1,i) if 0<=j<len(events)-1])
        checkpoint=len(seams.records) if seams is not None else 0
        before=section(mesh,z-step,tick,join=min(JOIN_MM,step/10),seams=seams,phase='cap-before')
        after=section(mesh,z+step,tick,join=min(JOIN_MM,step/10),seams=seams,phase='cap-after')
        change=before.difference(after.buffer(JOIN_MM)).union(after.difference(before.buffer(JOIN_MM)))
        from r2_bricks_caps import surface_slab
        source_closing=surface_slab(list(mesh)+list(seam_surfaces),z-step,z+step,tick)
        closing=source_closing.buffer(JOIN_MM)
        if seams is not None:closing=closing.union(seams.envelope(checkpoint))
        remaining=change.difference(closing)
        if remaining.area>1e-6:
            from r2_bricks_diagnostics import GeometryError
            raise GeometryError('Bricks: fehlende Quellflaeche am Z-Ereignis - keine erfundene Deck-/Bodenschicht',
                                stage='source_cap',z_mm=z,geometry=remaining)


def plan(mesh,layer_h,nozzle,tick=lambda:None,support_mode='OFF',seam_surfaces=(),source_retry_work_budget=None):
    from r2_bricks_support import MODES,attach
    from shapely.errors import ShapelyError
    if support_mode not in MODES:raise CatalogError('Bricks: unbekannter Stuetzmodus')
    extra=0
    try:
        try:
            result=_plan(mesh,layer_h,nozzle,tick,permit_support=support_mode!='OFF',seam_surfaces=seam_surfaces)
        except CatalogError as legacy:
            # A different source interpretation is NOT a retry for inadequate
            # width, missing supports, a rejected crossing or exhausted budgets.
            prefixes=('Bricks: offene Naht ohne eindeutig',
                      'Bricks: fehlende Quellflaeche am Z-Ereignis',
                      'Bricks: null-dicke Quellkante ausserhalb',
                      'Bricks: abgeleitete Kontur ohne Quellkante')
            if not str(legacy).startswith(prefixes):raise
            points=[p for tri in mesh for p in tri]
            height=max(p[2]for p in points)-min(p[2]for p in points)
            reserve=(len(mesh)+len(seam_surfaces))*(math.ceil(height/layer_h)+4*len({round(p[2],8)for p in points}))
            # Reserve BOTH complete source passes, even if the first failed
            # early. No per-part or six-axis search budget is increased/reset.
            if 2*reserve>MAX_WORK or(source_retry_work_budget is not None and reserve>source_retry_work_budget):
                raise CatalogError('Bricks: Quellzellen-Wiederholungsbudget ueberschritten') from None
            extra=reserve
            result=_plan(mesh,layer_h,nozzle,tick,permit_support=support_mode!='OFF',seam_surfaces=seam_surfaces,local_material_cells=True)
            result['source_seams']['local_material_cells']=dict(
                algorithm='bounded_local_source_boundary_incidence_v1',retry_source_work=extra,
                legacy_source_failure=str(legacy),independent_actual_bytes_required=True)
        if support_mode=='MODEL':
            from r2_bricks_support_model import attach as model_support
            from r2_bricks_start_support import prepare
            lifted=prepare(mesh,result,tick)
            result=model_support(result,tick)
            if lifted:result['support'].update(start_on_support=True,source_z_lift_mm=3*result['layer_h'])
            return result
        return attach(result,tick) if support_mode=='BED' else result
    except (CatalogError,ValueError,ShapelyError) as error:
        if extra:error.bricks_extra_source_work=extra
        raise


def _plan(mesh,layer_h,nozzle,tick,permit_support=False,seam_surfaces=(),local_material_cells=False):
    Polygon,LineString,MultiPolygon,box,union=geometry_api()
    if not mesh or any(len(t)!=3 for t in mesh) or len(mesh)>MAX_TRIANGLES or len(seam_surfaces)>MAX_TRIANGLES:raise CatalogError('Bricks: Mesh-Budget ueberschritten')
    points=[p for tri in mesh for p in tri]
    if any(len(p)!=3 or any(not math.isfinite(v) or abs(v)>10000 for v in p) for p in points):
        raise CatalogError('Bricks: ungueltige Quellkoordinaten')
    if local_material_cells and len({tuple(sorted(map(tuple,tri)))for tri in mesh})!=len(mesh):
        raise CatalogError('Bricks: doppelte Quellflaeche nicht durch Quellzellen freigegeben')
    lo=[min(p[i] for p in points) for i in range(3)];hi=[max(p[i] for p in points) for i in range(3)]
    height=hi[2]-lo[2];count=int(math.ceil(height/layer_h-1e-7))
    if not 1<=count<=MAX_LAYERS or (len(mesh)+len(seam_surfaces))*(count+4*len({round(p[2],8) for p in points}))>MAX_WORK:raise CatalogError('Bricks: Schicht-/Arbeitsbudget ueberschritten')
    h=height/count
    if h<.08:raise CatalogError('Bricks: Quellteil unter Mindestschichthoehe')
    from r2_bricks_seams import SeamLog
    seams=SeamLog(tick)
    seams.local_material_cells=local_material_cells
    validate_caps(mesh,tick,seams,seam_surfaces)
    from r2_bricks_sampling import sample_plane
    sample_events=sorted({p[2] for p in points});sample_adjustments=[]
    width=nozzle*1.08;layers=[];previous=Polygon();moves=0
    for n in range(count):
        tick();nominal=lo[2]+(n+.5)*h;sample_z=sample_plane(nominal,sample_events)
        if sample_z!=nominal:sample_adjustments.append(dict(source_layer=n+1,nominal_z_mm=nominal,sample_z_mm=sample_z))
        shape=section(mesh,sample_z,tick,seams=seams,phase='layer')
        if shape.is_empty:
            if not permit_support:raise CatalogError('Bricks: leere/abgehobene Quellschicht')
            layers.append(dict(z=(n+1)*h,sample_z_mm=sample_z,walls=[],fill=[],bridge_mm=0.,holes=[],_shape=shape,_needs_support=False))
            previous=shape
            continue
        # No buffer(0), hole filling, voxel replacement or model scaling.
        center=shape.buffer(-width/2,join_style=2)
        if center.is_empty or any(center.intersection(p).is_empty for p in polygons(shape)):
            from r2_bricks_diagnostics import GeometryError
            lost=union([p for p in polygons(shape) if center.intersection(p).is_empty])
            raise GeometryError('Bricks: Detail kleiner als druckbare Linienbreite',
                                stage='line_width',z_mm=sample_z,geometry=lost,line_width_mm=width)
        walls=[]
        for p in polygons(center):
            walls.append(list(p.exterior.coords))
            walls.extend(list(r.coords) for r in p.interiors)
        # Solid hatch of the core; overlap 15% into the innermost wall bead.
        core=shape.buffer(-width*1.35,join_style=2)
        choices=[]
        for vertical in (bool(n%2),not bool(n%2)):
            fill=hatch(core,width,vertical)
            try:bridge=supported(walls+fill,previous,h,first=n==0)
            except CatalogError:continue
            choices.append((bridge,fill))
        needs_support=not choices
        if needs_support and not permit_support:raise CatalogError('Bricks: Schicht braucht nicht erzeugte Supports oder Brueckenanker')
        bridge,fill=min(choices,key=lambda c:c[0]) if choices else (0.,hatch(core,width,bool(n%2)))
        moves+=sum(len(p)-1 for p in walls+fill)
        if moves>MAX_MOVES:raise CatalogError('Bricks: Bahnbudget ueberschritten')
        # Coverage sanity: no entire component/hole may disappear in offsets.
        if sum(len(p.interiors) for p in polygons(center))<sum(len(p.interiors) for p in polygons(shape)):
            from r2_bricks_diagnostics import GeometryError
            raise GeometryError('Bricks: Loch/Detail geht beim Bahnversatz verloren',
                                stage='offset_topology',z_mm=sample_z,geometry=shape,line_width_mm=width)
        layers.append(dict(z=(n+1)*h,sample_z_mm=sample_z,walls=walls,fill=fill,bridge_mm=bridge,
                           holes=[list(r.coords) for p in polygons(shape) for r in p.interiors]))
        if permit_support:layers[-1].update(_shape=shape,_needs_support=needs_support)
        previous=shape
    return dict(layers=layers,bounds=[lo,hi],height=height,layer_h=h,width=width,moves=moves,source_seams=dict(**seams.receipt(),layer_sample_rule='half_open_upper_at_arithmetic_source_event',layer_sample_adjustments=sample_adjustments))


def footprint_size(bb,nozzle):
    low,high=bb
    return tuple(high[i]-low[i]+2*(BRIM_MM+nozzle*1.08) for i in (0,1))


def validate_settings(bed,nozzle,layer_h,material,max_z,max_velocity,max_accel,filament,orientation,support_mode,color_mode='OFF'):
    from r2_bricks_colors import MODES as COLOR_MODES
    if color_mode not in COLOR_MODES:raise CatalogError('Bricks: unbekannter Farbwechselmodus')
    from r2_bricks_orientation import MODES
    from r2_bricks_support import MODES as SUPPORT_MODES
    # Validate frozen numeric types and finite bed data before any source I/O.
    parse_request(repr(dict(bed=bed,nozzle=nozzle,layer_h=layer_h,material=material,
                           max_z=max_z,max_velocity=max_velocity,max_accel=max_accel,
                           filament=filament,orientation=orientation,support_mode=support_mode,color_mode=color_mode)))
    if support_mode not in SUPPORT_MODES:raise CatalogError('Bricks: unbekannter Stuetzmodus')
    if orientation not in MODES:raise CatalogError('Bricks: unbekannte Druckausrichtung')
    if material not in ('PLA','PETG','ABS','ASA','TPU'):raise CatalogError('Bricks: ungueltiges Material')
    from r2_nozzle import print_profile
    try:print_profile(nozzle,layer_h)
    except ValueError as exc:raise CatalogError('Bricks: '+str(exc)) from None
    if abs(filament-1.75)>1e-6 or not 8<=max_velocity<=10000 or not 1<=max_accel<=10000:
        raise CatalogError('Bricks: Filament-/Bewegungsgrenzen ungueltig')
    if max_z is None or not math.isfinite(max_z) or max_z<=0:raise CatalogError('Bricks: reale Z-Grenze fehlt')
    pack_rectangles([(1,1)],bed)


def build(http,basket,output,bed,nozzle=.4,layer_h=.2,material='PLA',max_z=None,
          max_velocity=120.,max_accel=1500.,filament=1.75,tick=lambda:None,orientation='ORIGINAL',support_mode='OFF',color_mode='OFF',allow_partial=True,flat_output=False):
    from r2_bricks_job import build as whole_job
    settings=dict(bed=bed,nozzle=nozzle,layer_h=layer_h,material=material,max_z=max_z,
                  max_velocity=max_velocity,max_accel=max_accel,filament=filament,
                  orientation=orientation,support_mode=support_mode,color_mode=color_mode)
    validate_settings(**settings)
    return whole_job(http,basket,output,_build_batch,settings,tick,allow_partial=allow_partial,flat_output=flat_output)


def _build_batch(http,basket,output,bed,nozzle=.4,layer_h=.2,material='PLA',max_z=None,
          max_velocity=120.,max_accel=1500.,filament=1.75,tick=lambda:None,orientation='ORIGINAL',support_mode='OFF',color_mode='OFF'):
    import r2_postproc as pp
    from lego_rebrickable_ldraw_catalog import part_mesh
    from r2_bricks_orientation import choose,source_to_bed
    from r2_bricks_job import BatchCapacityError
    validate_settings(bed,nozzle,layer_h,material,max_z,max_velocity,max_accel,filament,orientation,support_mode,color_mode)
    if not basket or any(type(r.get('quantity')) is not int or r['quantity']<1 for r in basket):
        raise CatalogError('Bricks: leere/ungueltige Teileliste')
    if sum(r['quantity'] for r in basket)>MAX_INSTANCES:raise BatchCapacityError('Bricks: maximal 32 Originalteil-Instanzen je interner Charge')
    rows=deepcopy(basket);plans=[];instances=[];raw_sources={}
    if any(not re.fullmatch(r'[0-9]{1,6}',str(r.get('color',''))) for r in rows):
        raise CatalogError('Bricks: ungueltige Quell-Farb-ID')
    for index,row in enumerate(rows):
        tick();mesh,source=part_mesh(http,row['data'],tick)
        stale=getattr(http,'stale_urls',())
        if stale:
            source['cached_during_outage_urls']=list(stale)
            for dependency in source.get('dependencies',{}).values():
                if dependency.get('url') in stale:dependency['cached_during_outage']=True
        if row['data'].get('part_num') in getattr(http,'unverified_mapping',[]):
            source['mapping_verified']=False
            source['mapping_note']='Same-number LDraw source without verified catalogue mapping'
        from r2_bricks_mesh_seams import repair,surfaces
        original_mesh=mesh;raw_sources[index]=original_mesh
        mesh,row['source_mesh_seams']=repair(mesh,tick,part_num=row['id'])
        from r2_bricks_vertex_seams import repair as repair_corners
        mesh,row['source_vertex_seams']=repair_corners(mesh,tick,original=original_mesh)
        from r2_bricks_edge_strips import strips
        edge_patches,row['source_edge_seams']=strips(mesh,tick)
        decorated=bool(source.get('texture_mapping_present') or source.get('fixed_face_palette')
                       or any(run.get('ldraw_color')!='16' for run in source.get('face_color_runs',[])))
        if decorated and color_mode!='MANUAL':
            raise CatalogError('Bricks: mehrfarbige Flaechen brauchen echte Farbseparation - kein einfarbiger Ersatz')
        try:
            p,pose=choose(mesh,layer_h,nozzle,bed,max_z,material,orientation,tick,
                          max_moves=MAX_MOVES,support_mode=support_mode,seam_surfaces=surfaces(row['source_mesh_seams'])+edge_patches)
        except CatalogError as error:
            # Diagnostic JSON only, never commands or live LCD error text.
            # Bind all source hashes while bounding the human-readable sample.
            deps=source.get('dependencies',{})
            error.bricks_source=dict(part_num=source.get('part_num'),ldraw=source.get('ldraw'),
                dependency_count=len(deps),dependencies_sha256=hashlib.sha256(
                    json.dumps(deps,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
                dependencies={k:dict(sha256=deps[k].get('sha256'),url=deps[k].get('url','')[:512]) for k in sorted(deps)[:32]},
                dependencies_truncated=len(deps)>32)
            raise
        row['print_orientation']=pose;row['geometry']=source;row['source_seams']=p['source_seams']
        if decorated:
            from r2_bricks_colors import separate
            separate(http,row,mesh,p,tick,filament)
            if p['moves']>MAX_MOVES:raise CatalogError('Bricks: Farbseparations-Bahnbudget ueberschritten')
        if 'support' in p:row['support']=p['support']
        if sum(x['moves']*rows[i]['quantity'] for i,x in enumerate(plans))+p['moves']*row['quantity']>MAX_MOVES:
            raise BatchCapacityError('Bricks: Chargen-Bahnbudget ueberschritten')
        plans.append(p);row['geometry']=source
        row['slice']=dict(layers=len(p['layers']),layer_h=p['layer_h'],bounds_mm=p['bounds'],
                          bridge_max_mm=max(x['bridge_mm'] for x in p['layers']))
        instances.extend(dict(row=index,copy=i+1) for i in range(row['quantity']))
    if sum(plans[i['row']]['moves'] for i in instances)>MAX_MOVES:raise BatchCapacityError('Bricks: Chargen-Bahnbudget ueberschritten')
    # Same requested color => same filament plate. No invented RGB-to-tool mapping.
    plates=[]
    def size(i):
        return footprint_size(plans[i['row']]['bounds'],nozzle)
    for item in instances:
        for plate in plates:
            if str(rows[plate[0]['row']]['color'])!=str(rows[item['row']]['color']):continue
            if plans[plate[0]['row']]['layer_h']!=plans[item['row']]['layer_h']:continue
            try:pack_rectangles([size(i) for i in plate+[item]],bed)
            except ValueError:continue
            plate.append(item);break
        else:
            pack_rectangles([size(item)],bed);plates.append([item])
    parent=Path(output)/'Bricks';parent.mkdir(parents=True,exist_ok=True)
    target=Path(tempfile.mkdtemp(prefix='.original-gcode-',dir=parent));pending=[];files=[]
    try:
        manifest=dict(schema='r2-original-bricks-gcode/1',parts=rows,settings=dict(nozzle=nozzle,layer_h=layer_h,material=material,bed=list(bed),max_z=max_z,
                      max_velocity=max_velocity,max_accel=max_accel,filament=filament,orientation=orientation,support_mode=support_mode,color_mode=color_mode),
                      actual_gcode=True,autostart=False,assembled_set=False,physical_fit_verified=False,
                      section_join_tolerance_mm=JOIN_MM,brim_mm=round(BRIM_MM/(nozzle*1.08))*(nozzle*1.08),
                      first_layer_mm_s=min(20,max_velocity/2),bridge_limit_mm=MAX_BRIDGE_MM,
                      limitations=['Opt-in vertical PLA supports; MODEL mode needs lateral access, no trees','Surface color skin sampled at half bead width; manual changes/priming only, no automatic filament handling','Narrow core gaps may remain below nozzle resolution'],plates=[])
        for number,plate in enumerate(plates,1):
            tick();positions=pack_rectangles([size(i) for i in plate],bed)
            color=str(rows[plate[0]['row']]['color'])
            # Object names are generated numerically, never from remote source strings.
            entries=[]
            for j,(item,pos) in enumerate(zip(plate,positions)):
                p=plans[item['row']];lo,hi=p['bounds'];pad=BRIM_MM+nozzle*1.08
                def transform(v,lo=lo,hi=hi,pos=pos,pad=pad):
                    x,y=v[0]-lo[0],v[1]-lo[1]
                    if pos['rotated']:x,y=hi[1]-lo[1]-y,x
                    return x+pos['x']+pad,y+pos['y']+pad
                entries.append(dict(name='BRICK_%d'%(j+1),item=item,pos=pos,transform=transform,plan=p))
            common_h=entries[0]['plan']['layer_h']
            heights=[(n+1)*common_h for n in range(max(len(e['plan']['layers']) for e in entries))]
            # One shared Z grid is required for mixed original part heights.
            if any(e['plan']['layer_h']!=common_h for e in entries):
                raise CatalogError('Bricks: gemischte Teilhoehen brauchen ein gemeinsames Schichtraster')
            path=target/('V01_Bricks_Plate%03d.gcode'%number);tmp=path.with_suffix('.r2tmp')
            with tmp.open('w') as fh:
                sink=pp._Sink(fh);a=sink.append;pen=pp._Pen(sink,jump_d=6)
                a('; R2 original-source Bricks G-Code, no native replacement codes')
                a('; Requested source color ID: '+color+' - load before starting this plate')
                if any(e['plan'].get('support',{}).get('used') for e in entries):
                    a('; Experimental PLA supports: detach after cooling; removal/fit not physically verified')
                if any(e['plan'].get('support',{}).get('downward_removal') for e in entries):
                    a('; Stuetz-Abzugsnachweis DOWN setzt geloesten Bettkontakt und getrennten Brim voraus; keine physische Freigabe')
                a(pp.TAG)
                actual_h=entries[0]['plan']['layer_h']
                type_suffix=',SUPPORT' if any(e['plan'].get('support',{}).get('used') for e in entries) else ''
                a('_FILE_INFO MATERIAL=%s LAYER_HEIGHT=%.5f TOTAL_LAYERS=%d LINE_WIDTH=%.4f NOZZLE=%g SPEED_FIRST=20 TYPES=BRIM,WALL-OUTER,INFILL-SOLID,BRIDGE%s BY_OBJECT=0'%(material,actual_h,len(heights),nozzle*1.08,nozzle,type_suffix))
                for e in entries:
                    pos=e['pos'];x,y=pos['x'],pos['y'];w,h=pos['width'],pos['height']
                    a('EXCLUDE_OBJECT_DEFINE NAME=%s CENTER=%.3f,%.3f POLYGON=%s'%(e['name'],x+w/2,y+h/2,json.dumps([[x,y],[x+w,y],[x+w,y+h],[x,y+h]],separators=(',',':'))))
                a('PRINT_START MATERIAL=%s LAYER_HEIGHT=%.5f TOTAL_LAYERS=%d'%(material,actual_h,len(heights)))
                a('G90');a('M83');a('M107')
                current_color='RB_'+color;changes=[]
                def change_color(key):
                    nonlocal current_color
                    if key==current_color:return
                    from r2_bricks_colors import MAX_SWAPS
                    if len(changes)>=MAX_SWAPS:raise CatalogError('Bricks: zu viele manuelle Farbwechsel je Platte')
                    if not re.fullmatch(r'(RB_[0-9]{1,6}|RGB_[0-9A-F]{6})',key):raise CatalogError('Bricks: unsicherer Farbcode')
                    a('_BRICKS_COLOR_CHANGE COLOR='+key)
                    changes.append(dict(before_layer=n+1,object=e['name'],color=key))
                    current_color=key
                for n,z in enumerate(heights):
                    tick();a(';LAYER_CHANGE');a('LAYER_MARK');pen.set_z(z)
                    for e in entries:
                        p=e['plan']
                        if n>=len(p['layers']):continue
                        layer=p['layers'][n];transform=e['transform'];a('EXCLUDE_OBJECT_START NAME='+e['name'])
                        pen.hole_polys=[[transform(v) for v in ring] for ring in layer['holes']]
                        if n==0:
                            change_color('RB_'+color)
                            shape=section_source_footprint(layer,p['width'])
                            a(pp._apply_type_lines('BRIM'))
                            steps=max(1,round(BRIM_MM/p['width']))
                            for distance in (p['width']*(k+.5) for k in range(steps-1,-1,-1)):
                                for polygon in polygons(shape.buffer(distance,join_style=1)):
                                    emit(pen,[transform(v) for v in polygon.exterior.coords],p['layer_h'],p['width'],1800,pp)
                        if layer.get('support_walls') or layer.get('support_fill'):
                            change_color('RB_'+color)
                            a(pp._apply_type_lines('SUPPORT'))
                            if layer.get('support_on_model') or layer.get('support_bridge_mm'):a('M106 S255')
                            for vertices in layer['support_walls']+layer['support_fill']:
                                tick();emit(pen,[transform(v) for v in vertices],p['layer_h'],p['width'],1200,pp)
                        for key,normal_kind in [('walls','WALL-OUTER'),('fill','INFILL-SOLID')]:
                            kind='BRIDGE' if layer['bridge_mm'] or layer.get('on_support') else normal_kind
                            a(pp._apply_type_lines(kind))
                            if kind=='BRIDGE':a('M106 S255')
                            paths=layer.get('color_'+key)
                            if paths is None:paths=[dict(color='RB_'+color,vertices=vertices) for vertices in layer[key]]
                            else:
                                # Same layer/type only: preserve wall-before-core and
                                # previous-layer bridge anchors, avoid a pause at every
                                # alternating pixel run. Geometry/volume stay identical.
                                by_color={}
                                for segment in paths:by_color.setdefault(segment['color'],[]).append(segment)
                                order=sorted(by_color,key=lambda c:(c!=current_color,c))
                                paths=[segment for c in order for segment in by_color[c]]
                            for segment in paths:
                                tick();change_color(segment['color'])
                                emit(pen,[transform(v) for v in segment['vertices']],p['layer_h'],p['width'],1800 if n==0 else 2400,pp)
                        a('EXCLUDE_OBJECT_END NAME='+e['name'])
                a('M107');a('PRINT_END');sink.flush()
            # Explicit normal speed 40 => common normalizer's first-layer governor 20mm/s.
            pp._gen_normalize_speeds(str(tmp),print_f=min(2400,max_velocity*60),
                travel_f=min(7200,max_velocity*60),accel=min(1500,max_accel),travel_accel=min(3000,max_accel))
            cap_bridges(tmp)
            worst,rate=pp._move_rate_stats(str(tmp))
            if worst>1:
                pp._patch_info_kv(str(tmp),'MOVERATE','%.0f'%rate)
                pp._patch_info_kv(str(tmp),'MOVERATEMAX','%.0f'%worst)
            pending.append((tmp,path));files.append(str(path))
            manifest['plates'].append(dict(file=path.name,requested_color=color,filament_change='Load requested part color before starting this plate',
                instances=[dict(row=e['item']['row'],part=rows[e['item']['row']]['id'],color=color,copy=e['item']['copy'],name=e['name'],placement=e['pos'],
                    source_to_bed=source_to_bed(rows[e['item']['row']]['print_orientation']['matrix'],
                                              e['plan']['bounds'],e['pos'],BRIM_MM+nozzle*1.08)) for e in entries],layers=len(heights),filament_plan=dict(initial='RB_'+color,changes=changes,manual_prime_required=bool(changes),auto_unload=False,auto_purge=False)))
        if any(row['source_seams'].get('exact_internal_source_interfaces') or row['source_seams'].get('local_material_cells') or row['source_mesh_seams']['limit_mm']>.01 or row.get('support',{}).get('support_overlay_budget',{}).get('factored_inward_offsets') for row in rows):
            # The new interface path remains fail-closed: audit ORIGINAL seam
            # certificates and the ACTUAL staged bytes with an independent
            # source-cell algorithm, before publication, not a plan counter.
            from r2_bricks_source_check import verify_plate
            for record,(tmp,path) in zip(manifest['plates'],pending):
                proof=verify_plate(tmp,record,rows,raw_sources,tick)
                if not isinstance(proof,dict) or proof.get('whole_centerlines_inside') is not True or proof.get('actual_gcode_read') is not True or proof.get('outside_segments')!=0 or not proof.get('checked_body_centerline_segments'):
                    raise CatalogError('Bricks: internes Quellinterface ohne unabhaengigen Volumennachweis - keine Druckausgabe')
                record['independent_original_source_check']=proof
        tick()
        # Serialize only publication, never source/network/slicing. All files
        # stay hidden until the complete version is committed in one rename.
        with (parent/'.original-gcode.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            for version in range(1,1000000):
                destination=parent/('OriginalGcode-V%04d'%version)
                if destination.exists():continue
                break
            else:raise CatalogError('Bricks: keine freie Ausgabeversion')
            files=[]
            from r2_job_service import validate_job_output
            for number,(record,(tmp,path)) in enumerate(zip(manifest['plates'],pending),1):
                path=target/('V%04d_Bricks_C%s_P%03d.gcode'%(version,record['requested_color'],number))
                tmp.rename(path)
                if not validate_job_output(str(path))['ok']:
                    raise CatalogError('Bricks: G-Code-Endpruefung fehlgeschlagen')
                record['file']=path.name
                record['gcode_sha256']=file_sha256(path)
                files.append(path.name)
            atomic(target/'manifest.json',(json.dumps(manifest,indent=2)+'\n').encode())
            for path in target.iterdir():
                with path.open('rb') as stream:os.fsync(stream.fileno())
            tick()
            target.rename(destination)
        return [str(destination/f) for f in files]+[str(destination/'manifest.json')]
    except BaseException:
        shutil.rmtree(target,ignore_errors=True);raise


def section_source_footprint(layer,width):
    Polygon,LineString,MultiPolygon,box,union=geometry_api()
    # Exterior perimeter centerlines expanded back to the model boundary.
    shapes=[Polygon(path) for path in layer.get('brim_walls',layer['walls'])]
    outer=[]
    for i,p in enumerate(shapes):
        if not any(q.contains(p) for j,q in enumerate(shapes) if i!=j):outer.append(p.buffer(width/2,join_style=2))
    return union(outer)


def emit(pen,path,h,width,feed,pp):
    if len(path)<2:return
    pen.travel(*path[0])
    for p,q in zip(path,path[1:]):pen.extrude(*q,math.dist(p,q)*h*width/pp.FIL_AREA,feed)


def cap_bridges(path):
    # Normalize first, then preserve an explicit 20mm/s bridge cap in BOTH bytes
    # and Pre-Print metadata. Unlike changing the shared governor, this cannot
    # alter legacy generators or their golden motion outputs.
    bridge=False
    tmp=Path(str(path)+'.bridge-tmp')
    with Path(path).open() as source,tmp.open('w') as target:
        for raw in source:
            line=raw.rstrip('\n')
            if line.startswith('APPLY_TYPE '):bridge=any('TYPE='+kind in line for kind in ('BRIDGE','SUPPORT'))
            if line.startswith(('_FILE_INFO ','PRINT_START ')):
                line=re.sub(r'\bFS_(BRIDGE|SUPPORT)=[0-9.]+',lambda m:'FS_'+m[1]+'=20',line)
            if bridge and line.startswith('G1 ') and re.search(r'\bE[0-9]',line) and re.search(r'\b[XY]',line):
                line=re.sub(r'\bF([0-9.]+)',lambda m:'F%d'%min(1200,float(m[1])),line)
            target.write(line+'\n')
    tmp.replace(path)


def file_sha256(path):
    digest=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(131072),b''):digest.update(chunk)
    return digest.hexdigest()


def parse_request(raw):
    try:
        if not isinstance(raw,str) or len(raw)>4096:raise ValueError()
        r=ast.literal_eval(raw)
        required={'bed','nozzle','layer_h','material','max_z','max_velocity','max_accel','filament'}
        if not required<=set(r) or set(r)-required-{'orientation','support_mode','color_mode'}:raise ValueError()
        from r2_bricks_colors import MODES as COLOR_MODES
        if r.get('color_mode','OFF') not in COLOR_MODES:raise ValueError()
        from r2_bricks_support import MODES as SUPPORT_MODES
        if r.get('support_mode','OFF') not in SUPPORT_MODES:raise ValueError()
        from r2_bricks_orientation import MODES
        if r.get('orientation','ORIGINAL') not in MODES:raise ValueError()
        if not isinstance(r['bed'],(list,tuple)) or len(r['bed'])!=4:raise ValueError()
        if any(type(v) not in (int,float) or not math.isfinite(v) or abs(v)>10000
               for v in list(r['bed'])+[v for k,v in r.items() if k not in ('bed','material','orientation','support_mode','color_mode')]):raise ValueError()
        if r['material'] not in ('PLA','PETG','ABS','ASA','TPU'):raise ValueError()
        return r
    except (ValueError,TypeError,SyntaxError,RecursionError,KeyError):
        raise CatalogError('Bricks: eingefrorene Druckparameter fehlen/ungueltig') from None
