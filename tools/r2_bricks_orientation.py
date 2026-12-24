"""Bounded, rigid six-axis orientation for the original Bricks print path.

No scaling, reflection or mesh repair. Optional bed supports use the same
validated planner as explicit poses. AUTO evaluates only
axis-aligned poses; every eligible pose still passes the real path planner.
"""
import math
from r2_catalog import CatalogError
from r2_plate_layout import pack_rectangles

# Rows map source print-mm XYZ to oriented print-mm XYZ. All det=+1.
ROTATIONS = {
    'ORIGINAL': ((1,0,0),(0,1,0),(0,0,1)),
    'Z_NEG': ((1,0,0),(0,-1,0),(0,0,-1)),
    'X_POS': ((0,0,-1),(0,1,0),(1,0,0)),
    'X_NEG': ((0,0,1),(0,1,0),(-1,0,0)),
    'Y_POS': ((1,0,0),(0,0,-1),(0,1,0)),
    'Y_NEG': ((1,0,0),(0,0,1),(0,-1,0)),
}
MODES = ('ORIGINAL','AUTO','Z_NEG','X_POS','X_NEG','Y_POS','Y_NEG')
MAX_SEARCH_WORK = 16000000


class OrientationError(CatalogError):
    def __init__(self,attempts):
        super().__init__('Bricks: keine geeignete Drucklage in begrenzter Achsensuche - kein geeigneter Bahnplan oder Ersatzteil erzeugt')
        self.bricks_pose_attempts=attempts


def rotate(mesh, matrix, tick=lambda:None):
    """Fresh coordinates only, preserving triangle order and handedness."""
    result=[]
    for i,tri in enumerate(mesh):
        if i%128==0:tick()
        result.append([tuple(sum(row[j]*p[j] for j in range(3)) for row in matrix) for p in tri])
    return result


def bounds(mesh):
    points=[p for tri in mesh for p in tri]
    if not points or any(len(t)!=3 for t in mesh) or any(
            len(p)!=3 or any(type(v) not in (int,float) or not math.isfinite(v) or abs(v)>10000 for v in p)
            for p in points):
        raise CatalogError('Bricks: ungueltige Quellkoordinaten fuer Ausrichtung')
    return [[min(p[i] for p in points) for i in range(3)],
            [max(p[i] for p in points) for i in range(3)]]


def contact(mesh,plan,tick):
    """Only real horizontal source triangles count as bed contact.

    The first sampled section must lie above those faces within a 45 degree
    half-layer step; unsupported starts/point contacts are not made printable
    by adding a large brim around them.
    """
    from r2_bricks_gcode import geometry_api,section,JOIN_MM
    Polygon,_,_,_,union=geometry_api()
    if plan.get('support',{}).get('start_on_support'):
        from r2_bricks_start_support import verify_contact
        return verify_contact(mesh,plan,tick)
    z=plan['bounds'][0][2];caps=[]
    for i,tri in enumerate(mesh):
        if i%128==0:tick()
        if all(abs(p[2]-z)<1e-7 for p in tri):
            face=Polygon([(p[0],p[1]) for p in tri])
            if face.area>1e-12:caps.append(face)
    base=union(caps)
    if base.area<4*plan['width']**2:
        raise CatalogError('Bricks: Ausrichtung ohne ausreichende ebene Quell-Auflage')
    first=section(mesh,z+plan['layer_h']/2,tick)
    if first.difference(base.buffer(plan['layer_h']/2+JOIN_MM)).area>1e-6:
        raise CatalogError('Bricks: erste Schicht dieser Ausrichtung ohne belegte Auflage')
    return base.area


