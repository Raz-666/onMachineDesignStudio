"""Geometry primitives for a future Range piggy-bank implementation.

These functions operate on already reconstructed straight toolpath segments.
They do not parse G-code, select a cavity, establish printability, or authorize
publishing a COIN job. In particular an arc must be expanded by a compatible
G-code parser before these functions can be used.
"""
import math


def _point(p, label):
    try:
        p = tuple(float(x) for x in p)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError('invalid ' + label) from exc
    if len(p) != 3 or not all(math.isfinite(x) for x in p):
        raise ValueError('invalid ' + label)
    return p


def outside_box_intervals(start, end, lower, upper, clearance=0.0):
    """Return parameter intervals outside a closed axis-aligned 3D box.

    Points are start + t * (end - start), 0 <= t <= 1. `clearance` expands
    the box in all three directions; caller must establish the bead footprint
    and appropriate clearance independently. Zero-length outside pieces are
    omitted. Boundary contact is considered inside. A single-point tangent
    has zero measure and is split into two intervals at the contact point.
    """
    a, b = _point(start, 'start'), _point(end, 'end')
    lo, hi = _point(lower, 'lower bound'), _point(upper, 'upper bound')
    try:
        margin = float(clearance)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError('invalid clearance') from exc
    if not math.isfinite(margin) or margin < 0 or any(x >= y for x, y in zip(lo, hi)):
        raise ValueError('invalid box or clearance')
    lo = tuple(x - margin for x in lo)
    hi = tuple(x + margin for x in hi)
    if not all(math.isfinite(x) for x in lo + hi):
        raise ValueError('expanded box overflows')
    enter, leave = 0.0, 1.0
    for x, y, minimum, maximum in zip(a, b, lo, hi):
        delta = y - x
        if not math.isfinite(delta):
            raise ValueError('segment overflows')
        if delta == 0:
            if x < minimum or x > maximum:
                return [(0.0, 1.0)]
            continue
        first, last = (minimum - x) / delta, (maximum - x) / delta
        if first > last:
            first, last = last, first
        enter, leave = max(enter, first), min(leave, last)
        if enter > leave:
            return [(0.0, 1.0)]
    result = []
    if enter > 0:
        result.append((0.0, enter))
    if leave < 1:
        result.append((leave, 1.0))
    return result


def point_on_segment(start, end, t):
    """Interpolate XYZ on a straight move at an already checked fraction."""
    a, b = _point(start, 'start'), _point(end, 'end')
    try:
        t = float(t)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError('invalid fraction') from exc
    if not math.isfinite(t) or not 0 <= t <= 1:
        raise ValueError('invalid fraction')
    if t == 0: return a
    if t == 1: return b
    result = tuple(x + t * (y - x) for x, y in zip(a, b))
    if not all(math.isfinite(x) for x in result):
        raise ValueError('interpolation overflows')
    return result

# Resource cap for the *diagnostic* voxel proof. The caller must build a
# conservative occupancy model: 0 means proven empty, 1 means solid and 2
# means unknown. Unknown is blocked, never promoted to free space.
MAX_VOXELS = 262144
MAX_PREFIX_VOXELS = 530000
MAX_RASTER_VOXEL_WRITES = 8000000


def coin_box_cells(cell_size, orientation='X'):
    """Conservative grid size for an upright 2-euro coin with 1 mm clearance.

    Its circular face is enclosed in a 27.75 x 27.75 mm square. The thin
    dimension is 4.20 mm. No rotation or tilting is assumed during traversal.
    cell_size is (dx,dy,dz) in mm. A cell is counted even if only partially
    covered; this may reject usable geometry but must not admit a narrower box.
    """
    from r2_range_openings import COIN_LENGTH, COIN_WIDTH
    cell = _point(cell_size, 'cell size')
    if any(x <= 0 for x in cell):
        raise ValueError('cell size must be positive')
    axis = str(orientation).upper()
    if axis == 'X': extent = (COIN_LENGTH, COIN_WIDTH, COIN_LENGTH)
    elif axis == 'Y': extent = (COIN_WIDTH, COIN_LENGTH, COIN_LENGTH)
    else: raise ValueError('invalid coin orientation')
    ratios = tuple(x / r for x, r in zip(extent, cell))
    if not all(math.isfinite(value) and value <= MAX_VOXELS for value in ratios):
        raise ValueError('coin grid extent exceeds resource limit')
    counts = tuple(math.ceil(value) for value in ratios)
    if any(x < 1 or x > MAX_VOXELS for x in counts):
        raise ValueError('coin grid extent exceeds resource limit')
    return counts


