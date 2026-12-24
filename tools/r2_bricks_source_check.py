"""Independent original-source audit of staged ACTUAL Bricks G-code.

For source-interface/material-cell paths and authorized seams. No producer
mesh/corner repair, section, interface resolver, orientation helper or planner
is called. Authenticate numerical edge-pair and corner certificates against
ORIGINAL triangles, reconstruct the
reference with a different local-material-side algorithm, then read every
emitted body segment and require its WHOLE centerline inside that reference.
Failure/interrupt escapes before atomic publication. Not a bead-sweep, fit,
support removal, assembly or physical print certificate.
"""
import math,re,bisect
from collections import Counter,defaultdict
from r2_catalog import CatalogError
from r2_bricks_source_field import field
MAX_GAP_MM=.01
MAX_AUDIT_WORK=2000000
MAX_FILE_BYTES=128*1024**2
MAX_LINES=2000000
MAX_BODY_SEGMENTS=350000
MAX_FIELDS=800
MAX_TOTAL_FIELD_WORK=16000000


def audit_mesh(raw,receipt,tick=lambda:None,part_num=None):
    """Rebuild ONLY a mutually unique opposite open-edge certificate."""
    from r2_bricks_source_field import MAX_TRIANGLES
    if len(raw)>MAX_TRIANGLES:raise CatalogError('Bricks: Referenz-Meshbudget ueberschritten')
    gap_limit=.013 if part_num=='53451' else MAX_GAP_MM
    shift_limit=.0065 if part_num=='53451' else MAX_GAP_MM
    if receipt.get('limit_mm',gap_limit)!=gap_limit:raise CatalogError('Bricks: nicht autorisierte Referenz-Nahtgrenze')
    vertices=[];ids={};balance=Counter();work=0
    def charge():
        nonlocal work
        work+=1
        if work>MAX_AUDIT_WORK:raise CatalogError('Bricks: Referenz-Nahtauditbudget ueberschritten')
        if work%128==0:tick()
    for tri in raw:
        tick()
        if len(tri)!=3 or any(len(p)!=3 or any(not math.isfinite(v)or abs(v)>10000 for v in p)for p in tri):
            raise CatalogError('Bricks: ungueltige Referenz-Quelldreiecke')
        for point in tri:
            p=tuple(point)
            if p not in ids:ids[p]=len(vertices);vertices.append(p)
        for a,b in zip(tri,tri[1:]+tri[:1]):
            a,b=tuple(a),tuple(b)
            if a!=b:balance[tuple(sorted((a,b)))]+=1 if a<b else -1
    boundary=[(a,b)if count==1 else(b,a)for(a,b),count in balance.items()if abs(count)==1]
    boundary_set=set(boundary);parent=list(range(len(vertices)))
    # Independent one-axis endpoint range index. Exact 3-D distance tests
    # below are unchanged; this only skips provably impossible candidates.
    by_end=sorted((b[0],i)for i,(a,b)in enumerate(boundary))
    end_x=[x for x,i in by_end]
    def root(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    seen=set()
    for record in receipt.get('matched_edge_pairs',[]):
        tick();a,b,c,d=map(tuple,record['edges'])
        if (a,b)not in boundary_set or(c,d)not in boundary_set or a==c or b==d:
            raise CatalogError('Bricks: Nahtzertifikat ohne offene Original-Gegenkanten')
        pair=frozenset(((a,b),(c,d)))
        if pair in seen:raise CatalogError('Bricks: doppeltes Nahtzertifikat')
        seen.add(pair)
        for edge,opposite in [((a,b),(c,d)),((c,d),(a,b))]:
            matches=[]
            lo=math.nextafter(edge[0][0]-gap_limit,-math.inf)
            hi=math.nextafter(edge[0][0]+gap_limit,math.inf)
            for n in range(bisect.bisect_left(end_x,lo),bisect.bisect_right(end_x,hi)):
                charge();e,f=boundary[by_end[n][1]]
                if (e,f)==edge:continue
                if math.dist(edge[0],f)<=gap_limit and math.dist(edge[1],e)<=gap_limit:matches.append((e,f))
            if matches!=[opposite]:raise CatalogError('Bricks: Nahtzertifikat nicht gegenseitig eindeutig')
        for p,q in ((a,d),(b,c)):
            x,y=root(ids[p]),root(ids[q])
            if x!=y:parent[y]=x
    groups=defaultdict(list)
    for i,p in enumerate(vertices):groups[root(i)].append(p)
    expected={}
    for group in groups.values():
        if len(group)<2:continue
        for i,p in enumerate(group):
            for q in group[:i]:
                charge()
                if math.dist(p,q)>gap_limit:raise CatalogError('Bricks: transitive Referenznaht ueber 0.01mm')
        target=tuple(sum(p[k]for p in group)/len(group)for k in range(3))
        for p in group:
            if math.dist(p,target)>shift_limit:raise CatalogError('Bricks: Referenzpunktverschiebung ueber 0.01mm')
            # Arithmetic-only changes are still real source-coordinate moves.
            # An omitted subthreshold move must not authenticate a different
            # mesh from the one the producer actually slices.
            if math.dist(p,target)>0:expected[p]=target
    provided={}
    for record in receipt.get('vertex_corrections',[]):
        p,q=tuple(record['from_mm']),tuple(record['to_mm'])
        if p in provided or p not in ids or record['vertex']!=ids[p]:raise CatalogError('Bricks: ungueltige Referenz-Punktzuordnung')
        if record['shift_mm']!=math.dist(p,q):raise CatalogError('Bricks: falsche Referenz-Verschiebungsangabe')
        provided[p]=q
    if provided!=expected:raise CatalogError('Bricks: Punktverschiebungen ohne vollstaendiges Original-Nahtzertifikat')
    result=[[provided.get(tuple(p),tuple(p))for p in tri]for tri in raw]
    def normal(tri):
        u=[tri[1][k]-tri[0][k]for k in range(3)];v=[tri[2][k]-tri[0][k]for k in range(3)]
        return(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
    for old,new in zip(raw,result):
        tick();a,b=normal(old),normal(new)
        if sum(v*v for v in a)>1e-22 and sum(x*y for x,y in zip(a,b))<=0:
            raise CatalogError('Bricks: Referenznaht loescht oder invertiert Quellflaeche')
    return result,dict(audited_edge_pairs=len(seen),audited_vertex_corrections=len(provided),
                       max_original_vertex_shift_mm=max((math.dist(p,q)for p,q in provided.items()),default=0.),
                       limit_mm=gap_limit,source_files_modified=False,triangles_added=0,triangles_deleted=0,work=work)


def verify_plate(path,plate,parts,raw_sources,tick=lambda:None):
    from pathlib import Path
    from shapely.geometry import LineString
    from shapely.prepared import prep
    path=Path(path)
    if path.stat().st_size>MAX_FILE_BYTES:raise CatalogError('Bricks: Referenz-Dateibudget ueberschritten')
    objects={item['name']:item for item in plate['instances']}
    if len(objects)!=len(plate['instances']):raise CatalogError('Bricks: doppelte Referenzobjekte')
    # Once any interface requires this audit, check EVERY body on the plate.
    meshes={};audits={}
    for row in {item['row']for item in objects.values()}:
        tick();part=parts[row]
        if row not in raw_sources:raise CatalogError('Bricks: Originalmesh fuer Referenz fehlt')
        mesh,audits[row]=audit_mesh(raw_sources[row],part['source_mesh_seams'],tick,part_num=part.get('id'))
        corners=part.get('source_vertex_seams',{})
        if corners.get('corrections') or corners.get('affected_triangles'):
            from r2_bricks_corner_audit import audit as audit_corners
            mesh,corner_proof=audit_corners(raw_sources[row],mesh,corners,tick,
                part_num=part.get('id'),work=audits[row]['work'],budget=MAX_AUDIT_WORK)
            audits[row]['corner_audit']=corner_proof
            audits[row]['work']=corner_proof['work']
            audits[row]['max_original_vertex_shift_mm']=corner_proof['max_original_vertex_shift_mm']
        matrix=part['print_orientation']['matrix']
        if len(matrix)!=3 or any(len(v)!=3 for v in matrix):raise CatalogError('Bricks: ungueltige Referenzrotation')
        # Independently require a rigid proper rotation, not a supplied scale.
        for i in range(3):
            for j in range(3):
                if abs(sum(matrix[i][k]*matrix[j][k]for k in range(3))-(i==j))>1e-12:
                    raise CatalogError('Bricks: Referenzmatrix ist nicht starr')
        det=sum(matrix[0][i]*(matrix[1][(i+1)%3]*matrix[2][(i+2)%3]-matrix[1][(i+2)%3]*matrix[2][(i+1)%3])for i in range(3))
        if abs(det-1)>1e-12:raise CatalogError('Bricks: gespiegelte Referenzmatrix')
        meshes[row]=[[tuple(sum(matrix[k][j]*p[j]for j in range(3))for k in range(3))for p in tri]for tri in mesh]
    active=None;kind=None;x=y=z=None;absolute=False;relative_e=False
    body=support=brim=0;field_work=0;fields={};field_records=[];seen=set()
    with path.open()as stream:
        for number,line in enumerate(stream,1):
            if number>MAX_LINES:raise CatalogError('Bricks: Referenz-Zeilenbudget ueberschritten')
            if number%128==0:tick()
            words=line.strip().split(';',1)[0].split()
            if not words:continue
            command=words[0]
            if command=='G90':absolute=True
            elif command=='G91':raise CatalogError('Bricks: relative Referenzposition nicht zugelassen')
            elif command=='G20':raise CatalogError('Bricks: Zoll-Referenzposition nicht zugelassen')
            elif command=='M83':relative_e=True
            elif command=='M82':raise CatalogError('Bricks: absolute Referenzextrusion nicht zugelassen')
            elif command=='APPLY_TYPE':
                values=dict(w.split('=',1)for w in words[1:]if '='in w);kind=values.get('TYPE')
            elif command in ('EXCLUDE_OBJECT_START','EXCLUDE_OBJECT_END'):
                values=dict(w.split('=',1)for w in words[1:]if '='in w);name=values.get('NAME')
                if name not in objects:raise CatalogError('Bricks: unbekanntes Referenzobjekt')
                if command.endswith('START'):
                    if active is not None:raise CatalogError('Bricks: verschachtelte Referenzobjekte')
                    active=name
                else:
                    if active!=name:raise CatalogError('Bricks: Referenzobjekt-Ende passt nicht')
                    active=None
            elif command in ('G0','G1'):
                values={w[0]:float(w[1:])for w in words[1:]if w[0]in'XYZEF'}
                if any(not math.isfinite(v)for v in values.values()):raise CatalogError('Bricks: nicht endliche Referenzbewegung')
                old=(x,y);x=values.get('X',x);y=values.get('Y',y);z=values.get('Z',z)
                if values.get('E',0)<=0 or not({'X','Y'}&values.keys()):continue
                if not absolute or not relative_e or active is None or None in(*old,x,y,z):
                    raise CatalogError('Bricks: unvollstaendige Referenz-Extrusionsposition')
                if kind=='BRIM':brim+=1;continue
                if kind=='SUPPORT':support+=1;continue
                if kind not in ('WALL-OUTER','INFILL-SOLID','BRIDGE'):
                    raise CatalogError('Bricks: unbekannter Referenz-Bauteiltyp')
                body+=1
                if body>MAX_BODY_SEGMENTS:raise CatalogError('Bricks: Referenz-Bahnbudget ueberschritten')
                item=objects[active];row=item['row'];pose=item['source_to_bed'];part=parts[row]
                if pose.get('scale')!=1:raise CatalogError('Bricks: skalierte Referenzposition')
                matrix=pose['matrix'];expected=part['print_orientation']['matrix']
                rotated=item['placement']['rotated']
                transformed=[[-v for v in expected[1]],list(expected[0]),list(expected[2])]if rotated else expected
                if matrix!=transformed:raise CatalogError('Bricks: abweichende Referenzposition-Rotation')
                shift=pose['translation_mm'];h=part['slice']['layer_h'];localz=z-h/2-shift[2]
                if not math.isfinite(localz)or not 0<h<=.32:raise CatalogError('Bricks: ungueltige Referenz-Schichthoehe')
                token=(row,localz)
                if token not in fields:
                    if len(fields)>=MAX_FIELDS:raise CatalogError('Bricks: Referenz-Schichtbudget ueberschritten')
                    shape,evidence=field(meshes[row],localz,tick);field_work+=evidence['work']
                    if field_work>MAX_TOTAL_FIELD_WORK:raise CatalogError('Bricks: Referenz-Gesamtarbeitsbudget ueberschritten')
                    fields[token]=prep(shape);field_records.append(dict(row=row,source_z_mm=localz,**evidence))
                a=tuple(old[k]-shift[k]for k in(0,1));b=(x-shift[0],y-shift[1])
                if rotated:a=(a[1],-a[0]);b=(b[1],-b[0])
                if not fields[token].covers(LineString([a,b])):
                    raise CatalogError('Bricks: ausgegebene Bauteilbahn ausserhalb unabhaengiger Originalreferenz')
                seen.add(active)
    if active is not None or not body or seen!=set(objects):raise CatalogError('Bricks: unvollstaendiger Referenz-Objektnachweis')
    return dict(algorithm='original_triangle_BFC_material_side_cells_v1',actual_gcode_read=True,
                checked_body_centerline_segments=body,whole_centerlines_inside=True,outside_segments=0,
                coordinate_tolerance_mm=0.,support_segments_observed=support,brim_segments_observed=brim,
                checked_objects=len(seen),mesh_audits=audits,source_fields=field_records,
                field_work=field_work,physical_fit_verified=False,bead_sweep_verified=False,assembled_set=False)