def choose(mesh,layer_h,nozzle,bed,max_z,material,mode,tick=lambda:None,max_moves=None,support_mode='OFF',seam_surfaces=()):
    """Select among eligible actual plans, not bounding boxes.

    Original mode retains .49 path bytes and admission rules. AUTO ranks by
    no support first, then least bridging, larger source contact, height, footprint and
    stable candidate order. Partial budget-limited searches are reported as
    such, never called a global optimum. Cancel always escapes immediately.
    """
    from r2_bricks_gcode import plan,footprint_size,MAX_TRIANGLES,MAX_MOVES,geometry_api
    from r2_bricks_support import MODES as SUPPORT_MODES
    if support_mode not in SUPPORT_MODES:raise CatalogError('Bricks: unbekannter Stuetzmodus')
    if support_mode!='OFF' and material!='PLA':raise CatalogError('Bricks: Bettstuetzprofil derzeit nur fuer PLA')
    geometry_api()  # dependency failures are not mistaken for an unsuitable pose
    if mode not in MODES:raise CatalogError('Bricks: unbekannte Druckausrichtung')
    if len(mesh)>MAX_TRIANGLES:raise CatalogError('Bricks: Mesh-Budget ueberschritten')
    from shapely.errors import ShapelyError
    original_bounds=bounds(mesh)
    modes=tuple(ROTATIONS) if mode=='AUTO' else (mode,)
    best=None;score=None;attempts=[];used=0;complete=True
    for index,name in enumerate(modes):
        tick();matrix=ROTATIONS[name]
        transformed=mesh if name=='ORIGINAL' else rotate(mesh,matrix,tick)
        bb=bounds(transformed);low,high=bb
        record=dict(pose=name,matrix=[list(row) for row in matrix],eligible=False)
        attempts.append(record);extra_charged=False
        try:
            if high[2]-low[2]+.4>max_z:
                raise CatalogError('Bricks: Quelle samt Z-Hop ueber Z-Grenze')
            pack_rectangles([footprint_size(bb,nozzle)],bed)
            work=(len(mesh)+len(seam_surfaces))*(math.ceil((high[2]-low[2])/layer_h)+4*len({round(p[2],8) for t in transformed for p in t}))
            if mode=='AUTO' and used+work>MAX_SEARCH_WORK:
                complete=False;record['reason']='Suchbudget erreicht';continue
            used+=work
            options={'support_mode':support_mode} if support_mode!='OFF' else {}
            if seam_surfaces:options['seam_surfaces']=seam_surfaces if name=='ORIGINAL' else rotate(seam_surfaces,matrix,tick)
            if mode=='AUTO':options['source_retry_work_budget']=MAX_SEARCH_WORK-used
            p=plan(transformed,layer_h,nozzle,tick,**options)
            extra=p.get('source_seams',{}).get('local_material_cells',{}).get('retry_source_work',0)
            used+=extra;extra_charged=True
            if extra:record['extra_source_work']=extra
            pack_rectangles([footprint_size(p['bounds'],nozzle)],bed)
            if p['height']+.4>max_z:
                raise CatalogError('Bricks: Quelle samt Startstuetze und Z-Hop ueber Z-Grenze')
            bridge=max(l['bridge_mm'] for l in p['layers'])
            bridge_layers=sum(bool(l['bridge_mm']) for l in p['layers'])
            if material!='PLA' and bridge:
                raise CatalogError('Bricks: Brueckenprofil derzeit nur fuer PLA - kein geratenes Kuehlprofil')
            if p['moves']>(MAX_MOVES if max_moves is None else max_moves):
                raise CatalogError('Bricks: Auftrags-Bahnbudget ueberschritten')
            # Explicit ORIGINAL intentionally preserves .49 compatibility.
            area=contact(transformed,p,tick) if mode!='ORIGINAL' or support_mode!='OFF' else None
            record.update(eligible=True,bridge_max_mm=bridge,bridge_layers=bridge_layers,
                          support_used=p.get('support',{}).get('used',False),
                          contact_area_mm2=area,height_mm=p['height'],bounds_mm=bb)
            rank=(bool(p.get('support',{}).get('used')),bridge,bridge_layers,-(area or 0),p['height'],
                  (high[0]-low[0])*(high[1]-low[1]),index)
            if score is None or rank<score:best=(p,name,matrix);score=rank
        except (CatalogError,ValueError,ShapelyError) as error:
            if not extra_charged:
                extra=getattr(error,'bricks_extra_source_work',0);used+=extra
                if extra:record['extra_source_work']=extra
            if isinstance(error,ShapelyError):
                error=CatalogError('Bricks: GEOS konnte diesen Geometriekandidaten nicht verlaesslich auswerten')
            if mode!='AUTO':raise error
            # Only fixed local categories, no arbitrary exception/asset text.
            record['reason']='Geometrie/Supports/Detail oder Druckraum nicht geeignet'
            record['detail']=str(error)[:512]
            evidence=getattr(error,'bricks_geometry_evidence',None)
            if evidence is not None:record['geometry_evidence']=evidence
    if best is None:raise OrientationError(attempts)
    p,name,matrix=best
    receipt=dict(requested=mode,selected=name,matrix=[list(row) for row in matrix],
                 original_bounds_mm=original_bounds,search_complete=complete,
                 tested_candidates=len(attempts),estimated_triangle_section_tests=used,
                 attempts=attempts,scaled=False,reflected=False)
    return p,receipt


def source_to_bed(matrix,bb,pos,pad):
    """Exact rigid geometry transform incl. packer's optional XY quarter-turn.

    Printed beads sample source mid-slices and are emitted at each layer top;
    this transform describes the source solid, not a nozzle-center Z shift.
    """
    low,high=bb
    if pos['rotated']:
        rows=[[-v for v in matrix[1]],list(matrix[0]),list(matrix[2])]
        translation=[pos['x']+pad+high[1],pos['y']+pad-low[0],-low[2]]
    else:
        rows=[list(row) for row in matrix]
        translation=[pos['x']+pad-low[0],pos['y']+pad-low[1],-low[2]]
    return dict(matrix=rows,translation_mm=translation,scale=1)
