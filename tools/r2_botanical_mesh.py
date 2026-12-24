#!/usr/bin/env python3
"""Native R2 botanical STL kits, not replicas of the uploaded catalogue part IDs.

Real closed meshes: swept peg stems, petalled heads, lobed leaves, blind sockets
and a weighted foot. Shared 3.18-mm bar reference. Models require slicing and
physical fit/stability acceptance; no direct printer G-code is generated.
"""
import json
import math
from pathlib import Path
import struct
from r2_brick_fit import brick_fit

# petals, head radius, head height, leaf lobes; deliberately distinct plant presets.
SPECS = {
 'gaensebluemchen':(12,12,2.4,1), 'sonnenblume':(14,18,3.2,1),
 'margerite':(16,14,2.4,1), 'rose':(7,13,6.4,1), 'tulpe':(3,11,6.4,1),
 'lavendel':(8,7,6.4,1), 'pfingstrose':(11,16,6.4,1), 'orchidee':(5,16,3.2,2),
 'kornblume':(9,11,3.2,1), 'mohnblume':(4,16,3.2,1), 'narzisse':(6,13,5.6,1),
 'iris':(3,16,4.8,2), 'dahlie':(12,15,5.6,1), 'kamille':(10,10,2.4,1),
 'veilchen':(5,9,2.4,1), 'glockenblume':(5,10,6.4,1), 'ziergras':(3,6,5.6,3),
 'schilfgras':(4,5,6.4,1), 'federgras':(9,8,6.4,5), 'haferhalm':(6,6,5.6,3),
 'segge':(3,7,4.8,3), 'eukalyptus':(4,9,3.2,3), 'farn':(5,8,3.2,7),
 'efeu':(5,10,3.2,3), 'beerenzweig':(6,9,4.8,3),
}
N=64


def sub(a,b): return tuple(a[i]-b[i] for i in range(3))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


class Mesh:
    def __init__(self): self.faces=[]
    def triangle(self,a,b,c):
        # Weld-equivalent coordinates also remove collapsed inner-axis quads.
        a,b,c=(tuple(round(x,7) for x in p) for p in (a,b,c))
        normal=cross(sub(b,a),sub(c,a))
        if sum(x*x for x in normal)>1e-16: self.faces.append((a,b,c))
    def quad(self,a,b,c,d):
        self.triangle(a,b,c);self.triangle(a,c,d)
    def write(self,path):
        with Path(path).open('wb') as f:
            f.write(b'R2 native botanical MODEL ONLY - slice and fit test required'.ljust(80,b'\0'))
            f.write(struct.pack('<I',len(self.faces)))
            for a,b,c in self.faces:
                v=cross(sub(b,a),sub(c,a));norm=math.sqrt(sum(x*x for x in v))
                f.write(struct.pack('<12fH',*(x/norm for x in v),*a,*b,*c,0))
    def bounds(self):
        return [[min(p[i] for face in self.faces for p in face),
                 max(p[i] for face in self.faces for p in face)] for i in range(3)]


def shell(rows, outer, inner, point=None):
    """Closed radial shell along ordered stations; inner radius zero makes a solid."""
    if point is None: point=lambda s,r,t:(r*math.cos(t),r*math.sin(t),s)
    o=[[point(s,outer(s,2*math.pi*j/N),2*math.pi*j/N) for j in range(N)] for s in rows]
    inn=[[point(s,inner(s),2*math.pi*j/N) for j in range(N)] for s in rows]
    m=Mesh()
    for i in range(len(rows)-1):
        for j in range(N):
            k=(j+1)%N
            m.quad(o[i][j],o[i][k],o[i+1][k],o[i+1][j])
            m.quad(inn[i][j],inn[i+1][j],inn[i+1][k],inn[i][k])
    for j in range(N):
        k=(j+1)%N
        m.quad(o[0][j],inn[0][j],inn[0][k],o[0][k])
        m.quad(o[-1][j],o[-1][k],inn[-1][k],inn[-1][j])
    return m


def radial_profile(rows, radii, holes):
    # Duplicate Z stations encode a horizontal shoulder / blind socket floor.
    # Indices, not z values, distinguish either side of such a shoulder.
    return shell(list(range(len(rows))),lambda i,t:radii[int(i)],lambda i:holes[int(i)],
                 lambda i,r,t:(r*math.cos(t),r*math.sin(t),rows[int(i)]))


