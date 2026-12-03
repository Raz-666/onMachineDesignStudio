"""Source-face/PLANAR-PNG filament separation for explicit manual-change FDM.

Exact source RGB palette, no nearest-filament/tool guessing. Only opaque
palettes up to eight colors; source geometry stays unchanged. Surface skin
assignment has analytic face/texel boundaries within <=half-bead work segments, not claimed
as pixel-perfect decoration below nozzle resolution. Excessive swaps fail.
"""
import io
import math
from r2_catalog import CatalogError

MODES=('OFF','MANUAL')
MAX_COLORS=8
MAX_SAMPLES=250000
MAX_INDEX_CELLS=100000
MAX_SWAPS=128


def base_key(row):return 'RB_'+str(row['color'])


def separate(http,row,mesh,plan,tick=lambda:None,filament=1.75):
    from r2_ldraw_texture import prepare
    if row.get('data',{}).get('color_is_trans'):
        raise CatalogError('Bricks: transparente Grundfarbe braucht eigenes Materialprofil fuer Dekor')
    geometry=row['geometry'];base=base_key(row)
    assets=prepare(http,[row],tick).get(0,{})
    codes=['16']*len(mesh)
    for run in geometry.get('face_color_runs',[]):
        a=run['start'];b=a+run['count']
        if type(a) is not int or type(b) is not int or not 0<=a<=b<=len(mesh):raise CatalogError('Bricks: ungueltige Quell-Farbflaechen')
        codes[a:b]=[run['ldraw_color']]*(b-a)
    palette={base:dict(kind='requested_part_color',rebrickable_color=str(row['color']))}
    base_rgb=row.get('data',{}).get('color_rgb','').upper()
    base_opaque=bool(base_rgb) and not row.get('data',{}).get('color_is_trans')
    def rgb_key(rgb,kind='texture_rgb',code=None):
        rgb=rgb.upper()
        if len(rgb)!=6 or any(c not in '0123456789ABCDEF' for c in rgb):raise CatalogError('Bricks: ungueltiges Quell-RGB')
        if base_opaque and rgb==base_rgb:return base
        key='RGB_'+rgb
        palette.setdefault(key,dict(kind=kind,rgb=rgb,ldraw_color=code))
        if len(palette)>MAX_COLORS:raise CatalogError('Bricks: zu viele Originalfarben fuer manuelle Filamentwechsel')
        return key
    fixed={}
    for code,rgba in geometry.get('fixed_face_palette',{}).items():
        if len(rgba)!=9 or rgba[-2:].upper()!='FF':raise CatalogError('Bricks: transparente Quellfarben brauchen eigenes Materialprofil')
        fixed[code]=rgb_key(rgba[1:7],'ldraw_face',code)
    if any(code!='16' and code not in fixed for code in codes):raise CatalogError('Bricks: Quell-Farbflaeche ohne aufgeloeste Palette')
    images={};image_palettes={}
    for entry in assets.values():
        tick();asset=entry['asset'];key=asset['rendered_sha256']
        if key in images:continue
        from PIL import Image
        with Image.open(io.BytesIO(asset['png'])) as im:images[key]=im.convert('RGB').copy()
        colors=images[key].getcolors(MAX_COLORS+1)
        if colors is None:raise CatalogError('Bricks: PNG hat zu viele echte Farben fuer manuelle Filamentwechsel')
        image_palettes[key]={rgb_key(''.join('%02X'%v for v in color)) for _,color in colors}
    matrix=row['print_orientation']['matrix'];h=plan['layer_h'];width=plan['width']
    def rotated(p):return tuple(sum(r[j]*p[j] for j in range(3)) for r in matrix)
    faces=[];grid={};cell=max(2.,4*width);cells=0
    for i,tri in enumerate(mesh):
        if i%128==0:tick()
        if i not in assets and codes[i]=='16':continue
        q=[rotated(p) for p in tri];a,b,c=q
        u=[b[j]-a[j] for j in range(3)];v=[c[j]-a[j] for j in range(3)]
        n=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
        length=math.sqrt(sum(x*x for x in n))
        if length<1e-12:raise CatalogError('Bricks: entartete dekorierte Quellflaeche')
        n=tuple(x/length for x in n);uu=sum(x*x for x in u);vv=sum(x*x for x in v);uv=sum(u[j]*v[j] for j in range(3));det=uu*vv-uv*uv
        if det<=1e-16:raise CatalogError('Bricks: entartete Farbprojektion')
        reach=width/2*math.hypot(n[0],n[1])+h/2*abs(n[2])+1e-5
        face=dict(index=i,a=a,u=u,v=v,n=n,uu=uu,vv=vv,uv=uv,det=det,reach=reach,code=codes[i])
        faces.append(face)
        x0,y0=[math.floor((min(p[j] for p in q)-width)/cell) for j in (0,1)]
        x1,y1=[math.floor((max(p[j] for p in q)+width)/cell) for j in (0,1)]
        cells+=(x1-x0+1)*(y1-y0+1)
        if cells>MAX_INDEX_CELLS:raise CatalogError('Bricks: Farbprojektions-Indexbudget ueberschritten')
        for x in range(x0,x1+1):
            for y in range(y0,y1+1):grid.setdefault((x,y),[]).append(face)
    from r2_bricks_color_edges import Budget,cuts as boundary_cuts
    work=Budget(tick)
    samples=0;touched=set();used=set();required=set(fixed.values())
    for colors in image_palettes.values():required|=colors
    def color_at(point):
        nonlocal samples
        samples+=1
        if samples>MAX_SAMPLES:raise CatalogError('Bricks: Farbprojektions-Arbeitsbudget ueberschritten')
        if samples%128==0:tick()
        candidates=[]
        for f in grid.get((math.floor(point[0]/cell),math.floor(point[1]/cell)),[]):
            work.face()
            w=[point[j]-f['a'][j] for j in range(3)];dist=sum(w[j]*f['n'][j] for j in range(3))
            if abs(dist)>f['reach']:continue
            p=[w[j]-dist*f['n'][j] for j in range(3)]
            pu=sum(p[j]*f['u'][j] for j in range(3));pv=sum(p[j]*f['v'][j] for j in range(3))
            b=(pu*f['vv']-pv*f['uv'])/f['det'];c=(pv*f['uu']-pu*f['uv'])/f['det'];a=1-b-c
            if min(a,b,c)<-1e-5:continue
            i=f['index'];key=fixed.get(f['code'],base)
            if i in assets:
                entry=assets[i];uv=entry['uv'];tu=sum(t*coord[0] for t,coord in zip((a,b,c),uv));tv=sum(t*coord[1] for t,coord in zip((a,b,c),uv))
                im=images[entry['asset']['rendered_sha256']]
                x=min(im.width-1,max(0,int(tu*im.width)));y=min(im.height-1,max(0,int((1-tv)*im.height)))
                key=rgb_key(''.join('%02X'%v for v in im.getpixel((x,y))))
            candidates.append((abs(dist),key,i))
        if not candidates:return base
        closest=min(c[0] for c in candidates)
        nearest=[c for c in candidates if c[0]<=closest+1e-5]
        if len({c[1] for c in nearest})>1:raise CatalogError('Bricks: mehrdeutige Quellfarben an gleicher Oberflaeche')
        touched.update(c[2] for c in nearest)
        return nearest[0][1]
    for layer in plan['layers']:
        tick();z=layer.get('sample_z_mm',plan['bounds'][0][2]+layer['z']-h/2)
        for kind in ('walls','fill'):
            result=[]
            for path in layer[kind]:
                for a,b in zip(path,path[1:]):
                    length=math.dist(a,b);count=max(1,int(math.ceil(length/(width/2))))
                    runs=[]
                    for j in range(count):
                        p=[a[k]+(b[k]-a[k])*j/count for k in (0,1)];q=[a[k]+(b[k]-a[k])*(j+1)/count for k in (0,1)]
                        mid=[(p[k]+q[k])/2 for k in (0,1)]
                        candidates=grid.get((math.floor(mid[0]/cell),math.floor(mid[1]/cell)),[])
                        boundaries=boundary_cuts(p,q,z,candidates,assets,images,work)
                        for start,end in zip(boundaries,boundaries[1:]):
                            aa=[p[k]+(q[k]-p[k])*start for k in (0,1)]
                            bb=[p[k]+(q[k]-p[k])*end for k in (0,1)]
                            point=[(aa[k]+bb[k])/2 for k in (0,1)]+[z]
                            key=color_at(point);used.add(key)
                            if runs and runs[-1]['color']==key:runs[-1]['vertices'][-1]=bb
                            else:runs.append(dict(color=key,vertices=[aa,bb]))
                    for run in runs:
                        if result and result[-1]['color']==run['color'] and result[-1]['vertices'][-1]==run['vertices'][0]:
                            result[-1]['vertices'].extend(run['vertices'][1:])
                        else:result.append(run)
            for run in result:
                if not any(tuple(round(v,3) for v in a)!=tuple(round(v,3) for v in b)
                           and round(math.dist(a,b)*h*width/(math.pi*(filament/2)**2),5)>0
                           for a,b in zip(run['vertices'],run['vertices'][1:])):
                    raise CatalogError('Bricks: Farbdetail unter tatsaechlicher G-Code-Ausgabeaufloesung')
            layer['color_'+kind]=result
    if required-used:raise CatalogError('Bricks: Original-Dekorfarbe unter Druckaufloesung oder ohne extrudierte Flaeche')
    # A triangulation may contain tiny same-color slivers BETWEEN centerlines.
    # Do not confuse absence of a point witness with missing physical material:
    # for HORIZONTAL fixed-color faces only, prove the WHOLE triangle covered
    # by actually planned same-color beads in the touching layer. No extension,
    # recoloring, face omission or analogous guess for arbitrary 3-D/TEXMAP.
    from r2_bricks_color_edges import covered_horizontal_faces
    bead_witnesses=covered_horizontal_faces(faces,touched,assets,fixed,base,plan,tick)
    if {f['index'] for f in faces}-(touched|bead_witnesses):
        raise CatalogError('Bricks: dekorierte Quellflaeche ohne nachgewiesene Farbextrusion')
    old=sum(len(path)-1 for layer in plan['layers'] for key in ('walls','fill') for path in layer[key])
    new=sum(len(p['vertices'])-1 for layer in plan['layers'] for key in ('color_walls','color_fill') for p in layer[key])
    plan['moves']+=new-old
    row['color_separation']=dict(mode='MANUAL',palette=palette,used=sorted(used),sample_spacing_mm=width/2,
        samples=samples,source_surface_skin=True,pixel_exact=False,manual_swaps_required=bool(used-{base}),
        analytic_color_boundaries=True,bead_covered_faces=len(bead_witnesses),face_tests=work.faces,pair_tests=work.pairs,boundary_cuts=work.cuts)
    plan['color_separation']=row['color_separation']
    return plan