def _int3(values, label, minimum=0):
    try: values = tuple(values)
    except TypeError as exc: raise ValueError('invalid ' + label) from exc
    if len(values) != 3 or any(type(x) is not int or x < minimum for x in values):
        raise ValueError('invalid ' + label)
    return values


def clearance_path(occupancy, shape, footprint, entry, goal, tick=None):
    """Find a conservative, axis-aligned coin-box path in a bounded voxel grid.

    occupancy is a flat bytes-like array in x-fastest, then y, then z order;
    zero is certified free, one occupied, two unknown. `shape` and `footprint`
    are integer triples; `entry` and `goal` are *lower-corner positions* of
    that footprint. The result is a six-connected list of lower-corner grid
    positions including both endpoints, or None if there is no path. Adjacent
    boxes overlap, so each straight one-cell translation stays inside their
    union. The box never rotates. Every voxel intersected by a box must be
    certified free; unknown or out-of-grid space blocks the route.

    This only proves a path relative to the supplied model. It does NOT prove
    the model represents deposited plastic, that an opening is reachable from
    outside, that the object is printable, or that a coin can physically enter.
    Those checks remain the caller's responsibility.
    """
    from array import array
    from collections import deque
    nx, ny, nz = _int3(shape, 'grid shape', 1)
    sx, sy, sz = _int3(footprint, 'footprint', 1)
    start = _int3(entry, 'entry')
    end = _int3(goal, 'goal')
    total = nx * ny * nz
    px, py, pz = nx + 1, ny + 1, nz + 1
    if total > MAX_VOXELS or px * py * pz > MAX_PREFIX_VOXELS:
        raise ValueError('coin voxel grid exceeds resource limit')
    if sx > nx or sy > ny or sz > nz:
        raise ValueError('coin footprint exceeds grid')
    try: data = memoryview(occupancy).cast('B')
    except (TypeError, ValueError) as exc: raise ValueError('invalid occupancy') from exc
    if len(data) != total or any(v > 2 for v in data):
        raise ValueError('invalid occupancy')
    extent = (nx-sx+1, ny-sy+1, nz-sz+1)
    if any(p >= bound for p, bound in zip(start, extent)) or any(p >= bound for p, bound in zip(end, extent)):
        raise ValueError('coin endpoint outside grid')
    # Integral volume of all occupied OR unknown cells. For any discrete
    # placement, one eight-corner query certifies the entire box is free.
    prefix = array('I', [0]) * (px * py * pz)
    plane = px * py
    for z in range(1, nz + 1):
        for y in range(1, ny + 1):
            row_sum = 0
            src = ((z-1)*ny + y-1)*nx
            dst = z*plane + y*px
            for x in range(1, nx + 1):
                row_sum += data[src+x-1] != 0
                i = dst+x
                prefix[i] = row_sum + prefix[i-px] + prefix[i-plane] - prefix[i-plane-px]
        if tick and z % 8 == 0: tick()

    def free(pos):
        x,y,z = pos; x2,y2,z2=x+sx,y+sy,z+sz
        a=z*plane+y*px+x; b=z2*plane+y2*px+x2
        count = (prefix[b] - prefix[z*plane+y2*px+x2]
                 - prefix[z2*plane+y*px+x2] - prefix[z2*plane+y2*px+x]
                 + prefix[z*plane+y*px+x2] + prefix[z*plane+y2*px+x]
                 + prefix[z2*plane+y*px+x] - prefix[a])
        return count == 0

    if not free(start) or not free(end): return None
    def index(p): return (p[2]*ny+p[1])*nx+p[0]
    first, last = index(start), index(end)
    parent = array('i', [-1]) * total
    parent[first] = first
    pending = deque([start]); visited = 0
    while pending:
        p = pending.popleft(); here = index(p)
        if here == last:
            path = []
            while True:
                z, rem = divmod(here, nx*ny); y, x = divmod(rem, nx)
                path.append((x,y,z))
                if parent[here] == here: break
                here = parent[here]
            path.reverse()
            return path
        x,y,z = p
        for q in ((x-1,y,z),(x+1,y,z),(x,y-1,z),(x,y+1,z),(x,y,z-1),(x,y,z+1)):
            if any(v < 0 or v >= n for v,n in zip(q,extent)): continue
            child = index(q)
            if parent[child] == -1 and free(q):
                parent[child] = here
                pending.append(q)
        visited += 1
        if tick and visited % 2048 == 0: tick()
    return None


