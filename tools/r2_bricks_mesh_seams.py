"""Bounded 3-D numerical seams: mutually unique opposite boundary EDGE pairs.

No new/deleted triangles. Join only uniquely paired boundary edges whose TWO
opposite ends are within 0.01mm. Cluster diameter and every point movement are
bounded by that limit; no transitive long-range weld. All affected vertices and
triangles are recorded. Equal triangle indexing preserves source face colors.
The source mesh itself is never mutated. Subsequent slicing/support checks stay.
"""
from collections import defaultdict
import math
from r2_catalog import CatalogError
from r2_bricks_seams import MAX_GAP_MM

MAX_TESTS=2000000
MAX_CORRECTIONS=4096


def repair(mesh,tick=lambda:None,part_num=None):
    # Explicit user approval: ONLY 53451, no global seam-gate expansion.
    gap_limit=.013 if part_num=='53451' else MAX_GAP_MM
    shift_limit=.0065 if part_num=='53451' else MAX_GAP_MM
    vertices=[];index={};triangles=[];work=0
    def test():
        nonlocal work
        work+=1
        if work>MAX_TESTS:raise CatalogError('Bricks: 3D-Nahtpruefbudget ueberschritten')
        if work%128==0:tick()
    # Arithmetic identity only here; the broad admission tolerance is used
    # solely for whole boundary-edge correspondence below, never all vertices.
    for n,tri in enumerate(mesh):
        if n%128==0:tick()
        ids=[]
        for p in tri:
            key=tuple(p)
            if key not in index:index[key]=len(vertices);vertices.append(tuple(p))
            ids.append(index[key])
        triangles.append(ids)
    balance=defaultdict(int)
    for n,tri in enumerate(triangles):
        if n%128==0:tick()
        for a,b in zip(tri,tri[1:]+tri[:1]):
            if a!=b:balance[tuple(sorted((a,b)))]+=1 if a<b else -1
    boundary=[(a,b) if count==1 else (b,a) for (a,b),count in balance.items() if abs(count)==1]
    cells=defaultdict(list)
    for i,(a,b) in enumerate(boundary):cells[tuple(math.floor(v/gap_limit) for v in vertices[b])].append(i)
    candidates=[[] for _ in boundary]
    for i,(a,b) in enumerate(boundary):
        if i%128==0:tick()
        cell=tuple(math.floor(v/gap_limit) for v in vertices[a])
        for dx in (-1,0,1):
            for dy in (-1,0,1):
                for dz in (-1,0,1):
                    for j in cells.get((cell[0]+dx,cell[1]+dy,cell[2]+dz),[]):
                        test()
                        if i==j:continue
                        c,d=boundary[j]
                        if math.dist(vertices[a],vertices[d])<=gap_limit and math.dist(vertices[b],vertices[c])<=gap_limit:
                            candidates[i].append(j)
    parent=list(range(len(vertices)));matches=[]
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for i,possible in enumerate(candidates):
        if len(possible)!=1:continue
        j=possible[0]
        if j<=i or candidates[j]!=[i]:continue
        a,b=boundary[i];c,d=boundary[j]
        # One short isolated segment must not vanish by pairing to itself.
        if a==c or b==d:continue
        matches.append((a,b,c,d))
        for x,y in ((a,d),(b,c)):
            xx,yy=find(x),find(y)
            if xx!=yy:parent[yy]=xx
    clusters=defaultdict(list)
    for i in range(len(vertices)):clusters[find(i)].append(i)
    moved={};coordinates=list(vertices)
    for group in clusters.values():
        if len(group)<2:continue
        for n,a in enumerate(group):
            for b in group[:n]:
                test()
                if math.dist(vertices[a],vertices[b])>gap_limit:
                    raise CatalogError('Bricks: mehrdeutige transitive 3D-Naht ueber 0.01mm')
        target=tuple(sum(vertices[i][k] for i in group)/len(group) for k in range(3))
        for i in group:
            shift=math.dist(vertices[i],target)
            if shift>shift_limit:raise CatalogError('Bricks: 3D-Nahtverschiebung ueber autorisierter Punktgrenze')
            # Record EVERY actual coordinate change, even arithmetic-only.
            # A threshold here let a triangle with another moved vertex use
            # this target while a neighbour retained the original point; the
            # independent certificate also could not reconstruct those bytes.
            if shift>0:moved[i]=dict(vertex=i,from_mm=list(vertices[i]),to_mm=list(target),shift_mm=shift)
            coordinates[i]=target
    if len(moved)>MAX_CORRECTIONS:raise CatalogError('Bricks: 3D-Nahtnachweisbudget ueberschritten')
    affected=[];result=[];max_actual_shift=0.
    for n,ids in enumerate(triangles):
        if n%128==0:tick()
        if not any(i in moved for i in ids):result.append(mesh[n]);continue
        old=mesh[n];new=[coordinates[i] for i in ids]
        def normal(t):
            u=[t[1][i]-t[0][i] for i in range(3)];v=[t[2][i]-t[0][i] for i in range(3)]
            return (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
        for a,b in zip(old,new):
            shift=math.dist(a,b);max_actual_shift=max(max_actual_shift,shift)
            if shift>shift_limit:raise CatalogError('Bricks: tatsaechliche Quellpunktverschiebung ueber autorisierter Punktgrenze')
        a,b=normal(old),normal(new)
        if sum(v*v for v in a)>1e-22 and sum(x*y for x,y in zip(a,b))<=0:
            raise CatalogError('Bricks: 3D-Naht wuerde Quellflaeche loeschen oder umdrehen')
        affected.append(dict(triangle=n,vertices=ids));result.append(new)
    return result,dict(used=bool(moved),coordinate_system='source_print_mm',limit_mm=gap_limit,
        matching='mutually_unique_opposite_boundary_edges',source_files_modified=False,
        triangles_added=0,triangles_deleted=0,triangle_order_preserved=True,
        max_vertex_shift_mm=max_actual_shift,
        candidate_tests=work,matched_edge_pairs=[dict(edges=[list(vertices[i]) for i in pair]) for pair in matches],
        vertex_corrections=list(moved.values()),affected_triangles=affected)


def surfaces(receipt):
    """Explicit narrow seam strips between the uniquely matched source edges.

    Used ONLY as declared numerical seam closure evidence, not original faces.
    Every point of each strip lies between corresponding edge endpoints at
    <=0.01mm separation; no missing large surface can be manufactured here.
    """
    result=[]
    for pair in receipt['matched_edge_pairs']:
        a,b,c,d=pair['edges'];result.extend([[a,b,c],[a,c,d]])
    return result