def stem_mesh(posture, bar):
    shoulder=54.;theta={'gerade':0.,'geneigt':math.radians(25),'haengend':math.radians(105)}[posture]
    def axis(s):
        if s<=4:return (0.,s,0.)
        u=min(s,shoulder)-4
        angle=theta*u/(shoulder-4)
        radius=(shoulder-4)/theta if theta else 0
        x=radius*(1-math.cos(angle)) if theta else 0.
        z=4+radius*math.sin(angle) if theta else 4+u
        if s>shoulder:
            x+=(s-shoulder)*math.sin(theta);z+=(s-shoulder)*math.cos(theta)
        return x,z,angle
    def point(s,r,t):
        x,z,angle=axis(s)
        return x+r*math.cos(t)*math.cos(angle),r*math.sin(t),z-r*math.cos(t)*math.sin(angle)
    # Duplicate stations make true planar shoulders at axial 4 and 54 mm,
    # rather than tapered stops that would change the assembled stack length.
    stations=[0.,4.,4.]+[float(i) for i in range(6,54,2)]+[54.,54.,72.]
    radii=[bar/2,bar/2]+[2.]*(len(stations)-4)+[bar/2,bar/2]
    return shell(list(range(len(stations))),lambda i,t:radii[int(i)],lambda i:0.,
                 lambda i,r,t:point(stations[int(i)],r,t))



