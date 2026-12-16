"""Deterministic, four-connected bridges for stencil and collage plates.

Grow all existing material components through permitted cells simultaneously.
The first meeting of two components adds their two shortest grid paths, then
joins their sets. Registration holes and cells outside the carrier are never
available. Memory grows linearly in grid cells rather than in island count.
"""
from array import array
from collections import deque


def connect(mask, allowed, seed, width, tick=None, limit=None):
    rows = len(mask)
    cols = len(mask[0]) if rows else 0
    if not rows or not cols or len(allowed) != rows or any(len(x) != cols for x in mask) or any(len(x) != cols for x in allowed):
        raise ValueError('invalid bridge grid')
    sr, sc = seed
    if not (0 <= sr < rows and 0 <= sc < cols and mask[sr][sc] and allowed[sr][sc]):
        return 0, False
    width = max(1, int(width))
    size = rows * cols
    owner = array('i', [0]) * size
    previous = array('i', [-1]) * size
    cells = deque()
    component = 0
    visits = 0

    def check():
        nonlocal visits
        visits += 1
        if tick is not None and visits % 4096 == 0:
            tick()

    def neighbors(i):
        r, c = divmod(i, cols)
        if r: yield i-cols
        if c: yield i-1
        if c+1 < cols: yield i+1
        if r+1 < rows: yield i+cols

    # Label the initial four-connected material, enqueue all its cells as
    # simultaneous BFS sources. No mutation happens while labels are built.
    for r, row in enumerate(mask):
        for c, active in enumerate(row):
            i = r * cols + c
            if not active or owner[i]:
                continue
            if not allowed[r][c]:
                raise ValueError('material overlaps a protected registration hole')
            component += 1
            owner[i] = component
            flood = deque([i])
            while flood:
                j = flood.popleft(); cells.append(j); check()
                for k in neighbors(j):
                    rr, cc = divmod(k, cols)
                    if mask[rr][cc] and not owner[k]:
                        if not allowed[rr][cc]:
                            raise ValueError('material overlaps a protected registration hole')
                        owner[k] = component
                        flood.append(k)
    if component <= 1:
        return 0, True
    parents = list(range(component + 1))
    def find(x):
        while parents[x] != x:
            parents[x] = parents[parents[x]]
            x = parents[x]
        return x
    def draw(i):
        while i != -1:
            check()
            r, c = divmod(i, cols)
            r0, r1 = max(0, r-width//2), min(rows, r-width//2+width)
            c0, c1 = max(0, c-width//2), min(cols, c-width//2+width)
            # A protected hole can split the brush footprint. Only add the
            # portion attached to the path cell, never isolated diagonal dots.
            brush = [(r, c)]; seen = {(r, c)}
            while brush:
                rr, cc = brush.pop()
                mask[rr][cc] = True
                for nr, nc in ((rr-1,cc),(rr+1,cc),(rr,cc-1),(rr,cc+1)):
                    if (r0 <= nr < r1 and c0 <= nc < c1 and allowed[nr][nc]
                            and (nr,nc) not in seen):
                        seen.add((nr,nc)); brush.append((nr,nc))
            i = previous[i]

    remaining = component
    bridges = 0
    while cells:
        i = cells.popleft(); check()
        for j in neighbors(i):
            r, c = divmod(j, cols)
            if not allowed[r][c]:
                continue
            if not owner[j]:
                owner[j] = owner[i]
                previous[j] = i
                cells.append(j)
            elif owner[i] != owner[j]:
                a, b = find(owner[i]), find(owner[j])
                if a == b:
                    continue
                if limit is not None and bridges >= limit:
                    return bridges, False
                draw(i); draw(j)
                parents[b] = a
                bridges += 1
                remaining -= 1
                if remaining == 1:
                    return bridges, True
    return bridges, False