def rasterize_bead_envelopes(shape, origin, cell_size, segments, *, bead_width,
                             layer_height, margin=0.0, tick=None):
    """Conservatively voxelize known straight deposited segments.

    A segment is a pair of XYZ endpoints in millimetres. For each segment,
    mark the entire axis-aligned box enclosing its bead (width/2 in XY,
    layer_height below Z, plus `margin` in all directions). The box is an
    intentionally generous superset, especially on diagonal moves. Voxels
    touching its boundary are occupied. Any box that touches the outside
    grid boundary is rejected rather than clipped. The caller MUST supply all
    relevant material/supports and conservative bead dimensions: an omitted
    or wrongly sized path invalidates any subsequent clearance result.

    This is a geometric analysis primitive, NOT a G-code state interpreter
    or a claim of printability. Arc expansion, retract debt, unknown macros,
    changing bead widths and geometry of non-path objects must be handled by
    the caller before invoking it.
    """
    nx,ny,nz = _int3(shape, 'grid shape', 1)
    org = _point(origin, 'origin'); cell = _point(cell_size, 'cell size')
    if any(v <= 0 for v in cell): raise ValueError('invalid cell size')
    if nx*ny*nz > MAX_VOXELS or (nx+1)*(ny+1)*(nz+1) > MAX_PREFIX_VOXELS:
        raise ValueError('coin voxel grid exceeds resource limit')
    try: width,height,gap = float(bead_width),float(layer_height),float(margin)
    except (TypeError,ValueError,OverflowError) as exc: raise ValueError('invalid bead dimensions') from exc
    if not all(math.isfinite(v) for v in (width,height,gap)) or width<=0 or height<=0 or gap<0:
        raise ValueError('invalid bead dimensions')
    upper = tuple(o+n*r for o,n,r in zip(org,(nx,ny,nz),cell))
    if not all(math.isfinite(v) for v in upper): raise ValueError('grid overflows')
    result=bytearray(nx*ny*nz)
    voxel_writes = 0
    for number, pair in enumerate(segments,1):
        if number>1000000: raise ValueError('coin segment limit exceeded')
        try: a,b=pair
        except (TypeError,ValueError) as exc: raise ValueError('invalid segment') from exc
        a,b=_point(a,'segment start'),_point(b,'segment end')
        if a == b: raise ValueError('zero-length bead segment is ambiguous')
        lower=(min(a[0],b[0])-width/2-gap, min(a[1],b[1])-width/2-gap,
               min(a[2],b[2])-height-gap)
        higher=(max(a[0],b[0])+width/2+gap, max(a[1],b[1])+width/2+gap,
                max(a[2],b[2])+gap)
        if any(not math.isfinite(v) for v in lower+higher) or any(l<=o or h>=u for l,h,o,u in zip(lower,higher,org,upper)):
            raise ValueError('bead envelope reaches outside grid')
        lo=tuple(math.floor(math.nextafter((v-o)/r,-math.inf)) for v,o,r in zip(lower,org,cell))
        hi=tuple(math.floor((v-o)/r) for v,o,r in zip(higher,org,cell))
        if any(l<0 or h>=n for l,h,n in zip(lo,hi,(nx,ny,nz))):
            raise ValueError('bead envelope reaches outside grid')
        voxel_writes += math.prod(h-l+1 for l,h in zip(lo,hi))
        if voxel_writes > MAX_RASTER_VOXEL_WRITES:
            raise ValueError('coin raster work limit exceeded')
        run=bytes([1])*(hi[0]-lo[0]+1)
        for z in range(lo[2],hi[2]+1):
            for y in range(lo[1],hi[1]+1):
                index=(z*ny+y)*nx+lo[0]
                result[index:index+len(run)]=run
        if tick and number%2048 == 0: tick()
    return result