def export_native_kit(out, plant, posture='gerade', quantity=1, nozzle=.6, layer=.16, bed=(0,0,220,220), tick=lambda: None):
    if plant not in SPECS or posture not in ('gerade','geneigt','haengend'):
        raise ValueError('Unknown native plant/posture')
    if isinstance(quantity, bool) or not 1 <= int(quantity) <= 12 or int(quantity) != quantity:
        raise ValueError('Quantity must be an integer 1..12')
    fit=brick_fit(nozzle,layer);bar=fit['bar_d'];play=fit['body_play']
    petals,radius,height,lobes=SPECS[plant]
    # Leaf/head bores slide over the upper peg; foot/cap sockets are light interference.
    hole=(bar+play)/2;socket=(bar-play/2)/2
    head=shell([0.,.8,height*.6,height],
               lambda z,t:radius*(.72+.28*min(1,z/max(.8,height*.6)))*
                   (1+.18*math.cos(petals*t+(z/height)*.35)),lambda z:hole)
    leaf=shell([0.,1.6],lambda z,t:4.2+17*max(0.,math.cos(lobes*t))**4,lambda z:hole)
    spacer_h=18-3-3.2-height  # two leaves + head + cap insertion = upper peg length
    meshes={
        'foot':radial_profile([0.,4.,4.,8.],[16,16,16,15],[0,0,socket,socket]),
        'stem':stem_mesh(posture,bar),
        'leaf':leaf,'head':head,
        'spacer':radial_profile([0.,spacer_h],[3.6,3.6],[hole,hole]),
        'cap':radial_profile([0.,3.,3.,4.],[3.5,3.5,3.5,3.2],[socket,socket,0,0]),
    }
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    manifest=dict(schema='r2-native-botanical-kit/1',plant=plant,posture=posture,
                  design='Original R2 adaptation, NOT catalogue-part replicas',
                  print_ready=False,mesh_geometry_available=True,
                  bar_mm=bar,slide_bore_mm=2*hole,press_socket_mm=2*socket,
                  fit_physically_verified=False,parts=[],
                  assembly=['Print requested counts, remove supports and inspect each socket.',
                            'Insert lower stem peg 4 mm into foot socket (shoulder at foot top).',
                            'Slide both leaves over upper peg, rotate leaves as desired.',
                            'Add spacer, slide flower head onto peg, press cap onto final 3 mm.',
                            'Do not force a tight fit. Print fit coupons first and tune in slicer.',
                            'Bent/hanging stems require support/orientation planning and stability test.'],
                  limitations=['No replacement claim for original numbered parts, clips or ball joints.',
                               'Postures use continuous curved stems, NOT unimplemented articulated joints.',
                               'Organic silhouettes are stylized, not botanically exact CAD scans.',
                               'Individual STL models and arranged plate STL meshes. Re-slice required.'])
    for name,m in meshes.items():
        tick()
        file=name+'.stl';m.write(out/file)
        manifest['parts'].append(dict(file=file,count=int(quantity)*(2 if name=='leaf' else 1),
                                     triangles=len(m.faces),bounds_mm=m.bounds()))
    plate_layout(out, meshes, manifest, bed, tick=tick)
    tick()
    assembly_svg(out, manifest, height)
    from botanicals_modul import BotanicalsManager
    lines=['R2 NATIVE BOTANICAL - MODEL ONLY / SLICE BEFORE PRINTING', plant+' / '+posture,
           f'Peg {bar:g} mm, slide bore {2*hole:g} mm, press socket {2*socket:g} mm',
           f'Upper peg 18 mm = leaves 3.2 + spacer {spacer_h:g} + head {height:g} + cap 3 mm',
           'Lower peg 4 mm fits foot socket depth 4 mm. Fit and stability not proven.',
           'See assembly.svg for dimensioned stack; STL plates use by-layer slicing.',
           'Sideways stems: add tree supports from bed and 3 mm brim in slicer.',
           'Other parts: upright as exported. Check supports and preview every layer.',
           'No automatic Fin supports generated. No direct G-code / no autoprint.',
           'ASSEMBLY:'] + manifest['assembly']
    import textwrap
    lines=[row for line in lines for row in textwrap.wrap(line,83)]
    (out/'assembly.pdf').write_bytes(BotanicalsManager._baue_minimal_pdf(lines))
    (out/'kit.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (out/'assembly.txt').write_text('\n'.join(f'{i+1}. {s}' for i,s in enumerate(manifest['assembly']))+'\n')
    return manifest


def plate_layout(out, meshes, manifest, bed, tick=lambda: None):
    """Actual by-layer STL plates; 8 mm between AABBs for brims/support planning.

    Not by-object collision certification. Curved stem is laid on its side.
    Supports are never silently assumed to exist in an STL.
    """
    x0,y0,x1,y1=map(float,bed)
    if not all(math.isfinite(x) for x in (x0,y0,x1,y1)) or not (60<=x1-x0<=1000 and 60<=y1-y0<=1000):
        raise ValueError('Invalid bed dimensions')
    width,depth=x1-x0,y1-y0
    plates=[];current=Mesh();items=[];x=y=6.;row=0.
    def finish():
        if not items:return
        filename=f'plate-{len(plates)+1:02d}.stl';current.write(Path(out)/filename)
        plates.append(dict(file=filename,parts=list(items)))
    for part in manifest['parts']:
        source=meshes[part['file'][:-4]]
        # Rotate stem -90 deg about X to print longitudinally along the bed.
        transform=(lambda p:(p[0],-p[2],p[1])) if part['file']=='stem.stl' else (lambda p:p)
        faces=[[transform(p) for p in face] for face in source.faces]
        mins=[min(p[i] for face in faces for p in face) for i in range(3)]
        dims=[max(p[i] for face in faces for p in face)-mins[i] for i in range(3)]
        if dims[0]>width-12 or dims[1]>depth-12:
            raise ValueError(f"Native part {part['file']} does not fit the bed")
        for copy in range(part['count']):
            tick()
            if x+dims[0]>width-6:
                x=6.;y+=row+8.;row=0.
            if y+dims[1]>depth-6:
                finish();current=Mesh();items=[];x=y=6.;row=0.
            for face in faces:
                current.triangle(*(tuple(p[i]-mins[i]+(x if i==0 else y if i==1 else 0) for i in range(3)) for p in face))
            items.append(dict(part=part['file'],copy=copy+1,origin_mm=[x,y,0],size_mm=dims,
                              support_required=part['file']=='stem.stl'))
            x+=dims[0]+8.;row=max(row,dims[1])
    finish()
    manifest['plate_layout']=dict(origin_mm=[x0,y0],bed_size_mm=[width,depth],
        brim_recommendation_mm=3,minimum_object_gap_mm=8,mode='BY_LAYER_ONLY',
        supports_generated=False,
        support_strategy='Stem laid on side: organic/tree supports from bed plus 3-mm brim; inspect underside. Other parts upright as exported. Never print by object.',
        plates=plates)
    return plates


def assembly_svg(out, manifest, height):
    """Dimensioned exploded peg/shoulder stack; coordinates reflect actual axial lengths."""
    from xml.sax.saxutils import escape
    spacer=18-3-3.2-height
    stack=[('2 leaves',3.2,'#60835d'),('spacer',spacer,'#ccccaa'),('head',height,'#dca790'),('cap socket',3.,'#808c67')]
    y=390.;draw=[]
    draw.append('<rect x="155" y="210" width="18" height="180" fill="#bbb"/>')
    draw.append('<rect x="150" y="390" width="28" height="35" fill="#60835d"/>')
    draw.append('<path d="M105 210 H120 M113 210 V390 M105 390 H120" fill="none" stroke="#333"/>')
    draw.append('<text x="35" y="305">18 mm</text>')
    draw.append('<text x="190" y="420">Stem shoulder: axial 54 mm</text>')
    for name,length,color in stack:
        h=length*10
        draw.append(f'<rect x="130" y="{y-h:.2f}" width="68" height="{h:.2f}" fill="{color}" stroke="#333"/>')
        draw.append(f'<text x="218" y="{y-h/2:.2f}">{escape(name)}: {length:g} mm</text>')
        y-=h
    svg='<svg xmlns="http://www.w3.org/2000/svg" width="700" height="530" viewBox="0 0 700 530"><rect width="700" height="530" fill="white"/><g font-family="sans-serif" font-size="15">'
    svg+='<text x="25" y="30">R2 native botanical - dimensioned upper peg assembly</text>'
    svg+=f'<text x="25" y="60">{escape(manifest["plant"])} / {escape(manifest["posture"])}, peg diameter {manifest["bar_mm"]:g} mm</text>'
    svg+=''.join(draw)+'<text x="25" y="470">Upper peg: 18 mm = leaves + spacer + head + cap insertion</text><text x="25" y="500">Lower peg: 4 mm into 4 mm foot socket. Fit/stability test required.</text></g></svg>'
    (Path(out)/'assembly.svg').write_text(svg)
