"""Read-only, bounded surface diagnostics, NOT a mesh repair or slicer.

Exact coordinate welding only (no epsilon/snapping/scale changes to clutch
geometry). Edge closure/orientation cannot prove absence of intersections,
physical strength, support-free printability or original assembly fidelity.
"""
from collections import Counter, defaultdict
import math

MAX_TRIANGLES = 50000


def audit_mesh(triangles, tick=lambda: None):
    if not triangles or len(triangles) > MAX_TRIANGLES:
        raise ValueError('Mesh empty or over diagnostic triangle budget')
    vertices = {}
    edges = defaultdict(list)
    faces = set()
    parent = []
    volumes = []
    bounds = [[math.inf]*3, [-math.inf]*3]
    degenerate = duplicate = 0

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for index, tri in enumerate(triangles):
        if index % 256 == 0:
            tick()
        if len(tri) != 3:
            raise ValueError('Invalid triangle')
        points = []
        ids = []
        for p in tri:
            if len(p) != 3 or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or abs(v) > 1e7 for v in p):
                raise ValueError('Invalid mesh coordinate')
            p = tuple(float(v) for v in p)
            points.append(p)
            if p not in vertices:
                vertices[p] = len(vertices)
            ids.append(vertices[p])
            for axis, value in enumerate(p):
                bounds[0][axis] = min(bounds[0][axis], value)
                bounds[1][axis] = max(bounds[1][axis], value)
        parent.append(index)
        a, b, c = points
        ab = tuple(b[i]-a[i] for i in range(3))
        ac = tuple(c[i]-a[i] for i in range(3))
        cross = (ab[1]*ac[2]-ab[2]*ac[1], ab[2]*ac[0]-ab[0]*ac[2], ab[0]*ac[1]-ab[1]*ac[0])
        if len(set(ids)) < 3 or sum(v*v for v in cross) <= 1e-24:
            degenerate += 1
        key = tuple(sorted(ids))
        if key in faces:
            duplicate += 1
        faces.add(key)
        # Local origin for stable volume at large source coordinates.
        origin = triangles[0][0]
        ar, br, cr = [tuple(p[i]-origin[i] for i in range(3)) for p in points]
        volumes.append((ar[0]*(br[1]*cr[2]-br[2]*cr[1]) + ar[1]*(br[2]*cr[0]-br[0]*cr[2]) + ar[2]*(br[0]*cr[1]-br[1]*cr[0]))/6)
        for a_id, b_id in zip(ids, ids[1:]+ids[:1]):
            if a_id == b_id:
                continue
            edge = tuple(sorted((a_id, b_id)))
            if edges[edge]:
                ra, rb = root(index), root(edges[edge][0][0])
                parent[ra] = rb
            edges[edge].append((index, 1 if a_id < b_id else -1))
    boundary = sum(len(f) == 1 for f in edges.values())
    nonmanifold = sum(len(f) > 2 for f in edges.values())
    inconsistent = sum(len(f) == 2 and f[0][1] == f[1][1] for f in edges.values())
    components = Counter(root(i) for i in range(len(parent)))
    signed = defaultdict(float)
    for i, v in enumerate(volumes):
        signed[root(i)] += v
    closed = not (boundary or nonmanifold or inconsistent or degenerate or duplicate)
    # Even a clean positive oriented shell is ONLY a topology candidate.
    candidate = closed and len(components) == 1 and all(v > 1e-9 for v in signed.values())
    return dict(schema='r2-source-surface-audit/1', triangles=len(triangles), vertices=len(vertices),
                bounds_mm=bounds, exact_weld_only=True, boundary_edges=boundary,
                nonmanifold_edges=nonmanifold, inconsistent_edges=inconsistent,
                degenerate_triangles=degenerate, duplicate_triangles=duplicate,
                connected_components=len(components), signed_volume_mm3=math.fsum(volumes),
                edge_closed_consistently_oriented=closed, single_positive_shell_candidate=candidate,
                self_intersections_checked=False, vertex_manifold_checked=False,
                support_strategy_verified=False, print_ready=False,
                warning='Topology diagnostics only; no repair, scale change, slicing or original assembly validation.')