def ranked_slot_surfaces(heights, shape, slot_cells, *, rim_cells=1,
                         max_height_span=2.0, limit=16, tick=None):
    """Rank caller-certified contiguous surface patches for a horizontal slot.

    `heights` is an x-fastest 2D array of top Z values (mm); None or NaN means
    no certified supporting surface at that cell. `slot_cells` is the
    axis-aligned (x,y) opening in grid cells and `rim_cells` adds the same
    number of cells on all sides. Every cell inside the expanded rectangle
    must be present, and its highest/lowest Z difference must not exceed the
    caller's conservative bound. Results are ordered by highest *minimum* Z,
    then least height variation, then deterministic coordinates. An isolated
    high point or a perimeter around an internal hole cannot qualify.

    Each result is {'slot': (x,y), 'z_min': ..., 'z_max': ...}; x/y are the
    opening's lower cell corner, not its centre. Height provenance, exposure
    to air, the 3D boolean cut, coin passage and actual printability MUST be
    established separately. This routine does not inspect G-code.
    """
    import heapq
    try:
        shape=tuple(shape); slot=tuple(slot_cells)
    except TypeError as exc: raise ValueError('invalid surface dimensions') from exc
    if (len(shape)!=2 or len(slot)!=2 or any(type(v) is not int or v<1 for v in shape+slot)
            or type(rim_cells) is not int or rim_cells<0 or type(limit) is not int or not 1<=limit<=128):
        raise ValueError('invalid surface dimensions')
    nx,ny=shape; sx,sy=slot
    if nx*ny>MAX_VOXELS or sx+2*rim_cells>nx or sy+2*rim_cells>ny:
        raise ValueError('surface grid or slot outside resource limits')
    try:
        span=float(max_height_span)
        count=len(heights)
    except (TypeError,ValueError,OverflowError) as exc:
        raise ValueError('invalid surface data') from exc
    if count!=nx*ny or not math.isfinite(span) or span<0:
        raise ValueError('invalid surface data')
    # Validate the whole grid rather than silently treating malformed inputs
    # as missing material. An unknown NaN is deliberately treated as absent.
    vals=[]
    for value in heights:
        if value is None: vals.append(None);continue
        if isinstance(value,bool): raise ValueError('invalid surface height')
        try: value=float(value)
        except (TypeError,ValueError,OverflowError) as exc: raise ValueError('invalid surface height') from exc
        if math.isinf(value): raise ValueError('invalid surface height')
        vals.append(value if math.isfinite(value) else None)
    wx,wy=sx+2*rim_cells,sy+2*rim_cells
    candidates=(nx-wx+1)*(ny-wy+1)
    if candidates*wx*wy > MAX_RASTER_VOXEL_WRITES:
        raise ValueError('surface search work limit exceeded')
    best=[];checked=0
    for y0 in range(ny-wy+1):
        for x0 in range(nx-wx+1):
            minimum=math.inf; maximum=-math.inf;valid=True
            for y in range(y0,y0+wy):
                for x in range(x0,x0+wx):
                    v=vals[y*nx+x]
                    if v is None:
                        valid=False;break
                    minimum=min(minimum,v);maximum=max(maximum,v)
                    if maximum-minimum > span:
                        valid=False;break
                if not valid: break
            if valid:
                x,y=x0+rim_cells,y0+rim_cells
                item=(minimum,-(maximum-minimum),-y,-x,maximum)
                if len(best)<limit:heapq.heappush(best,item)
                elif item>best[0]:heapq.heapreplace(best,item)
            checked+=1
            if tick and checked%2048==0:tick()
    best.sort(reverse=True)
    return [{'slot':(-item[3],-item[2]),'z_min':item[0],'z_max':item[4]} for item in best]


