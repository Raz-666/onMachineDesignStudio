"""Analytic source-face/UV boundaries on a straight deposited centerline.

Classification is piecewise constant between triangle/skin intersections,
PNG texel boundaries and nearest-surface exchanges. No uniform-point sampling
may erase a short same-palette color island. The physical bead is not a pixel.
"""
import math
from r2_catalog import CatalogError

MAX_FACE_TESTS=2000000
MAX_PAIR_TESTS=1000000
MAX_CUTS=500000


class Budget:
    def __init__(self,tick):self.tick=tick;self.faces=0;self.pairs=0;self.cuts=0
    def face(self):
        self.faces+=1
        if self.faces>MAX_FACE_TESTS:raise CatalogError('Bricks: Farb-Flaechentestbudget ueberschritten')
        if self.faces%128==0:self.tick()
    def pair(self):
        self.pairs+=1
        if self.pairs>MAX_PAIR_TESTS:raise CatalogError('Bricks: Farb-Oberflaechenpaarbudget ueberschritten')
        if self.pairs%128==0:self.tick()
    def cut(self):
        self.cuts+=1
        if self.cuts>MAX_CUTS:raise CatalogError('Bricks: Farb-Grenzschnittbudget ueberschritten')
        if self.cuts%128==0:self.tick()


def coordinates(f,p):
    w=[p[j]-f['a'][j] for j in range(3)]
    dist=sum(w[j]*f['n'][j] for j in range(3))
    projected=[w[j]-dist*f['n'][j] for j in range(3)]
    pu=sum(projected[j]*f['u'][j] for j in range(3));pv=sum(projected[j]*f['v'][j] for j in range(3))
    b=(pu*f['vv']-pv*f['uv'])/f['det'];c=(pv*f['uu']-pu*f['uv'])/f['det']
    return dist,(1-b-c,b,c)


def cuts(a,b,z,faces,assets,images,budget):
    """Return sorted segment parameters. All decisions within intervals exact
    for the linear projection model (apart from documented float tolerances).
    Caller limits this segment to half a bead so its expanded face index is
    conservative. Budgets include inactive faces and all pair comparisons.
    """
    result={0.,1.};active=[]
    def add(t):
        if 1e-12<t<1-1e-12:budget.cut();result.add(t)
    def clip(lo,hi,v0,v1,lower):
        delta=v1-v0
        if abs(delta)<1e-15:return (lo,hi) if v0>=lower else (1.,0.)
        t=(lower-v0)/delta
        return (max(lo,t),hi) if delta>0 else (lo,min(hi,t))
    for f in faces:
        budget.face();d0,w0=coordinates(f,(*a,z));d1,w1=coordinates(f,(*b,z));lo,hi=0.,1.
        for x,y,lower in [(d0,d1,-f['reach']),(-d0,-d1,-f['reach'])]+[(x,y,-1e-5) for x,y in zip(w0,w1)]:
            lo,hi=clip(lo,hi,x,y,lower)
            if hi-lo<=1e-12:break
        if hi-lo<=1e-12:continue
        add(lo);add(hi);active.append((lo,hi,d0,d1))
        entry=assets.get(f['index'])
        if entry:
            uv=entry['uv'];im=images[entry['asset']['rendered_sha256']]
            for axis,size in ((0,im.width),(1,im.height)):
                u0=sum(w*p[axis] for w,p in zip(w0,uv));u1=sum(w*p[axis] for w,p in zip(w1,uv));du=u1-u0
                if abs(du)<1e-15:continue
                p,q=sorted((u0+du*lo,u0+du*hi))
                first=max(1,math.floor(p*size)+1);last=min(size-1,math.ceil(q*size)-1)
                if last-first+1>MAX_CUTS-budget.cuts:raise CatalogError('Bricks: zu viele PNG-Grenzen auf Farbsegment')
                for k in range(first,last+1):add((k/size-u0)/du)
    # abs(distanceA)==abs(distanceB) at roots of dA-dB OR dA+dB.
    # Include the classifier's equal-distance tolerance boundaries too.
    for i,(lo,hi,a0,a1) in enumerate(active):
        for low,high,b0,b1 in active[:i]:
            budget.pair();left=max(lo,low);right=min(hi,high)
            if right-left<=1e-12:continue
            for sign in (-1,1):
                v0=a0+sign*b0;delta=a1+sign*b1-v0
                if abs(delta)<1e-15:continue
                for level in (-1e-5,0.,1e-5):
                    t=(level-v0)/delta
                    if left<t<right:add(t)
    return sorted(result)


MAX_COVERAGE_SEGMENTS=20000


def covered_horizontal_faces(faces,touched,assets,fixed,base,plan,tick):
    from shapely.geometry import Polygon
    from r2_bricks_support import deposited
    proved=set();cache={};segments=0;h=plan['layer_h'];width=plan['width']
    for f in faces:
        if f['index'] in touched or f['index'] in assets:continue
        tick()
        if abs(f['n'][2])<1-1e-10:continue
        key=fixed.get(f['code'],base)
        a=f['a'];b=[a[j]+f['u'][j] for j in range(3)];c=[a[j]+f['v'][j] for j in range(3)]
        triangle=Polygon([p[:2] for p in (a,b,c)])
        if triangle.is_empty or triangle.area<=1e-12:continue
        masks=[]
        for n,layer in enumerate(plan['layers']):
            if n%128==0:tick()
            z=layer.get('sample_z_mm',plan['bounds'][0][2]+layer['z']-h/2)
            if abs(z-a[2])>h/2+1e-7:continue
            token=(n,key)
            if token not in cache:
                paths=[p['vertices'] for kind in ('color_walls','color_fill') for p in layer[kind] if p['color']==key]
                segments+=sum(len(p)-1 for p in paths)
                if segments>MAX_COVERAGE_SEGMENTS:
                    raise CatalogError('Bricks: Farb-Bead-Nachweisbudget ueberschritten')
                tick();cache[token]=deposited(paths,width);tick()
            masks.append(cache[token])
        if not masks:continue
        from shapely.ops import unary_union
        ink=unary_union(masks)
        # Only float tolerance, NOT a half-bead dilation of missing color.
        if triangle.difference(ink.buffer(1e-7)).area<=min(1e-8,triangle.area*1e-6):proved.add(f['index'])
    return proved