def highest_reachable_slot(occupancy, shape, footprint, candidates, goal, tick=None):
    """Choose the highest externally certified candidate with a free-box route.

    Each candidate is {'entry': (x,y,z), 'surface_z': float}. Entry is the
    lower corner of the coin box. The caller is responsible for verifying the
    slot's exposed surface and the geometrical correspondence between entry,
    surface and cutting body. At most 16 candidates are examined to bound
    memory and time; candidates are tried from highest to lowest surface.
    Unknown voxels are solid. Returns {'candidate': ..., 'path': ...} or None.
    This composes the two tests but is not a printability or real-world proof.
    """
    try: candidates=list(candidates)
    except TypeError as exc: raise ValueError('invalid slot candidates') from exc
    if len(candidates)>16: raise ValueError('too many slot candidates')
    normalized=[]
    for candidate in candidates:
        if not isinstance(candidate,dict) or set(candidate)!={'entry','surface_z'}:
            raise ValueError('invalid slot candidate')
        entry=_int3(candidate['entry'],'slot entry')
        if isinstance(candidate['surface_z'],bool):raise ValueError('invalid surface height')
        try:z=float(candidate['surface_z'])
        except (TypeError,ValueError,OverflowError) as exc:raise ValueError('invalid surface height') from exc
        if not math.isfinite(z):raise ValueError('invalid surface height')
        normalized.append({'entry':entry,'surface_z':z})
    normalized.sort(key=lambda c:(-c['surface_z'],c['entry']))
    for candidate in normalized:
        path=clearance_path(occupancy,shape,footprint,candidate['entry'],goal,tick=tick)
        if path is not None:
            return {'candidate':candidate,'path':path}
    return None


def split_extrusion_at_box(start, end, filament, lower, upper, *, clearance=0.0):
    """Plan a clipped straight extrusion without emitting or modifying G-code.

    Returns contiguous dictionaries {'kind': 'extrude'|'travel', 'start': XYZ,
    'end': XYZ, 'filament': mm}. Pieces inside the clearance-expanded box are
    travel with zero E, outside pieces retain their proportional original E.
    The whole original move is traversed, including a removed middle section.
    A tangent of zero length does not introduce a travel. Coordinates and E
    are unrounded; a real writer must independently manage firmware state,
    extrusion modes, retract debt, collisions and rounding/bead tolerances.
    Only straight, positive-deposition moves with no outstanding retract debt
    are within this function's contract; arcs must first be planner chords.
    """
    a=_point(start,'start');b=_point(end,'end')
    if a==b:raise ValueError('stationary extrusion is ambiguous')
    if isinstance(filament,bool):raise ValueError('invalid extrusion')
    try:e=float(filament)
    except (TypeError,ValueError,OverflowError) as exc:raise ValueError('invalid extrusion') from exc
    if not math.isfinite(e) or e<=0:raise ValueError('invalid extrusion')
    outside=outside_box_intervals(a,b,lower,upper,clearance)
    result=[];cursor=0.
    def add(kind,lo,hi):
        if hi<=lo:return
        result.append({'kind':kind,'start':point_on_segment(a,b,lo),
                       'end':point_on_segment(a,b,hi),
                       'filament': e*(hi-lo) if kind=='extrude' else 0.})
    for lo,hi in outside:
        if lo>cursor:add('travel',cursor,lo)
        add('extrude',lo,hi)
        cursor=hi
    if cursor<1:add('travel',cursor,1.)
    return result


def assess_model_cavity(occupancy, shape, footprint, entry, goal, portal, tick=None):
    """Assess a caller-certified voxel model, not a physical printed object.

    A fixed-orientation coin box must reach the goal from a grid-boundary
    placement. The caller supplies free cells of the *one externally certified
    slot*; these are temporarily sealed to test whether the goal's air region
    is enclosed. Unknown cells touching that region are inconclusive. The
    route must actually cross the supplied seal, and the entire goal box must
    remain in the same sealed-off component. Six-neighbour connectivity is a
    grid-model convention, not a claim that diagonal pinholes cannot leak.

    Values: 0 certified air, 1 material, 2 unknown. Returns model_enclosed,
    model_open, unknown, no_model_path, or portal_mismatch. A successful result
    is conditional on a complete, accurately certified solid/air model and a
    correctly identified exterior slot; deposition centrelines alone do not
    supply that certification. This helper neither parses G-code nor changes
    production output or authorizes printing.
    """
    from collections import deque
    nx,ny,nz = _int3(shape, 'grid shape', 1)
    sx,sy,sz = _int3(footprint, 'footprint', 1)
    start,end = _int3(entry, 'entry'),_int3(goal, 'goal')
    total=nx*ny*nz
    if total>MAX_VOXELS or (nx+1)*(ny+1)*(nz+1)>MAX_PREFIX_VOXELS:
        raise ValueError('coin voxel grid exceeds resource limit')
    try:
        view=memoryview(occupancy).cast('B')
    except (TypeError,ValueError) as exc:
        raise ValueError('invalid occupancy') from exc
    if len(view)!=total:
        raise ValueError('invalid occupancy')
    # Freeze once so caller mutation cannot change the two analyses midway.
    data=bytes(view)
    if any(value>2 for value in data):
        raise ValueError('invalid occupancy')
    dims=(nx,ny,nz); size=(sx,sy,sz)
    if any(s>n for s,n in zip(size,dims)) or any(
            p+s>n for p,s,n in zip(start,size,dims)) or any(
            p+s>n for p,s,n in zip(end,size,dims)):
        raise ValueError('coin endpoint outside grid')
    if not any(p==0 or p+s==n for p,s,n in zip(start,size,dims)):
        raise ValueError('entry must touch grid boundary')
    sealed=bytearray(data)
    cells=[]
    try:
        for raw in portal:
            if len(cells)>=total: raise ValueError('portal exceeds resource limit')
            point=_int3(raw,'portal cell')
            if any(v>=n for v,n in zip(point,dims)):
                raise ValueError('portal outside grid')
            x,y,z=point; idx=(z*ny+y)*nx+x
            if sealed[idx]!=0: raise ValueError('portal must contain distinct free cells')
            sealed[idx]=1;cells.append(point)
    except TypeError as exc:
        raise ValueError('invalid portal') from exc
    if not cells: raise ValueError('portal is empty')
    if not any(len({p[axis] for p in cells})==1 for axis in range(3)):
        raise ValueError('portal must be planar')
    path=clearance_path(data,dims,size,start,end,tick=tick)
    if path is None:return {'status':'no_model_path'}
    if len(path)*len(cells)>MAX_RASTER_VOXEL_WRITES:
        raise ValueError('portal intersection work limit exceeded')
    crossed=False
    for number,(x,y,z) in enumerate(path,1):
        if any(x<=a<x+sx and y<=b<y+sy and z<=c<z+sz for a,b,c in cells):
            crossed=True;break
        if tick and number%2048==0:tick()
    if not crossed:return {'status':'portal_mismatch'}
    def idx(x,y,z):return (z*ny+y)*nx+x
    if any(sealed[idx(end[0]+x,end[1]+y,end[2]+z)]!=0
           for z in range(sz) for y in range(sy) for x in range(sx)):
        return {'status':'portal_mismatch'}
    pending=deque([end]);seen=bytearray(total);seen[idx(*end)]=1
    unknown=False;visited=0
    while pending:
        x,y,z=pending.popleft();visited+=1
        if x in (0,nx-1) or y in (0,ny-1) or z in (0,nz-1):
            return {'status':'model_open','cells':visited}
        for a,b,c in ((x-1,y,z),(x+1,y,z),(x,y-1,z),(x,y+1,z),(x,y,z-1),(x,y,z+1)):
            i=idx(a,b,c)
            if sealed[i]==2:unknown=True
            elif sealed[i]==0 and not seen[i]:seen[i]=1;pending.append((a,b,c))
        if tick and visited%2048==0:tick()
    if any(not seen[idx(end[0]+x,end[1]+y,end[2]+z)]
           for z in range(sz) for y in range(sy) for x in range(sx)):
        return {'status':'portal_mismatch'}
    return {'status':'unknown' if unknown else 'model_enclosed','cells':visited}
