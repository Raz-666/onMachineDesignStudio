#!/usr/bin/env python3
"""MANUAL.pdf — the illustrated user handbook (stamped at build time).
Mirrors MANUAL.md: daily workflow first, generators next, calibration ladder,
reference tables. 21 vector diagrams (font specimens + range variants drawn
from the REAL generator glyph data), full parameter tables."""
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer,
                                Table, TableStyle, PageBreak, HRFlowable, CondPageBreak, KeepTogether)
from reportlab.platypus.flowables import Flowable
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Circle, Polygon, PolyLine
from r2_version import VERSION as _R2VER
from make_texture_pdf import PAT_ORDER as _PAT_ORDER   # ONE truth for the pattern count

FD = '/usr/share/fonts/truetype/dejavu/'
pdfmetrics.registerFont(TTFont('DVS', FD + 'DejaVuSans.ttf'))
pdfmetrics.registerFont(TTFont('DVSB', FD + 'DejaVuSans-Bold.ttf'))

BLUE = colors.HexColor('#1c4e8c'); LBLUE = colors.HexColor('#e8f0fa')
ORANGE = colors.HexColor('#e07b00'); GRAY = colors.HexColor('#58595b')
LGRAY = colors.HexColor('#f2f2f2'); GREEN = colors.HexColor('#1e7d32')
RED = colors.HexColor('#b3261e'); PURPLE = colors.HexColor('#6a3fb5')
TEAL = colors.HexColor('#00706b'); BLACK = colors.HexColor('#111111')

S = {
 'title': ParagraphStyle('t', fontName='DVSB', fontSize=26, leading=30, textColor=BLUE, alignment=TA_CENTER),
 'sub':   ParagraphStyle('s', fontName='DVS', fontSize=14.5, leading=20.5, textColor=GRAY, alignment=TA_CENTER),
 'h1':    ParagraphStyle('h1', fontName='DVSB', fontSize=21, leading=27, textColor=BLUE, spaceBefore=12, spaceAfter=2, keepWithNext=1),
 'h2':    ParagraphStyle('h2', fontName='DVSB', fontSize=15.5, leading=22, spaceBefore=17, spaceAfter=8, keepWithNext=1),
 'p':     ParagraphStyle('p', fontName='DVS', fontSize=12.2, leading=18.6, spaceAfter=7, allowWidows=0, allowOrphans=0),
 'b':     ParagraphStyle('b', fontName='DVS', fontSize=12.2, leading=18, leftIndent=12, spaceAfter=5.5, allowWidows=0, allowOrphans=0),
 'code':  ParagraphStyle('c', fontName='DVS', fontSize=10.8, leading=15.8, backColor=LGRAY, borderPadding=5, leftIndent=6, spaceAfter=8, allowWidows=0, allowOrphans=0),
 'cap':   ParagraphStyle('cap', fontName='DVS', fontSize=10.5, leading=15, textColor=GRAY, alignment=TA_CENTER, spaceBefore=3, spaceAfter=8, allowWidows=0, allowOrphans=0),
 'ts':    ParagraphStyle('ts', fontName='DVSB', fontSize=10.5, leading=14.2, textColor=colors.white),
 'tc':    ParagraphStyle('tc', fontName='DVS', fontSize=10.5, leading=14.2),
 'end':   ParagraphStyle('end', fontName='DVSB', fontSize=13, leading=18, textColor=BLUE, alignment=TA_CENTER),
}
H1 = lambda t: Paragraph(t, S['h1'])
def H2(t): return [CondPageBreak(46*mm), Paragraph(t, S['h2'])]
def CENT(d):
    d.hAlign='CENTER'; return d
P = lambda t: Paragraph(t, S['p']); CAP = lambda t: Paragraph(t, S['cap'])
B = lambda *i: [Paragraph('•  ' + x, S['b']) for x in i]
CODE = lambda t: Paragraph(t.replace('\n', '<br/>').replace(' ', '&nbsp;'), S['code'])

def TBL(headers, rows, widths, pad=4):
    data = [[Paragraph(h, S['ts']) for h in headers]] + [[Paragraph(c, S['tc']) for c in r] for r in rows]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,0), BLUE),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, LGRAY]),
        ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor('#c9d4e4')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('LEFTPADDING', (0,0), (-1,-1), 4), ('RIGHTPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), pad), ('BOTTOMPADDING', (0,0), (-1,-1), pad)]))
    return t

# ============================ DIAGRAMS ============================
def d_state_machine():
    d = Drawing(480, 210); 
    def box(x,y,w,h,txt,fill,fs=9):
        d.add(Rect(x,y,w,h,rx=6,fill=1,stroke=0,fillColor=fill))
        d.add(String(x+w/2,y+h/2-3,txt,fontName='DVSB',fontSize=fs,textAnchor='middle',fillColor=colors.white))
    def arrow(x1,y1,x2,y2,lbl='',lx=0,ly=0,col=GRAY):
        d.add(Line(x1,y1,x2,y2,strokeColor=col,strokeWidth=1.1)); import math
        a=math.atan2(y2-y1,x2-x1)
        for s in (2.6,-2.6): d.add(Line(x2,y2,x2-5*math.cos(a-s),y2-5*math.sin(a-s),strokeColor=col,strokeWidth=1.1))
        if lbl: d.add(String((x1+x2)/2+lx,(y1+y2)/2+ly,lbl,fontName='DVS',fontSize=7.3,fillColor=col))
    box(15,155,90,26,'idle',BLUE); box(190,155,100,26,'waiting',ORANGE)
    box(355,155,100,26,'starting',GRAY); box(355,85,100,26,'printing',GREEN)
    box(190,85,100,26,'paused',colors.HexColor('#c79100')); box(190,12,100,26,'filament',TEAL)
    box(15,12,90,26,'finished',PURPLE)
    arrow(105,168,190,168,'PRINT_START',0,8); arrow(290,168,355,168,'decision',0,8)
    arrow(405,155,405,111,'file released',8,7); arrow(355,98,290,98,'PAUSE / M600',0,8)
    arrow(290,85,355,85,'RESUME',0,-11); arrow(240,85,240,38,'runout / M600',8,0)
    arrow(240,38,240,85,'RESUME (purge)',0,-13)
    arrow(355,90,105,30,'PRINT_END / legacy end',26,26)
    d.add(Line(60,38,60,155,strokeColor=colors.HexColor('#9bb2cc'),strokeWidth=1,strokeDashArray=[3,3]))
    d.add(String(52,90,'watcher re-syncs',fontName='DVS',fontSize=7.5,fillColor=GRAY,angle=90))
    return d

def d_start_stages():
    stages=[('Homing','cyan scanner','r2_stage_home'),('Bed heats','red chase','r2_stage_heat'),
            ('Bed mesh','magenta scanner','r2_stage_mesh'),('Hotend heats','red chase','r2_stage_heat'),
            ('Temp ok','-','r2_hot'),('Purge/Prime','leveling','r2_prime'),('PRINT','slow blue breath','r2_printing')]
    d=Drawing(480,120); x=8
    for i,(n,led,snd) in enumerate(stages):
        w=57
        d.add(Rect(x,55,w,30,rx=5,fill=1,stroke=0,fillColor=BLUE if i<len(stages)-1 else GREEN))
        d.add(String(x+w/2,75,n,fontName='DVSB',fontSize=7.6,textAnchor='middle',fillColor=colors.white))
        d.add(String(x+w/2,64,'State: '+led,fontName='DVS',fontSize=6.3,textAnchor='middle',fillColor=colors.HexColor('#d7e3f4')))
        d.add(String(x+w/2,43,snd,fontName='DVS',fontSize=6.6,textAnchor='middle',fillColor=GRAY))
        if i<len(stages)-1:
            d.add(Line(x+w+1,70,x+w+8,70,strokeColor=GRAY,strokeWidth=1.2))
            d.add(Polygon(points=[x+w+8,70,x+w+3,72.4,x+w+3,67.6],fillColor=GRAY,stroke=0))
        x+=w+8
    d.add(String(240,26,'parked HIGH while heating · nozzle never waits on the bed · overrides applied before the file runs',
                 fontName='DVS',fontSize=7.5,textAnchor='middle',fillColor=GRAY))
    d.add(String(240,97,'Print start choreography (identical for every start mode)',fontName='DVSB',fontSize=9.5,textAnchor='middle',fillColor=BLUE))
    return d

def d_l1l2():
    d=Drawing(480,170)
    d.add(String(240,158,'L1/L2 temperatures & speed — every object starts from scratch',fontName='DVSB',fontSize=9.5,textAnchor='middle',fillColor=BLUE))
    ox,oy,w,h=40,22,400,112
    d.add(Line(ox,oy,ox+w,oy,strokeColor=colors.black,strokeWidth=1)); d.add(Line(ox,oy,ox,oy+h,strokeColor=colors.black,strokeWidth=1))
    for i in range(5):
        d.add(Line(ox+i*100,oy,ox+i*100,oy+3,strokeColor=colors.black))
        d.add(String(ox+i*100,oy-10,f'obj {i+1}' if i else 'obj 1',fontName='DVS',fontSize=7,textAnchor='middle'))
    d.add(String(ox+w/2,2,'print progress — sequential "print by object"',fontName='DVS',fontSize=7,textAnchor='middle',fillColor=GRAY))
    yL1,yL2,ys1,ys2=oy+30,oy+88,oy+12,oy+54
    poly=[]; x=ox
    for i in range(4):
        poly+=[(x,yL1),(x+22,yL1),(x+22,yL2),(x+100,yL2)]; x+=100
    for i in range(len(poly)-1): d.add(Line(poly[i][0],poly[i][1],poly[i+1][0],poly[i+1][1],strokeColor=RED,strokeWidth=1.6))
    poly=[]; x=ox
    for i in range(4):
        poly+=[(x,ys1),(x+22,ys1),(x+22,ys2),(x+100,ys2)]; x+=100
    for i in range(len(poly)-1): d.add(Line(poly[i][0],poly[i][1],poly[i+1][0],poly[i+1][1],strokeColor=BLUE,strokeWidth=1.6,strokeDashArray=[3,2]))
    d.add(String(ox+6,yL1+5,'L1 temp (adhesion)',fontName='DVS',fontSize=7,fillColor=RED))
    d.add(String(ox+130,yL2+5,'L2 temp from layer 2',fontName='DVS',fontSize=7,fillColor=RED))
    d.add(String(ox+26,ys1-10,'L1 speed 75% (feature factors capped)',fontName='DVS',fontSize=7,fillColor=BLUE))
    d.add(String(ox+215,ys2+5,'L2 speed 100% (feature factor)',fontName='DVS',fontSize=7,fillColor=BLUE))
    d.add(String(ox+398,yL1-16,'object change: pause + wait for L1',fontName='DVSB',fontSize=6.8,fillColor=GREEN,textAnchor='end'))
    return d

def d_seq():
    d=Drawing(480,178)
    d.add(String(240,166,'Sequential object detection — why z-hop cannot fool it',fontName='DVSB',fontSize=9.5,textAnchor='middle',fillColor=BLUE))
    ox,oy,w=40,25,400
    d.add(Line(ox,oy,ox+w,oy,strokeColor=colors.black,strokeWidth=1))
    yts,ytl=oy+96,oy+30
    d.add(Line(ox,yts,ox+w,yts,strokeColor=GREEN,strokeWidth=0.8,strokeDashArray=[4,3]))
    d.add(String(ox+w-2,yts+3,'high-water ≥1.6',fontName='DVS',fontSize=6.6,textAnchor='end',fillColor=GREEN))
    d.add(Line(ox,ytl,ox+w,ytl,strokeColor=ORANGE,strokeWidth=0.8,strokeDashArray=[4,3]))
    d.add(String(ox+w+2,ytl-2,'Z < 1.5',fontName='DVS',fontSize=6.6,fillColor=ORANGE))
    d.add(Line(ox+10,ytl+6,ox+10,oy+106,strokeColor=BLUE,strokeWidth=1.8))
    d.add(Line(ox+10,oy+106,ox+80,oy+106,strokeColor=BLUE,strokeWidth=1.8))
    d.add(Line(ox+80,oy+106,ox+90,ytl+4,strokeColor=BLUE,strokeWidth=1.8))
    d.add(Line(ox+90,ytl+4,ox+150,ytl+4,strokeColor=BLUE,strokeWidth=1.8))
    d.add(String(ox+16,oy+108,'object 1 (vase only rises)',fontName='DVS',fontSize=7,fillColor=BLUE))
    d.add(String(ox+14,ytl+9,'fall >1 mm + stays low ≥0.8 s',fontName='DVSB',fontSize=7,fillColor=GREEN))
    d.add(String(ox+92,ytl+10,'→ OBJECT CHANGE: L1 restart',fontName='DVSB',fontSize=7.2,fillColor=GREEN))
    d.add(Line(ox+230,ytl+2,ox+230,oy+70,strokeColor=RED,strokeWidth=1.8))
    d.add(Line(ox+230,oy+70,ox+330,oy+70,strokeColor=RED,strokeWidth=1.8))
    for hx in (ox+250,ox+280,ox+310):
        d.add(Line(hx,oy+52,hx,oy+70,strokeColor=RED,strokeWidth=1.4)); d.add(Line(hx,oy+70,hx+8,oy+52,strokeColor=RED,strokeWidth=1.4))
    d.add(String(ox+236,oy+74,'object 2 (low layers, z-hop travels)',fontName='DVS',fontSize=7,fillColor=RED))
    d.add(String(ox+244,oy+40,'hop bounces: fall ≤1 mm and/or brief',fontName='DVSB',fontSize=7,fillColor=RED))
    d.add(String(ox+244,oy+31,'→ ignored (no false alarm)',fontName='DVSB',fontSize=7,fillColor=RED))
    return d

def d_calibration():
    steps=['1 Shaper','2 Probe Z','3 Screws','4 Extruder','5 PID','6 Mesh','7 PA','8 Flow']
    d=Drawing(480,62); x=6
    for i,s in enumerate(steps):
        w=54
        d.add(Rect(x,22,w,24,rx=5,fill=1,stroke=0,fillColor=BLUE if i%2==0 else colors.HexColor('#2f6db3')))
        d.add(String(x+w/2,31,s,fontName='DVSB',fontSize=7,textAnchor='middle',fillColor=colors.white))
        if i<len(steps)-1:
            d.add(Line(x+w+1,34,x+w+4.5,34,strokeColor=GRAY,strokeWidth=1.2))
            d.add(Polygon(points=[x+w+4.5,34,x+w+2.5,35.4,x+w+2.5,32.6],fillColor=GRAY,stroke=0))
        x+=w+5
    d.add(String(240,10,'once per printer (left -> right) - then per material: Temp Tower + Ironing card',
                 fontName='DVS', fontSize=6.8, textAnchor='middle', fillColor=GRAY))
    return d

def d_menu():
    d=Drawing(480,195)
    d.add(String(240,183,'LCD menu overview (12864 — every line fits 16 characters)',fontName='DVSB',fontSize=9.5,textAnchor='middle',fillColor=BLUE))
    def box(x,y,w,h,t,f,fs=7):
        d.add(Rect(x,y,w,h,rx=4,fill=1,stroke=0,fillColor=f))
        d.add(String(x+w/2,y+h/2-2.5,t,fontName='DVSB',fontSize=fs,textAnchor='middle',fillColor=colors.white))
    def ln(x1,y1,x2,y2): d.add(Line(x1,y1,x2,y2,strokeColor=colors.HexColor('#9bb2cc'),strokeWidth=0.9))
    box(195,155,90,18,'R2-D2',BLUE,fs=9)
    # R89/R90: seven groups - Tools (the seven part generators) joined the row
    items=[('Start Print?',ORANGE),('Live Tuning',GREEN),('Pre-Print',GRAY),('Macros',TEAL),
           ('Tools',colors.HexColor('#5a3d8a')),('Maintenance',PURPLE),('System',RED)]
    xs=[2,70,138,206,274,342,410]
    for (n,c),x in zip(items,xs):
        ln(240,155,x+32,127); box(x,109,64,18,n,c,fs=6.4)
    subs=[('AS SLICED / AS','LEGACY / cancel',),
          ('speed+accel global,','vel, extrusion,','pause'),
          ('Z-babysteps,','cockpit, material,','temps+fan L2, mesh'),
          ('load/unload, sync,','sounds',''),
          ('cable ties, angles,','lithophane, gaskets,','frames, labels,','plotter'),
          ('vib, level, mesh,','extr, PID, PA, flow,','tower, iron, fil,','KAMP, tests'),
          ('restarts 2x,','shutdown 2x,','save config')]
    col=[0,0, 1,1,1, 2,2,2, 3,3,3, 4,4,4,4, 5,5,5,5, 6,6,6]
    ys=[96,88, 96,88,80, 96,88,80, 96,88,80, 96,88,80,72, 96,88,80,72, 96,88,80]
    for line,y,c in zip([l for grp in subs for l in grp],ys,col):
        d.add(String(xs[c]+32,y,line,fontName='DVS',fontSize=5.9,textAnchor='middle',fillColor=GRAY))
    d.add(String(240,12,'Live Tuning appears during a print — for EVERY start mode, legacy included',fontName='DVS',fontSize=7.5,textAnchor='middle',fillColor=GRAY))
    return d

def d_park():
    d=Drawing(480,190)
    d.add(String(240,178,'Safe parking — every pause, the same anatomy',fontName='DVSB',fontSize=9.5,textAnchor='middle',fillColor=BLUE))
    # bed top view
    d.add(Rect(40,30,290,130,fillColor=colors.white,strokeColor=GRAY,strokeWidth=1.2))
    d.add(String(185,15,'bed, top view (objects from the file polygons)',fontName='DVS',fontSize=7,fillColor=GRAY,textAnchor='middle'))
    d.add(Rect(80,70,110,60,rx=3,fillColor=LBLUE,strokeColor=BLUE,strokeWidth=1))
    d.add(String(135,95,'objects',fontName='DVSB',fontSize=8,textAnchor='middle',fillColor=BLUE))
    d.add(Circle(310,145,9,fillColor=GREEN,stroke=0))
    d.add(String(310,128,'PARK',fontName='DVSB',fontSize=6.5,textAnchor='middle',fillColor=GREEN))
    d.add(String(310,120,'farthest',fontName='DVS',fontSize=5.8,textAnchor='middle',fillColor=GREEN))
    d.add(String(310,112,'corner',fontName='DVS',fontSize=5.8,textAnchor='middle',fillColor=GREEN))
    d.add(Line(135,100,295,138,strokeColor=GREEN,strokeWidth=1.2,strokeDashArray=[4,3]))
    d.add(String(60,45,'front left = fallback',fontName='DVS',fontSize=6.5,fillColor=GRAY))
    # side annotations
    notes=[('lift +5 mm (capped below Z max)','never rams the frame'),
           ('retract −3 mm anti-ooze','only if hotend ≥ 170 °C'),
           ('sensor OFF · timeout ∞','no false runout while parked'),
           ('resume: XY first, then Z F300','slow — cannot rip the print off')]
    y=160
    for a,b in notes:
        d.add(String(344,y,a,fontName='DVSB',fontSize=7,fillColor=colors.black))
        d.add(String(344,y-9,b,fontName='DVS',fontSize=6.6,fillColor=GRAY)); y-=30
    return d

def d_runout():
    d=Drawing(480,110)
    d.add(String(240,98,'Filament runout — the friendly way',fontName='DVSB',fontSize=9.5,textAnchor='middle',fillColor=BLUE))
    steps=[('filament\nempty','alarm\n6 s repeat'),('pause at NEXT\nlayer boundary','clean layer\nfinish'),('filament\nmode','load new\nfilament'),('insert event','squeak'),('RESUME','purge 15 mm\n+ continue')]
    x=10
    for i,(a,b) in enumerate(steps):
        w=80
        d.add(Rect(x,38,w,34,rx=5,fill=1,stroke=0,fillColor=TEAL if i in (0,2) else BLUE))
        for j,l in enumerate(a.split('\n')): d.add(String(x+w/2,62-j*9,l,fontName='DVSB',fontSize=7,textAnchor='middle',fillColor=colors.white))
        for j,l in enumerate(b.split('\n')): d.add(String(x+w/2,26-j*8,l,fontName='DVS',fontSize=6.2,textAnchor='middle',fillColor=GRAY))
        if i<len(steps)-1:
            d.add(Line(x+w+1,55,x+w+8,55,strokeColor=GRAY,strokeWidth=1.2))
            d.add(Polygon(points=[x+w+8,55,x+w+4,57,x+w+4,53],fillColor=GRAY,stroke=0))
        x+=w+10
    d.add(String(240,8,'no print is ever canceled by runout — direct drive keeps enough filament to finish the layer',
                 fontName='DVS',fontSize=7.3,textAnchor='middle',fillColor=GRAY))
    return d

def d_mesh():
    d=Drawing(480,120)
    d.add(String(240,108,'Bed mesh dispatch — who decides the mesh area?',fontName='DVSB',fontSize=9.5,textAnchor='middle',fillColor=BLUE))
    d.add(Rect(10,60,120,30,rx=6,fill=1,stroke=0,fillColor=BLUE))
    d.add(String(70,74,'_CALIBRATE_MESH',fontName='DVSB',fontSize=7.4,textAnchor='middle',fillColor=colors.white))
    d.add(String(70,65,'PROFILE=r2',fontName='DVS',fontSize=6.6,textAnchor='middle',fillColor=colors.white))
    qs=[('KAMP installed + objects + ON?','KAMP adaptive (KAMP cfg)',GREEN,160),
        ('native ADAPTIVE + objects?','Klipper adaptive, margin 5',ORANGE,270),
        ('else','full bed',RED,380)]
    for q,a,c,xx in qs:
        d.add(Line(130,70,xx-4,70,strokeColor=GRAY,strokeWidth=1))
        d.add(Polygon(points=[xx,70,xx-5,72,xx-5,68],fillColor=GRAY,stroke=0))
        d.add(String(xx+2,78,q,fontName='DVSB',fontSize=6.8,fillColor=c))
        d.add(String(xx+2,58,a,fontName='DVS',fontSize=6.6,fillColor=GRAY))
    d.add(String(240,15,'always at BED temperature · saved as profile r2 (session) · persistence is your choice',
                 fontName='DVS',fontSize=7.3,textAnchor='middle',fillColor=GRAY))
    return d

def d_stack():
    d=Drawing(480,150)
    d.add(String(240,138,'Override priority — who wins?',fontName='DVSB',fontSize=9.5,textAnchor='middle',fillColor=BLUE))
    rows=[('1  LCD override (ON + value > 0)','your explicit choice',GREEN,300),
          ('2  file value (PRINT_START params / M104…)','what the slicer asks',ORANGE,240),
          ('3  material preset (PLA/PETG/…)','your saved defaults',BLUE,180)]
    y=95
    for a,b,c,w in rows:
        x=(480-w)/2
        d.add(Rect(x,y,w,24,rx=4,fill=1,stroke=0,fillColor=c))
        d.add(String(240,y+12,a,fontName='DVSB',fontSize=8,textAnchor='middle',fillColor=colors.white))
        d.add(String(240,y+3.5,b,fontName='DVS',fontSize=6.4,textAnchor='middle',fillColor=colors.white))
        y-=32
    d.add(String(240,14,'gate: switch OFF or value 0 → the next lower layer rules · AS SLICED bypasses layer 1 entirely (file = king)',
                 fontName='DVS',fontSize=7.3,textAnchor='middle',fillColor=GRAY))
    return d

def d_robot():
    d=Drawing(220,235); line=GRAY
    d.add(Circle(110,170,42,fillColor=colors.HexColor('#eef2f8'),strokeColor=line,strokeWidth=1.2))
    d.add(Circle(110,170,10,fillColor=BLUE,stroke=0)); d.add(Circle(110,170,4.5,fillColor=colors.white,stroke=0))
    d.add(Rect(96,195,28,7,rx=3,fillColor=colors.HexColor('#9bb2cc'),stroke=0))
    d.add(Rect(70,75,80,60,rx=6,fillColor=colors.HexColor('#dfe7f2'),strokeColor=line,strokeWidth=1.2))
    d.add(Rect(84,115,52,8,rx=2,fillColor=BLUE,stroke=0))
    for i in range(4): d.add(Circle(84+i*17,95,5.5,fillColor=colors.HexColor('#0a1f4d'),stroke=0))
    ledc=[colors.HexColor('#0a1f4d'),BLUE,colors.HexColor('#2f6db3'),colors.HexColor('#5b8fd6')]
    for i in range(4): d.add(Circle(60+i*18,42,6,fillColor=ledc[i],stroke=0))
    
    d.add(Circle(160,42,6,fillColor=ORANGE,stroke=0)); d.add(String(160,29,'nozzle',fontName='DVS',fontSize=7,fillColor=GRAY,textAnchor='middle'))
    d.add(Line(80,75,70,52,strokeColor=line,strokeWidth=3)); d.add(Line(140,75,150,52,strokeColor=line,strokeWidth=3))
    d.add(Line(60,52,84,52,strokeColor=line,strokeWidth=3)); d.add(Line(136,52,160,52,strokeColor=line,strokeWidth=3))
    return d


# ---- R37 power/electrics diagrams ----
def d_power_tree():
    d=Drawing(480,225)
    d.add(String(240,213,'Voltage map — who feeds whom (and who must not)',fontName='DVSB',fontSize=9.5,textAnchor='middle',fillColor=BLUE))
    def box(x,y,w,h,txt,fill,fs=7.5,tc=colors.white):
        d.add(Rect(x,y,w,h,rx=5,fill=1,stroke=0,fillColor=fill))
        for j,l in enumerate(txt.split('\n')): d.add(String(x+w/2,y+h-11-j*9.5,l,fontName='DVSB' if j==0 else 'DVS',fontSize=fs,textAnchor='middle',fillColor=tc))
    box(170,178,140,20,'230 V mains + fuse',GRAY)
    d.add(Line(240,178,240,160,strokeColor=GRAY,strokeWidth=1.3))
    box(170,136,140,24,'[ 24 V PSU ]',BLUE)
    d.add(Line(240,136,240,124,strokeColor=GRAY,strokeWidth=1.3))
    d.add(Line(15,124,465,124,strokeColor=RED,strokeWidth=2))
    d.add(String(15,128,'+24 V rail',fontName='DVS',fontSize=7,fillColor=RED))
    d.add(Line(15,118,465,118,strokeColor=colors.black,strokeWidth=1.4))
    d.add(String(15,108,'0 V (GND)',fontName='DVS',fontSize=7,fillColor=GRAY))
    for x,w,n in [(18,88,'bed heater\n(HB, 20 A fuse)'),(116,88,'hotend\n(E0)'),(214,100,'steppers\nX Y Z E'),(324,60,'fans\n24 V'),(394,68,'probe /\nVIN pin')]:
        box(x,88 if x>300 else 84,w,32,n,colors.HexColor('#4a4a4a'),fs=6.6)
        d.add(Line(x+w/2,124,x+w/2,120 if x>300 else 116,strokeColor=RED,strokeWidth=1))
    box(15,40,205,52,'SKR mini E3 v3.0\nonboard 5 V buck ~1 A max\n(made for the logic — not for a Pi)',BLUE,fs=7.5)
    d.add(Line(60,118,60,92,strokeColor=RED,strokeWidth=1.2))
    box(245,40,220,52,'POWER FROM THE BOARD BUCK = NO\nPi + Neopixels on ~1 A rail:\nbrown-outs, unstable Pi, SD risk',RED,fs=7)
    d.add(Line(100,92,100,118,strokeColor=colors.HexColor('#9bb2cc'),strokeWidth=0))
    box(245,4,220,28,'DCDC 24V->5V >=3 A feeds Pi\nBTT DCDC Mode V1.0 (Neo-PWR1) or buck',GREEN,fs=6.8)
    d.add(Line(355,118,355,32,strokeColor=RED,strokeWidth=1.2))
    return d

def d_supply_target():
    d=Drawing(480,232)
    d.add(String(240,220,'Target wiring — one 24 V source, dedicated 5 V rails, ONE ground star',fontName='DVSB',fontSize=9.5,textAnchor='middle',fillColor=BLUE))
    def box(x,y,w,h,txt,fill,fs=7.2,tc=colors.white):
        d.add(Rect(x,y,w,h,rx=5,fill=1,stroke=0,fillColor=fill))
        for j,l in enumerate(txt.split('\n')): d.add(String(x+w/2,y+h-11-j*9.5,l,fontName='DVSB' if j==0 else 'DVS',fontSize=fs,textAnchor='middle',fillColor=tc))
    box(12,120,86,64,'24 V PSU\nV+  V-',GRAY)
    d.add(Line(98,168,290,168,strokeColor=RED,strokeWidth=2)); d.add(String(120,172,'+24 V (red)',fontName='DVS',fontSize=7,fillColor=RED))
    box(290,128,96,56,'DCDC 24V->5V\n>=3 A\n(5.0-5.2 V!)',GREEN)
    d.add(Line(386,168,455,168,strokeColor=RED,strokeWidth=2)); d.add(String(390,199,'+5 V (Pi)',fontName='DVS',fontSize=7,fillColor=RED))
    box(120,128,130,56,'SKR mini E3 v3.0\nVIN+ / VIN-\nUART to Pi (3 wires)',BLUE)
    box(372,150,98,44,'Pi Zero 2 W\nUSB-PWR or GPIO\n5V (2/4) + GND (6)',ORANGE,fs=6.8)
    box(372,86,98,44,'5x Neopixel\nexternal 5 V\ndata: PA8 + resistor',PURPLE,fs=6.8)
    d.add(Line(386,150,386,140,strokeColor=RED,strokeWidth=1.6))
    d.add(Line(421,128,421,130,strokeColor=RED,strokeWidth=1.6))
    d.add(Line(386,140,421,140,strokeColor=RED,strokeWidth=1.6)); d.add(String(300,143,'+5 V (own rail)',fontName='DVS',fontSize=7,fillColor=RED))
    d.add(Line(300,140,386,140,strokeColor=RED,strokeWidth=1.6))
    d.add(Line(60,120,60,34,strokeColor=colors.black,strokeWidth=1.6))
    d.add(Line(185,128,185,34,strokeColor=colors.black,strokeWidth=1.6))
    d.add(Line(338,128,338,34,strokeColor=colors.black,strokeWidth=1.6))
    d.add(Line(421,86,421,34,strokeColor=colors.black,strokeWidth=1.6))
    d.add(Line(40,34,455,34,strokeColor=colors.black,strokeWidth=3.4))
    d.add(String(250,20,'COMMON GROUND STAR — every V- tied HERE. Only GND is shared: NEVER tie +5 V of two sources!',
                 fontName='DVSB',fontSize=7.6,textAnchor='middle',fillColor=GREEN))
    d.add(String(250,8,'SW_USB jumper on the SKR: REMOVE (no USB-5V backfeed) · measure 5.0-5.2 V BEFORE connecting Pi',
                 fontName='DVS',fontSize=7,textAnchor='middle',fillColor=GRAY))
    return d

def d_uart():
    d=Drawing(480,168)
    d.add(String(240,156,'UART serial link — 3 wires instead of USB',fontName='DVSB',fontSize=9.5,textAnchor='middle',fillColor=BLUE))
    def pin(x,y,txt,anchor='start'):
        d.add(Circle(x,y,2.6,fillColor=colors.white,strokeColor=GRAY,strokeWidth=1))
        d.add(String(x+6 if anchor=='start' else x-6,y-2.5,txt,fontName='DVS',fontSize=7,fillColor=colors.black,textAnchor='start' if anchor=='start' else 'end'))
    d.add(Rect(14,36,168,100,rx=6,strokeColor=BLUE,strokeWidth=1.2,fillColor=colors.HexColor('#eef2f8')))
    d.add(String(98,122,'Raspberry Pi Zero 2 W',fontName='DVSB',fontSize=8.4,textAnchor='middle',fillColor=BLUE))
    d.add(String(98,111,'GPIO header',fontName='DVS',fontSize=7,textAnchor='middle',fillColor=GRAY))
    d.add(Rect(298,36,168,100,rx=6,strokeColor=GREEN,strokeWidth=1.2,fillColor=colors.HexColor('#eef8f2')))
    d.add(String(382,122,'SKR mini E3 v3.0',fontName='DVSB',fontSize=8.4,textAnchor='middle',fillColor=GREEN))
    d.add(String(382,111,'TFT port',fontName='DVS',fontSize=7,textAnchor='middle',fillColor=GRAY))
    pin(176,92,'pin 8  TXD','end'); pin(176,68,'pin 10 RXD','end'); pin(176,48,'pin 6  GND','end')
    pin(304,92,'RX   (TFT pin 2)'); pin(304,68,'TX   (TFT pin 3)'); pin(304,48,'GND (TFT pin 4)')
    d.add(Line(182,92,298,92,strokeColor=ORANGE,strokeWidth=1.8)); d.add(String(240,97,'TX -> RX',fontName='DVSB',fontSize=7.2,textAnchor='middle',fillColor=ORANGE))
    d.add(Line(182,68,298,68,strokeColor=TEAL,strokeWidth=1.8)); d.add(String(240,73,'RX <- TX',fontName='DVSB',fontSize=7.2,textAnchor='middle',fillColor=TEAL))
    d.add(Line(182,48,298,48,strokeColor=colors.black,strokeWidth=1.8)); d.add(String(240,53,'GND <-> GND  (mandatory!)',fontName='DVSB',fontSize=7.2,textAnchor='middle',fillColor=colors.black))
    d.add(String(240,24,'crossover! Pi-TX goes to board-RX · both boards keep their OWN 5 V supply',
                 fontName='DVS',fontSize=7.4,textAnchor='middle',fillColor=GRAY))
    d.add(String(240,12,'[mcu] serial: /dev/ttyAMA0 · baud 250000 · restart_method: command  (pin numbers: verify against the BTT pinout PDF)',
                 fontName='DVS',fontSize=7,textAnchor='middle',fillColor=GRAY))
    return d

def d_prime():
    d=Drawing(480,132)
    d.add(String(240,120,'Prime line — probe-safe: only X, start right, drawn toward x=0',fontName='DVSB',fontSize=9.5,textAnchor='middle',fillColor=BLUE))
    d.add(Rect(60,18,300,84,strokeColor=GRAY,strokeWidth=1.2,fillColor=colors.HexColor('#eef2f8')))
    d.add(Rect(60,18,16,84,fillColor=colors.HexColor('#f6dede'),strokeColor=GRAY,strokeWidth=0.5))
    d.add(Rect(344,18,16,84,fillColor=colors.HexColor('#f6dede'),strokeColor=GRAY,strokeWidth=0.5))
    d.add(String(68,104,'margin 5 mm',fontName='DVS',fontSize=6,fillColor=GRAY))
    d.add(String(352,104,'margin 5 mm',fontName='DVS',fontSize=6,fillColor=GRAY))
    d.add(Rect(180,42,120,44,rx=4,fillColor=LBLUE,strokeColor=BLUE,strokeWidth=1))
    d.add(String(240,60,'objects',fontName='DVSB',fontSize=8,textAnchor='middle',fillColor=BLUE))
    d.add(String(240,50,'(file polygons)',fontName='DVS',fontSize=6.6,textAnchor='middle',fillColor=BLUE))
    d.add(Circle(284,34,3.4,fillColor=GREEN,strokeColor=GREEN))
    d.add(Line(284,34,96,34,strokeColor=GREEN,strokeWidth=3.5))
    d.add(Polygon(points=[84,34,96,39,96,29],fillColor=GREEN,stroke=0))
    d.add(String(284,42,'start (right)',fontName='DVSB',fontSize=7,textAnchor='middle',fillColor=GREEN))
    d.add(String(184,42,'up to 110 mm · width 1.2 mm · toward x=0',fontName='DVSB',fontSize=7,textAnchor='middle',fillColor=GREEN))
    d.add(String(184,24,'[probe] x/y offset respected — nozzle AND probe stay on the bed',fontName='DVS',fontSize=6.8,textAnchor='middle',fillColor=GRAY))
    d.add(String(52,10,'x=0',fontName='DVS',fontSize=6.6,fillColor=GRAY))
    d.add(String(352,10,'x=max',fontName='DVS',fontSize=6.6,fillColor=GRAY))
    d.add(String(400,70,'_PROBE_STOW',fontName='DVSB',fontSize=8,fillColor=PURPLE))
    d.add(String(400,60,'runs first',fontName='DVS',fontSize=7,fillColor=PURPLE))
    d.add(String(400,49,'KAMP LINE purge',fontName='DVS',fontSize=7,fillColor=GRAY))
    d.add(String(400,39,'skipped if probe',fontName='DVS',fontSize=7,fillColor=GRAY))
    d.add(String(400,29,'offset &gt; 10 mm',fontName='DVS',fontSize=7,fillColor=GRAY))
    d.add(Line(396,66,320,52,strokeColor=PURPLE,strokeWidth=1,strokeDashArray=[3,2]))
    return d

# ============================ DOC ============================
class Mark(Flowable):
    ch=''
    def __init__(self, ch=''):
        super().__init__(); self.ch=ch; self.width=0; self.height=0
    def draw(self): pass

class Doc(BaseDocTemplate):
    def __init__(self, fn):
        super().__init__(fn, pagesize=A4, leftMargin=17*mm, rightMargin=17*mm, topMargin=16*mm,
                         bottomMargin=16*mm, title='R2-D2 Macro System — Manual (illustrated edition)',
                         author='klipper-e3-r2d2')
        f=Frame(self.leftMargin,self.bottomMargin,self.width,self.height,id='f')
        self.addPageTemplates([PageTemplate(id='pt',frames=[f],onPage=self.footer,onPageEnd=self.header)])
        self.ch=''
    def afterFlowable(self, fl):
        if isinstance(fl, Mark): self.ch=fl.ch
    def header(self,c,doc):
        if not self.ch: return
        c.saveState(); c.setFont('DVSB',7.5); c.setFillColor(BLUE)
        c.drawRightString(A4[0]-17*mm,A4[1]-10*mm,self.ch); c.restoreState()
    def footer(self,c,doc):
        c.saveState(); c.setFont('DVS',7.5); c.setFillColor(GRAY)
        c.drawString(17*mm,9*mm,'R2-D2 Macro System · %s · user handbook' % _R2VER)
        c.drawRightString(A4[0]-17*mm,9*mm,f'Page {doc.page}')
        c.setStrokeColor(colors.HexColor('#c9d4e4')); c.setLineWidth(0.6); c.line(17*mm,12*mm,A4[0]-17*mm,12*mm)
        c.restoreState()

# ---- R82 diagrams: file flow, calibration ladder, font specimen, label anatomy, range variants --

def _font_lines(m, text, fname, x0, base, cap_px, stroke=0.8, col=None):
    """render stroke-font text with the REAL glyph data from r2_postproc.
    Returns (list_of_PolyLine, advance_end_x). cap_px = cap height in px."""
    col = col or colors.black
    g = m._label_glyphs(fname)
    scale = cap_px / max(0.5, g['cap_units'])
    out = []
    x = x0
    for ch in text:
        adv, sts = g.get(ch, (3.0, []))
        for st in sts:
            pts = []
            for (px, py) in st:
                pts.append(x + px * scale)
                pts.append(base - (py - g['baseline']) * scale)
            if len(pts) >= 4:
                out.append(PolyLine(points=pts, strokeColor=col, strokeWidth=stroke))
        x += adv * scale
    return out, x


def d_file_flow():
    d = Drawing(480, 205)
    d.add(String(240, 195, 'Intended flow from upload to print — check each file', fontName='DVSB', fontSize=9.5, textAnchor='middle', fillColor=BLUE))
    def box(x, y, w, h, t1, t2='', c=BLUE, fs=7.2):
        d.add(Rect(x, y, w, h, rx=5, fill=1, stroke=0, fillColor=c))
        d.add(String(x + w / 2, y + h / 2 + (2.4 if t2 else 0), t1, fontName='DVSB', fontSize=fs, textAnchor='middle', fillColor=colors.white))
        if t2:
            d.add(String(x + w / 2, y + h / 2 - 6, t2, fontName='DVS', fontSize=6.2, textAnchor='middle', fillColor=colors.white))
    def arr(x1, y1, x2, y2):
        d.add(Line(x1, y1, x2, y2, strokeColor=GRAY, strokeWidth=1.1))
        import math as _fm
        a = _fm.atan2(y2 - y1, x2 - x1)
        for da in (0, 2.55, -2.55):
            d.add(Polygon(points=[x2, y2, x2 - 6 * _fm.cos(a - da), y2 - 6 * _fm.sin(a - da)], fillColor=GRAY, stroke=0))
    box(160, 168, 160, 20, 'upload / copy / scp', 'Mainsail · USB · scp', colors.HexColor('#2f6db3'))
    box(160, 136, 160, 20, 'gcodes folder', 'systemd service watches (1 s)', GRAY)
    box(120, 100, 240, 22, 'r2_postproc.py — the interceptor', '', BLUE)
    box(8, 54, 145, 34, 'G-code', 'tagged: LAYER_MARK +', GREEN)
    d.add(String(80, 56, 'APPLY_TYPE + _FILE_INFO', fontName='DVS', fontSize=6.0, textAnchor='middle', fillColor=colors.white))
    box(160, 52, 150, 32, 'images / text', 'png/jpg/svg/pdf/txt ->', GREEN)
    d.add(String(235, 56, 'pen-plot file in place', fontName='DVS', fontSize=6.0, textAnchor='middle', fillColor=colors.white))
    box(318, 54, 150, 34, 'generators', 'Range · Labels · towers', GREEN)
    d.add(String(393, 56, '· bridge · resonance', fontName='DVS', fontSize=6.0, textAnchor='middle', fillColor=colors.white))
    box(160, 14, 240, 22, 'start dialog: AS LEGACY or AS SLICED', '', ORANGE)
    d.add(String(240, 40, 'PRINT -> held at position 0 -> decision', fontName='DVS', fontSize=6.4, textAnchor='middle', fillColor=GRAY))
    d.add(String(240, 2, 'then: homing -> bed temp -> adaptive mesh -> nozzle wipe -> purge -> L1 rules -> layer 2 = L2', fontName='DVS', fontSize=6.6, textAnchor='middle', fillColor=GRAY))
    arr(240, 168, 240, 156); arr(240, 136, 240, 122)
    arr(200, 100, 80, 88); arr(240, 100, 240, 84); arr(285, 100, 393, 88)
    arr(240, 52, 240, 36)
    return d


def d_calib_ladder():
    d = Drawing(480, 118)
    d.add(String(240, 108, 'The calibration ladder — the Maintenance menu follows it top to bottom', fontName='DVSB', fontSize=9.5, textAnchor='middle', fillColor=BLUE))
    r1 = ['1 PID', '2 Leveling', '3 Bed mesh', '4 Extruder', '5 Shaper']
    r2 = ['6 Temp tower', '7 Flow', '8 PA + smooth', '9 Retract', '10 Bridge', '11 Ironing']
    def row(items, y, c, label):
        d.add(String(4, y + 6, label, fontName='DVSB', fontSize=6.4, fillColor=c))
        x = 74
        w = (452 - 74 - 6 * (len(items) - 1)) / len(items)
        for i, s in enumerate(items):
            d.add(Rect(x, y, w, 20, rx=5, fill=1, stroke=0, fillColor=c))
            d.add(String(x + w / 2, y + 6.5, s, fontName='DVSB', fontSize=7.0, textAnchor='middle', fillColor=colors.white))
            if i < len(items) - 1:
                d.add(Line(x + w + 0.5, y + 10, x + w + 5.5, y + 10, strokeColor=GRAY, strokeWidth=1.1))
                d.add(Polygon(points=[x + w + 6, y + 10, x + w + 2, y + 11.8, x + w + 2, y + 8.2], fillColor=GRAY, stroke=0))
            x += w + 6
    row(r1, 78, BLUE, 'once per\nprinter')
    row(r2, 36, colors.HexColor('#2f8f4e'), 'per\nmaterial')
    d.add(Line(240, 78, 240, 60, strokeColor=GRAY, strokeWidth=1.1))
    d.add(Polygon(points=[240, 57, 237.4, 62, 242.6, 62], fillColor=GRAY, stroke=0))
    d.add(String(252, 64, 'shaper honest -> PA/flow tests are meaningful', fontName='DVS', fontSize=6.4, fillColor=GRAY))
    d.add(String(240, 14, 'then: care — Clean Nozzle · Filament (cold pull) · Z Gantry Sync · KAMP · Tests', fontName='DVS', fontSize=7.0, textAnchor='middle', fillColor=GRAY))
    return d


def d_font_specimen():
    import importlib.util as _ilu
    _p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'r2_postproc.py')
    _sp = _ilu.spec_from_file_location('r2p_fonts', _p)
    _m = _ilu.module_from_spec(_sp); _sp.loader.exec_module(_m)
    d = Drawing(480, 320)
    d.add(String(240, 311, 'The eight label fonts — same cap height, real glyph data from the generator', fontName='DVSB', fontSize=9.5, textAnchor='middle', fillColor=BLUE))
    rows = [('SMOOTH', 'proportional, handwriting-like — the all-rounder'),
            ('MONO', 'even letter widths — technical, numbers'),
            ('COND', 'Oswald: condensed + tall x-height — the small-text workhorse'),
            ('NARROW', 'Roboto Condensed: clean + narrow'),
            ('CAPS', 'Bebas: everything prints as capitals — key fobs'),
            ('SCRIPT', 'Dancing Script: flowing handwriting with swashes'),
            ('HAND', 'Caveat: casual marker handwriting'),
            ('PLATE', 'D-DIN: clean technical plate lettering')]
    y = 280
    for fname, desc in rows:
        lines, xe = _font_lines(_m, 'Garage 0815', fname, 96, y, 15.5)
        for ln in lines:
            d.add(ln)
        d.add(String(8, y - 4, fname, fontName='DVSB', fontSize=7.6, fillColor=BLUE))
        d.add(String(96, y - 22, desc, fontName='DVS', fontSize=6.2, fillColor=GRAY))
        d.add(Line(96, y - 15.5, min(xe, 470), y - 15.5, strokeColor=colors.HexColor('#dfe6f0'), strokeWidth=0.5))
        y -= 30
    d.add(String(240, 6, 'stroke = letter line width (0.6 mm = one line per stroke) · letters never get shorter — the label grows', fontName='DVS', fontSize=6.6, textAnchor='middle', fillColor=GRAY))
    return d


def d_label_anatomy():
    import importlib.util as _ilu
    _p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'r2_postproc.py')
    _sp = _ilu.spec_from_file_location('r2p_fonts', _p)
    _m = _ilu.module_from_spec(_sp); _sp.loader.exec_module(_m)
    d = Drawing(480, 150)
    d.add(String(240, 141, 'Label anatomy — hole, margins, auto-fit and the grown fallback', fontName='DVSB', fontSize=9.5, textAnchor='middle', fillColor=BLUE))
    # left: normal 50x15 label, hole LEFT  ·  right: grown label (same scale!)
    sc = 2.7
    y0 = 48
    x0, w = 30, 50 * sc
    x1, w1 = 300, 61 * sc
    h = 15 * sc
    d.add(Rect(x0, y0, w, h, rx=3, fillColor=colors.HexColor('#f4f7fb'), strokeColor=BLUE, strokeWidth=1.2))
    d.add(Circle(x0 + 2 * sc, y0 + h / 2, 2.5 * sc, fillColor=colors.white, strokeColor=GRAY, strokeWidth=1.0))
    lines, xe = _font_lines(_m, 'GARAGE', 'COND', x0 + 10 * sc, y0 + 5.4 * sc, 7.6 * sc, stroke=1.0, col=BLUE)
    for ln in lines:
        d.add(ln)
    d.add(String(x0 + w / 2, y0 + h + 12, '50 × 15 mm · hole LEFT, 2 mm from the edge', fontName='DVS', fontSize=6.4, textAnchor='middle', fillColor=GRAY))
    d.add(String(x0 + w / 2, y0 + h + 4, 'text fills ~94% of the free area', fontName='DVS', fontSize=6.0, textAnchor='middle', fillColor=GRAY))
    d.add(Line(x0, y0 - 7, x0 + 2 * sc, y0 - 7, strokeColor=GREEN, strokeWidth=1.0))
    d.add(String(x0 + 1.0 * sc, y0 - 16, '2mm', fontName='DVS', fontSize=5.4, textAnchor='middle', fillColor=GREEN))
    # right: grown label (too long text -> grow), SAME scale
    d.add(Rect(x1, y0, w1, h, rx=3, fillColor=colors.HexColor('#f4f7fb'), strokeColor=GREEN, strokeWidth=1.4))
    d.add(Circle(x1 + 2 * sc, y0 + h / 2, 2.5 * sc, fillColor=colors.white, strokeColor=GRAY, strokeWidth=1.0))
    lines, xe = _font_lines(_m, 'WERKSTATT', 'COND', x1 + 10 * sc, y0 + 5.4 * sc, 7.6 * sc, stroke=1.0, col=GREEN)
    for ln in lines:
        d.add(ln)
    d.add(String(x1 + w1 / 2, y0 + h + 12, 'same text too long -> label GROWS (50 -> 61 mm)', fontName='DVS', fontSize=6.4, textAnchor='middle', fillColor=GREEN))
    d.add(String(x1 + w1 / 2, y0 + h + 4, 'text is NEVER shortened · grows up to bed size (width first)', fontName='DVS', fontSize=6.0, textAnchor='middle', fillColor=GRAY))
    # center arrows between panels
    d.add(Line(x0 + w + 10, y0 + h / 2, x1 - 10, y0 + h / 2, strokeColor=GRAY, strokeWidth=1.0, strokeDashArray=[3, 2]))
    d.add(String((x0 + w + x1) / 2, y0 + h / 2 + 6, 'auto-fit', fontName='DVS', fontSize=6.2, textAnchor='middle', fillColor=GRAY))
    d.add(String(240, 14, 'hole NONE/LEFT/RIGHT/TOP/BOTTOM · stroke = line width · floor cap 2.8 mm (readability with a 0.6 nozzle)', fontName='DVS', fontSize=6.6, textAnchor='middle', fillColor=GRAY))
    return d


def d_range_variants():
    d = Drawing(480, 158)
    d.add(String(240, 149, 'Range generator — floor shapes, fills and the brim (top views of the SAME layer)', fontName='DVSB', fontSize=9.5, textAnchor='middle', fillColor=BLUE))
    # the demo layer: L-shape (concave) — vertical bar + horizontal bar
    def hatch_rect(x0, y0, w, h, step, col):
        # 45-degree hatch across a rect, clipped by sampling (schematic)
        i = -h
        while i < w:
            xa, ya, xb, yb = x0 + i, y0, x0 + i + h, y0 + h
            seg = []
            for k in range(0, 101):
                t = k / 100.0
                x = xa + (xb - xa) * t
                y = ya + (yb - ya) * t
                ins = (x0 - 0.01 <= x <= x0 + w + 0.01
                       and y0 - 0.01 <= y <= y0 + h + 0.01)
                if ins:
                    seg.append((x, y))
                else:
                    if len(seg) > 1:
                        d.add(Line(seg[0][0], seg[0][1], seg[-1][0], seg[-1][1],
                                   strokeColor=col, strokeWidth=0.55))
                    seg = []
            if len(seg) > 1:
                d.add(Line(seg[0][0], seg[0][1], seg[-1][0], seg[-1][1],
                           strokeColor=col, strokeWidth=0.55))
            i += step
    def panel(x, title, sub, hull=False, solid=False, brim=0, col=BLUE):
        d.add(String(x + 33, 128, title, fontName='DVSB', fontSize=6.9, textAnchor='middle', fillColor=col))
        d.add(String(x + 33, 16, sub, fontName='DVS', fontSize=5.6, textAnchor='middle', fillColor=GRAY))
        ox, oy, s = x + 4, 38, 2.35
        # L-shape geometry in local units
        bar_h = (10, 4, 30, 12)    # x, y, w, h of the horizontal bar
        col_v = (22, 16, 18, 14)   # the vertical column (right side)
        # outline polygon (L)
        Lp = [(10, 4), (40, 4), (40, 30), (22, 30), (22, 16), (10, 16)]
        d.add(Polygon(points=[c for (a, b) in Lp for c in (ox + a * s, oy + b * s)],
                      fillColor=colors.HexColor('#eef3fa'), strokeColor=col, strokeWidth=1.2))
        step = 3.2 if solid else 6.0
        if hull:
            # convex hull rect + hatch over everything
            hatch_rect(ox + 10 * s, oy + 4 * s, 30 * s, 26 * s, step * s, colors.HexColor('#9db4d6'))
            d.add(Polygon(points=[c for (a, b) in [(10, 4), (40, 4), (40, 30), (10, 30)] for c in (ox + a * s, oy + b * s)],
                          fillColor=None, strokeColor=col, strokeWidth=1.2, strokeDashArray=[3, 2]))
        else:
            # true outline: hatch only the L (two rects)
            hatch_rect(ox + 10 * s, oy + 4 * s, 30 * s, 12 * s, step * s, colors.HexColor('#9db4d6'))
            hatch_rect(ox + 22 * s, oy + 16 * s, 18 * s, 14 * s, step * s, colors.HexColor('#9db4d6'))
        if brim:
            for k in range(brim):
                off = 2.4 * (k + 1)
                d.add(Polygon(points=[c for (a, b) in [(10 - off, 4 - off), (40 + off, 4 - off), (40 + off, 30 + off), (10 - off, 30 + off)] for c in (ox + a * s, oy + b * s)],
                              fillColor=None, strokeColor=GREEN, strokeWidth=0.9))
    panel(6, 'FOOTPRINT + GRID', 'hull bridges concavities', hull=True)
    panel(126, 'OUTLINE + GRID', 'outline follows the wall', col=GREEN)
    panel(246, 'FOOTPRINT + SOLID', 'lines overlap: solid', hull=True, solid=True)
    panel(358, 'BRIM (Brim 3)', 'zero-gap loops', hull=True, brim=3, col=ORANGE)
    d.add(String(240, 28, 'Floor = generated raft UNDER the section (welds flush, zero gap) · Top = solid cap OVER the last layer', fontName='DVS', fontSize=6.4, textAnchor='middle', fillColor=GRAY))
    return d

E=[]

# ---- R86 diagrams: cable-tie anatomy + angle-plate anatomy ----------------------

def d_tie_anatomy():
    d = Drawing(480, 208)
    d.add(String(240, 199, 'Cable tie anatomy — strap, teeth, and the auto-scaled closure head',
                 fontName='DVSB', fontSize=9.5, textAnchor='middle', fillColor=BLUE))

    # ---- top view: head + strap with teeth + tip (left half of the panel) ----
    y0 = 96
    d.add(String(120, 180, 'TOP VIEW (width 8 mm example)', fontName='DVSB', fontSize=6.9,
                 textAnchor='middle', fillColor=GRAY))
    sc = 2.1
    # R89 CLASSIC head: HL = width+4.5 = 12.5, HW = width+2.6 = 10.6 at width 8
    hx, hy, hl, hw = 30, y0, 12.5 * sc, 10.6 * sc
    d.add(Rect(hx, hy, hl, hw, fillColor=colors.HexColor('#eef3fa'), strokeColor=BLUE, strokeWidth=1.3))
    slotw = 8.5 * sc                    # slot = width + 0.5
    cy = hy + hw / 2
    # slot channel (open through the head)
    d.add(Rect(hx, cy - slotw / 2, hl, slotw, fillColor=colors.white, strokeColor=GRAY, strokeWidth=0.8))
    # pawl strip at the channel ENTRY (top view: the short strip at the left end)
    d.add(Rect(hx + 1.2 * sc, cy - (slotw / 2 + 0.9), max(2.5, 8 * 0.4) * sc, slotw + 1.8,
               fillColor=colors.HexColor('#bcd0ea'), strokeColor=BLUE, strokeWidth=0.8))
    d.add(String(hx + 2.8 * sc, cy + slotw / 2 + 12, 'pawl strip (entry)', fontName='DVS',
                 fontSize=5.8, textAnchor='middle', fillColor=GRAY))
    # strap with teeth
    sx = hx + hl
    d.add(Rect(sx, cy - 8 * sc / 2, 120 * sc, 8 * sc, fillColor=colors.HexColor('#eef3fa'),
               strokeColor=BLUE, strokeWidth=1.2))
    # chamfered tip
    d.add(Polygon(points=[sx + 120 * sc, cy - 4 * sc * 0.75, sx + 116 * sc, cy - 4 * sc,
                          sx + 116 * sc, cy + 4 * sc, sx + 120 * sc, cy + 4 * sc * 0.75],
                  fillColor=colors.HexColor('#eef3fa'), strokeColor=BLUE, strokeWidth=1.0))
    # teeth (low nub + steep lock flank, pitch 3.6 at width 8)
    tx = sx + 4 * sc
    while tx < sx + 112 * sc:
        d.add(Rect(tx, cy - 4 * sc, 1.8 * sc, 8 * sc, fillColor=colors.HexColor('#9db4d6'),
                   strokeColor=BLUE, strokeWidth=0.6))
        d.add(Rect(tx + 0.6 * sc, cy - 4 * sc, 0.8 * sc, 8 * sc, fillColor=colors.HexColor('#5a7fb5'),
                   strokeColor=None))
        tx += 3.6 * sc
    d.add(String(hx + hl / 2, hy - 12, 'head (width+4.5) x (width+2.6) · slot = width + 0.5', fontName='DVS',
                 fontSize=6.2, textAnchor='middle', fillColor=GRAY))
    d.add(String(sx + 60 * sc, cy + 4 * sc + 8, 'teeth: low ramp (light) + steep flank (dark), pitch 0.45 x width',
                 fontName='DVS', fontSize=6.2, textAnchor='middle', fillColor=GRAY))
    d.add(String(sx + 118 * sc, cy - 14, 'chamfered tip', fontName='DVS', fontSize=5.8,
                 textAnchor='end', fillColor=GRAY))
    # dimension line: strap width
    d.add(Line(sx + 20 * sc, cy - 4 * sc - 6, sx + 20 * sc, cy + 4 * sc + 6,
               strokeColor=GREEN, strokeWidth=0.9))
    d.add(String(sx + 22 * sc, cy - 4 * sc - 15, 'Width 2-12', fontName='DVS', fontSize=5.8,
                 textAnchor='middle', fillColor=GREEN))

    # ---- cross-section through the head (right half) -------------------------
    x1 = 300
    d.add(String(390, 180, 'HEAD CROSS-SECTION (CLASSIC)', fontName='DVSB', fontSize=6.9,
                 textAnchor='middle', fillColor=GRAY))
    s = 2.1
    bx, by = x1, 100
    # layers bottom-up: base plate (2), channel band (layers+3), ceiling (2)
    zb = [12, 9]           # heights of the two base layers
    ch = 18                # channel band
    ce = [5, 5]            # ceiling layers
    # base plate (the channel floor)
    d.add(Rect(bx, by, 60 * s, (zb[0] + zb[1]) * 1.0, fillColor=colors.HexColor('#dbe6f4'),
               strokeColor=BLUE, strokeWidth=1.1))
    d.add(String(bx - 4, by + 14, 'base', fontName='DVS', fontSize=5.8, textAnchor='end', fillColor=GRAY))
    # channel walls
    wy = by + zb[0] + zb[1]
    wallh = ch
    d.add(Rect(bx, wy, 60 * s, 6, fillColor=colors.HexColor('#dbe6f4'), strokeColor=BLUE, strokeWidth=1.0))
    d.add(Rect(bx, wy + wallh - 6, 60 * s, 6, fillColor=colors.HexColor('#dbe6f4'), strokeColor=BLUE, strokeWidth=1.0))
    # strap + teeth inside the channel
    d.add(Rect(bx + 8, wy + 6, 44, 8, fillColor=colors.HexColor('#9db4d6'),
               strokeColor=BLUE, strokeWidth=0.8))
    d.add(Rect(bx + 18, wy + 14, 6, 4, fillColor=colors.HexColor('#5a7fb5'), strokeColor=None))
    d.add(Rect(bx + 30, wy + 14, 6, 4, fillColor=colors.HexColor('#5a7fb5'), strokeColor=None))
    d.add(String(bx + 30, wy + 24, 'strap + teeth ride in the channel (1 layer clearance)',
                 fontName='DVS', fontSize=5.8, textAnchor='middle', fillColor=GRAY))
    # ceiling band: side walls + the PAWL at the entry reaching one layer DOWN
    cyy = wy + wallh
    d.add(Rect(bx, cyy, 8, 10, fillColor=colors.HexColor('#dbe6f4'), strokeColor=BLUE, strokeWidth=1.0))
    d.add(String(bx + 6, cyy + 22, 'entry', fontName='DVS', fontSize=5.6, textAnchor='end', fillColor=GRAY))
    d.add(Rect(bx + 8, cyy, 44, 5, fillColor=colors.HexColor('#dbe6f4'), strokeColor=BLUE, strokeWidth=0.9))
    # the pawl: hangs one layer into the slot, right at the entry
    d.add(Rect(bx + 8, cyy - 5, 10, 5, fillColor=colors.HexColor('#bcd0ea'), strokeColor=BLUE, strokeWidth=0.9))
    d.add(String(bx + 62, cyy + 32, 'pawl (darker): the first ceiling layer drops INTO the slot at the entry —'
                 ' the tooth flanks catch under it',
                 fontName='DVS', fontSize=5.6, textAnchor='middle', fillColor=GRAY))
    d.add(Rect(bx + 52, cyy, 10 * s - 52 + 60, 10, fillColor=colors.HexColor('#dbe6f4'),
               strokeColor=BLUE, strokeWidth=1.0))
    d.add(String(bx + 84, cyy + 22, 'exit (anchored)', fontName='DVS', fontSize=5.6,
                 textAnchor='start', fillColor=GRAY))

    # ---- bottom strip: the two variants + width auto-scaling -----------------
    d.add(String(240, 84, 'THE TWO CLOSURES', fontName='DVSB', fontSize=6.9,
                 textAnchor='middle', fillColor=GRAY))
    # CLASSIC: small head box, pawl strip at the entry (left), tooth strap
    x = 40
    d.add(String(x + 52, 70, 'CLASSIC — one-way', fontName='DVSB', fontSize=6.8,
                 textAnchor='middle', fillColor=BLUE))
    yy = 30
    d.add(Rect(x, yy, 104, 28, fillColor=colors.HexColor('#eef3fa'), strokeColor=BLUE, strokeWidth=1.2))
    d.add(Rect(x + 6, yy + 4, 26, 20, fillColor=colors.HexColor('#dbe6f4'), strokeColor=BLUE, strokeWidth=1.0))
    d.add(Rect(x + 9, yy + 16, 5, 8, fillColor=colors.HexColor('#bcd0ea'), strokeColor=BLUE, strokeWidth=0.9))
    d.add(String(x + 19, yy + 34, 'pawl', fontName='DVS', fontSize=5.4, textAnchor='middle', fillColor=BLUE))
    for k in range(4):
        d.add(Rect(x + 40 + k * 12, yy + 10, 4, 8, fillColor=colors.HexColor('#9db4d6'),
                   strokeColor=BLUE, strokeWidth=0.7))
    d.add(String(x + 52, yy - 10, 'thread in, pull tight, cut to remove', fontName='DVS',
                 fontSize=5.6, textAnchor='middle', fillColor=GRAY))
    # LOOP: frame ring with open slot + strap with beads
    x = 260
    d.add(String(x + 52, 70, 'LOOP — adjustable + reusable', fontName='DVSB', fontSize=6.8,
                 textAnchor='middle', fillColor=GREEN))
    yy = 30
    d.add(Rect(x, yy, 104, 28, fillColor=colors.HexColor('#eef3fa'), strokeColor=GREEN, strokeWidth=1.2))
    d.add(Rect(x + 6, yy + 4, 30, 20, fillColor=colors.HexColor('#dbe6f4'), strokeColor=GREEN, strokeWidth=1.0))
    d.add(Rect(x + 14, yy + 9, 18, 10, fillColor=colors.white, strokeColor=GRAY, strokeWidth=0.8))
    d.add(String(x + 21, yy + 34, 'loop (open slot)', fontName='DVS', fontSize=5.4,
                 textAnchor='middle', fillColor=GREEN))
    for k in range(4):
        bxk = x + 42 + k * 12
        d.add(Polygon(points=[bxk + 3, yy + 14 + 3, bxk + 6, yy + 14, bxk + 3, yy + 14 - 3, bxk, yy + 14],
                      fillColor=colors.HexColor('#9db4d6'), strokeColor=GREEN, strokeWidth=0.8))
    d.add(String(x + 66, yy + 34, 'beads', fontName='DVS', fontSize=5.4,
                 textAnchor='middle', fillColor=GREEN))
    d.add(String(x + 52, yy - 10, 'catches at every bead, lifts back out', fontName='DVS',
                 fontSize=5.6, textAnchor='middle', fillColor=GRAY))

    # width auto-scaling mini strip
    d.add(String(240, 10, 'Width sets everything: width 2 -> head 8x6.6 · width 8 -> head 12.5x10.6 · '
                 'width 12 -> head 16.5x14.6 (slot, tooth pitch, bead gap scale with it)',
                 fontName='DVS', fontSize=6.2, textAnchor='middle', fillColor=GRAY))
    return d


def d_litho_anatomy():
    d = Drawing(480, 208)
    d.add(String(240, 199, 'Lithophane — brightness becomes thickness, levels posterize',
                 fontName='DVSB', fontSize=9.5, textAnchor='middle', fillColor=BLUE))

    # ---- left: the standing plate (side view) with thickness ramp -----------
    d.add(String(110, 182, 'SIDE VIEW — STANDING ON THE BED', fontName='DVSB', fontSize=6.9,
                 textAnchor='middle', fillColor=GRAY))
    x0, y0 = 40, 40
    d.add(Rect(x0, y0, 24, 6, fillColor=colors.HexColor('#dbe6f4'), strokeColor=GRAY, strokeWidth=0.7))
    d.add(String(x0 + 12, y0 - 10, 'brim', fontName='DVS', fontSize=5.6, textAnchor='middle', fillColor=GRAY))
    # the plate: thickness ramps from 0.7 (light) to 3.0 (dark)
    steps = 12
    for k in range(steps):
        h = 14 + k * 5
        shade = 235 - k * 16
        d.add(Rect(x0 + 24 + k * 9, y0, 9, h,
                   fillColor=colors.Color(shade / 255.0, shade / 255.0, shade / 255.0),
                   strokeColor=GRAY, strokeWidth=0.5))
    d.add(String(x0 + 24, y0 + 96, 'thin 0.7 mm = light (glows first)', fontName='DVS',
                 fontSize=5.8, textAnchor='start', fillColor=GREEN))
    d.add(String(x0 + 24 + 9 * steps, y0 + 96, 'thick 3.0 mm = dark', fontName='DVS',
                 fontSize=5.8, textAnchor='end', fillColor=GRAY))
    d.add(String(x0 + 78, y0 - 10, '100% solid, one picture row per layer', fontName='DVS',
                 fontSize=5.8, textAnchor='middle', fillColor=GRAY))
    # light rays behind
    for k in range(3):
        d.add(Line(x0 - 18, y0 + 20 + k * 18, x0 - 4, y0 + 20 + k * 18,
                   strokeColor=colors.HexColor('#e8b84b'), strokeWidth=1.4))
    d.add(String(x0 - 12, y0 + 76, 'back-light', fontName='DVS', fontSize=5.6,
                 textAnchor='middle', fillColor=colors.HexColor('#b58a1f')))

    # ---- right: Levels effect (0 = photo vs 4 vs 12) -------------------------
    d.add(String(330, 182, 'LEVELS — HOW MANY BRIGHTNESS STEPS', fontName='DVSB', fontSize=6.9,
                 textAnchor='middle', fillColor=GRAY))
    def ramp(x, y, w, h, n):
        if n == 0:      # continuous gradient -> 24 stripes
            for k in range(24):
                v = 235 - k * 9
                d.add(Rect(x + k * w / 24.0, y, w / 24.0, h,
                           fillColor=colors.Color(v / 255.0, v / 255.0, v / 255.0),
                           strokeColor=None))
        else:
            for k in range(n):
                v = 235 - int(k * 200 / max(1, n - 1))
                d.add(Rect(x + k * w / float(n), y, w / float(n), h,
                           fillColor=colors.Color(v / 255.0, v / 255.0, v / 255.0),
                           strokeColor=colors.white, strokeWidth=0.8))
        d.add(Rect(x, y, w, h, fillColor=None, strokeColor=GRAY, strokeWidth=0.8))
    d.add(String(268, 158, '0 = photo (continuous)', fontName='DVS', fontSize=5.8,
                 textAnchor='start', fillColor=GRAY))
    ramp(268, 138, 130, 14, 0)
    d.add(String(268, 122, '4 = posterized (chunky retro)', fontName='DVS', fontSize=5.8,
                 textAnchor='start', fillColor=GRAY))
    ramp(268, 102, 130, 14, 4)
    d.add(String(268, 86, '12 = subtle terraces', fontName='DVS', fontSize=5.8,
                 textAnchor='start', fillColor=GRAY))
    ramp(268, 66, 130, 14, 12)
    d.add(String(330, 46, 'every step prints as ONE thickness — chunky at 2-4, photo-like at 8-12',
                 fontName='DVS', fontSize=5.6, textAnchor='middle', fillColor=GRAY))
    d.add(String(330, 26, 'auto-optimized before slicing: contrast stretch · smoothing · mirror '
                 '(white/natural PLA glows best)',
                 fontName='DVS', fontSize=5.8, textAnchor='middle', fillColor=GREEN))
    return d


def d_seal_anatomy():
    d = Drawing(480, 208)
    d.add(String(240, 199, 'Gasket — flat face vs groove with two sealing lips',
                 fontName='DVSB', fontSize=9.5, textAnchor='middle', fillColor=BLUE))

    # ---- left: top view ring ----
    d.add(String(120, 182, 'TOP VIEW (OD / ID)', fontName='DVSB', fontSize=6.9,
                 textAnchor='middle', fillColor=GRAY))
    cx, cy, ro, ri = 120, 118, 64, 34
    d.add(Circle(cx, cy, ro, fillColor=colors.HexColor('#eef3fa'), strokeColor=BLUE, strokeWidth=1.3))
    d.add(Circle(cx, cy, ri, fillColor=colors.white, strokeColor=BLUE, strokeWidth=1.1))
    d.add(Line(cx + ri * 0.72, cy + ri * 0.72, cx + ro * 0.72, cy + ro * 0.72,
               strokeColor=GREEN, strokeWidth=0.9))
    d.add(String(cx + 58, cy + 62, 'OD 12-200', fontName='DVS', fontSize=5.8,
                 textAnchor='middle', fillColor=GREEN))
    d.add(String(cx, cy - 4, 'ID 6-190', fontName='DVS', fontSize=5.8,
                 textAnchor='middle', fillColor=GRAY))
    d.add(String(cx, cy - 50, 'one CONTINUOUS spiral per band — no seam, no start blob',
                 fontName='DVS', fontSize=5.8, textAnchor='middle', fillColor=GRAY))

    # ---- right: the two faces in cross-section --------------------------------
    d.add(String(330, 182, 'THE TWO FACES (CROSS-SECTION)', fontName='DVSB', fontSize=6.9,
                 textAnchor='middle', fillColor=GRAY))
    # FLAT
    y = 130
    d.add(String(268, y + 32, 'FLAT — the all-round gasket', fontName='DVSB', fontSize=6.4,
                 textAnchor='start', fillColor=BLUE))
    d.add(Rect(268, y, 190, 12, fillColor=colors.HexColor('#dbe6f4'), strokeColor=BLUE, strokeWidth=1.1))
    d.add(Line(268, y + 16, 458, y + 16, strokeColor=GREEN, strokeWidth=1.2))
    d.add(String(363, y + 20, 'flange contact (full face)', fontName='DVS', fontSize=5.6,
                 textAnchor='middle', fillColor=GREEN))
    # NUT
    y = 70
    d.add(String(268, y + 32, 'NUT — groove + two sealing lips', fontName='DVSB', fontSize=6.4,
                 textAnchor='start', fillColor=GREEN))
    d.add(Rect(268, y, 190, 12, fillColor=colors.HexColor('#dbe6f4'), strokeColor=GREEN, strokeWidth=1.1))
    d.add(Rect(318, y, 90, 5, fillColor=colors.white, strokeColor=GREEN, strokeWidth=0.9))
    d.add(Line(268, y + 16, 458, y + 16, strokeColor=GREEN, strokeWidth=1.2))
    d.add(String(288, y + 20, 'lip', fontName='DVS', fontSize=5.4, textAnchor='middle', fillColor=GREEN))
    d.add(String(438, y + 20, 'lip', fontName='DVS', fontSize=5.4, textAnchor='middle', fillColor=GREEN))
    d.add(String(363, y - 12, 'groove: 2 raised lips = higher contact pressure on uneven flanges '
                 '(falls back to FLAT if the band is too narrow)',
                 fontName='DVS', fontSize=5.6, textAnchor='middle', fillColor=GRAY))
    d.add(String(330, 26, 'Height 0.4-6 mm (1.2 standard, 2+ for NUT) · TPU seals best, PETG works '
                 '— the file already prints at 15 mm/s',
                 fontName='DVS', fontSize=5.8, textAnchor='middle', fillColor=GREEN))
    return d


def d_frame_anatomy():
    d = Drawing(480, 208)
    d.add(String(240, 199, 'Frame — the zero-overhang profile & the two closures',
                 fontName='DVSB', fontSize=9.5, textAnchor='middle', fillColor=BLUE))

    # ---- left: cross-section through the wall (front UP) --------------------
    d.add(String(120, 182, 'CROSS-SECTION (PRINTS LYING, FRONT UP)',
                 fontName='DVSB', fontSize=6.9, textAnchor='middle', fillColor=GRAY))
    bx, by = 34, 46
    # front band (ironed top) + shelf + groove + back band, then the plate
    d.add(Rect(bx, by + 96, 152, 14, fillColor=colors.HexColor('#dbe6f4'),
               strokeColor=BLUE, strokeWidth=1.1))
    d.add(String(bx + 76, by + 101, 'FRONT — ironing pass (the visible face)',
                 fontName='DVSB', fontSize=5.4, textAnchor='middle', fillColor=BLUE))
    # shelf + view step (left half only wall, right half the bridge)
    d.add(Rect(bx, by + 84, 152, 12, fillColor=colors.HexColor('#dbe6f4'),
               strokeColor=BLUE, strokeWidth=1.0))
    d.add(String(bx + 76, by + 88, 'shelf — photo stop (bridge over the groove)',
                 fontName='DVS', fontSize=5.4, textAnchor='middle', fillColor=GRAY))
    # groove zone: photo + plate + nub
    d.add(Rect(bx + 8, by + 70, 60, 9, fillColor=colors.HexColor('#f7ddd2'),
               strokeColor=ORANGE, strokeWidth=0.8))
    d.add(String(bx + 38, by + 73, 'photo', fontName='DVS', fontSize=5.2,
                 textAnchor='middle', fillColor=ORANGE))
    d.add(Rect(bx + 8, by + 58, 60, 10, fillColor=colors.HexColor('#e8e2f4'),
               strokeColor=colors.HexColor('#7b5fb5'), strokeWidth=0.8))
    d.add(String(bx + 38, by + 61, 'backplate 0.8', fontName='DVS', fontSize=5.2,
                 textAnchor='middle', fillColor=colors.HexColor('#7b5fb5')))
    # nubs above the plate at the wall inner edge
    for nxx in (bx + 2, bx + 72):
        d.add(Rect(nxx, by + 58, 6, 12, fillColor=colors.HexColor('#cfe3cf'),
                   strokeColor=GREEN, strokeWidth=0.9))
    d.add(String(bx + 40, by + 47, 'nubs 1mm over the plate — bayonet (drop in, slide 2.5mm)',
                 fontName='DVS', fontSize=5.3, textAnchor='middle', fillColor=GREEN))
    # back band + wall
    d.add(Rect(bx, by + 40, 152, 18, fillColor=colors.HexColor('#eef3fa'),
               strokeColor=BLUE, strokeWidth=1.0))
    d.add(String(bx + 76, by + 47, 'back band (case: the deep box)',
                 fontName='DVS', fontSize=5.4, textAnchor='middle', fillColor=GRAY))
    d.add(String(bx + 76, by + 28, 'groove = photo + plate + play · depth < 15 = flat frame, '
                 '15+ = case', fontName='DVS', fontSize=5.5, textAnchor='middle', fillColor=GRAY))
    d.add(String(bx + 76, by + 16, 'border 4-30 · corner r 0-30 · RECT or OVAL · every part '
                 'an exclude object', fontName='DVS', fontSize=5.5, textAnchor='middle', fillColor=GRAY))

    # ---- right: front view + the two closures -------------------------------
    d.add(String(350, 182, 'THE TWO CLOSURES', fontName='DVSB', fontSize=6.9,
                 textAnchor='middle', fillColor=GRAY))
    # BACK: front view with view opening + plate with notches
    fx, fy = 288, 96
    d.add(String(fx + 40, fy + 72, 'BACK — bayonet plate', fontName='DVSB',
                 fontSize=6.4, fillColor=BLUE))
    d.add(Rect(fx, fy, 80, 60, fillColor=colors.HexColor('#eef3fa'),
               strokeColor=BLUE, strokeWidth=1.2, rx=6))
    d.add(Rect(fx + 12, fy + 9, 56, 42, fillColor=colors.white,
               strokeColor=BLUE, strokeWidth=0.9, rx=4))
    d.add(String(fx + 40, fy + 27, 'photo', fontName='DVS', fontSize=5.4,
                 textAnchor='middle', fillColor=GRAY))
    # the plate below with L/R notches + slide arrow
    d.add(Rect(fx + 6, fy - 26, 68, 20, fillColor=colors.HexColor('#e8e2f4'),
               strokeColor=colors.HexColor('#7b5fb5'), strokeWidth=1.0))
    d.add(Rect(fx + 6, fy - 16, 8, 10, fillColor=colors.white,
               strokeColor=colors.HexColor('#7b5fb5'), strokeWidth=0.8))
    d.add(Rect(fx + 66, fy - 16, 8, 10, fillColor=colors.white,
               strokeColor=colors.HexColor('#7b5fb5'), strokeWidth=0.8))
    d.add(String(fx + 40, fy - 20, 'notches', fontName='DVS', fontSize=5.0,
                 textAnchor='middle', fillColor=colors.HexColor('#7b5fb5')))
    d.add(Line(fx + 40, fy - 34, fx + 40, fy - 42, strokeColor=GREEN, strokeWidth=1.4))
    d.add(Polygon(points=[fx + 40, fy - 46, fx + 36, fy - 40, fx + 44, fy - 40],
                  fillColor=GREEN, stroke=0))
    d.add(String(fx + 52, fy - 43, 'slide 2.5mm = locked', fontName='DVS',
                 fontSize=5.4, fillColor=GREEN))
    # SIDE: slot in the left wall
    sx, sy = 400, 96
    d.add(String(sx + 36, sy + 72, 'SIDE — slide-in slot', fontName='DVSB',
                 fontSize=6.4, fillColor=GREEN))
    d.add(Rect(sx, sy, 72, 60, fillColor=colors.HexColor('#eef3fa'),
               strokeColor=GREEN, strokeWidth=1.2, rx=6))
    d.add(Rect(sx + 10, sy + 9, 52, 42, fillColor=colors.white,
               strokeColor=GREEN, strokeWidth=0.9, rx=4))
    # the slot: gap in the left wall + arrow
    d.add(Rect(sx - 2, sy + 24, 14, 12, fillColor=colors.white,
               strokeColor=GREEN, strokeWidth=1.0))
    d.add(Line(sx - 18, sy + 30, sx - 6, sy + 30, strokeColor=GREEN, strokeWidth=1.4))
    d.add(Polygon(points=[sx - 2, sy + 30, sx - 9, sy + 26, sx - 9, sy + 34],
                  fillColor=GREEN, stroke=0))
    d.add(String(sx + 36, sy - 10, 'photo + plate slide in', fontName='DVS',
                 fontSize=5.4, textAnchor='middle', fillColor=GREEN))
    d.add(String(350, 26, 'hang keyhole hidden in the plate (4 sides) · stand studs plug '
                 'into 2 plate holes · no room = 2 plates (frame | plate+stand), kit only if even the frame overflows',
                 fontName='DVS', fontSize=5.6, textAnchor='middle', fillColor=GREEN))
    return d


def d_angle_anatomy():
    d = Drawing(480, 196)
    d.add(String(240, 187, 'Angle plate & flat connector — auto hole layout, countersink, stiffening',
                 fontName='DVSB', fontSize=9.5, textAnchor='middle', fillColor=BLUE))

    # ---- left: 90 deg plate top view with the auto hole layout ---------------
    d.add(String(112, 176, 'ANGLE 90° — TOP VIEW (60/60, width 25)', fontName='DVSB', fontSize=6.9,
                 textAnchor='middle', fillColor=GRAY))
    s = 1.62
    ox, oy = 34, 44
    Lp = [(0, 0), (60, 0), (60, 25), (25, 25), (25, 60), (0, 60)]
    d.add(Polygon(points=[c for (a, b) in Lp for c in (ox + a * s, oy + b * s)],
                  fillColor=colors.HexColor('#eef3fa'), strokeColor=BLUE, strokeWidth=1.3))
    # corner zone (legs overlap there) + hole centerline zones
    d.add(Rect(ox, oy, 25 * s, 25 * s, fillColor=colors.HexColor('#f7ddd2'),
               strokeColor=None))
    d.add(String(ox + 12.5 * s, oy + 13.5 * s, 'corner', fontName='DVS', fontSize=5.2,
                 textAnchor='middle', fillColor=ORANGE))
    d.add(String(ox + 12.5 * s, oy + 9.5 * s, 'zone', fontName='DVS', fontSize=5.2,
                 textAnchor='middle', fillColor=ORANGE))
    # holes on leg A (y = 12.5): centers 30.5 / 54.5
    for cxx in (30.5, 54.5):
        d.add(Circle(ox + cxx * s, oy + 12.5 * s, 2 * s, fillColor=colors.white,
                     strokeColor=GREEN, strokeWidth=1.1))
        d.add(Circle(ox + cxx * s, oy + 12.5 * s, 0.7 * s, fillColor=GREEN, strokeColor=None))
    # holes on leg B (x = 12.5)
    for cyy in (30.5, 54.5):
        d.add(Circle(ox + 12.5 * s, oy + cyy * s, 2 * s, fillColor=colors.white,
                     strokeColor=GREEN, strokeWidth=1.1))
        d.add(Circle(ox + 12.5 * s, oy + cyy * s, 0.7 * s, fillColor=GREEN, strokeColor=None))
    # gusset rib over the corner
    tri = [(2.2, 2.2), (20, 2.2), (2.2, 20)]
    d.add(Polygon(points=[c for (a, b) in tri for c in (ox + a * s, oy + b * s)],
                  fillColor=colors.HexColor('#cfe0f2'), strokeColor=BLUE, strokeWidth=1.0,
                  strokeDashArray=[2.5, 2]))
    d.add(String(ox + 9 * s, oy + 6.5 * s, 'rib', fontName='DVS', fontSize=5.4,
                 textAnchor='middle', fillColor=BLUE))
    d.add(String(ox + 26 * s, oy - 12, 'holes auto-space on the centerline', fontName='DVS',
                 fontSize=6.0, textAnchor='middle', fillColor=GRAY))
    d.add(String(ox + 26 * s + 10, oy - 20, 'diameter clamps to width-6 · 2+2 placed', fontName='DVSB',
                 fontSize=6.0, textAnchor='middle', fillColor=GREEN))

    # ---- right top: countersink cross-section ---------------------------------
    x1 = 300
    d.add(String(390, 176, 'COUNTERSINK (CROSS-SECTION)', fontName='DVSB', fontSize=6.9,
                 textAnchor='middle', fillColor=GRAY))
    px, py, pw = x1, 118, 180
    d.add(Rect(px, py, pw, 26, fillColor=colors.HexColor('#eef3fa'), strokeColor=BLUE, strokeWidth=1.2))
    # stepped cone: 4 -> 6 -> 8
    d.add(Polygon(points=[px + 70, py, px + 84, py, px + 98, py + 26, px + 56, py + 26],
                  fillColor=colors.white, strokeColor=GREEN, strokeWidth=1.1))
    d.add(Line(px + 70, py, px + 56, py + 26, strokeColor=GREEN, strokeWidth=1.1))
    d.add(Line(px + 84, py, px + 98, py + 26, strokeColor=GREEN, strokeWidth=1.1))
    # screw (schematic, flat head sits flush)
    d.add(Polygon(points=[px + 66, py + 26, px + 88, py + 26, px + 88, py + 34, px + 66, py + 34],
                  fillColor=colors.HexColor('#9db4d6'), strokeColor=GRAY, strokeWidth=0.8))
    d.add(Rect(px + 73, py - 22, 8, 22, fillColor=colors.HexColor('#9db4d6'),
               strokeColor=GRAY, strokeWidth=0.8))
    d.add(String(px + 90, py + 30, 'flat-head screw sits FLUSH', fontName='DVS', fontSize=5.8,
                 anchor='start', textAnchor='start', fillColor=GRAY))
    d.add(String(px + 90, py + 8, 'top 2 layers: 1.5x then 2x hole', fontName='DVS', fontSize=5.8,
                 textAnchor='start', fillColor=GREEN))
    d.add(String(px + 90, py - 2, 'hole D stays through the plate', fontName='DVS', fontSize=5.8,
                 textAnchor='start', fillColor=GRAY))
    d.add(String(px + pw / 2, py - 34, 'OFF = straight hole for screw head + nut', fontName='DVS',
                 fontSize=5.8, textAnchor='middle', fillColor=GRAY))

    # ---- right bottom: angle variants + flat splice ---------------------------
    d.add(String(390, 76, 'ANGLE & FLAT — what the parameters do', fontName='DVSB', fontSize=6.9,
                 textAnchor='middle', fillColor=GRAY))
    def plate(x, y, deg, label, col, flat=False):
        s2 = 0.78
        if flat:
            pts = [(0, 0), (46, 0), (46, 10), (0, 10)]
        else:
            import math as _m
            th = _m.radians(deg)
            uA = (1, 0)
            uB = (_m.cos(th), _m.sin(th))
            la, lb, w = 34, 30, 11
            A2 = (la, 0)
            A3 = (la, w)
            B1 = (lb * uB[0], lb * uB[1])
            B2 = (B1[0] + w * uB[1], B1[1] - w * uB[0])
            B0 = (w * uB[1], -w * uB[0])
            # inner corner: intersect y=w line with B inner edge
            # B inner edge: from B0 dir uB: point = B0 + t*uB, y = -w*cos + t*sin = w -> t = w(1+cos)/sin
            if abs(uB[1]) > 1e-9:
                t = w * (1 + uB[0]) / uB[1]
                P_in = (B0[0] + t * uB[0], w)
            pts = [(0, 0), A2, A3, P_in, B2, B1]
        d.add(Polygon(points=[c for (a, b) in pts for c in (x + a * s2, y + b * s2)],
                      fillColor=colors.HexColor('#eef3fa'), strokeColor=col, strokeWidth=1.2))
        if flat:
            for hx in (9, 20, 33):
                d.add(Circle(x + hx * s2, y + 5 * s2, 2.2, fillColor=colors.white,
                             strokeColor=GREEN, strokeWidth=0.9))
                d.add(Circle(x + (46 - hx) * s2, y + 5 * s2, 2.2, fillColor=colors.white,
                             strokeColor=GREEN, strokeWidth=0.9))
        d.add(String(x + 18, y - 10, label, fontName='DVS', fontSize=5.6,
                     textAnchor='middle', fillColor=col))
    plate(300, 44, 45, 'Angle 45° — sharp', BLUE)
    plate(380, 44, 135, 'Angle 135°', ORANGE)
    plate(300, 22, 0, 'FLAT splice', GREEN, flat=True)
    d.add(String(386, 14, 'same hole pattern on BOTH halves', fontName='DVS', fontSize=5.4,
                 textAnchor='middle', fillColor=GREEN))
    d.add(String(240, 4, 'Leg A/B set independently (20-150) · Width 8-60 · Layers 4-12 · rib = gusset over '
                 'the corner (none / gusset / stepped)', fontName='DVS', fontSize=6.0,
                 textAnchor='middle', fillColor=GRAY))
    return d


def d_range_hole():
    """R86.2: floor hole (boss ring) + top hole (bridge-first) anatomy."""
    d = Drawing(480, 208)
    d.add(String(240, 198, 'Range holes — centered, with a thick boss ring', fontName='DVSB',
                 fontSize=9.5, textAnchor='middle', fillColor=BLUE))
    d.add(Rect(18, 46, 216, 138, fillColor=colors.white, strokeColor=GRAY, strokeWidth=1.2))
    d.add(String(126, 172, 'FLOOR hole — top view', fontName='DVSB', fontSize=8,
                 textAnchor='middle', fillColor=BLUE))
    d.add(Rect(44, 66, 164, 92, fillColor=LBLUE, strokeColor=BLUE, strokeWidth=1.2))
    import math as _m862
    _pts862 = []
    for _i862 in range(0, 180):
        _ang862 = _i862 * 360.0 / 56.0 * 3.14159265 / 180.0
        _r862 = 9.5 + (20.0 - 9.5) * _i862 / 179.0
        _pts862.append((126 + _r862 * _m862.cos(_ang862), 112 + _r862 * _m862.sin(_ang862)))
    d.add(PolyLine(points=_pts862, fillColor=None, strokeColor=ORANGE, strokeWidth=1.4))
    d.add(String(126, 109, 'hole', fontName='DVS', fontSize=6, textAnchor='middle', fillColor=GRAY))
    for yy in (78, 92, 106, 120, 134, 148):
        d.add(Line(46, yy, 104, yy, strokeColor=BLUE, strokeWidth=0.7))
        d.add(Line(148, yy, 206, yy, strokeColor=BLUE, strokeWidth=0.7))
    d.add(String(126, 58, 'boss = 1 continuous spiral (thick rim), hatch', fontName='DVS', fontSize=6.2,
                 textAnchor='middle', fillColor=GRAY))
    d.add(String(126, 51, 'stops at its outer edge - E14 15 / E27 28 mm', fontName='DVS', fontSize=6.2,
                 textAnchor='middle', fillColor=GRAY))
    d.add(Rect(246, 46, 216, 138, fillColor=colors.white, strokeColor=GRAY, strokeWidth=1.2))
    d.add(String(354, 172, 'TOP hole — bridge-first, side view', fontName='DVSB', fontSize=8,
                 textAnchor='middle', fillColor=BLUE))
    d.add(Rect(286, 60, 136, 9, fillColor=LBLUE, strokeColor=BLUE, strokeWidth=1))
    d.add(String(281, 63, 'body', fontName='DVS', fontSize=5.8, textAnchor='end', fillColor=GRAY))
    d.add(Rect(286, 70, 136, 8, fillColor=LBLUE, strokeColor=BLUE, strokeWidth=1))
    d.add(Line(326, 74, 386, 74, strokeColor=ORANGE, strokeWidth=2.4))
    d.add(String(430, 72, 'layer 1: anchor', fontName='DVS', fontSize=5.8, textAnchor='end', fillColor=ORANGE))
    d.add(String(430, 65, 'ring at the edge', fontName='DVS', fontSize=5.8, textAnchor='end', fillColor=ORANGE))
    for yy in (80, 90):
        d.add(Rect(286, yy, 32, 8, fillColor=LBLUE, strokeColor=BLUE, strokeWidth=1))
        d.add(Rect(390, yy, 32, 8, fillColor=LBLUE, strokeColor=BLUE, strokeWidth=1))
    d.add(String(430, 84, 'layers 2+: hole open,', fontName='DVS', fontSize=5.8, textAnchor='end', fillColor=GREEN))
    d.add(String(430, 77, 'boss rim on top', fontName='DVS', fontSize=5.8, textAnchor='end', fillColor=GREEN))
    d.add(String(354, 84, 'air', fontName='DVS', fontSize=5.6, textAnchor='middle', fillColor=GRAY))
    d.add(String(354, 94, 'air', fontName='DVS', fontSize=5.6, textAnchor='middle', fillColor=GRAY))
    d.add(String(354, 120, 'nothing sags: every clipped', fontName='DVS', fontSize=6.2, textAnchor='middle', fillColor=GRAY))
    d.add(String(354, 113, 'line welds onto the ring', fontName='DVS', fontSize=6.2, textAnchor='middle', fillColor=GRAY))
    d.add(String(354, 106, 'Top auto-raises to 3 layers', fontName='DVS', fontSize=6.2, textAnchor='middle', fillColor=GRAY))
    d.add(String(240, 34, 'Floor hole: cable feed, E14/E27 lampholder (thread 15 / 28 mm; body: measure + 0.3) · '
                 'diameter clamps to the REAL outline + 2mm', fontName='DVS', fontSize=6.0,
                 textAnchor='middle', fillColor=GRAY))
    d.add(String(240, 4, 'Console: SET_LAYER_RANGE FLOOR=3 FLOOR_HOLE=15 TOP=3 TOP_HOLE=28 · presets E14 = 15.0, E27 = 28.0',
                 fontName='DVS', fontSize=6.0, textAnchor='middle', fillColor=GRAY))
    return d


def d_wiring():
    """R86.2: power + CAN architecture with the BTT Relay / U2C / EBB42."""
    d = Drawing(480, 252)
    d.add(String(240, 242, 'One harness to the toolhead - printer off, Pi stays on', fontName='DVSB',
                 fontSize=9.5, textAnchor='middle', fillColor=BLUE))
    d.add(Rect(14, 196, 60, 30, fillColor=colors.white, strokeColor=RED, strokeWidth=1.4))
    d.add(String(44, 210, '230V', fontName='DVSB', fontSize=8, textAnchor='middle', fillColor=RED))
    d.add(String(44, 202, 'mains', fontName='DVS', fontSize=6.5, textAnchor='middle', fillColor=RED))
    d.add(Rect(96, 196, 74, 30, fillColor=colors.white, strokeColor=RED, strokeWidth=1.4))
    d.add(String(133, 210, 'RELAY V1.2', fontName='DVSB', fontSize=7.5, textAnchor='middle', fillColor=RED))
    d.add(String(133, 202, '10A/250VAC - L only', fontName='DVS', fontSize=5.8, textAnchor='middle', fillColor=RED))
    d.add(Rect(192, 196, 66, 30, fillColor=colors.white, strokeColor=BLACK, strokeWidth=1.4))
    d.add(String(225, 210, 'PSU 24V', fontName='DVSB', fontSize=8, textAnchor='middle', fillColor=BLACK))
    d.add(String(225, 202, 'N + PE direct!', fontName='DVS', fontSize=5.8, textAnchor='middle', fillColor=GRAY))
    d.add(Line(74, 211, 96, 211, strokeColor=RED, strokeWidth=1.6))
    d.add(String(85, 216, 'L', fontName='DVSB', fontSize=6.5, textAnchor='middle', fillColor=RED))
    d.add(Line(170, 211, 192, 211, strokeColor=RED, strokeWidth=1.6))
    d.add(String(225, 188, 'never switch PE', fontName='DVS', fontSize=5.8, textAnchor='middle', fillColor=RED))
    d.add(Rect(120, 140, 96, 34, fillColor=colors.white, strokeColor=BLUE, strokeWidth=1.4))
    d.add(String(168, 160, 'SKR Mini E3 V3', fontName='DVSB', fontSize=7.5, textAnchor='middle', fillColor=BLUE))
    d.add(String(168, 152, 'bed, X/Y/Z, LCD', fontName='DVS', fontSize=5.8, textAnchor='middle', fillColor=GRAY))
    d.add(String(168, 145, 'UART to Pi (10k series!)', fontName='DVS', fontSize=5.8, textAnchor='middle', fillColor=GRAY))
    d.add(Rect(300, 140, 96, 34, fillColor=colors.white, strokeColor=BLUE, strokeWidth=1.4))
    d.add(String(348, 160, 'EBB42 CAN V1.2.1', fontName='DVSB', fontSize=7.5, textAnchor='middle', fillColor=BLUE))
    d.add(String(348, 152, 'at the extruder stepper', fontName='DVS', fontSize=5.8, textAnchor='middle', fillColor=GRAY))
    d.add(String(348, 145, 'heater, fans, probe', fontName='DVS', fontSize=5.8, textAnchor='middle', fillColor=GRAY))
    d.add(Line(216, 196, 168, 174, strokeColor=BLACK, strokeWidth=1.2))
    d.add(String(178, 184, '24V (switched)', fontName='DVS', fontSize=5.8, fillColor=GRAY))
    d.add(Line(240, 196, 340, 174, strokeColor=BLACK, strokeWidth=1.2))
    d.add(String(300, 186, '24V + GND, 20AWG', fontName='DVS', fontSize=5.8, fillColor=GRAY))
    d.add(Rect(60, 78, 118, 34, fillColor=colors.white, strokeColor=GREEN, strokeWidth=1.4))
    d.add(String(119, 98, 'Pi Zero 2', fontName='DVSB', fontSize=8, textAnchor='middle', fillColor=GREEN))
    d.add(String(119, 90, 'OWN 5V USB PSU (>=2.5A)', fontName='DVS', fontSize=5.8, textAnchor='middle', fillColor=GREEN))
    d.add(String(119, 83, 'runs Mainsail + klipper', fontName='DVS', fontSize=5.8, textAnchor='middle', fillColor=GRAY))
    d.add(Rect(240, 78, 86, 34, fillColor=colors.white, strokeColor=GREEN, strokeWidth=1.4))
    d.add(String(283, 98, 'U2C V2.1', fontName='DVSB', fontSize=8, textAnchor='middle', fillColor=GREEN))
    d.add(String(283, 90, 'USB to CAN', fontName='DVS', fontSize=5.8, textAnchor='middle', fillColor=GRAY))
    d.add(String(283, 83, '120R jumper ON', fontName='DVS', fontSize=5.8, textAnchor='middle', fillColor=ORANGE))
    d.add(Line(178, 95, 240, 95, strokeColor=GREEN, strokeWidth=1.6))
    d.add(String(209, 100, 'USB', fontName='DVS', fontSize=6, textAnchor='middle', fillColor=GREEN))
    d.add(Line(326, 112, 348, 140, strokeColor=ORANGE, strokeWidth=1.6))
    d.add(String(344, 122, 'CAN H/L twisted, 120R ON', fontName='DVS', fontSize=5.8, fillColor=ORANGE))
    d.add(String(344, 116, '(exactly 2 terminators)', fontName='DVS', fontSize=5.8, fillColor=ORANGE))
    d.add(Line(140, 140, 118, 196, strokeColor=RED, strokeWidth=1.2, strokeDashArray=[4, 3]))
    d.add(String(96, 168, 'control pin', fontName='DVS', fontSize=5.8, fillColor=RED))
    d.add(String(96, 162, 'HIGH = ON', fontName='DVS', fontSize=5.8, fillColor=RED))
    d.add(String(96, 156, 'klipper dead', fontName='DVS', fontSize=5.8, fillColor=RED))
    d.add(String(96, 150, '= printer OFF', fontName='DVS', fontSize=5.8, fillColor=RED))
    d.add(String(240, 60, 'button on the relay = manual ON - then FIRMWARE_RESTART (the MCUs were completely off)',
                 fontName='DVS', fontSize=6.2, textAnchor='middle', fillColor=GRAY))
    d.add(String(240, 50, 'CAN-H to CAN-L with everything off: ~60 ohm = two 120R - the termination check',
                 fontName='DVS', fontSize=6.2, textAnchor='middle', fillColor=GRAY))
    d.add(String(240, 4, 'Relay switches the 230V PHASE only (L). Printer ~1.5A at 230V - never use it on the 24V side (bed ~10A DC arc!)',
                 fontName='DVS', fontSize=6.0, textAnchor='middle', fillColor=RED))
    return d

# ---- cover ----
E+= [Spacer(1,10*mm),Paragraph('R2-D2 Macro System',S['title']),Spacer(1,2*mm),
     Paragraph('The Complete User Handbook — illustrated edition',S['sub']),Spacer(1,3*mm),
     Paragraph('Version %s · Ender-3 + BTT SKR mini E3 + Pi Zero 2 W (Mainsail)' % _R2VER,S['sub']),
     Spacer(1,6*mm),CENT(d_robot()),Spacer(1,6*mm),
     Paragraph('The USER HANDBOOK: from file to print in one read — every file type (by layer / by object / vase /<br/>'
               'legacy / movement data), the start dialog, pre-print settings, live tuning, pauses, object skip ·<br/>'
               'the generators: RANGE (partial prints), LABELS (eight fonts, auto-grow), PLOTTER (images, text) ·<br/>'
               'the calibration ladder in the right order · maintenance &amp; care · full reference: menus,<br/>'
               '140+ macros, overrides, sounds, troubleshooting, cheat sheet · appendices: installation,<br/>'
               'power &amp; electrics, first start',
               S['sub']),Spacer(1,22*mm),
     Paragraph('Companions: INSTALL.md · ISHAPER.md · slicer/ORCA.md + slicer/CURA.md · MANUAL.md (plain text)',S['sub']),
     PageBreak()]

# ---- TOC ----
E+=[Mark('Contents'),H1('Contents'),HRFlowable(width='100%', thickness=1.1, color=BLUE, spaceBefore=1, spaceAfter=14),
TBL(['Ch.','Topic'],[
 ['1','Safety first — fire &amp; hardware'],['2','The system in five minutes'],
 ['3','From file to print — the daily workflow'],['4','Scenario library — every file type walked through'],
 ['5','The generators: Range, Labels, Plotter, Cable ties, Angles, Lithophanes, Gaskets &amp; Frames'],['6','During the print: tuning, pauses, objects'],
 ['7','Filament: load / unload / change / runout / cold pull'],['8','Temperature system L1/L2'],
 ['9','Speed, acceleration &amp; machine limits'],['10','Calibration — the ladder to good prints'],
 ['11','Bed mesh &amp; KAMP'],['12','Purge / prime line'],['13','Maintenance &amp; care'],
 ['14','LCD menu reference'],['15','Overrides reference'],['16','Sound reference'],
 ['18','Console messages'],['19','System: Klipper &amp; Pi'],['20','Variables &amp; editing'],
 ['21','What happens when a macro executes'],['22','Troubleshooting'],['23','Limits &amp; known behavior'],
 ['24','Cheat sheet: LCD paths &amp; Mainsail commands'],['25','Complete macro index — all macros with parameters'],
 ['A–C','Appendices: Installation · Power &amp; electrics · First start'],
],[14*mm,150*mm],pad=2),
P('<b>21 diagrams:</b> file flow (3) · state machine + override stack (2) · start choreography (4) · range '
  'variants, font specimens, label anatomy (5) · L1/L2 curves, sequential detection, park anatomy (6) · runout '
  'flow (7) · calibration ladder (10) · mesh dispatch (11) · prime line (12) · menu tree (14) · volume '
  'vocabulary (17) · power tree, wiring, UART, Neopixel (B).')]

def chapter(num, title, *flow):
    E.append(PageBreak()); E.append(Mark(f'{num} · {title}')); E.append(H1(f'{num} · {title}'))
    E.append(HRFlowable(width='100%', thickness=1.1, color=BLUE, spaceBefore=1, spaceAfter=14))
    flat=[]
    for f in flow: flat.extend(f) if isinstance(f, list) else flat.append(f)
    i=0
    def _iscap(x): return isinstance(x, Paragraph) and getattr(x.style, 'name', '') == 'cap'
    def _ish2(x): return isinstance(x, Paragraph) and getattr(x.style, 'name', '') == 'h2'
    while i < len(flat):
        f=flat[i]
        if _ish2(f) and i+2 < len(flat) and isinstance(flat[i+1], Drawing) and _iscap(flat[i+2]):
            flat[i+1].hAlign='CENTER'; E.append(KeepTogether([f, flat[i+1], flat[i+2]])); i += 3; continue
        if isinstance(f, Drawing) and i+1 < len(flat) and _iscap(flat[i+1]):
            f.hAlign='CENTER'; E.append(KeepTogether([f, flat[i+1]])); i += 2; continue
        E.append(f); i += 1

chapter('1','Safety first — fire &amp; hardware',
  P('A 3D printer combines hot heaters, high currents and unattended hours. This system adds software guardrails — '
    'software is never a substitute for hardware safety.'),
  H2('Hardware safety you should have'),
  *B('<b>Smoke detector</b> in the printer room — printers are fire load, especially overnight.',
     'Fused mains side, PSU with protection circuitry, cables in good condition.',
     'Cable strain relief at the heatbed (the classic Ender-3 chafe point).',
     'Clean bed, free airflow around the electronics, nothing flammable stacked on top.',
     'Never print behind a locked door; do not leave the printer alone for days.'),
  H2('What the macro system does for you'),
  *B('Heaters off at print end (heaters_off_at_end) + hotend fan cool-down (cooldown_fan_time, default 30 s).',
     'Pauses KEEP temperatures on purpose (you want to continue) — CANCEL_PRINT turns heaters off.',
     'SYS_SHUTDOWN: heaters/fans off BEFORE the Pi goes down (two presses).',
     'After a Klipper error: alarm sound, system goes idle.',
     'Runout pauses at the next layer boundary — detected BEFORE the print starves.',
     'EMERGENCY_STOP (System menu or console) halts everything immediately.'),
  H2('Smoke / heat action plan'),
  CODE('EMERGENCY_STOP -> switch off at the MAINS -> if smoking:\n'
       'extinguish with CO2/foam only - NEVER water on live electronics'),
  P('<b>Not</b> protected by macros: a stuck MOSFET, a blocked fan, a loose heater cartridge. Inspect the printer regularly.'))


chapter('2','The system in five minutes',
  CENT(d_state_machine()),CAP("The mode state machine — the watcher re-syncs it from printer.print_stats every second"),
  H2('The intended file-to-print flow'),
  P("A Python service watches eligible G-code and can add markers and file information. The start macros "
    "provide a decision dialog on supported paths. Coverage of all file types and start paths is not proven: "
    "check the selected file, detected features and start mode before printing. Offline tests are not a "
    "physical printer or firmware approval."),
  TBL(['Tool','What it does','When it runs'],[
   ['r2_postproc.py','The watcher tags eligible G-code (LAYER_MARK, APPLY_TYPE, _FILE_INFO with measured '
    'per-feature speeds/accels), contains the generators (Range, Labels, towers, bridging, resonance) and the '
    'plot converters (PNG/JPEG/SVG/PDF/TXT)','continuously (service, 1 s)'],
   ['make_label_fonts.py','builds the label fonts baked into r2_postproc.py (SMOOTH, MONO, COND, NARROW, CAPS)','build time only'],
   ['macro_render_test.py / config_validator.py / r81_golden_check.py','the test battery the package is built against','after edits'],
  ],[34*mm,100*mm,26*mm]),
  P("Tagging can rewrite an eligible file in place; keep verified backups. Already-tagged files may skip. "
    "Generator and conversion outputs have their own publication rules; verify their destinations."),
  H2('The watcher (macro side, 1-second heartbeat)'),
  *B('catches prints started WITHOUT PRINT_START (legacy files) and activates overrides + live tuning',
     'counts layers via Z when the file has no LAYER_MARK markers (and in AS LEGACY mode)',
     'switches L1 to L2 temps/fan/speed at the tracked layer 2 — the mirror of LAYER_MARK',
     'detects sequential object changes (Z falling edge)',
     'temperature tower band control and self-healing: stuck pause states resolved, expired cancels disarmed (60 s)',
     'keeps print_stats and the internal mode in sync — the LCD never lies about the state'),
  H2('Overrides instead of re-slicing'),
  CODE('Rule:     override ON + value > 0  =  applied. Otherwise the file rules.\n'
       'Priority: LCD override (ON)  >  file value  >  material preset.'),
  CENT(d_stack()),CAP("The override stack — which layer wins when several want to say something"),
  P("M104/M109/M140/M190/M106/M204/M220/M221/SET_PRESSURE_ADVANCE/SET_RETRACTION from the file are intercepted "
    "and redirected — strictly by layer (ch. 8). The interceptors remember what the FILE asked for — temps, PA, "
    "retraction, fan value, flow factor (shown as File H:215/210C hints in the menus)."),
  H2('Render before execute'),
  P("Klipper renders a whole macro template BEFORE running it — a macro cannot see values it just set. "
    "Verification phases therefore run as delayed_gcode seconds later (ch. 21). This one fact explains most "
    "quirks you will meet:"),
  TBL(['What you see','What it really is','What to do'],[
   ['a macro seems to wait for a state it just set','render-before-execute — the delayed phase runs seconds later','nothing — by design'],
   ['M104 logs OVERWRITE, temp stays','AS SLICED run — the file is king','switch mode or set the overwrite ON'],
   ['State re-synced after an object change','watcher self-healing after a double resume','cosmetic — safe to ignore'],
   ['LCD shows a File: value next to your override','the interceptor captured the file value for comparison','use it to compare on the spot'],
  ],[52*mm,64*mm,66*mm]))


chapter('3','From file to print — the daily workflow',
  CENT(d_file_flow()),CAP("The complete path: upload, interceptor, start dialog, start choreography"),
  H2('3.1 Getting a file onto the printer'),
  P("Drag the file into the Mainsail gcode panel (or USB / scp / download) — within a second the postproc service "
    "has tagged it: ; R2-POSTPROC v4 at the top, a _FILE_INFO parameter block, LAYER_MARK before every layer and "
    "APPLY_TYPE after every ;TYPE: comment. The console logs one line per file. Files already carrying the tag are skipped."),
  P("The moment you SELECT a file, its _FILE_INFO is replayed: Pre-Print > File (G-code) immediately shows THAT "
    "file — type (MARKED / LEGACY / PLOT), material, layers, line widths, flow ratio, by-object, the features it "
    "contains (TYPES=) and the MEASURED original speed/accel of each feature (FS_*/FA_*)."),
  P("Since .136r both File info menus (Start? dialog and Pre-Print > File info) carry the Feat row: the file's "
    "features as compact codes — WO WI walls, IS/IL sparse/solid infill, ST/SB top/bottom surface, BR/IB "
    "bridge/internal bridge, GP gaps, SU support, IR ironing, SK skirt, BM brim, OH overhang, PT prime tower, "
    "CU custom, C1..C9 numbered custom blocks. Press it for the full TYPES list; an empty row (Feat: ?) means "
    "LEGACY or not measured yet."),
  P("Since .135 _FILE_INFO also carries SEQWARN=n - the sequence audit's count of impossible "
    "feature orders (ironing on layer 1 or before the layer's first top, brim outside the first "
    "layers, top surface on layer 1). A FLAG only: tagged data always wins, nothing is rewritten."),
  H2('3.2 File types and how the system tells them apart'),
  TBL(['File type','Detected by','What the system does'],[
   ['print by layer (normal)','layer comments or Z-scan, BY_OBJECT=0','the normal case: L1 rules on layer 1, L2 at layer 2, per-feature overrides'],
   ['print by object (sequential)','several objects + Z falling edges','every object restarts with L1 temps + L1 speed; layer counter re-anchors per object'],
   ['multi-object with object data','EXCLUDE_OBJECT_DEFINE lines','adaptive KAMP mesh, per-object skip, smart parking'],
   ['vase mode (continuous Z)','Z-scan: slow continuous rise','accumulated layer marks — vase prints still get layer events'],
   ['legacy file (no markers)','no tag, no PRINT_START','LEGACY start dialog; AS LEGACY = full takeover with Z layer counting'],
   ['old mod file','calls its own START_PRINT','real legacy start: home, heat, purge — then your decision'],
   ['pure movement data','nothing heats, nothing calls','net probe: home + heat + purge, then 1:1'],
   ['plot file (pen)','; R2-PLOT header','plotter flow, live tuning works while plotting'],
   ['generated file (Range/Labels/towers)','tag + PRINT_START header','normal start flow like any sliced file'],
  ],[40*mm,52*mm,66*mm]),
  H2('3.3 Pre-Print — the settings before you start'),
  TBL(['Entry','Contents'],[
   ['Offset X/Y/Z','SET_GCODE_OFFSET X/Y/Z at the very top: 0.1 mm steps + fine rows 0.05 mm (halved), realtime (MOVE=1)'],
   ['File info','pure information: full slicer summary + measured values + temps (material preset fallback for generated files) + 16 feature activator rows - OW [on] 60mm/s SAPF style, the markers >/* say what a press does'],
   ['Fixes','Retract, Vol->mm, Segment, flow cap, Travel, Quality and Speed queue a private source copy. Wait for SAVED. A completed separate result appears in FileFix; the original and held selection stay unchanged. Select the result explicitly. File check is a separate in-place retagging operation.'],
   ['Material','LOAD NOW + all values + Save as preset — active-material edits apply live'],
   ['Temperatures / Velocity','L1/L2 bed+hotend, fan L2 · Velocity: retraction, accel, velocity, MCR, corner, Z-Hop (global PA moved to PA per feat, .104)'],
   ['Features','16 submenus: file original + ON + speed percent + accel per feature'],
   ['Spd/Acc/PA/Flw per feat','four quick lists (also in Live Tuning): per-feature values + the GLOBALS — 1st-layer speed (Spd), global accel + ON (Acc), global PA + smooth + File PA (PA), global flow + ON (Flw) + Now: the active feature'],
   ['Bed Mesh','ON/AUTO/OFF, adaptive, travel cap, profiles'],
   ['Profiles','per-file profiles (pre/post), the 8 default profiles, material presets - see 3.3a'],
   ['Range/Stop','planned end at layer N + the range generator: From/To, Floor/Top shapes+fills, Fl.hole + Top hole 0-80 mm centered, Brim, Create (ch. 5.1, press 2x)'],
   ['Filament','load / unload / change before the print'],
   ['Plotter','only for plot files, at the END: PEN FILE, pen speed %, Pen Z, Shift X/Y, Reset overrides'],
   ['Ret verdict','Pre-Print > Fixes > Ret: line - FIX! (Bowden-era retracts override yours, SHOULD fix) / can X.Xmm (optional) / fixed (already rewritten) / fw (slicer G10/G11, generated files too) - the RetFix operation remains available for all verdicts; STALE (v4) files show -- until retagged'],
   ['RETAG','System > File check (2x): upgrades STALE v4 files in place - same markers, new info line (MAXRATE/SEAM/CFG keys/retract verdict), verified original snapshot, idle only, 20 per run'],
   ['Click pacing','multi-value actions (material, presets, range, fixes) insert ~100ms pauses between disk writes - Pi Zero burst protection; no-ops while printing'],
  ],[34*mm,126*mm]),
  P("<b>Quality / Speed fixes:</b> these reject unsupported or ambiguous motion before rewriting. "
    "Quality requires G90 and relative extrusion (M83); Speed requires a safe explicit XY and feed "
    "move after skipped ironing. Unknown macros, arcs and unsafe retract sequences are rejected. "
    "Quality uses a line-segment heuristic, not a nozzle or obstacle model. Speed removes travel "
    "waypoints and may cross obstacles. Stop other writers and do not start printing during a fix: "
    "the revision check is not an exclusive reservation. Offline tests are not a printer test."),
  P("<b>The golden rule:</b> overrides only apply when they are ON. A stored value without ON never touches the "
    "print; the file rules until you switch something on."),
  H2('3.3a Per-file profiles — the memory of every print'),
  P('Rate print NO restores the in-memory pre-print overrides and features, not material, drive or Z-hop. Invalid baseline fields reject restore and leave the question pending. While idle with no active or held SD reader, Rate print &gt; Keep current 2x closes it without restoring or creating a copy. Current settings, including partial changes after a failed restore, remain; inspect them before printing. At cancelled or empty print end an invalid baseline is skipped with a warning so the remaining end sequence can proceed.'),
  P("Every legacy-printed file can carry its OWN profile: all pre-print settings (temps, PA, retraction, "
    "motion, flow, fan, ironing, first-layer speed, material, all 16 feature switches + values) plus everything "
    "tuned LIVE during the print. Two slots: <b>pre</b> (saved MANUALLY from Pre-Print > Profiles > This file) "
    "and <b>post</b> (saved AUTOMATICALLY at PRINT_END of a successful print - the state it finished with; "
    "cancelled prints write nothing). Auto-load on file selection picks the NEWER slot; the auto-save NEVER "
    "overwrites a manual 'pre'. The key is the path under the gcodes root, so Petg/vase.gcode and vase.gcode "
    "are two files - exactly like the selection list. Applying a profile writes the values AND their ON "
    "switches (the old load-default-preset bug is fixed with the same code path)."),
  TBL(['Sub-menu','Contents'],[
   ['Material','LOAD / SAVE / RESET for PLA, PETG, TPU + LOAD/SAVE ABS/ASA - SAVE writes the material values WITHOUT loading it first'],
   ['Defaults','the 8 standalone default profiles: Save, Info, Load 1-8, Delete 1-8'],
   ['This file','Save as pre / Load pre / Load post / Delete pre / Delete post (only existing slots appear) + Auto-load + Auto-save post toggles'],
  ],[34*mm,126*mm]),
  H2('3.4 The start dialog — AS LEGACY or AS SLICED'),
  TBL(['Mode','What rules'],[
   ['AS SLICED','the FILE, truly 1:1 — no overrides, no first-layer brake beyond the L1/L2 rules. First-layer rules shape LAYER 1; from layer 2 the file runs 1:1 — only YOUR armed L2 override still wins. Live commands still apply'],
   ['AS LEGACY','takeover with YOUR parameters: overrides ON, mesh + purge, Z layer tracking, sequential handling'],
   ['CANCEL','requests cancellation; preheat or homing may already have occurred, and error cleanup is not fully verified'],
  ],[30*mm,130*mm]),
  P("On the SDCARD_PRINT_FILE dialog path, new preheat follows successful file loading, hold and initial homing; "
    "any earlier heater targets remain. On the fresh M24 dialog path preheat follows the initial intercept. "
    "A homing failure can leave the homing guard active until its delayed release or restart. "
    "Other failures can leave targets set or an SD reader held. The latch is volatile and is not "
    "a persistent recovery mechanism. Inspect the printer, heater targets and selected file before "
    "starting again. These paths have not been validated on the installed printer."),
  P("How to decide: sliced with this system profile and values as wanted — either mode works. Foreign file, old "
    "profile, or your material preset / feature speeds / first-layer brake should apply — <b>AS LEGACY</b> "
    "(recommended default). Range and label files announce it in their header comment. start_confirm OFF = "
    "immediate LEGACY takeover."),
  H2('3.5 While it prints / after the print'),
  P("Everything is adjustable while the job runs — global and per-feature speed, flow, PA, accel, temps, "
    "babystepping — plus pauses, object skips and the planned end (ch. 6). After PRINT_END: lift, park away from "
    "the part, stats, fanfare, cooldown, heaters off; _PRINT_CLEANUP resets all per-print state — your pre-print "
    "settings, material and mesh deliberately KEPT."),
  H2('3.6 Foreign G-code — other slicers, other firmware, other hardware'),
  P("Files not sliced by you, not sliced for Klipper, or sliced for a DIFFERENT extruder. Twelve slicer families are "
    "recognized by their header (OrcaSlicer, PrusaSlicer, SuperSlicer, Bambu Studio, Cura, Elegoo, Kiri:Moto, "
    "AstroPrint, SliceBeam, ideaMaker, Simplify3D, FlashPrint) and their dialects normalized: layer comments "
    "(LAYER_CHANGE / LAYER:n / CHANGE_LAYER) all become LAYER_MARKs, feature names (Outer wall vs WALL-OUTER vs "
    "Support/Base) map to the same 16 internal codes (census table below), config headers feed the preview. Two Marlin habits break "
    "on Klipper — both detected, flagged and fixed IN PLACE:"),
  TBL(['Case','Symptom','The fix (one click)'],[
   ['Marlin-volumetric file (FLAVOR:Marlin (Volumetric), Cura)','E counts mm³ instead of mm — the print starves',
     'Pre-Print &gt; File &gt; Vol-&gt;mm fix: every E divided by 2.405 mm², markers neutralized, idempotent'],
   ['Old Bowden-era file (5–6 mm retracts baked in)','overrides your tuned ~0.8 mm direct-drive retraction',
     'Pre-Print &gt; Fixes &gt; Retract fix (or RetFix ON for future uploads): pairs become G10/G11 — your retraction applies, live-tunable. '
     'The offer only shows when it applies: it appears for files with classic G1 E- retracts (the convertible kind) - firmware-retraction files (G10/G11) and already-fixed files never show it; the file info names the case'],
   ['Marlin file without those quirks','nothing breaks','LEGACY start flow takes over: dialog, mesh, purge, L1/L2 — just press PRINT'],
   ['File calling its own START_PRINT','double start risk','real legacy start: homing, heat, purge — then your decision rules'],
   ['Pure movement data (no heaters, no macros)','would run cold','net probe: home + heat + purge first, then 1:1'],
   ],[44*mm,52*mm,64*mm]),
  P("The file info line 'sliced by &lt;slicer&gt; for &lt;firmware&gt;' tells you upfront what you are holding. The "
    "reverse case (direct-drive file on a Bowden machine) needs no file fix — just your retraction values."),
  H2('Slicing for this system — the settings that unlock everything'),
  P("Why does G-code for other firmware or machines print here at all? Because the system does not "
    "trust the file — it READS it: 12 slicer families' dialects are normalized (layer comments to "
    "LAYER_MARK, feature names to the 16 codes, header to file info), the interceptors translate "
    "some Marlin commands. PRINT_START/PRINT_END provide the supported choreography; not every file or "
    "unsupported command is guaranteed to be detected or converted. Inspect unfamiliar G-code."),
  TBL(['Slice it like this','What it unlocks'],[
   [';TYPE: feature comments (slicer default)','the 16 feature overrides + Live Tuning showing the feature printing NOW'],
   ['layer comments (LAYER_CHANGE / LAYER: / CHANGE_LAYER)','layer counting, L1/L2 temps, fan from layer 2, Pause@, Stop@, the Range generator'],
   ['Klipper flavor (absolute or relative E — both fine)','clean values everywhere; Marlin-volumetric works after the Vol-&gt;mm fix'],
   ['start gcode calls PRINT_START with the file values','full start choreography: dialog, mesh, purge, first-layer rules'],
   ['end gcode calls PRINT_END','park, stats, fanfare, cooldown — never a parked hot nozzle'],
   ['\"label objects\" enabled','KAMP adaptive mesh, object skip, smart park'],
   ['no M220/M221 spam from custom scripts','the clean-global system stays honest'],
  ],[64*mm,96*mm]),
  H2('3.7 The feature census — all 16 features in every slicer family'),
  P("Every modern slicer writes ;TYPE: comments into the G-code. The post-processor maps each spelling to one "
    "internal code, MEASURES speeds/accels per feature and injects an APPLY_TYPE marker after every ;TYPE: — that "
    "is what makes features live-tunable. Values without an own marker (e.g. small perimeters) come from the "
    "config header into the file info instead:"),
  TBL(['Feature (menu)','OrcaSlicer / Bambu','PrusaSlicer / SuperSlicer','Cura'],[
   ['OW Outer wall','Outer wall','External perimeter','WALL-OUTER'],
   ['IW Inner wall','Inner wall','Perimeter (Thin wall too)','WALL-INNER'],
   ['OH Overhang wall','Overhang perimeter','Overhang perimeter','— (in WALL-OUTER)'],
   ['SP Sparse infill','Sparse infill','Internal infill','FILL'],
   ['SO Solid infill','Internal solid infill','Solid infill','— (in FILL/SKIN)'],
   ['TP Top surface','Top surface / Top solid infill','Top solid infill','SKIN'],
   ['BT Bottom surface','Bottom surface / Bottom solid infill','Bottom solid infill','SKIN (bottom)'],
   ['BR Bridge','Bridge','Bridge infill','BRIDGE'],
   ['IB Internal bridge','Internal bridge','Internal bridge infill','—'],
   ['GP Gap fill','Gap fill / Gap infill','Gap fill','—'],
   ['SU Support','Support (+ interface/transition)','Support material (+interface)','SUPPORT (+SUPPORT-INTERFACE)'],
   ['IR Ironing','Ironing','Ironing','—'],
   ['SK Skirt','Skirt / Ooze shield','Skirt','SKIRT'],
   ['BM Brim','Brim','Brim','BRIM'],
   ['PT Prime tower','Prime tower','Wipe tower','PRIME-TOWER — the R2 generators tag their own prime tower as PRIME-TOWER since .135'],
   ['CU Custom code','custom (custom G-code)','custom','— + numbered C1..C9 slots for unknown blocks (.136l: one slot per distinct shape, separately tunable)'],
   ],[30*mm,42*mm,48*mm,40*mm]),
  P("Small perimeters are a pure SPEED setting (Orca default 50% of the wall speed) — the slicer decides per loop "
    "which wall counts as small, there is no own ;TYPE: marker: small_perimeter_speed/acceleration is read from "
    "the config header and shown in the file info (Speed/Accel small) so you can see why short loops run slower. "
    "Types without an own menu entry map honestly: Raft to BT, Support interface/transition to SU, Ooze shield to "
    "SK, plain Infill to SP. The 'mystery feature' (low accel values, no menu owned it) were "
    "custom G-code sections with their own M204 — they are now the editable feature CU Custom code. Since .136l an UNRECOGNIZED block never masquerades as a wall (a mis-read bridge would print too fast): it gets its own numbered slot C1..C9 with the full regulator set; identical blocks across layers share the number, value-less blocks get no slot at all."),
  CODE('PRINT_START MATERIAL=[filament_type] BED=[first_layer_bed_temperature]\n'
       'HOTEND_FIRST=[first_layer_temperature] HOTEND_AFTER=[temperature]\n'
       'LAYER_HEIGHT=[layer_height] TOTAL_LAYERS=[num_layers]\n'
       'OUTER_WALL_SPEED=[outer_wall_speed] SUPPORT_SPEED=[support_speed]\n'
       'IRONING_SPEED=[ironing_speed]   ... PRINT_END at the end\n'
       '(Orca/Prusa/SuperSlicer/Bambu/Elegoo placeholders — Cura: {material_type} etc.;\n'
       'step by step: slicer/ORCA.md + slicer/CURA.md)'),
  TBL(['Slicer','Watch out for'],[
   ['OrcaSlicer (reference), PrusaSlicer, SuperSlicer','works out of the box — enable label objects'],
   ['Bambu Studio','export without Bambu header macros; keep type comments on'],
   ['Elegoo Slicer, SliceBeam','Orca relatives — behave like Orca'],
   ['Cura','CURA.md start gcode; Marlin (Volumetric) files: Vol-&gt;mm fix once'],
   ['Kiri:Moto, AstroPrint','layer comments by default; PRINT_START/PRINT_END into the boxes'],
   ['ideaMaker, Simplify3D, FlashPrint','set flavor to Klipper; old profiles bake in long retracts — RetFix file'],
  ],[64*mm,96*mm]),
  P("<b>Limits no translation can fix:</b> the machine is still this machine (bigger bed / Delta / "
    "15 mm/s² files run clamped to YOUR limits); M-codes the firmware does not know stop the print "
    "(move exotic Marlin logic to macros); arcs G2/G3 are fine; AS SLICED = 1:1 with first-layer rules "
    "per your switch."))


chapter('4','Scenario library — every file type walked through',
  CENT(d_start_stages()),CAP("Start choreography — sound at every stage, identical for every start mode"),
  H2('The core scenarios'),
  *B('<b>A — sliced, print by layer (normal case):</b> upload, start dialog, AS LEGACY. Purge + layer 1 with L1 '
     'temps + first-layer brake; layer 2: L2 temps, file fan, 100 percent speed',
     '<b>B — sliced, print by object:</b> at every object change L1 temps + L1 speed (pause only if a heater must '
     'move); the next object switches back to L2 at its layer 2',
     '<b>C — legacy file, by layer:</b> LEGACY dialog, AS LEGACY = takeover (mesh, purge, gapless continue, Z '
     'layer counting); AS SLICED = the file rules 1:1',
     '<b>D — legacy file, by object:</b> C plus per-object restarts (choose AS LEGACY — AS SLICED never injects '
     'object handling)',
     '<b>E — sliced file, started AS LEGACY:</b> takeover on a good file — overrides ON, markers still fire',
     '<b>F — same file, different material:</b> Pre-Print > Material LOAD NOW the PETG preset, start AS LEGACY. '
     'Temps/fan/PA/retraction/flow from the preset, geometry stays the file',
     '<b>G — printing a RANGE:</b> Pre-Print > Range/Stop: From/To/Floor/Brim, Create — the excerpt appears in Generated, '
     'start AS LEGACY (ch. 5.1)',
     '<b>H — printing LABELS:</b> Tools > Labels > Text, Settings, Job > Add, Create — start like any file; M600 pause '
     'for color 2 (ch. 5.2)',
     '<b>I — plotting an image:</b> upload the plain photo.png (no .gcode tail), select it in the file list - '
     'the watcher generates V01_Plot_*.gcode, start it (AS SLICED = pure pen), M0 '
     'pauses at pen changes (ch. 5.3)',
     '<b>J — test the critical middle:</b> range with Floor 0 / Top 2 — the section prints on the bed with a '
     'solid cap: the fastest overhang/clearance test'),
  H2('Filament change mid-print (M600)'),
  P("Live Tuning > Pause &amp; Control > Change (M600): parks hot, unloads, waits with sound. Load until "
    "the sensor clicks, RESUME purges (PURGE_MORE for 15 mm more), the print continues."),
  H2('Typical console session (Mainsail)'),
  CODE('SET_MATERIAL MATERIAL=PETG                      # load preset\n'
       'SET_OVERRIDE_VALUE NAME=hotend_first VALUE=235  # + ON automatically\n'
       'SHOW_STATUS                                    # mode + file type + parameters\n'
       '# during the print (every mode):\n'
       'SET_GLOBAL_SPEED PERCENT=80\n'
       'SET_LIVE_RETRACTION LENGTH=1.0                  # one parameter, others stay\n'
       'PAUSE_AT_LAYER LAYER=17\n'
       'CANCEL_PRINT                                    # twice within 60 s'))


chapter('5','The generators: Range, Labels, Plotter, Cable ties, Angles, Lithophanes, ColorPic, Gaskets, Frames, Bricks, Kits &amp; Figures, String Art',
  H2('26.45 Achsen-Diagnose without automatic correction'),
  P('Maintenance > Achsen-Diagnose: reference entry never moves an axis or schedules a save. CALIBRATE_STEPS reports deviation and configured rotation_distance only. No M92, no XYZ measure-and-trim correction; inspect belt/pulley or screw hardware. FLOW SD controls and limits remain unchanged; other patterns still require migration.'),
  H2('26.44 FLOW start window reservation'),
  P('Recommended package: 26.44. The native reader yields after noting printing, before the first file line. The state watcher now reserves this pre-BEGIN window for FLOW: no legacy dialog, preheat or homing injection. All 26.43 setup requirements and remaining limits still apply. See docs-notes/FLOW-START-26.44.md.'),
  H2('26.43 executable FLOW SD pilot'),
  P('Maintenance > Flow Cal.: SD-Datei erstellen, SD Start (2x), Hauptmenue FLOW SD Steuerung. '
    'Install _FLOW_SD_ERROR in virtual_sdcard on_error_gcode before printing, preserving own hooks. '
    'Frozen FIFO job, fresh full mesh, cooperative heating, contacting 2mm brim, L1 50 percent. '
    'Actual SD progress/layers and stationary pause/resume, bounded Z, absolute fan, two-press cancel. '
    'No auto-start. Homing/mesh cancel only at native command boundaries; MCU queued motion is not '
    'erased. Not hardware-certified. Other patterns remain open. See docs-notes/FLOW-SD-26.43.md. '
    'The following .42/.41 sections are historical or refer only to the separate preflight action.'),
  H2('26.42 queued FLOW preflight - NOT a print job'),
  P('Maintenance > Flow Cal. > Plan erstellen replaces the old immediate LCD macro print action. '
    'Two presses freeze the same parameter/hardware snapshot into the existing global idle/RAM/STOP FIFO. '
    'Output in FlowPlan is an atomic versioned .plan.zip: manifest.json and comments-only preview.txt. '
    'BLOCKED_INTEGRATION - no executable print file, selection, heating or motion. FLOW_TEST remains '
    'unchanged for console compatibility. The actual SD start/mesh/override and pause/Z/fan/cancel '
    'cleanup contracts remain open. The .41 notes below are historical; see docs-notes/FLOW-QUEUE-26.42.md.'),
  H2('26.41 FLOW geometry foundation - offline only'),
  P('The new FLOW planner freezes tool/hardware parameters and preserves the hollow four-side measurement '
    'contour while adding a touching 2mm brim and half-speed first layer in the offline geometry plan. '
    'It is NOT connected to FLOW_TEST, either engine or the global queue. Status BLOCKED_INTEGRATION: '
    'the preview is comments only, not a print job. Virtual-SD start/mesh, LCD pause/Z/fan/cancel and '
    'cleanup remain implementation work, not completed features. See docs-notes/FLOW-PILOT-26.41.md.'),
  H2('26.40 source catalogue migration - read before the historical examples'),
  P('Active Bricks > Katalog uses paged Rebrickable metadata and recursively resolved LDraw surfaces; '
    'Botanicals is a separate all-source-sets entry. RC Modellbau is separate with its own persistent parts list. '
    'OBJ + BOM export needs two presses and uses the global idle/RAM/cancel queue. One model per unique part/color, '
    'count in manifest. No auto-print or assembly/printable-support guarantee. Practical alternatives, '
    'where available, identify requested and substitute parts in the manifest and README; neither original identity nor fit is verified.'),
  P('The native Bricks, Figure and BrickKit generators are also active alongside the online catalogue. '
    'BrickKit G-code conversion remains separate from original set inventories. '
    'Private optional key setup in setup.sh/update.sh; manual/opt-in scheduled refresh under System > Kataloge, '
    'automation OFF by default. Complete operating guide: docs-notes/KATALOGE-26.40.md.'),
  P('In the parts list choose Praxis-GCode twice for on-machine slicing with supports. The update/setup installs '
    'the pinned slicer and dependencies. PLA, PETG, ABS, ASA and TPU are selectable. Plates are written under '
    'BricksPractical and appear in the SD file list. Decorations are rendered in the body color and very fine '
    'features may be lost; remove supports and check fit. Strict-GCode remains available. Catalogue preparation '
    'is persistent. Remote originals are copied during preparation before individual plate jobs are queued. '
    'New practical plate jobs slice a private working copy and record its SHA-256 in the G-code; '
    'it identifies the combined plate STL, not a verified original or physical fit. The extra JSON is '
    'best effort and can be missing after interruption; older or recovered outputs may not have this marker.'),
  P('If catalogue metadata is temporarily unavailable, an existing same-number LDraw source may be used '
    'with its mapping explicitly unverified. If that source is unavailable, the part is retried individually '
    'instead of being listed as confirmed missing or silently replaced. With a missing API key or permanently absent '
    'metadata, the practical path can use explicitly labelled alternatives if available. Setup optionally '
    'downloads a checksum-pinned third-party relationship list into the r2-postproc service user account. '
    'If switching users requires unavailable noninteractive sudo, setup reports an error. Alternatively run '
    'python3 tools/r2_part_alternates.py --archive FILE as that user; conflicting files are preserved. '
    'Only directed P/M/A relations are considered, up to four candidates. Sources must '
    'actually exist; requested and used IDs, relation and source hash are reported. No relationship download '
    'occurs during a job. Separate third-party terms apply. These are not verified originals or fit guarantees.'),
  P('Historical offline Botanical inventories are sourced from Rebrickable (https://rebrickable.com/downloads/). '
    'They may be outdated; five of 61 indexed entries have no saved inventory. These can still be chosen '
    'as explicit set requests, not invented parts: SET markers denote unknown inventory, not real part IDs '
    'or known colors. Mixed request counts include set markers; reports identify them separately. Clear and '
    'select again to use a later available inventory. When all requested geometry '
    'is missing or its mapping unresolved, whole jobs may produce an explicitly empty manual file '
    'containing normal start/purge/end and no parts; no auto-start. New large feed plans produce it only '
    'after all positions resolve missing, never while waiting, failed or available. Old plans do not change.'),
  P('LCD: Bricks > Fehlteile anzeigen, also in Botanicals, pages through waiting and missing entries; '
    'reports distinguish missing geometry, unresolved mappings and processing errors. Display receipts are reconciled again in idle after storage errors or restart. Bricks > Katalog > Jobs lets you set the '
    'free RAM reserve for practical slicing, default 256 MB. Same-number LDraw fallback is explicitly '
    'marked as an unverified catalogue mapping in the manifest.'),
  P('Praxis-GCode plans large baskets in sections and saves one persistent queue job per '
    'plate with its own frozen mesh. The queue lists actual jobs; not-yet-planned parts are shown separately. '
    'A later plate failure or cancellation does not delete completed plates. Strict Bricks also queues one '
    'independently generated plate per copy in bounded sections; missing sources are reported.'),
  P("One quality rule applies to every generator (field-log rule): the nozzle never travels over an "
    "open hole or slot without retracting, no matter how short the hop. Every opening is a registered "
    "keep-out: label and screw holes, the cable-tie head channel and loop slot, the gasket groove, the "
    "backplate keyhole and stud holes, the frame view opening and the bridge-test spans. FLAT gaskets "
    "and lithophanes have no openings at all — one continuous bead per layer, nothing to cross."),
  P('Experimental 3D COIN: select a COIN top in the Range menu, enable 3D search, and set '
    'the assumed bead, depth, clearance, layer height and actual Z-hop model. Fixed hop also '
    'needs the real Z maximum. The queue freezes these assumptions and publishes nothing on '
    'search failure or cancellation. Its non-blocking upright path estimate sweeps to one assumed '
    'layer above the lowest labelled object path, using the specified Z-hop and arc assumptions '
    'plus a 6.2 mm vertical uncertainty band. Inspect the output note and preview. The sampled top '
    'and infill may be internal; neither the search nor body hollowing proves exterior access, '
    'a connected cavity, roof support or coin fit. A later 3D cut invalidates earlier floor '
    'and top passage estimates. With a valid recorded floor center and orientation and '
    'top-estimate assumptions, the floor estimate is recomputed on the changed body; '
    'otherwise the output warns that it remains invalid. Neither marker nor estimate '
    'proves a physical passage. '
    'Manual and searched terminal cuts are also available with --auto: '
    'python3 tools/r2_coin_top_slot.py --help. No automatic print starts.'),
  P('New queued generator and modifier jobs keep their configured bed boundaries and nozzle diameter '
    'from submission, alongside the selected job settings. Later configuration changes apply to '
    'new jobs. Older queued records without a snapshot use their existing compatibility path.'),
  H2('5.0 Two presses + QUEUE or PREVIEW (.84/.120)'),
  P("<b>Every Create row on the LCD confirms with a DOUBLE PRESS</b>: the first press "
    "arms ('Again = start' on the display, a soft click), the second press within 10 s starts the "
    "build - a short start chirp plays, and a start dialog that was still waiting closes quietly "
    "by itself (nothing prints unasked). No second press within 10 s disarms safely. Console and "
    "Mainsail stay single-shot: a typed command IS the confirmation."),
  P("My presets stores selected generator settings for later Load/Delete, eight slots per page. "
    "Generic Bricks presets include layer height but not the parts list. Generic figure presets "
    "do not include shared layer height. BrickKit presets do not include the source file or shared "
    "layer height. Loading settings does not start a print; older presets may omit newer settings."),
  P("Every generator (range, labels, plotter, cable ties, angles, lithophane, gasket, frame, texture, "
    "bridging test, resonance plots) finishes by asking what should happen with the new file. "
    "<b>Tools > After gen</b> holds the sticky answer. With start confirmation enabled, QUEUE "
    "offers the result in the file list without replacing the current or held selection. "
    "With start confirmation disabled, auto-selection is skipped; the current completion path does not "
    "replace a held selection. Select the finished file for an explicit start."),
  P("PREVIEW writes the file without requesting automatic selection. For queued file fixes, "
    "completion does not start or reselect it. Their idle admission uses a snapshot. "
    "This filter is not an exclusive reservation against another start or outside writer; "
    "do not start a print or modify the source while a file fix is running. "
    "Migrated outputs have short marker names and collision B; older generators may still use versioned names. Every generator also takes a per-run OUT= "
    "(example below); the setting survives a reboot."),
  CODE('_GEN_OUT_SET OUT=PREVIEW\n'
       'GEN_CABLE_TIES COUNT=8 OUT=PREVIEW    (this run only)'),
  P('OBJ_EXPORT creates an approximate ribbon-box mesh of labelled surface paths, not a reconstructed solid. '
    'Supports and other helpers are omitted; infill and inner walls are normally omitted too. '
    'Overlapping or stacked ribbons can be non-manifold: inspect or repair before re-slicing. '
    'Exports are named with an Obj marker; collisions add B without replacing existing files. '
    'The .obj.gcode file is model data, not a print; download it and remove the .gcode suffix.'),
  H2('5.1 Range — print a section of an existing file'),
  P("Re-print a broken section, test the critical middle of a long print, or make a part from a few layers. "
    "Pre-Print > Range/Stop: From/To (capped to the real layer count), Floor, Top, Brim + their shapes and fills, "
    "Create. The output uses a range marker and does not replace the held selection; select it explicitly. Start AS LEGACY "
    "(recommended) or AS SLICED (source temps 1:1)."),
  *B('layer FROM prints as the FIRST layer at Z 0.2 on the bed (global shift, original spacing kept)',
     'PRINT_START header means the NORMAL start flow: dialog, mesh, purge, first-layer rules',
     'own _FILE_INFO at the top — Live Tuning > File (G-code) shows the excerpt values from layer 1',
     'the source fan returns from layer 2 — layer 1 prints without fan',
     'real PRINT_END at the end: park, stats, fanfare — never parked ON the part',
     'EXCLUDE_OBJECT_DEFINE blocks carried over; E and Z shifted to the file extrusion mode'),
  CENT(d_range_variants()),CAP("The same L-shaped layer with the four floor/brim variants — FOOTPRINT bridges concavities, OUTLINE follows the wall"),
  TBL(['Parameter','Values','Meaning'],[
   ['F.Shape / T.Shape','FOOTPRINT, OUTLINE','FOOTPRINT = convex hull (compact base); OUTLINE = true outline (concavities and holes stay open)'],
   ['F.Fill / T.Fill','GRID, SOLID','GRID = 45/135-degree hatch lattice (fast); SOLID = dense overlapping lines (solid surface, E-compensated)'],
   ['Floor / Top','0–10 layers','generated raft under the section (welds flush, zero gap) / solid cap over the last layer'],
   ['Brim','0–10 loops','zero-gap loops around the outline, printed on the FIRST layer (at the start of raft layer 1) — the first loop touches the model wall'],
   ['Fl.hole (floor hole)','0–80 mm, 0 = off','centered hole in the base with a THICK boss ring, printed as ONE continuous spiral from the hole edge outwards; travels over the hole retract; auto-clamps to the REAL outline + 2mm margin (never sticks out of L/round sections)'],
   ['Top hole','0–80 mm, 0 = off','centered hole in the cap, BRIDGE-FIRST: layer 1 anchors the edge (no sagging), layers 2+ open'],
  ],[34*mm,34*mm,92*mm]),
  CENT(d_range_hole()),CAP('Floor hole: cable feed or lampholder — E14 thread 15.0, E27 28.0, socket body: measure + 0.3 mm · top hole prints bridge-first'),
  TBL(['Preset','Diameter','Fits'],[
   ['cable feed','3–12 mm','zip ties, sensor cables, mains cable with gland'],
   ['E14','15.0 mm','E14 thread passes through (14 mm + tolerance)'],
   ['E27','28.0 mm','E27 thread passes through (27 mm + tolerance)'],
   ['socket body','measure + 0.3','whole lampholder body: typical E14 ~24, E27 ~33 mm — measure YOURS'],
  ],[40*mm,34*mm,86*mm]),
  P("Lamp parts: PETG, and for a press-fit thread start 0.2–0.3 mm under the measured diameter. A top "
    "hole auto-raises Top to 3 layers (bridge + 2 solid)."),
  P("The raft counts as INFILL-SOLID, the brim as BRIM — feature overrides work on the generated geometry. "
    "The excerpt OPENS with the feature that was active at the cut (a vase-style source states its ;TYPE: once in "
    "layer 1 - the excerpt re-asserts it, so the section never prints as the raft's solid infill), and the file info "
    "describes what the EXCERPT really contains: features from layers outside the range show as n/a, per-feature "
    "speeds are measured from the excerpt's own layers. ;TYPE: names from Orca/Bambu (gap fill), PrusaSlicer "
    "(External perimeter, top solid infill, ...) and Cura (WALL-OUTER) all map. "
    "Console: SET_LAYER_RANGE START=125 END=225 FLOOR=5 FLOOR_SHAPE=1 TOP=3 BRIM=4 FLOOR_HOLE=15 TOP_HOLE=28 (shape 0 = footprint / 1 = outline, fill 0 = grid / 1 = solid). <b>Stop@ N</b> "
    "in the same menu ends a print NORMALLY at layer N (stats, fanfare — not a cancel)."),
  H2('5.2 Labels — the built-in label maker'),
  P("Name tags, key fobs, drawer labels — engraved text without a slicer, entirely from the LCD: Tools > Labels > Text "
    "(up to 5 lines, character editor), Settings, Job > Add (queue n/24), Create. The watcher builds "
    "text-Labels.gcode and beeps; a repeat adds B to the marker without overwriting. Split queue plates and separate handles are independent jobs. Direct results are privately staged and published without clobber; a power loss can leave a partial set. "
    "Printing by layer: all bases in color 1, M600 pause, RESUME purges into the purge tower (15 mm clear, on the "
    "side the probe does not sweep), text on top. Every label is an exclude object. Between glyphs the head "
    "retracts — discrete letters, no ghost lines; the stroke never exceeds 1/5 of the cap height (anti-merge)."),
  CENT(d_font_specimen()),CAP("The eight fonts at the same cap height — COND, NARROW and CAPS are the small-text specialists (narrow glyphs, tall x-height)"),
  CENT(d_label_anatomy()),CAP("Hole positions, the ~94 percent auto-fit with safe margins — and the grown fallback: text is NEVER shortened"),
  TBL(['Setting','Values','Meaning'],[
   ['W x H','default 50 x 15 mm','the plate — keychain tags up to near-bed signs (220 x 220)'],
   ['Font','SMOOTH, MONO, COND, NARROW, CAPS','CAPS prints everything as capitals'],
   ['Lines','1-5','text lines per label'],
   ['Size','0 = auto, or cap height in mm','0: font fills ~94 percent of the label; explicit size is a TARGET — the label GROWS so it fits'],
   ['Stroke','0 = auto, or mm','letter LINE WIDTH — 0.6 = nozzle width = single-line letters; capped at cap/5 (anti-merge)'],
   ['Vers','V01-V09','version in every generated file name — same text + same version replaces its own file, a new version keeps the old one'],
   ['Hole','NONE/LEFT/RIGHT/TOP/BOTTOM + diameter','2 mm from the edge — key rings clip through'],
   ['Base/Text layers, LH, Ironing, Brim, 2 colors, Gap','—','plate thickness, text relief, surface, adhesion, two-color mode, grid spacing'],
  ],[34*mm,44*mm,82*mm]),
  P("Auto-fit / auto-grow: if the letters would drop below ~2.8 mm caps — or an explicit size does not fit — the "
    "label grows (width first, then height, up to bed size) instead of erroring. Preview fit? (Tools > Labels > Settings) "
    "answers with the REAL numbers before you generate anything: final label size including growth, cap height, "
    "effective stroke, ~characters per line, the MINIMUM size a fixed font needs, plus warnings (stroke capped, "
    "tower does not fit). Console one-liner: "
    "GEN_LABELS TEXT=Werkstatt~Keller|Vase W=60 H=30 FONT=COND SIZE=8 HOLE=LEFT HOLE_D=5 (~ = line break)."),
  H2('5.3 Plotter — images, photos and text with a pen'),
  P('Saved plot requests, including the older plot nonce channels, use a private source copy and frozen settings and resume through the queue. The old nonce channel can still lose a request before the watcher receives it. Direct text plots publish a separate file without overwriting; direct image or vector conversion requires an explicit unused output path.'),
  P("Mount a pen instead of (or next to) the nozzle. Upload the PLAIN file - photo.png (PNG), "
    "foto.jpg (baseline or progressive JPEG), drawing.svg (SVG), plan.pdf (vector PDF), notes.txt (text page) - no .gcode "
    "tail anymore: SELECT it in the file list and the queue generates name-Plot.gcode on demand "
    "(settings: Tools > Plotter; Maintenance > gen-out decides start vs preview). "
    "Options in the name: bild.c3.s035.png = 3 shades, 0.35 mm hatch (defaults c2/s040)."),
  *B('auto-contrast (Otsu) finds the ink on any paper tint — photos of hand sketches just work',
     'dark backgrounds just work: the converter samples the image border; dark border + brighter interior = '
     'INVERT (Invert AUTO/ON/OFF in the menu, logged in the file header)',
     'text auto-wraps and auto-shrinks to fit ONE page (letters 7 mm down to 1.8 mm), umlauts correct',
     'Plot status draws the SHOW_STATUS report on paper — mode, material, temps, PA, flow, shaper, overrides',
     'menu: DRAW vs DOTS stipple, dot gap, pen offset X/Y/Z, scale X/Y percent (auto-capped at the bed), bed '
     'corner limits, extruder ON/OFF (draw with filament), speeds, Drive frame test — everything centered automatically',
     'start: AS SLICED = pure pen (no purge); AS LEGACY heats when the extruder is ON. Multi-color plots pause '
     '(M0) at every pen change; live tuning while plotting: pen speed percent, pen Z +-0.05, X/Y +-0.5',
     'the resonance diagrams of the calibration chapter are plotted or printed the same way (ch. 10.5)'),
  H2('5.4 Cable ties — the built-in cable-tie maker'),
  P("Printable cable ties in ONE file, straight from the LCD (menu Tools > Cable ties) — no slicer, no modeling. "
    "Each tie is a flat strap with a NORMAL small closure head like a shop-bought tie: thread the chamfered tip "
    "in, pull tight, cut off the excess. Head size, slot clearance, tooth pitch and bead spacing ALL auto-scale "
    "with the strap width — you never tune the mechanism. Two closures: CLASSIC (the normal one-way pawl — locks "
    "at every tooth, cut to remove) and LOOP (a frame loop with an open slot plus beads along the strap — catches "
    "at every bead, lifts back out: adjustable and reusable). Settings: Count 1-24, Len 50-300 mm, Width 2-12 mm, "
    "Layers 3-6 (strap thickness), LH 0.12-0.32 (finer layers = smoother teeth), Closure, Brim, Vers. Create "
    "(beeps) builds the file in the background (~1-3 s, niced), it appears in Generated with its dimensions and a Ties marker "
    "and the ready-message lists everything that was auto-adapted. Every tie is an exclude object (TIE_1..n)."),
  CENT(d_tie_anatomy()),CAP("Anatomy of a generated tie: top view with teeth and chamfered tip, the head "
    "cross-section (channel, pawl strip at the entry), the two closures CLASSIC vs LOOP — and how width 2/8/12 auto-scales the head"),
  TBL(['Setting','Range','Meaning'],[
   ['Count','1-24','ties in ONE project file — the grid fits them or errors clearly'],
   ['Len','50-300 mm','strap length: bundle circumference + head + pull-in reserve'],
   ['Width','2-12 mm','strap width — the closure AUTO-SCALES: head (w+4.5)x(w+2.6), slot w+0.5, pitch 0.45x; under 3.6 mm a 0.4 nozzle prints crisper'],
   ['Layers','3-6','strap thickness: 3 = flexible, 6 = stiff strong band'],
   ['LH','0.12-0.32 mm','layer height — 0.12-0.16 prints smoother teeth'],
   ['Closure','CLASSIC / LOOP','normal one-way pawl vs adjustable bead loop (reusable)'],
   ['Brim','ON/OFF','loops around each head on layer 1 (thin-part adhesion)'],
   ['Vers','V01-V09','same settings + same version = the file replaces itself'],
  ],[26*mm,32*mm,102*mm]),
  P("Material matters (thin flexing parts): PETG or TPU bend best and hold tight loops; PLA works for gentle "
    "curves only. The file sets fan from layer 2 itself; the standard first-layer brake applies. Console: "
    "GEN_CABLE_TIES COUNT=6 LENGTH=120 WIDTH=8 LAYERS=3 VARIANT=LOOP (everything optional)."),
  H2('5.5 Angles & flat connectors — structural plates'),
  P("Angle plates (L-brackets in ANY angle 30-170, equal or unequal legs) and flat connectors (two boards joined "
    "side by side) — screw-on structural parts, menu Tools > Angles+Flat. Mode switches between Angle (L) and "
    "Flat splice (the Angle input and the Rib submenu hide themselves in Flat mode; the legs rename to "
    "Left/Right). THE HOLE SYSTEM: holes sit on each leg's centerline, evenly spaced between the corner zone "
    "and the leg end; the diameter is CLAMPED to width - 6 mm (never too big for the leg); the count "
    "auto-reduces if the leg is too short; in FLAT mode both halves share the SAME pattern. Countersink ON "
    "adds a two-step cone so flat-head screws sit flush. Stiffener: None / Gusset rib (triangle over the "
    "corner) / Stepped rib (gusset + smaller one on top — strongest). Create (press 2x) -> "
    "a descriptive name with an Angle marker, available in Generated, each plate an exclude object."),
  CENT(d_angle_anatomy()),CAP("The auto hole layout (corner zone shaded, holes on the centerline, clamped "
    "diameter), the countersink cross-section (flat-head screw flush), and what Angle 45/135 + Flat splice look like"),
  TBL(['Setting','Range','Meaning'],[
   ['Mode','Angle / Flat','bracket vs straight splice — Flat hides Angle and Rib, renames legs to Left/Right'],
   ['Angle','30-170 deg','only in Angle mode'],
   ['Leg A / B (Left/Right)','20-150 mm','the two legs (from the corner) or the two halves of a flat splice'],
   ['Width','8-60 mm','leg width (plate depth)'],
   ['Layers','4-12','plate thickness'],
   ['Holes + Hole D','0-6 per leg, 2-10 mm','auto-arranged, diameter clamped to width-6 (max 10), count auto-reduced'],
   ['Countersink','ON/OFF','two-step cone on the top layers (flush flat-head screws) vs straight hole'],
   ['Rib','None / Gusset / Stepped','corner stiffening (angle mode only)'],
   ['Count + Vers','1-12, V01-V09','plates per project file; version in the name'],
  ],[30*mm,34*mm,96*mm]),
  P("Sizing rule of thumb: an angle's corner zone is as wide as the leg (the legs overlap there) — the first "
    "hole sits about width + hole/2 + 1.5 mm from the corner; a 90/40/40 bracket with 4 mm screws fits 1-2 "
    "holes per leg. The ready-message lists EVERY automatic adjustment — nothing clamps silently. Console: "
    "GEN_ANGLES COUNT=2 ANGLE=90 LEG_A=60 LEG_B=60 WIDTH=25 LAYERS=6 HOLES=2 HOLE_D=4 CS=1 STIFFENER=1 FLAT=0 "
    "(CS=1 countersunk; FLAT=1 = flat connector)."),
  H2('Queue source stays with its job'),
  P('Before SAVED, each new durable job makes a private copy of its selected source, texture map and chain preset where applicable. Later selections, edits or deletion of the original cannot change that job. Copying needs free space; a source changing during the copy is not acknowledged. Older queued requests still use revision checks. Toolchain intermediates remain private and only final results are indexed.'),
  H2('Generator queue: geometry and functional parts'),
  P('Geometry, gaskets, cable ties, angle plates, blank molds, picture frames, building bricks, figures and G-code brick kits save independent requests in the persistent queue. Interrupted generator jobs are reconciled and automatically resumed after restart, not physical prints. New jobs retain their accepted bed and nozzle settings; older jobs without snapshots use their compatibility path. Geometry, gaskets, ties and angle plates use descriptive version-free names for direct and queued generation. Existing files are never overwritten; multi-part publication is not atomic across a crash or power loss.'),
  H2('Gift packages — one-piece folding blanks (experimental)'),
  P('Direct gift packages are staged and normalized before publication using a descriptive Giftbox name and B on collision. Fold and closure fit remain material-dependent and experimentally unverified.'),
  P('Tools &gt; Gift packages: choose box or handbag style and one of three presets, then width, depth and height. The last edited dimension has priority when fitting to the configured bed including tab and adhesion reserves. Queue the file and select it explicitly in SD Card &gt; Generated.'),
  P('Choose one to three layers, optional brim or skirt and ironing. Default feature speed is 30 mm/s. The first layer connects the net; upper layers leave thinner fold bands. Slots, flaps and handle locks depend on nozzle and material. Check the preview and test the fit and fold durability; physical closure and strength are not yet established.'),
  P('Lithophane, image stamps and ColorPic stage direct outputs privately and verify the image revision before publishing without overwriting. Stamp and separate handle publication rolls back on handled errors, but is not atomic across a power loss.'),
  P('RESONANCE_DIAGRAM MODE=PRINT or MODE=PLOT: X and Y are independent saved jobs. Each copies its newest usable measurement CSV before saved confirmation, freezes plot and machine settings, and resumes after restart. If one CSV is absent, that axis reports the failure while the other can still run. Each result and preview is published in Towers with a Resonance or ResonancePlot marker and B on collision. After reading the table use Vibration Cal > Apply result or SHAPER_RESULT. Stored recommendations are retried if Klipper is temporarily unreachable. CSVs are limited to 8 MiB and 20000 rows. The older nonce paths remain synchronous.'),
  H2('5.6 Lithophanes — photos that glow (+ spray stencils)'),
  P("Turn any picture into a back-lit relief print: dark areas print thick, light areas thin — held against a "
    "lamp or window the photo appears. No slicer, no modeling, no manual image editing: upload a .png/.jpg into "
    "the gcodes folder (drag + drop in Mainsail), the Images list of Tools > Lithophane refreshes on its own "
    "(newest first, 10 slots — pictures uploaded for PEN PLOTTING are in the same list, the original stays "
    "untouched). Slot press = Create (press twice): the watcher generates in its own background thread (big pictures ~a "
    "minute), the file appears in Generated as name-Litho.gcode (a repeat adds B). The picture prints STANDING (layer lines run "
    "with the image — that is what keeps the detail), 100% solid, thickness 0.7-3.0 mm, the file sets speeds "
    "and fan itself. White or natural PLA glows best; the effect unfolds with back-light 20-50 mm behind the "
    "plate. Delete image = 2-press confirm — only the image goes away, its plotter .gcode stays. Console: "
    "LITHO_CREATE INDEX=0 / LITHO_DEL_SLOT INDEX=2."),
  CENT(d_litho_anatomy()),CAP("How brightness becomes thickness (0.7 mm light - 3.0 mm dark, standing plate "
    "with brim) and what Levels does: 0 = continuous photo grey, 4 = chunky posterized, 12 = subtle terraces"),
  TBL(['Setting','Range','Meaning'],[
   ['Orient','STANDING / FLAT','STANDING (default): on edge, the classic recipe - most detail. FLAT (step print): lying on the bed - back glass-flat, the top carries the image as clean gray STEPS (full layers, no wavy relief)'],
   ['Height / Size','30-200 mm','STANDING: picture height = print height in Z. FLAT: the picture size in XY (the bed plane) - Z is only the relief = layer count x layer height'],
   ['Layer','0.08-0.2 mm','0.12 default; 0.08 = maximum detail (double the print time)'],
   ['Levels','0-12','STANDING: 0 = continuous grey (photo), 2-12 posterized. FLAT: the gray STEP count (0 = auto 4)'],
   ['StepL','1-30','FLAT: layers per gray step - step 0 = the whole light background as full layers, every darker step its region on top, the darkest = the contour lines'],
   ['Color swap','OFF / LAST / EACH','FLAT only: OFF = one filament. LAST = M600 right before the darkest step (white body + black contours). EACH = M600 at every step. A purge tower (12x12, 15mm probe clearance) prints along whenever swaps are on'],
   ['Border / Corner','0-10 / 0-20 mm','FLAT: picture frame at full height around the plate; Corner = rounded corners (0 = square)'],
   ['Contrast','ON/OFF','extra boost after the stretch - level edges stand out (sketches, logos, text)'],
   ['Frame','ON/OFF','border frame that holds the thin plate straight (recommended)'],
   ['Brim','0-10 loops','the plate prints STANDING — the brim anchors it'],
   ['Ironing','ON/OFF','slow smoothing pass over the light side (FLAT: every step cap)'],
   ['Vers','V01-V09','same settings + same version = the file replaces itself'],
  ],[26*mm,32*mm,102*mm]),
  P("How FLAT prints (step print): "
    "the picture is contrast-stretched (percentiles) + optionally boosted, quantized "
    "into Levels gray steps and printed ONE STEP AFTER ANOTHER as full layers. Step 0 = "
    "the whole light background (one clean surface - iron it), every darker step its "
    "nested region on top, the darkest = the black contour lines. Nothing ever prints "
    "over air, the nozzle never dives, the probe never catches. The classic sketch "
    "recipe: white background image + Levels 3 + Color swap LAST = white body with "
    "black lines. File: name-Litho.gcode (stamp: name-Stamp.gcode)."),
  P('Direct stencil and collage builds verify the image revision before publishing their private staged plates. A collision adds the same B generation to the set; power loss can still leave a partial set. Queue plates remain independent jobs.'),
  P("SPRAY STENCILS (R267) — the same images, cut into tone bands (menu Tools > Stencil, it reuses the "
    "lithophane image list): the picture is quantized into 2-4 tone bands (Bands setting) and EVERY band "
    "becomes its own flat stencil plate — the cutouts are exactly that tone, so you spray lightest first, "
    "darkest last, stacking the plates on pins. Bridges are automatic at 3x nozzle (floating plate pieces "
    "— the center of an O — stay attached, thin enough to hardly show), every plate is a rectangle with 4 "
    "registration holes D4.2 mm at the SAME position (stack on M4 pins, same corner orientation), and "
    "Negative ON reverses material and cutout for each requested spray plate without adding a plate (the "
    "same number of plates). A band under 2% of the area is reported; the generator "
    "keeps the requested plate count. Settings: Bands 1-4, Edge 40-220 mm "
    "(the longer picture edge; aspect follows), Thick 0.4-2 mm, Negative. Console: STENCIL_CREATE INDEX=0."),
  H2('5.7 Gaskets — the built-in seal maker'),
  P("Sealing rings straight from the LCD (menu Tools > Gaskets): outer/inner diameter and height, flat face "
    "or groove. One continuous spiral per band — no seam, no start-stop blob where a seal would leak, and no "
    "string ever dragged across the open groove (crossings retract, even the short band-to-band hop between "
    "the lips). Settings: "
    "OD 12-200, ID 6-190 (band >= 2.4 mm), Height 0.4-6 mm, Face FLAT/NUT, Ironing, LH, Vers. NUT mills a "
    "groove into the face: two raised sealing lips = higher contact pressure = seals better on uneven flanges "
    "(needs 2 mm+ height, falls back to FLAT with a note if the band is too narrow). Create (press 2x) -> "
    "the Seal result appears in Generated. Measure the sealing surface of the flange, not the pipe. TPU "
    "seals best (the file already prints at 15 mm/s), PETG works — and DRY the filament: moisture bubbles are "
    "the #1 seal killer. Console: GEN_SEAL OD=40 ID=20 HEIGHT=1.2 PROFILE=FLAT IRONING=0."),
  CENT(d_seal_anatomy()),CAP("The ring (OD/ID, one continuous spiral — no seam) and the two faces in "
    "cross-section: FLAT = full contact, NUT = groove with two raised sealing lips"),
  H2('5.8 Frames — picture frames & display cases'),
  P('Direct frames stage all requested plates privately and publish without overwriting. A collision adds the same B generation to the set. Handled errors roll back where possible; power loss can leave a partial set. Queue plates remain separate durable jobs and are selected explicitly.'),
  P("A frame for a photo or a deep display case, printed in one piece with its backplate, stand and "
    "hidden hanging options (menu Tools > Frames). Main design goal: a uniform, smooth FRONT face — the "
    "frame prints lying on its back, the visible face points up and gets the ironing pass. Settings: "
    "Preset (9x13 · 10x15 · 13x18 · A6 — sized for the real 220mm bed) or custom W/H 40-230, Depth 3-60 "
    "(under 15 = flat frame, 15+ = display case), Border 4-30, Corner r 0-30, Shape RECT/OVAL, Closure "
    "BACK/SIDE, Hang TOP/BOTTOM/LEFT/RIGHT/OFF, Stand, Ironing, Infill 5-100 (sparse body below "
    "100 - its own feature tag), Top layers (front face, auto/1-15), Bottom layers (back skin, "
    "default 2), Vers. The profile is "
    "zero-overhang: solid back band, photo groove with the closure nubs, bridge shelf, ironed front."),
  P("Placement & first layer: every plate — one-piece, multi Part A/B, split kit — "
    "sits centered on the usable bed, never crammed into the x0/y0 corner. The first layer of every "
    "part prints in a fixed discipline: brim → inner wall → outer wall → ONE continuous zigzag fill "
    "(back-and-forth with extruded connectors — singly printed lines curled up at their starts/ends "
    "and frayed the borders); the only travels inside that fill cross open holes (keyhole, stud "
    "holes, cable slot) and those retract."),
  P("Bed fit is checked while generating (real bed from [r2_postproc]): frame + backplate side by side "
    "fit = one file; they don't but the frame alone fits = TWO PLATES (R90.1a): Part A = frame, Part B = "
    "backplate + stand — Part A follows the After gen and start-confirmation settings, "
    "the generation beeps once per plate, "
    "and direct multi-plate output reminds you to select the other plate without guessing its name; even the frame alone too big and "
    "RECT = 4-strip glue kit (strips on plate A, plate on B, every part an exclude object, glue the "
    "butt joints with wood glue); still too big or OVAL = a clear message with the border limit — the "
    "guard beeps and shows on the LCD, nothing is written. Assembly BACK (.91 field fix): the photo "
    "drops onto the shelf with 0.8mm play per side (real photos run up to ~1mm over the nominal cut - "
    "no trimming), the backplate is 0.3mm smaller than the photo shaft per side - press it in, the 4 "
    "wall nubs (left/right/top/bottom) click over its edge with a 0.2mm overlap. No sanding, no "
    "sliding. SIDE: photo + cover plate slide together through the slot in the left wall. The hang keyhole hides in the plate (invisible from the front); "
    "the easel stand plugs into two D2.7 plate holes. Console: GEN_FRAME PRESET=10x15 DEPTH=8 BORDER=12 "
    "SHAPE=RECT CLOSURE=BACK HANG=TOP STAND=1."),
  P("R90.1b surface & extras (each its own submenu): SURF picks the visible face — Ironed (classic), "
    "Bed texture (FLIP: the front prints against the bed, the plate texture is the face, no ironing), "
    "or a structured border: Lines / Waves / Honeycomb with depth 0.4-2.4, spacing 2-15, angle 0-90, "
    "wave amplitude 0.3-3, cell 4-20mm, direction IN (grooves) or OUT (ridges) — RECT only, replaces "
    "ironing. DISC adds a glass/plexi/foil/litho insert: FRONT = in front of the photo, captured by a "
    "1.2mm lip; BACK = behind the photo on the back band (backlit) — the groove grows by the disc "
    "thickness. CABLE (display case only) = a hidden 6mm duct through the bottom bar, opening 2.5mm "
    "behind the back face straight into the interior — wiring without a visible hole. Console: "
    "GEN_FRAME PRESET=10x15 DEPTH=20 CABLE=1 DISC=PLEXI DISC_T=1 DISC_SIDE=BACK."),
  CENT(d_frame_anatomy()),CAP("Cross-section through the wall (front up: ironed front band, bridge "
    "shelf, groove with photo + plate + nubs, back band) and the two closures: BACK = snap-in plate "
    "(press in - 4 wall nubs click over it), SIDE = slide-in slot in the left wall"),

  P('Plot calibration: choose pen or filament mode in the Plotter menu, then request PLOT_CAL and wait for queue saved confirmation. The border checks placement; 63 dots test placement and bleed; lines, 0.5 mm pairs and circles show line quality. Each request freezes plot settings and resumes after restart. The result and preview are in Plot. Filament mode generates extrusion moves; prepare the machine for the selected mode before starting.'),

  P('Status plots freeze available readings and plot settings when requested, then resume from the saved queue after restart. Wait for the saved confirmation. Missing readings show question marks; the report time is when requested. Results and previews are published in Plot with StatusPlot and B collision markers, without overwriting. Direct photo StringArt checks its image revision before publication. Resonance diagrams check for ordinary CSV changes during the read. These checks are not exclusive source locks.'),

  P('Durable output receipts check duplicate destinations and ordinary file changes during copying or hashing. Independent restart cleanup and report passes continue if another area fails. Checks do not lock out arbitrary external writers and do not resume a physical print.'),

  P('Durable practical Bricks plates use their own output receipt. Colliding files remain untouched and the actual B-suffixed name is saved in the batch report. If progress cannot be saved, the job retries using its receipt. Owned strict-source plates require their own verified output receipt.'),

  P('Plot chains check supported absolute pen moves, including compact syntax, against bed bounds and freeze start overrides. They do not simulate printer offsets or custom macro motion. Combined frame list Create now freezes its list and machine settings as a durable plate job, with restart and published-output recovery. List edits remain separate operations and older saved lists remain usable.'),
  P('The setup and update catalogue wizard offers to keep, change or explicitly test a Rebrickable API key for the watcher user. A live check bypasses cache; network failures do not mean a bad key. A service environment key overrides the private settings file; no account password is entered on the printer.'),
  P('Bricks collision variants appear in the generated index and their real paths are recorded. Owned strict plates are checked against saved hashes. Catalog reports have bounded reads and restart-safe directory sync; timeout and temporary DNS errors can retry separately. Direct output sets still cannot be atomic across power loss.'),

  H2('5.10 Building bricks — parametric parts'),
  P('Direct built-in brick and figure sets stage privately before no-overwrite publication; a collision adds B to every member of a direct set. Queued plates remain independent durable jobs. A power loss can leave a partial direct set.'),
  P("The built-in generator makes parametric bricks, plates and tiles based on nominal dimensions of a "
    "building-block system. Original fidelity and physical compatibility are not established. Nominal "
    "numbers that matter: body = n*8-0.2mm (nominal clearance; the active fit profile may adjust it), stud = O4.8x1.8mm hollow "
    "(1.2mm wall - prints without a solid blob), underside tube = O6.31 at every inner grid crossing "
    "(intended to engage the stud; clutch requires a printed fit test). Brick 9.6 / plate 3.2mm, "
    "tiles = smooth plates; layer heights that do not divide evenly snap to whole layers (noted in "
    "the header). Layer 1 prints solid + brim, the tubes open from layer 2 up. Catalog: 45 codes - "
    "B=brick, P=plate, T=tile, each 1x1..8x8 (width x length in studs). LCD: Tools > Bricks > "
    "Catalog bumps the count per code (same codes merge, max 120 parts), CREATE builds "
    "a descriptive Bricks output - each part is an exclude object; multiple colors may create separate plates. Console: "
    "GEN_BRICKS CODES=\"B2x4:3|P2x2:2\"."),
  H2('5.11 Brick kit — a sliced file becomes a building kit'),
  P('Direct kits are staged privately and source-revision checked before no-overwrite publication; one B generation applies to the complete direct set. Queued kit plates have separate frozen sources and restartable jobs. Revision checks are not an exclusive source lock; power loss can leave a partial direct set.'),
  P("The kit generator reads ANY sliced print file and rebuilds it as a stylized brick kit: the "
    "object is rasterized onto the stud grid (0.8mm sampling) and decomposed into 2-wide bricks - "
    "the kit look. ONLY the object flows in: support, brim, skirt and prime-tower moves are filtered "
    "out before the geometry is built (foreign slicer files work too). Closed bodies fill solid; "
    "hollow bodies (vases, sparse infill under 15%) become RING WALLS - the silhouette stays, print "
    "time drops. Detail AUTO picks the band size by model size (up to 10 studs BIG, up to 26 "
    "SMALL, else MICRO - brick bands 9.6mm vs plate bands 3.2mm). Colors 1-8 with two strategies: "
    "BY_LAYER = one color per plate, the plate change IS the color change (zero M600); BY_OBJECT = "
    "parts print sequentially, M600 only at color boundaries. Up to 800 parts, ~110 per plate "
    "(A, B, C...), every part its own exclude object. LCD: Tools > Bricks > Kit from file uses the "
    "selected file, with Detail, Mode and Colors. Console: GEN_BRICKKIT SRC=box.gcode "
    "DETAIL=AUTO MODE=BY_LAYER COLORS=3."),
  H2('5.12 Figures — assemble-it-yourself'),
  P("Generic figures are stylized designs, not verified original parts. PARTS produces five pieces "
    "per figure; SINGLE is fused. Fit, assembly and movement require physical testing at every "
    "scale. Choose 25-300% and 1-24 figures, subject to bed capacity. LCD: Tools > Bricks > "
    "Generic Figuren. Console: GEN_FIGURES SCALE=100 COUNT=2."),
  H2('5.13 ColorPic — photos in full color, no backlight'),
  P("The color sibling of the lithophane: the photo prints FLAT as stacked color bands, lightest "
    "first - every darker band prints only its (nested) region on top, so the picture needs NO "
    "backlight and works from every angle. Same image list as the lithophane; the pipeline "
    "stretches the contrast (percentiles + optional boost) and quantizes into 2-8 luminance bands. "
    "At every band boundary the file calls M600 - the nozzle "
    "color while you swap, and a purge tower (12x12mm, 15mm probe clearance) takes prime + wipe "
    "after every change. Swap can be switched OFF (every band prints in one color) and Contrast "
    "toggles the boost. Settings: Width 25-230, Bands 2-8, Band height 0.4-3mm (total height = "
    "bands x band height), Colors = per-band palette light->dark (14 codes, auto ramps when "
    "empty), Ironing per band cap. LCD: Tools > ColorPic. Console: GEN_COLORPIC SRC=photo.png "
    "WIDTH=120 BANDS=4 COLORS=WHT,GRY,BLK BANDH=0.8 SWAP=1."),
  )

chapter('5.9','Texture: fuzzy skin & shaped bumps (supported G-code)',
  P("The only generator that does not create a part - it rewrites the OUTER WALL of a file you "
    "already have. FUZZY scatters every outer-wall vertex (seeded - same file + same settings = same "
    "result): matte, grippy, the classic fuzzy skin. BUMPS follows a pattern from the LIBRARY: "
    "113 patterns on 15 pages, 8 slots each (a * marks the active one) - Ridges, Waves, "
    "Grid, Hatch, Checker, Hex, Honeycomb, Basket, Rope, Planks, Bricks, Sandstone, "
    "Concrete, Clay, Crepe, Fabric, Plush, Hilbert, Scratch, Glitch, Knit, Fluted, "
    "Bark, Scales, Facets, Macrame, Stonewall, Rubble, Tiles, Parquet, Laminate, "
    "Maze, Perforation, Vent, Carbon, Pindots, Octagons, Chainlink, Netgrid, plus "
    "the organics Rings (growth rings), Oak, Beech, Knot (burl), Oldbark (the deep "
    "old trunk - pair with depth 2-3.5mm), Leather (quilted), Orange (peel, small "
    "depth), Cracks (dried mud), Wrinkle (heavy folds), and the decor set Hearts "
    "(staggered candy-box hearts), Golf (dense dimples), Basketball (channels over "
    "pebble grain), Woodchip (Raufaser), Rooftiles (overlapping courses), Crochet "
    "(knotty openwork) - and MAP (your own image "
    "wrapped around the part, dark = deep). Every one of them "
    "ships a ready library look (since R265). Fluted is the one to reach for when "
    "Z-banding on a cylinder has to disappear. "
    "SEAMLESS BY DESIGN: your mm values are guidelines - the tool lays WHOLE grooves around the "
    "perimeter and WHOLE repeats in Z (the top edge ends flush) and reports the effective size. "
    "Same seed = same look; a lithophane falls back to every-path-is-geometry and says so in "
    "the header. BUMPS may also move inner-wall paths; arc-fitted walls can be flattened "
    "into chords. Deep relative-E relief adjusts extrusion to displaced length, so total E "
    "can change. Geometry and thickness estimates are not physical guarantees."),
  P("<b>Texture preflight:</b> relative XYZ, non-E coordinate resets, unit/offset or tool "
    "changes, arcs without explicit X and Y, and single-axis textured extrusion are refused. "
    "Other valid slicer files can also be refused. Source identity and SHA-256 are rechecked "
    "before publication, but other writers are not locked out. Inspect output and stop "
    "other writers; offline tests are not printer validation."),
  TBL(['Parameter','Range','Meaning'],[
   ['Mode','OFF / FUZZY / BUMPS','OFF = Apply refuses with a hint'],
   ['Fuz thick','0.05-1.5 mm','scatter radius (fuzzy; Orca-sized window 0.15-0.5)'],
   ['Fuz dens','10-100 %','share of scattered vertices'],
   ['Pattern','library: %d + MAP' % (len(_PAT_ORDER) - 1), '3 pages; MAP = own image, wrapped seamlessly'],
   ['Around','3-60 mm','groove size around the perimeter (snapped to whole grooves)'],
   ['Height','0.4-20 mm','repeat in Z (snapped to whole repeats, ends flush)'],
   ['Depth','0.05-1.5 mm','groove/bump depth'],
   ['Seed','1-999','same seed = same look (Sandstone/Glitch)'],
   ['Dir','OUT / IN','grows away from / cuts into the part'],
  ],[34*mm,52*mm,78*mm]),
  P("Workflow: select the file as always, Pre-Print > Texture, pick mode + values, > Apply (beeps) - "
    "the watcher writes a NEW Vnn_name_TX.gcode in the background (the folder number counts up on repeat, the "
    "source is never touched), then CHECK IT IN THE 3D VIEWER - nothing auto-starts, by design. "
    "After gen applies (ch. 5.0): QUEUE selects the _TX result and replaces the source's "
    "selection (the source file itself stays untouched); PREVIEW leaves the selection alone. "
    "Files without outer-wall markers can use the all-path fallback; inspect the header. "
    "The first outer vertex and zero-length restarts have no approach direction. "
    "OrcaSlicer/Bambu wall spellings are recognized."),
  CODE('TEXTURE_APPLY FILE=myfile.gcode MODE=FUZZY THICK=0.3 DENSITY=100\n'
       'TEXTURE_APPLY FILE=myfile.gcode MODE=BUMPS PATTERN=WAVES SCALE=10 AMP=0.35 DIR=OUT'),
  P("FILE may be omitted - the SELECTED file is the target (same as the LCD). Done = r2_done beeps "
    "+ console summary; an error sounds the alarm and the LCD says what to fix."),
  )


chapter('5.14','String Art: a picture woven from strands',
  P("The field proof (a generic StringArt3D file, 180 mm ring / 600 anchors / 1700 strands) is a native "
    "generator. An ANCHOR RING prints first - TWO WALLS on every layer, 3 solid bottom + 3 solid top layers "
    "+ 5% sparse infill between (.136n: the all-solid ring wasted half a spool), brim, first-layer fan off; "
    "then thin strands (0.5 mm wide, ~0.07 mm thick) shoot from anchor to anchor in SIX Z bands above the "
    "ring - crossings in the same band fuse, later bands clear the earlier ones. Two finishing loops and a cover "
    "ring tie the strand ends down."),
  P("The .136n field round (the test print brought seven findings, all fixed): E is filament mm again (the old "
    "values were volumetric scale, ~2.4x over-extruded); the file carries its temperatures; each strand runs "
    "as a 2 mm BOW in Z and the strand travel hops over the bows (the nozzle never drags through strands "
    "laid before); the pull direction alternates; consecutive starts keep >= 15 deg apart; SHAPE=RECT builds "
    "a rectangular frame ring with the photo-size presets - string art drops into the Frames system."),
  TBL(['Setting','Range','Meaning'],[
   ['Pattern','SPIRAL / PHOTO','SPIRAL = classic winding, no image; PHOTO weaves a picture (dark = dense, seeded = reproducible)'],
   ['Shape','ROUND / RECT','the classic circle (Ring diameter) or a rectangular frame ring (W x H)'],
   ['Preset','9x13 .. 18x24','RECT photo sizes, the Frames values (10x15 = 102x152 mm); Custom = W/H below'],
   ['W / H','60-400 mm','RECT frame size (clamped to the bed)'],
   ['Ring','60-400 mm','ROUND anchor ring diameter (clamped to the bed)'],
   ['Anchors','24-720','the nails on the ring (field proof: 600 on 180 mm)'],
   ['Strands','50-4000','more strands = finer shading (PHOTO) / fuller spiral'],
   ['RingH','1.2-6 mm','ring height (2 walls + 3 solid + 5% sparse + 3 solid)'],
   ['Bow','0-4 mm','strand bow in Z, default 2 (0 = flat; the travel hops over the bows)'],
   ['Img','root images','PHOTO source - the lithophane image list, newest first'],
  ],[30*mm,34*mm,100*mm]),
  P("Workflow: Tools > String art, pattern + shape + values, Img picks the PHOTO source, > Weave it (press 2x). "
    "The queued file lands in StringArt as Spiral-StringArt or photo-StringArt; repeats add B. It "
    "appears in Generated. Print notes: strands run at 60 mm/s (field-proven; FS_BRIDGE is in the file - the Pre-Print "
    "Spd/Acc/feature row can slow them live), leave the fan to the file (first layer off, then a ramp per band), "
    "no ironing. My presets saves every value (ch. 5.0)."),
  CODE('STRINGART_APPLY PATTERN=1 SHAPE=1 W=102 H=152 RING_H=2.4 ARC=2.0 ANCHORS=300 LINES=1700 FILE=photo.png'),
  )

chapter('5.15','Scale X/Y: resize with estimated flow',
  P("Scale the SELECTED file per axis, 25-300%. Deposited XY moves use the local X*Y area "
    "factor, including diagonals; retracts and E-only moves remain unchanged. This is an "
    "affine volume estimate, not a guarantee of real nozzle width, bonding or printability. "
    "The layer height stays untouched, the result is "
    "centered on the bed, G2/G3 arcs flatten to scaled chords, and the NEW 100% flow baseline is "
    "the new file (name_SXXX-YYY.gcode in the Scale/ folder, numbered copies, never overwrites). "
    "The bed guard names the required size if it does not fit."),
  TBL(['Setting','Range','Meaning'],[
   ['X / Y','25-300 %','scale per axis (Step 5)'],
   ['How? (E/flow)','—','prints the flow math'],
   ['> Apply','2 presses','arm, then start - output in Scale/'],
  ],[30*mm,34*mm,100*mm]),
  P('Scale, Twist and Mirror normalize relative XYZ when the starting axes are known; motion and E modes must be established, and absolute E needs a known baseline. '
    'Unsupported coordinate modes or arcs are rejected. Selective Mirror requires XY travel '
    'at object transitions. Private no-clobber output and source-revision checks are not '
    'a lock, collision check or hardware safety proof. Inspect results before printing.'),
  CODE('SCALE_APPLY X=150 Y=150 FILE=myfile.gcode'),
  )

chapter('5.16','Cake cut: split a print with a plane',
  P("Slice the SELECTED file with a plane: yaw / pitch / roll on the 0.5-degree grid "
    "(where the tilt points / front-back / left-right) and Z plane = the plane's height at the "
    "bed center. Every move splits exactly at the plane, E divides by length share, arcs flatten "
    "first. LOWER keeps its place; UPPER becomes its own file - dropped to the file's first "
    "layer height, or with Reorient ON rotated so the CUT FACE LIES FLAT ON THE BED (the "
    "natural way to print a top piece). Output: name_CUT-U.gcode / name_CUT-L.gcode in the "
    "Cake/ folder; PART picks UPPER / LOWER / BOTH. Guards refuse planes above/below the object."),
  TBL(['Setting','Range','Meaning'],[
   ['Yaw / Pitch / Roll','-180..180 / ±90','plane angles, 0.5-degree steps'],
   ['Z plane','-50..250 mm','plane height at the bed center'],
   ['Part','UPPER / LOWER / BOTH','which halves to write'],
   ['Reorient','ON / OFF','cut face flat on the bed (UPPER)'],
  ],[34*mm,30*mm,100*mm]),
  CODE('CAKE_APPLY PITCH=15 Z=5 PART=BOTH REORIENT=1'),
  )

chapter('5.17','Twist, Mirror, Geometry &amp; STL export (.136n)',
  H2('5.17 Twist — rotate around the Z axis'),
  P("Rotates XY paths around the object centre with angle changing linearly with Z. "
    "On a constant-height move E stays unchanged; changing-Z moves are subdivided "
    "and deposited E follows the XY path-length ratio. Arcs become chords; explicit "
    "retraction and recovery stay unscaled. Zero degrees is a repeatable centred "
    "copy, not a blocked action. Output lands in Twist/ (LCD: Pre-Print > Tools > Twist)."),
  H2('5.18 Geometry — parametric solids &amp; vases'),
  P("Builds standalone shapes (triangle, square/rect, polygon, circle/cylinder, star, vase/shell) directly "
    "into Shapes/ without a slicer (LCD: Tools > Geometry)."),
  H2('5.19 STL export — G-code back into a mesh'),
  P("Extracts object extrusions only (drops skirt, brim, support, prime tower) into a binary STL saved as "
    "gcodes/STL/name.stl.gcode for direct download in Mainsail (LCD: Pre-Print > File info > STL: shell)."),
  H2('5.20 Mirror — flip on X or Y in place'),
  P("Reflects every object coordinate across the part's own X or Y centroid axis so the bed footprint "
    "stays exactly in place; output lands in Mirror/ (LCD: Pre-Print > Tools > Mirror)."),
  )

chapter('5.21','Toolchain &amp; Casting molds (R259 / R270–R273)',
  H2('5.21 Toolchain — chain tools via a .json preset'),
  P("Chains Range, Scale, Texture, Twist, Mirror and single-half Mold / Blank-Mold steps in one background "
    "job: pick a .json preset in the SD browser (example Toolchain/scale-twist.json), Pre-Print > Tools > "
    "Toolchain > Apply (2x). Progress runs as Chain k/N on the LCD; only the final output stays in Toolchain/."),
  CODE('TOOLCHAIN_APPLY PRESET=Toolchain/scale-twist.json FILE=myfile.gcode OUT=PREVIEW'),
  H2('5.22 Casting molds — negative molds &amp; parametric blanks'),
  P("Turns the selected G-code file into a 2-, 3- or 4-part casting mold in Molds/ (LCD: Tools > Casting molds). "
    "Both halves print mating-face UP (the top half mirrored in Y so it flips like a lid), aligned by 4 dowel "
    "holes (Pin D + 0.3 mm clearance) with pour channel, conical funnel and seam vents. Undercuts beyond Gap, "
    "oversized blocks, dowel/wall clashes (Pin D + 1.5 mm > Wall) or sector bridges > 25 mm refuse cleanly "
    "without writing half a file. Surface modes: STANDARD (60 mm/s), FINE (parting face ironed at 15% flow + "
    "20 mm/s), FUZZY (deterministic inward-only cavity jitter <= 0.12 mm for a matte cast)."),
  P('Direct source and blank molds stage privately and publish finished plates without overwriting; multi-plate collisions use a shared B suffix. Blank molds create their own temporary parametric body and remove it afterward. Queue plates remain independent jobs; a power loss can leave a partial direct set.'),
  P("<b>Parametric blank molds (R273):</b> Tools > Casting molds > Blank molds builds MEDALLION, PLAQUE or "
    "tapered BAR molds without any source file — including a vertical-walled boss (Seat depth > 0) that casts "
    "a flush relief pocket into the top face for Lithophane, ColorPic or StringArt inlays (full equations and "
    "worked examples in MOLDS.pdf)."),
  TBL(['Macro / LCD branch','Key parameters','Purpose'],[
   ['MOLD_CREATE','PART, PLANE, SECTORS, HALF, SURFACE, FILE','2/3/4-part mold around selected G-code'],
   ['MOLD_BLANK_CREATE','SHAPE, DIA/WIDTH/HEIGHT/LENGTH, POCKET_T','parametric blank mold + flush relief seat'],
   ['MOLD_INFO / MOLD_BLANK_INFO','—','print current mold / blank settings to console'],
  ],[48*mm,54*mm,62*mm]),
  CODE('MOLD_CREATE PART=BOTH PLANE=AUTO SURFACE=FINE\n'
       'MOLD_BLANK_CREATE SHAPE=MEDALLION DIA=50 THICK=10 POCKET_T=2'),
  )

chapter('6','During the print: tuning, pauses, objects',
  H2('6.1 Live tuning reference'),
  P("Works in EVERY start mode — including AS SLICED and while plotting. The LCD shows Klipper REAL values: flow "
    "reads the actual extrude factor, PA reads pressure_advance, accel reads max_accel — what you see is what runs."),
  CODE('Speeds:  SET_GLOBAL_SPEED PERCENT=20..300 — ONE global factor (running feature re-applies on top)\n'
       'Feature: SET_OVERRIDE_VALUE NAME=feat_spd_<code> VALUE= · feat_acc_<code> · feat_on_<code> (16 codes)\n'
       'Accel:   SET_GLOBAL_ACCEL ACCEL= — features with their own accel keep it\n'
       'FeatAcc: SET_GLOBAL_ACCEL_PERCENT PERCENT=10..300 — scales ALL feature accel limits in the same ratio\n'
       'Limits:  SET_LIVE_VELOCITY · SET_LIVE_MINIMUM_CRUISE_RATIO · SET_LIVE_SQUARE_CORNER\n'
       'Extrusion: SET_FLOW_RATE PERCENT=1..300 · SET_LIVE_PRESSURE_ADVANCE · SET_LIVE_PA_SMOOTH\n'
       '          SET_LIVE_RETRACTION LENGTH= SPEED= UNRETRACT_SPEED= EXTRA=\n'
       'Temps:   SET_LIVE_HOTEND_TEMP T= · SET_LIVE_BED_TEMP T=\n'
       'Fan:     SET_FAN_LIVE PERCENT=/ON= (your absolute %, beats all) -\n'
       '         SET_FAN_SCALE (25-150% x the file value)   Babystep: BABYSTEP_UP/DOWN[_FINE]\n'
       'Objects: SKIP_OBJECT NAME=name (2x) · SKIP_CURRENT_OBJECT · SHOW_OBJECTS\n'
       'Z-Hop:   SET_Z_HOP ENABLE=1|0 HEIGHT=0.1..3 (lifts over every firmware retract)\n'
       'FeatPA:  SET_FEAT_PA FEATURE=<code> PA=0..0.3 — PA for ONE feature, global returns after\n'
       'Shaper:  SET_FEAT_SHAPER_OFF FEATURE=<code> STATE=1|0 — shaper off while that feature prints\n'
       'Fan: SCALE multiplies the file; HARD forces a fixed output on M106 (including S0); clamp/bridge boost retired. M107 is not intercepted; the next M106 reapplies HARD. Print-end cleanup uses native fan commands.\n'
       'UnretX:  SET_UNRETRACT_EXTRA EXTRA=-1..3 — seals the dot after a travel (0 = off)'),
  P("<b>Where does a value come from?</b> PARAM_SOURCES (Live Tuning > Sources) prints the provenance of every "
    "parameter: file, your pre-print override, or LIVE in Klipper now. FeatSpd/FeatOn/FeatAcc edit the feature "
    "CURRENTLY printing (the Now: line); feature overrides the file cannot use are parked at start and listed in "
    "the console."),
  H2('6.2 All pauses explained'),
  CENT(d_l1l2()),CAP("L1/L2 temps (red) + speed (blue dashed) — every object starts from scratch"),
  TBL(['Pause','Trigger / condition','After'],[
   ['User pause','LCD PAUSE NOW, PAUSE, QUICK_PAUSE, M0/M1','parked, waits for RESUME'],
   ['Start dialog hold','file calls PRINT_START','AS SLICED / AS LEGACY / CANCEL'],
   ['Planned','PAUSE_NEXT_LAYER, PAUSE_AT_LAYER LAYER=n','one-shot at the next boundary / at layer n'],
   ['Runout','sensor empty, next layer boundary, filament mode','load, RESUME purges'],
   ['Filament change','M600 / CHANGE_FILAMENT','filament mode; RESUME purges'],
   ['Legacy dialog','old file detected, start_confirm ON','decision within seconds; heaters only preheat in the background'],
   ['Legacy prep','AS LEGACY + Old files ON','homes, heats, meshes, purges, GAPLESS continue (position restored, anti-ooze standby at 170 C)'],
   ['Sequential object','Z falling edge >=1.6 to <0.75 mm, layer >=2 (z-hops filtered)','L1 temps + L1 speed; pauses only if a heater must move'],
   ['Cancel 1st press','CANCEL_PRINT once','arms; 2nd press within 60 s cancels; the arm expires'],
  ],[32*mm,66*mm,62*mm]),
  CENT(d_seq()),CAP("Sequential object detection: Z falls clearly at the object change and re-anchors — z-hops and parking never fake a change"),
  P("While paused: heaters KEEP targets, idle timeout infinite, sensor disabled, the LCD shows the reason. "
    "Self-healing: if our mode disagrees with Klipper, the watcher re-syncs after ~5 s."),
  H2('6.3 Resume &amp; cancel'),
  *B('RESUME: disarms confirmations, returns XY, refills the park retract ON THE WAY (net -0.5mm de-ooze, never a positive extrusion at the print position - after a filament change the strip already settled the pressure), then Z slowly, re-applies the current '
     'feature type, re-applies the L1 speed brake while layer 1 runs (not in AS SLICED - the file rules 1:1 there)',
     'CANCEL_PRINT (2x): 1st press arms, 2nd within 60 s: lift, park, heaters off, stats — override switches stay as set',
     'after EVERY end: _PRINT_CLEANUP resets per-print state (live tuning to 100 percent, layer tracking, planned '
     'pauses) — pre-print settings, material and mesh deliberately KEPT'),
  H2('6.4 Parking &amp; safe movement'),
  CENT(d_park()),CAP("Park anatomy — lift, farthest corner, anti-ooze, slow resume"),
  *B('lift +5 mm capped below Z max; XY to the corner FARTHEST from the objects; anti-ooze retract -3 mm only if >=170 C',
     'every move checks homed_axes — unhomed axes never move; PAUSE, M600, M0/M1 inherit the same guard',
     'Z high-water re-anchored at PAUSE and every object start — parking can never fake an object change',
     'every start path homes first (G28); babystepping is runtime-only, the saved offset never changes'),
  H2('6.5 Skipping objects &amp; ending early'),
  P("<b>Skip a single object</b> (multi-object prints): Live Tuning > Objects — SKIP_OBJECT NAME=name (2x "
    "confirm), SKIP_CURRENT_OBJECT for the one printing now, SHOW_OBJECTS lists all. Works for sliced "
    "multi-object files AND generated files (labels, ranges, towers — every generated part is an exclude object). "
    "KAMP mesh and smart parking know the remaining objects."),
  P("<b>End normally at a planned layer:</b> Stop@ N — when layer N begins, the print ends like a FINISHED print "
    "(park, stats, fanfare, cooldown). With the range generator this covers printing only part of it in both "
    "directions: up to N from the file start, or a standalone section From-To."))


chapter('7','Filament: load / unload / change / runout / cold pull',
  CENT(d_runout()),CAP('Runout: alarm → pause at the next boundary → load → RESUME purges'),
  *B('temperatures always right: print temp kept during prints; idle heats to ≥ 200 °C (or preset)',
     'load_length 60 mm (LCD 20-150) feeds LOAD_FILAMENT · unload_length 90 mm (LCD 40-150) feeds unload AND change',
     'PURGE_MORE purges another 15 mm during a change (until the old color is gone)',
     '<b>R92 color-change purge:</b> the flush lands as a FLAT 0.3 mm strip beside the objects (front edge, '
     'probe-safe window) - never a blob at the park corner where the micro probe would catch it while meshing',
     'repeat runout events while armed are ignored (no spam)',
     '<b>BTT SFS V2.0:</b> switch part = filament end (planned pause at the boundary); encoder part = clog '
     'takes the SECTION name (the BTT switch_sensor section). '
     'Pause/resume/cancel switch the encoder too (guarded)',
     '<b>Cold pull</b> (Maintenance &gt; Filament): Heat-to (PLA ~240) / Pull-at (PLA ~100, PETG/ABS 120-140) → '
     '"1) Prep + PULL" heats, extrudes 25 mm, fan-cools → ALARM → pull in ONE firm motion → "2) Finish" verifies. Idle only.',
     '<b>Retraction test:</b> retract/unretract pairs at temperature to compare stringing live'))


chapter('8','Temperature system L1/L2',
  *B('<b>Two temperatures per heater:</b> Layer 1 (L1) and from-layer-2 (L2). '
     '<b>One priority ladder for BOTH: your override (ON) &gt; file value &gt; material preset.</b>',
     'L1: the start paths heat to your armed L1 override, else the file&#39;s first-layer value, else the material preset (L1 rules ON)',
     'L2: at the layer-2 boundary the system switches to your armed L2 override, else the file&#39;s own layer-2 value '
     '(its M104/M140 or the file info), else the material preset — in BOTH start modes, marked (LAYER_MARK) and '
     'unmarked (Z tracker) files alike; generated + range files (no own M104/M140) switch through the preset too '
     '— the bed no longer stays at its layer-1 value (field fix .121)',
     'interceptors BY LAYER — AS LEGACY: layer 1 → L1 value, layer ≥ 2 → your armed override rewrites the '
     'command, else the file&#39;s value passes unchanged · AS SLICED: layer 1 → first-layer rule (material preset, '
     'your armed override wins), layer ≥ 2 → truly 1:1 except your armed L2 override '
     '(&quot;M104: 215C -&gt; YOUR L2 override -&gt; 240C (AS SLICED, layer 2)&quot;); every write idempotent '
     '(target moves &gt; 0.5 °C) and logged once',
     'layer 2 = L2 — switched by LAYER_MARK (marked files) or the Z tracker (legacy / AS LEGACY), identical values; '
     'the held layer-1 fan returns at the boundary (M106 S&lt;file value&gt;) and your material fan scale re-applies',
     'sequential: every object restarts with L1',
     'LIVE temperature setters pin a changed target for the active job, also in AS SLICED. RELEASE_LIVE_TEMP FIELD=HOTEND|BED|ALL releases priority without changing the target; saved overrides remain.',
     'M104/M109/M140/M190 S0 always turn off and clear the corresponding pin. Automatic layer/object changes do not reheat a heater with target zero; direct external heater commands are not intercepted.',
     'idle filament handling heats to ≥ 200 °C (or the preset value)'),
  H2('Temperature safety'),P('heaters off at print end + on shutdown/cancel paths; pauses keep targets ON purpose; '
    'hotend fan cools down (cooldown_fan_time, default 30 s); after errors: check the console, then TURN_OFF_HEATERS.'))


chapter('9','Speed, acceleration &amp; machine limits',
  H2('First-layer speed (default 75%, 0 = off)'),
  *B('global M220 brake during layer 1 — set at the start, re-applied after EVERY resume (Klipper restores the '
     'speed factor from pause time — that back door is now closed) and at every object change',
     'the file\'s own M220 commands are capped to the limit while layer 1 runs',
     'AS SLICED: not applied','restored at layer 2 (marker or Z-tracked, whichever counts)'),
  H2('Global = the ONE overall regulator '),
  *B('Global Speed % (LCD, L1 brake, file M220) scales EVERY speed in relation — stored CLEAN as g_speed_clean, '
     'never multiplied by anything else',
     'per-feature values sit ON TOP of the clean global: Feature speed = % × global (global 80 + wall 80 = 64 for '
     'wall segments; the next feature is back at 80 — no decay). Example: feature base 60 mm/s at 200% = 120; '
     'global 150% = 180 mm/s — the feature percentage itself never moves',
     'FLOW — same shape (R92.1): the global flow is the ONE regulator; a feature flow % always REFERS to it: '
     'global 98% × feature 110% = 107.8% effective (it used to REPLACE the global — fixed)',
     'ACCEL — feature values are HARD LIMITS; the global accel never overrides them (it rules travel + features '
     'without their own). ON TOP: one global percent scaler (Feat x% / SET_GLOBAL_ACCEL_PERCENT) scales ALL '
     'feature limits in the same ratio — Live Tuning > Acc per feat shows the current value live (Eff: 1500mm/s2)',
     'BOTH SET (field rule): every global speed change re-applies the running feature ON THE SPOT — global 100 -> 150 '
     'with wall at 200% moves the wall from 200 to 300%, not back to 150. And a feature with its own accel KEEPS it; '
     'the global accel rules everything that prints without one',
     'WHY: features talk to Klipper directly via the BASE commands M99220/M99221/M99204 — a feature '
     'factor never multiplies onto an already-scaled one, the global value is never touched',
     '16 features + the file\'s own C1..C9 custom slots (.136l): outer/inner wall, overhang wall, sparse/solid '
     'infill, top/bottom surface, bridge, internal bridge, gap fill, support, ironing (+flow), skirt, brim, '
     'prime tower, custom code — own ON switch each (Pre-Print > Features); Live Tuning shows the CURRENTLY '
     'printing feature as Cur:/CurOv:/CurAcc: and has ALL of them as Live Tuning > Features (edits re-apply '
     'on the spot)',
     'ORIGINALS & OFF : post-processor v4 MEASURES the real speed (most frequent F per feature segment) and '
     'accel (M204 in effect) straight from the g-code — shown everywhere (File: rows) and used as the reset target: '
     'switching a feature OFF restores speed 100% / the file\'s accel / the slicer ironing flow. Only features the '
     'file really contains are editable (TYPES= guard; unprocessed files stay fully editable)',
     'SET_GLOBAL_SPEED is never capped; without overrides the file rules 1:1'),
  P('Live Tuning keeps the familiar adjustment rows first. Optional Live overrides or Temp overrides '
    'submenus contain release actions. Releasing does not reset a value: it removes live priority, so a '
    'later applicable file or profile command can take control. What is this? shows an LCD hint and '
    'an explanation in the console. Acccap options contains the separate acceleration-cap release.'),
  H2('Machine limits (Klipper toolhead limits)'),
  TBL(['Parameter','Override (Pre-Print &gt; Velocity)','Live command (Live &gt; Velocity)','Klipper setting'],[
   ['Acceleration cap','Acccap (independent limit)','SET_LIVE_ACCEL','max_accel shows effective value'],
   ['Max velocity','Velcap (live)','SET_LIVE_VELOCITY','max_velocity'],
   ['Minimum cruise ratio','MCR (live)','SET_LIVE_MINIMUM_CRUISE_RATIO','minimum_cruise_ratio (replaced accel_to_decel/a2d)'],
   ['Square corner velocity','Corner (live)','SET_LIVE_SQUARE_CORNER','square_corner_velocity'],
  ],[36*mm,40*mm,52*mm,34*mm]),
  P('Velocity, MCR and corner are shared live with Mainsail and are not overwritten at print start. '
    'A loaded profile restores its captured machine settings; later changes win. Old profiles keep the '
    'separate print acceleration base. Acccap limits file, feature and base candidates, while max_accel '
    'shows the actual value. The cap survives normal start/end/cancel but is volatile across restart; save '
    'a profile to restore it. Calibration and meshing may temporarily change native settings. Internal '
    'BASE commands can bypass the cap; it is not a hardware safety limit.'))


chapter('10','Calibration — the ladder to good prints',
  CENT(d_calib_ladder()),CAP("Calibration dependencies: baseline heater stability and later material-specific retuning are separate"),
  P("Verify mechanical prerequisites first; choose material temperature before flow and PA. "
    "This diagram is a dependency guide, not a universal once-only order. Recheck PID stability after significant temperature/fan changes."),
  H2('Shared SD calibration temperature safety'),
  P('Flow/Smooth/PA/Retract/Temp/Iron freeze their heater targets. M104/M109/M140/M190 cannot '
    'replace them; S0 cancels the entire calibration. Live temperature fields do not write overrides, '
    'including pause. Positive extrusion requires heater targets within 0.5C of the frozen values, '
    'hotend actual within 3C, and can_extrude=true. Nonfinite status fails closed. Z/fan and Temp '
    'cooling gates remain usable. Normal/legacy prints with inactive SD state are unchanged. '
    'Setup: docs-notes/CALIBRATION-HEAT-26.78.md. No hardware acceptance.'),
  H2('All LCD Z keys share the SD phase and failure gate'),
  P('The four legacy BABYSTEP keys route through FLOW_SD_Z during active SD calibration or either failure latch. '
    'Valid print/pause phase, homed Z, max 0.05mm step and max 0.5mm absolute resulting offset are required; '
    'accepted moves use 2mm/s. The +/-0.04mm keys work; +/-0.12mm is rejected, not split or reduced. '
    'Use Kalib SD +/-0.025mm for finer control. No legacy Z bypass during initial heat, homing, mesh or failed '
    'cancel/restore. Existing Temp inter-block heat/cool pause exception stays. NaN/Inf invalid, feedback on '
    'rejection. Normal Z keys/fan unchanged. docs-notes/CALIBRATION-Z-26.82.md. No physical acceptance.'),
  H2('26.107: Source packs, real bundles and resumable production'),
  P('56 of61 frozen BOMs available, not56 finished print sets. Three bundles expand their actual '
    'child-set inventories; five inventories remain missing. Supplemental LDraw CC-BY source pack '
    'is pinned and SHA-checked: python3 tools/r2_practical.py setup --sources, explicit host setup only. '
    'New plates contain at most eight copies. Complete older jobs are reused only after BOM, '
    'numbered-copy, full profile and G-code hash verification. Exact-input private slice cache '
    'retains completed work without publishing a partial set. No autostart or physical fit approval. '
    'PRACTICAL-PRINTING-26.107.md.'),
  H2('26.106: Practical production from supplied STL and minifigure'),
  P('Actual CuraEngine slicing with detachable PLA supports now complements the strict original path. '
    'The supplied32607/93061 STL are used at source scale; no hole offsets or intentional hole filling. '
    'Small details may disappear and decoration becomes body color. Setup: python3 tools/r2_practical.py setup; '
    'then import-minifig with the supplied ZIP. LCD: Praxis-GCode 2x or Minifig aus ZIP. '
    'Minifig LP family: nine pieces including two hands, CC-BY-NC-SA4.0, noncommercial. '
    'Complete Micro Orchid6569161-1 BOM generated:39 pieces on seven color plates. '
    'Other set production continues, not all61 sets complete. No auto-start or physical fit approval. '
    'Remove supports from holes and joints before trial assembly. PRACTICAL-PRINTING-26.106.md.'),
  P('Bricks catalogue: with a valid empty basket, Leerauftrag 2x explicitly creates a file with no parts. Confirm twice. Creation does not start a print; a later manual start can heat, home, move and purge. Missing or invalid baskets are not consent.'),
  H2('26.105: Nozzle-aware Bricks/Blocks and actual LCD guidance'),
  P('Configured 0.2/0.4/0.6 mm nozzles now drive the direct-print width; 0.2 defaults '
    'to 0.12 mm layers when no saved layer exists. Blocks bands end at exact Z, walls '
    'are inset and toolchains receive the actual nozzle. LCD rows show configured '
    'nozzle and recommend 0.2 for fine parts, without faking a physical swap. '
    'STL/ZIP uploads recognized despite PNG suffix, no automatic original replacement. '
    'Botanicals: one generated complete set package out of 61 catalogue entries; '
    '20 known inventories use 32607/93061, 13 inventories missing. No new Orchid '
    'or minifig print/assembly acceptance. PARTS-NOZZLE-DISPLAY-26.105.md.'),
  H2('26.104: Profile Save/Delete/Restore guard and fine-part nozzle guidance'),
  P('15 further profile writer/arm/queue entries reject active SD, abort/cleanup and native '
    'calibration prefixes before BEGIN. No state/write/success after refusal; old unlocked bodies '
    'unchanged. Numeric profile validation/global M01 remain open. For fine Bricks/Botanicals '
    'details a physical 0.2 mm nozzle is recommended as a calibrated option, not fit acceptance. '
    'Use newly generated files: never relabel historical 0.3 mm Lily archives. Blocks direct '
    'print is not yet qualified for 0.2 mm. Forma/Sculta researched, not integrated. '
    'docs-notes/PROFILE-WRITERS-26.104.md and PARTS-NOZZLE-BLOCKS-26.104.md.'),
  H2('26.103: Profile loads cannot overwrite frozen SD calibration preferences'),
  P('Default, Depot, file, auto-load and optimized profile entries plus shared _PROFILE_APPLY '
    'reject active/abort/cleanup and native printing/paused calibration prefixes before BEGIN. '
    'No Force/Confirm bypass, saves, RAM/arm/timer/prompt changes or success feedback after refusal. '
    'Outside the guard the complete prior command plans remain unchanged. Preferences only, '
    'all16 .96 LIVE retract pin masks preserved. Partial writes are not transactions; other '
    'profile writers and global M01 remain open. docs-notes/PROFILE-LOAD-26.103.md.'),
  H2('26.102: Iron SD absolute report with declared context'),
  P('IRON_SD_RESULT CARD=n reports frozen absolute test flow and speed only after complete success, '
    'matching declared material/hardware/preferences and RAM completion witness. Old data, restart, '
    'manual effective fan or per-card PA/Smooth/Flow changes: measure again. No automatic relative '
    'feature conversion, no settings writes/heaters/motion/native retraction changes. .96 pins remain. '
    'Legacy stripe strategy unchanged, not physical ironing acceptance. Global M01 remains open. '
    'docs-notes/IRON-CONTEXT-26.102.md.'),
  H2('26.101: Temp SD result context and RAM completion witness'),
  P('TEMP_SD_RESULT BLOCK=n only after complete success with matching declared material, physical '
    'configuration including thermal limits, preferences and RAM completion witness. Restart, old data, '
    'manual effective SD fan changes or different PA/Smooth/Flow at block boundaries: measure again. '
    'Planned L1 fan transition stays valid; cooldown and sweep edits do not recalculate the result. '
    'Only two saved hotend preferences change, no heaters/motion/native retraction and no global Best '
    'tail after partial failure. Writes are not transactional. .96 LIVE pins and .97-.100 remain; '
    'Iron context bounded since .102; global M01/physical acceptance stay open. docs-notes/TEMP-CONTEXT-26.101.md.'),
  H2('26.100: manual wall-flow calculation context, not SD provenance'),
  P('FLOW_CAL MEASURE=0.5 TARGET=0.4 BASE=100 freezes the declared calculation context. '
    'BASE must be the flow actually printed, explicitly supplied for different SD Flow settings. '
    'Omitting BASE keeps the legacy stored override ON / otherwise 100 assumption, not a measurement. '
    'FLOW_CAL_APPLY only while idle and with matching material, hardware, preferences and RAM calculation witness. '
    'Old or restart-stale data: intentionally calculate again. No claimed SD completion witness or physical origin. '
    'Only saved flow preference changes; no native M221, heat, motion or release of .96 LIVE retraction pins. '
    'Temp/Iron and global M01 remain open. Details: docs-notes/FLOW-CONTEXT-26.100.md.'),
  H2('Motion and flow live controls are frozen during SD calibration'),
  P('The ten global/live Speed, Accel, feature-accel-percent, Flow, velocity cap, minimum cruise ratio, '
    'square corner and historical Infill speed/accel setters reject changes before native limits or '
    'live/saved preference writes when calibration is active or either failure latch is set. '
    'Combined VELOCITY/PERCENT calls use the same guard. LCD rows call these setters. Normal '
    'non-calibration prints keep existing behaviour; controls return after successful finish/cancel. '
    'Calibration Z/fan remain available in valid print/pause. For different test values end the job '
    'properly, configure and generate a fresh confirmed SD file. Not a global console/pre-print override lock; '
    'never force native aliases. docs-notes/CALIBRATION-MOTION-26.81.md.'),
  H2('SD cleanup must finish before releasing controls'),
  P('Calibration stays active and cleanup_pending during motionless restore. If G-code state, PA/Smooth, '
    'motion limits or CLEAR_PAUSE fail, Wiederherstellung remains latched. No Resume/M24, live heat/PA/Smooth, '
    'Z or file-helper bypass, even with partially cleared active. The state watcher does not automatically retry '
    'failed cleanup. Fix the cause, then retry Cancel: native cancel and the entire saved restore must succeed. '
    'Recovery is cancelled, never retroactive measurement success. Do not reset latch variables or force '
    'native aliases. Software return is no physical MCU ACK. docs-notes/CALIBRATION-CLEANUP-26.80.md.'),
  H2('Shared SD calibration stop failures'),
  P('Heaters off and stop latch BEFORE native cancel. If CANCEL_PRINT_BASE raises, Stopp angefordert '
    'remains latched; no shared resume/reheat/motion/success. Resume/M24 cannot clear the latch. '
    'M24 also respects unfinished calibration heat gates. Only normal cancel return permits '
    'motionless cleanup: software confirmation, not a physical MCU stop ACK. Check the cause '
    'before retrying Cancel; never force native aliases or reset latch variables by hand. '
    'Normal non-calibration handling unchanged. docs-notes/CALIBRATION-STOP-26.79.md. No hardware certificate.'),
  H2('26.39 calibration repair - important limits'),
  P('Several legacy direct calibration macros are NOT Virtual-SD print jobs. Reliable live cancellation, '
    'babystepping and fan control remain open for those paths. Do not equate visible menu/status with '
    'effective in-print control. C39-09..12 require a separate streaming/start/adhesion redesign.'),
  P('First verify mechanics/sensors. Baseline PID stabilizes heaters; choose material temperature, '
    'then flow, PA/smooth, retraction and bridge/cooling. Recheck stability/PID after significant '
    'target/fan changes. PID target editing now only stores values; start separately. Shared calibration '
    'profile explicitly copies existing tool fields without starting heat or replacing test sweeps.'),
  P('Screw feedback uses distinct short clock/direction rows, bounded safe-lift nozzle positioning '
    'and probe offsets. Both mesh menus share manual/material temperature and travel settings; wait '
    'for cooling as well as heating. Resonance/5-shaper diagrams remain visible without a sensor, '
    'but sensor measurement/apply still require the corresponding Klipper components.'),
  P('Bridge towers are rotated 45 degrees into span direction, so edge strands anchor. Each tower '
    'has at least 2mm brim, layer 1 15mm/s vs normal 40mm/s or faster. This does not yet certify all '
    'other calibration first layers. Belt air motion is diagnostic only, not tension calibration.'),
  H2('Belt frequency estimate - motionless LCD calculator (.83)'),
  P('Maintenance > Riemen / Diagnose > Spannung aus Hz: enter known free span in mm, belt mass in g/m '
    'including actual width, optional manufacturer target in N and three externally measured fundamental '
    'frequencies in Hz. Calculate separately. LCD shows median, relative range and T~ from mu*(2L*f)^2 in SI; '
    'with a known target also fSoll~/delta. Ideal-string approximation, not a sensor, pass grade or automatic '
    'correction. No universal mass, tension or deflection value. Only measure/adjust on a stopped cooled '
    'machine per manufacturer procedure. Values are RAM-only; geometry/F1 or any edit after a result '
    'starts fresh samples, so set geometry/target before F1/F2/F3. Unknown/invalid data cannot yield a result. '
    'Old air rectangle/scale diagnostics unchanged. Real meter/manufacturer validation remains open. '
    'docs-notes/BELT-TENSION-26.83.md.'),
  H2('10.1 PID tuning (Maintenance > PID Tuning)'),
  P("First — everything temperature-dependent needs stable heaters. Hotend at print temp WITH the part fan "
    "percent it will actually run (own submenu), then bed. TUNE_PID HEATER=extruder TARGET=215 FAN=100 / TUNE_PID HEATER=heater_bed TARGET=60."),
  H2('10.2 Leveling (Maintenance > Leveling)'),
  P("Probe Z offset: TESTZ then ACCEPT. Check the Klipper response, then System &gt; Save config? arm &gt; SAVE+RESTART to store all pending values. No automatic save. Do not power off during restart. Screw LCD has separate name, clock (full turns:minutes), direction and nozzle position rows. Legacy context: "
    "console report. This is what makes layer 1 look right — before any material calibration."),
  H2('10.3 Bed mesh (Maintenance > Bed Mesh)'),
  P("A fresh adaptive mesh runs at EVERY print start (at bed temp, over the real objects — details in ch. 11). "
    "Here: profiles, adaptive, travel cap, Level old files."),
  H2('10.4 Extruder steps (Maintenance > Extruder Cal.)'),
  P("Mark 120 mm, extrude 100, enter the rest — the calculator sets the rotation distance. Before flow and PA: "
    "both assume the extruder moves exactly what it is told."),
  H2('10.5 Input shaper (Maintenance > Resonanz / Shaper)'),
  P("The motion foundation. Calibrate X / Y / X+Y (frequency range and max smoothing editable), then close the "
    "loop as easily as PA calibration: <b>Diagram (print)</b> or <b>(plot)</b> builds a plate per axis with the "
    "PSD curve, all 5 shaper response curves and the SHAPER TABLE (recommended shaper boxed, marked OK) — read "
    "the table on the paper, <b>Apply result > X/Y > shaper</b> (the stored frequency is applied and saved as "
    "boot override — printer.cfg untouched). <b>No accelerometer? Use Manual</b> (a submenu of Vibration "
    "Cal.): the status row says what Klipper runs now and what the override holds; per axis pick "
    "<b>Override ON/off</b>, <b>Shaper</b> (ZV / MZV / EI / 2HUMP_EI / 3HUMP_EI, or <i>printer.cfg</i> to take the "
    "file's type, frequency and damping back) and <b>Freq</b> (5–200 Hz in 0.5 steps). Each pick applies live "
    "and survives every restart. Console: SHAPER_RESULT, SHAPER_RESULT AXIS=X TYPE=MZV, TYPE=EI FREQ=58; "
    "SHAPER_MANUAL AXIS=X TYPE=MZV FREQ=52 = the same from the console, TYPE=CONFIG = back to printer.cfg. "
    "Recalibrate after mechanical changes; the status line shows the active shapers."),
  H2('10.6 Temperature tower (Maintenance > Temp Tower)'),
  P("Per material, FIRST. Band control on a sliced tower (Start/End/Step/Band, Plan = calculate, works with "
    "marked AND legacy files), separately from the standalone SD tower: SD erstellen twice then SD Start twice, "
    "frozen global FIFO, no autostart. Contacting 2mm brim, L1 half speed/fan off, fresh mesh. "
    "Each block waits for heating AND cooling within 2C at Z+2 with balanced retract. "
    "Pause/resume/cancel/Z/fan under Kalib SD Steuerung; Best uses completed TEMP_SD_RESULT BLOCK=n, "
    "not edited start/step fields. Legacy XY/E/decimal feeds preserved; actual block height int(BLOCK/LAYER)*LAYER. "
    "Frozen temperature live controls; S0 aborts. Retract completion now checks real nested PrintStats info.current_layer. Setup: docs-notes/TEMP-SD-26.76.md. No physical approval."),
  H2('10.7 Pressure advance (Maintenance > PA Cal.)'),
  P("PA SD: choose LINES or ANGLE, then SD erstellen (2x) and separately SD Start (2x). "
    "The global FIFO freezes all measurement and hardware values without heating or moving. "
    "At least one solid base layer, a 2mm contacting brim and L1 at half the slowest measuring feed. "
    "Fresh mesh, actual SD pause/resume/cancel, Z and fan in Kalib SD Steuerung. "
    "Measuring XY/E/feed stay unchanged. Unfitting ranges fail instead of silently losing lines. "
    "Best line uses PA_SD_RESULT from the completed snapshot. BASE=0 is rejected for SD. "
    "The old CALIBRATE_PA console macro is legacy, not an interactive SD job. "
    "Update macros and watcher and configure _FLOW_SD_ERROR first. No hardware approval. "
    "Details: docs-notes/PA-SD-26.74.md. Smooth has its own separately confirmed SD path."),
  H2('10.8 Flow (Maintenance > Flow Cal.)'),
  P("Print cube GENERATES the single-wall cube — SIZE/HEIGHT/LAYER/FLOW percent (FLOW percent baked into E, "
    "independent of the flow override), mesh + prime + your motion values included. Measure the wall, Wall: "
    "value GO = suggested flow percent, Apply flow (override ON)."),
  H2('10.9 Retraction (Maintenance > Retract Tower)'),
  P("GENERATED two-mast tower, the retract length rises block by block with slicer-style G1 E- retracts. Params: "
    "START/STEP/BLOCK/BLOCKS/DIST/TOWER/RETRACT_SPEED/LAYER/SPEED/TRAVEL_SPEED + temps. "
    "Since .75: SD erstellen twice, then separately SD Start twice. Frozen shared FIFO, no autostart, "
    "two contacting 2mm brims, L1 half feed, fresh mesh. Pause/resume/cancel/Z/fan under Kalib SD Steuerung. "
    "Best uses completed RETRACT_SD_RESULT BLOCK=n, never edited fields. Manual retract sequence and "
    "legacy XY/E/decimal feeds preserved; actual block height int(BLOCK/LAYER)*LAYER. No extra base layer. "
    "Heaters off and motion/PA/smooth restored. Setup: docs-notes/RETRACT-SD-26.75.md. No hardware approval."),
  H2('10.10 Bridging (Maintenance > Bridging)'),
  P("GENERATED test: LEN (default 160 mm) + a SHORT span at 10–50 percent of it hanging clearly BELOW the long "
    "bridge on its own lower tower — inspect both sags from the side. Every parameter live: Live Tuning > "
    "Features > BRIDGE (speed percent), fan, flow. Every tower and bridge is an exclude object. "
    "Each request freezes machine, material and bridge settings in the durable queue. Wait for saved confirmation; "
    "after restart it resumes and publishes the result and path preview in Towers. Zero fan remains zero. "
    "Heights are aligned to layers and adjusted for at least 10 mm planned separation; actual sag can still touch."),
  H2('10.11 Ironing card (Maintenance > Ironing Cal.)'),
  P("SD erstellen twice, then separately SD Start twice. Frozen shared FIFO, no autostart. "
    "CARDS 1–6, dense bases printed layer-major, contacting 2mm brim, L1 half base feed, fresh mesh. "
    "Legacy measuring stripe, NOT full-card ironing. Each card = frozen flow/absolute mm/s pair. "
    "Best uses completed IRON_SD_RESULT CARD=n: report only, no overrides. Later edited fields do not "
    "alter the result. Legacy console remains separate. docs-notes/IRON-SD-26.77.md. No physical approval."),
  H2('10.12 The per-material recipe'),
  P("1) temperature tower, 2) flow, 3) pressure advance, 4) PA smooth time, 5) retraction, 6) bridging, "
    "7) ironing card, <b>Save as preset</b> (a preset stores pa_smooth + unretract speed too). Print a small "
    "model of the material real use case between steps — the generators make that cheap."))


chapter('11','Bed mesh &amp; KAMP',
  CENT(d_mesh()),CAP('Dispatch: KAMP → native adaptive → full bed — always saved as profile r2'),
  *B('one profile r2 for everything; adaptive when the file has labeled objects (margin 5)',
     'Mesh mode (tri-state): ON (default) = fresh mesh at every start, at bed temperature · AUTO = keep whatever is loaded (calibrate only if none) · OFF = no meshing at all — the loaded mesh simply stays',
     '"Level old files" ON (default): legacy files also get mesh + purge at their start (OFF = only home + purge)',
     'Unload mesh: clear + re-level next time (nothing deleted) · Save as 60C: name = bed temperature',
     'Load…/Delete… (2×): live profile list · "Save after print" ON = auto SAVE_CONFIG after the print',
     'KAMP toggles (Maintenance &gt; KAMP): mesh · purge LINE/VORON · smart park — politely say "not installed" otherwise',
     '<b>Adaptive BEFORE the print :</b> the start flow holds the file at position 0 — its object definitions have not run yet, so the watcher replays them at selection: KAMP meshes the real object area, not the full bed',
     '<b>Travel cap :</b> mesh moves are capped (default 120 mm/s, Pre-Print &gt; Bed Mesh &gt; Travel cap) and the limit is restored afterwards — the mesh phase used to be the fastest continuous motion of the whole print (Timer-too-close hardening)',
     '<b>Host check :</b> System &gt; Host check shows undervoltage/throttle flags, CPU temp, load, RAM, disk'))


chapter('12','Purge / prime line',
  CENT(d_prime()),CAP('Only X — starts right, drawn toward x=0; nozzle AND probe stay on the bed'),
  *B('<b>Nozzle wipe first (since then):</b> every purge chain heats (180C if cold) + zigzag-wipes the pad '
     'X0-13/Y0-13 at max Z4, then parks HIGH before the line/logo is drawn',
     '<b>1) Flush 6 mm</b> (E F150) after a 3 s heat soak — refills the molten pocket, presses debris out',
     '<b>2) Fat line</b> up to 110 mm, 1.2 mm wide (E from layer height) at F1200 — visible, wipes the nozzle',
     '<b>3) De-ooze handover</b> (field log): retract −3.5 mm + slow push-back +3.0 mm = net −0.5 mm held back — nothing drips on the way to the part, the file\'s first extrusion fills the rest invisibly',
     'part fan OFF after every purge — a cool-down fan from the PREVIOUS print (100% for 30 s) can no longer bleed into the new first layer',
     'placement : LONGEST option wins — front strip 10 mm below the objects, left or right of them,',
     'never over them (field log: 56 mm beside vs 110 mm in front)',
     'runs in EVERY start path — marked files, legacy prep (Old files ON), legacy home (OFF), AS LEGACY',
     'KAMP purge (LINE/VORON) replaces it when installed + enabled — but the LINE purge is NOT probe-offset aware: '
     'skipped automatically with a side offset &gt; 10 mm (our probe-safe line runs instead)',
     'edit spots: 08 _PRIME_LINE (flush, width, length, margin) + _PROBE_STOW (dock hook)'),
  P('<b>Probe-safe geometry (since then, after a field crash):</b> the line runs along X, STARTS at the RIGHT end and '
    'is drawn toward x=0; Y only ever increases. The [probe] x_offset/y_offset is respected — nozzle AND probe stay '
    'inside the bed with a 5 mm margin, so a side-mounted probe can no longer slam into the bed frame at the line '
    'start. _PROBE_STOW runs before every purge: BLTouch/CR-Touch need nothing (Klipper stows the pin itself), '
    'Klicky/Euclid users simply uncomment their DOCK_PROBE in that hook.'))


chapter('13','Maintenance &amp; care',
  P("The care side of the Maintenance menu — after the calibration ladder follow the care entries."),
  *B('<b>Clean Nozzle</b> — heats to 180 C, zigzag wipe on the silicone pad, parks high. Runs in every purge '
     'chain automatically',
     '<b>Filament</b> — load/unload/change + <b>cold pull</b>: heat, advance fresh filament, cool below the '
     'softening point, pull — the classic fix for partial clogs and stringing after a material change',
     '<b>Z Gantry Sync</b> — re-syncs both Z motors to a common zero; after mechanical work or a visibly tilted gantry',
     '<b>KAMP</b> — mesh/purge/smart-park settings (ch. 11)',
     '<b>Tests</b> — sound demo, self test, status: verify actuators without heating anything'),
  H2('Regular checks (recommended rhythm)'),
  TBL(['When','What'],[
   ['every print','glance at layer 1 — the purge line + first perimeter tell the whole story'],
   ['weekly / ~1 kg filament','clean the nozzle, cold pull if stringing increases, check the bed for residue'],
   ['monthly','belt tension (ping test), V-roller play, PTFE tube seat at the hotend, gantry screws'],
   ['after mechanical changes','re-run the ladder from step 5 (shaper) — steps 1–2 if hotend/bed moved'],
   ['after a heater/fan change','PID tuning again'],
  ],[46*mm,114*mm]))


chapter('14','LCD menu reference',
  CENT(d_menu()),CAP('Seven top groups in LCD order — Start Print? (waiting), Live Tuning (printing), then Pre-Print, Quick Macros, Tools (the part generators: Cable ties · Angles+Flat · Lithophane · ColorPic · Gaskets · Frames · Labels · Bricks (source catalogue, sets, Botanicals), RC Modellbau · Plotter · String art), Maintenance, System. Klipper\'s stock menus OctoPrint / Temperature / Setup are HIDDEN — everything lives in the R2 menus; SD Card (Klipper\'s own flat list — eligible subfolder files may be exposed as bounded root links; stock Start/Resume/Pause/Cancel, plus the Optimized and Generated submenus), Control and Tune stay. The menu order inside: Pre-Print = File info, Fixes, Tools (Offset/Texture/Range/Scale X/Y/Cake cut/Plotter), Temps, Motion, Features, utilities, Profiles last; Live Tuning = Temps & Fan first, then the four quick lists (Spd / Acc / PA / Flow per feature) directly under it, Motion, Sources/File, Exclude/Pause last — the separate Live > Features submenu no longer exists, its regulators are those four lists. The old continuous full-tree browser stays parked. SD Card > Dateien Ordner loads one folder page on demand, with eight entries per page and explicit file selection. It reaches nested plates without relying on root links; it does not delete files.'),
  P('Every line fits the 16 characters of the 12864 display — the value you edit is always visible '
    '(test-enforced). Pattern: first line = ON/OFF toggle (value stays stored), then the values.'),
  P('Dateien Ordner: choose Start / Aktualisieren, open a folder and use the next or previous page. At every level directories come first, followed by files sorted by name (case-insensitive), eight entries per page, not by modification time. Page loading never selects a file and does not run a continuous watcher. Safe ASCII names and lowercase .gcode/.gco/.g files are shown; hidden entries, symbolic links and OBJ/STL exports are omitted. Paths are limited to 512 characters and folders to 100,000 entries. Folder contents can change between pages. Offline tested; physical LCD test pending.'),
  H2('Links in the gcodes root - what they are'),
  P("Eligible subfolder files can be shown by a <b>symbolic link</b> in the gcodes root. "
    "A link is not a copy: deleting it does not delete the source. At most 200 managed links "
    "and three folder levels are scanned, with further limits in generator lists. "
    "Collisions get stable alternate names, while real root files win. An incomplete scan "
    "or filesystem error can leave files unlisted; check the watcher log and Mainsail. "
    "Only links recorded in the ownership manifest with the unchanged target are removed "
    "when stale after a complete scan. User and older unmarked links are left alone. "
    "Do not remove the hidden manifest or lock while the watcher runs. A crash before "
    "saving the manifest can leave an unmarked link. These rules have offline tests, "
    "not validation on the installed printer firmware."),
  H2('Sending evidence: the Log pack'),
  P("When something fails, one file is all that is needed: <b>System &gt; Diagnostics &gt; Log pack</b> "
    "(or on SSH: <i>python3 tools/r2_collect.py</i>). It lands in "
    "gcodes/crash_archive as <b>R2-DOCTOR-&lt;date&gt;.txt.gcode</b> <i>and</i> as .txt - the .gcode tail "
    "is there because Mainsail only lists files it considers printable (that is why the old mcu-*.log "
    "snapshots were in that folder but invisible). Download it in Mainsail under Dateien &rarr; "
    "crash_archive and send that one file. Inside: build stamps, host health, the three services with "
    "their journals, the watcher state, variables.cfg, printer.cfg, an incident digest cut out of "
    "klippy.log (shutdowns, probe failures, the worst Reactor stalls <b>with their stacks</b>, MCU "
    "statistics), the last 3 MB of the log and the newest MCU snapshot. Read-only, no sudo, idle-gated; "
    "the post-processor skips R2-DOCTOR-* names. Do not select the log-pack G-code for printing."),
  H2('One post-processor and its legacy entry point'),
  P("The sole implementation is <b>tools/r2_postproc.py</b>, which the service starts. "
    "<b>tools/r2_postproc_next.py</b> is a compatibility entry point that executes the "
    "same implementation and requires the canonical file beside it. It is not a separate "
    "engine or fallback. Old pp_engine values and --engine options cannot select another "
    "engine. The LCD row reports status and build, not a switch. Updates and rollbacks "
    "require a complete matching package and the normal service restart."),
  TBL(['Live Tuning (during print)','Contents'],[
   ['Z +0.04 / +0.12 / −0.04 / −0.12','babystepping right at the top'],
   ['Hot / Bed / Fan / Zoff','cockpit: temperatures, fan %, Z-offset display — one click deep. The fan row is the LIVE dial: your absolute % beats hold, scale, clamp AND the layer-1 rule; How? prints the chain'],
   ['Spd per feat','head row == SPEED == + Glob % (THE overall regulator) + FeatOn (the running feature) + Src + Now + all 16 feature % rows (TRV = travels)'],
   ['Acc per feat','head row == ACCEL == + global mm/s² + Feat x % + effective accel + Now + all 16 feature accel rows'],
   ['PA / Flw per feat','head row == PA == / == FLOW == + Glob PA / Glob flow % + all 16 feature rows each'],
   ['Features','16 submenus = Pre-Print > Features LIVE: edits re-apply immediately when that feature prints'],
   ['File (G-code)','FULL mirror of the Pre-Print file info : measured originals per feature, 16 activators, temps, PA, retraction, fan, flow'],
   ['Extrusion','Flow 1–300, PA, PA smooth, RetLen/RetSpd/Unret, Ironing flow — every input shows what Klipper REALLY runs + Src info '],
   ['Velocity','max velocity · minimum cruise ratio · square corner — live, like Mainsail'],
   ['File (G-code)','what the file asks for: type, material, layers, L1/L2 temps, PA, retract, fan F, flow Fl, accel A'],
   ['Pause &amp; Control','pause now / next layer / at layer / Stop@ (planned NORMAL end) / M600 / cancel (2×)'],
   ['Objects','skip single objects (2× confirm)'],
  ],[56*mm,108*mm]),
  TBL(['Pre-Print','Contents'],[
   ['Offset X/Y/Z','X/Y/Z 0.1 mm + each a fine row 0.05 mm (halved steps, realtime MOVE=1) — SET_GCODE_OFFSET, the first thing you reach'],
   ['File (G-code)','full slicer summary + MEASURED per-feature originals (post-processor v4): speeds/accels straight from the g-code, temps, PA, retraction, sliced-by slicer + firmware flavor (volumetric warning) — PLUS 16 activator rows (OW..BM + OH/IB/PT/CU): real file speed + o:ON; CLICK toggles (absent features: n/a, refuse)'],
   ['Material','LOAD NOW + 11 values + Save as preset — edits of the ACTIVE material apply LIVE too '],
   ['Features','16 submenus : each shows the file\'s ORIGINAL (File:) + own ON switch + speed % (× global) + accel; only features in the file are editable (n/a guard); OFF resets to the original — never touches the global values'],
   ['Temperatures','Bed L1/L2, Hotend L1/L2, Fan L2 (ON/OFF each) + File H:215/210C / File B:60/55C = the file\'s own values'],
   ['Velocity','retraction len/spd/unretract + File R: · print Accel (ON/OFF) + live Vel + MCR + Corner · Z-Hop ON/OFF + height — global PA moved to PA per feat'],
   ['Spd/Acc/PA/Flw per feat','the four quick lists with the globals merged in: 1st-layer speed % (0 = off, default 75) · global accel + ON · global PA + smooth + File PA · global flow + ON · Now: the active feature'],
   ['Plotter','plot files only, at the END: PEN FILE · pen speed % · Pen Z · Shift X/Y · Reset'],
   ['Bed Mesh','Level old files ON/OFF · Mesh ON/AUTO/OFF · Save after · Adaptive · Travel cap (mm/s while meshing, 0 = off) · Calibrate now · Load… / Delete… (2×)'],
   ['Range/Stop','Stop@ + From/To (capped to the file) + Floor/Top (FOOTPRINT or OUTLINE, GRID or SOLID) + Brim + Create - builds Vnn_src_La-b.gcode (running number first, never overwrites), ends with a proper PRINT_END '],
   ['Defaults','Save the current settings as Default 1-8 (lowest free slot, never overwrites) + Load + Delete '],
   ['Preheat','ON/OFF + saved nozzle/bed standby levels; on the dialog print-file path new preheat follows loading, hold and initial homing. OFF does not prove the machine is cold.'],
  ],[42*mm,122*mm]),
  TBL(['Labels (in Tools)','Contents'],[
   ['Text','L1-L5 pickers (up to 5 lines per label) · Show text · Pos 1-N (N = character limit of the label size) · Chr (A-Z a-z 0-9 space ÄÖÜäöüß + symbols) · Delete char · Clear text'],
   ['Settings','W/H · Font SMOOTH/MONO/COND/NARROW/CAPS · Lines 1-5 · Size (cap mm, 0=auto) · Spc · Stroke · Vers V01-V09 · Preview fit? (real numbers incl. growth) · Base/Text layers · LH · 1st · Ironing · Hole · Brim · 2 colors · Gap'],
   ['Job','Queue n/24 · Add label · Del last · Clear all (2×) · Create (press 2x, watcher builds the file) · Fit (how many fit the bed)'],
  ],[42*mm,122*mm]),
  TBL(['Cable ties (in Tools — ch. 5.4)','Contents'],[
   ['Info','every setting in one console listing + material tip'],
   ['Settings','Count 1-24 · Len 50-300 mm · Width 2-12 mm · Layers 3-6 · LH 0.12-0.32 · Closure CLASSIC/LOOP (the * marks the active) · Brim · Vers V01-V09'],
   ['Info | Images (Create) | Delete image | Settings | How it works','LITHOPHANE (ch. 5.6): the gcodes folder\'s .png/.jpg list (newest first, 10 slots; plotter uploads included) — slot press = Create; Delete = 2-press confirm (plotter .gcode stays); Height 30-200 · Layer 0.08-0.2 · Levels 0-12 (0 = photo) · Frame · Brim 0-10 · Ironing · Vers'],
   ['Info | Settings | Create (press 2x) | How it works','GASKETS (ch. 5.7): OD 12-200 · ID 6-190 · Height 0.4-6 · Face FLAT/NUT (groove + two sealing lips) · Ironing · LH · Vers'],
   ['Info | Settings | Create (press 2x) | How it works','FRAMES (ch. 5.8): Preset or W/H 40-230 · Depth 3-60 · Border 4-30 · Corner r · RECT/OVAL · Closure BACK/SIDE · Hang 4 sides/OFF · Stand · Ironing · Infill'],
   ['Create (press 2x)','validates, bumps the job counter — the watcher builds the file in the background, beeps and offers the result in Generated'],
   ['How it works','the flow + PETG/TPU tip + the Mainsail one-liner on the LCD'],
  ],[42*mm,122*mm]),
  TBL(['Angles+Flat (in Tools — ch. 5.5)','Contents'],[
   ['Info','every setting + the auto-hole rules'],
   ['Mode','Angle (L) / Flat splice — the * marks the active mode'],
   ['Settings','Angle 30-170° (HIDDEN in Flat mode) · Leg A/B 20-150 (Left/Right in Flat mode) · Width 8-60 · Layers 4-12 · LH · Holes 0-6 · Hole D 2-10 (auto-clamped) · Countersunk/Normal · Rib None/Gusset/Stepped (hidden in Flat) · Walls 1-6 · Infill 20-100% · Ironing on/off · Count 1-12 · Vers'],
   ['Create (press 2x)','validates, bumps the job counter — ready in ~1-2 s with the full adjustment report'],
  ],[42*mm,122*mm]),
  TBL(['Maintenance (calibration order!)','Contents'],[
   ['Clean Nozzle','heat 180C + zigzag pad wipe X0-13/Y0-13, Z<=4, parks high; in every purge '],
   ['Resonanz / Shaper','input shaper measurement (ISHAPER.md) + Diagram (print/plot) + Apply result + Manual override (type/frequency per axis by hand, no sensor needed) '],
   ['Bridging','long diagonal bridge + short one below, all parameters '],
   ['Leveling','bed screws + Z-offset (TESTZ ±0.04/±0) + probe offset'],
   ['Bed Mesh','status, calibrate now, save as 60C, unload, load…/delete…'],
   ['Extruder Cal.','rotation distance via 120 mm mark method'],
   ['PID Tuning','Hotend PID (with own fan %) + Bed PID as submenus'],
   ['PA Cal.','line test, mesh FIRST, all parameters editable, "Best line" → PA override (ch. 10)'],
   ['PA Smooth Cal.','smooth-time line test 0.004–0.020 with YOUR PA, "Best sm. ln" → override ON '],
   ['Flow Cal.','Print cube (generated,) + measure + calculator + Apply (ch. 10)'],
   ['Temp Tower','band plan for real files + GENERATED standalone tower + Best '],
   ['Ironing Cal.','CARDS cards x (flow%/speed) on BASE base layers, sizes auto-fit, Best → overrides '],
   ['Retract Tower','two masts, retract rises per block, Best → retract override '],
   ['Plotter (in Tools)','DRAW/DOTS, dot gap, pen offset X/Y/Z, scale X/Y% (bed-capped), corners, frame test, extruder on/off, Fil Z , auto-contrast, Z/speeds '],
   ['Filament','load 60 / unload 90 mm (LCD-settable), M600 change, retraction test - ALSO in Pre-Print and while paused ; cold pull = Maintenance only (wizard: material presets, beep countdown, extruder assist)'],
   ['Z Gantry Sync','run now + boot/print toggles'],['KAMP','mesh/purge/smart-park toggles (when installed)'],
   ['Tests','sound demo, self test'],
  ],[52*mm,112*mm]),
  P('<b>Macros:</b> load/unload, gantry sync / z tilt, status, sounds on/off. <b>System:</b> restarts (2×), '
    'Pi shutdown (2×), Force end print, save config (2×, dark-LCD warning), status.'))


chapter('15','Overrides reference',
  P('Every override = value + OWN ON switch. SET_OVERRIDE_VALUE sets + switches ON · TOGGLE_OVERRIDE flips · '
    'CLEAR_OVERRIDES switches all off (values stay stored). Only ON applies — SHOW_STATUS lists exactly the active ones.'),
  TBL(['Group','Keys','Defaults','Applied'],[
   ['Temps','bed, bed_after, hotend_first, hotend_after','60/55 · 225/210 e.g.','start + intercepted M104/109/140/190 (by layer)'],
   ['PA','pa, pa_smooth','0.05 · 0.04','from purge on; SET_PRESSURE_ADVANCE redirected'],
   ['Retraction','retract_len, retract_speed, unretract_speed','0.75 · 35 · 35','from purge on; per-key redirect'],
   ['Machine limits','Acccap, velocity, MCR, corner','runtime Klipper values','live; a profile can restore its captured settings'],
   ['Flow / Fan','flow, fan','100 · 100','flow global (M221) · fan scaled from the START : the file\'s M106 S0 stays 0, everything else scales by your %'],
  ],[24*mm,58*mm,28*mm,54*mm]),
  P('The interceptors remember what the FILE asked for — file_hotend_first/after, file_bed/after, '
    'file_retract_len/speed, file_fan, file_flow, file_accel, file_speed — shown as "File H:215/210C", '
    '"File B:60/55C", "File R:0.8/35", "File F/Fl/A" hints in the menus (0 = not seen yet). M221 (flow), '
    'M204 (accel) and M220 (speed) are intercepted too: your overwrites win when ON, otherwise the file '
    'value passes 1:1 (since then).'))


chapter('16','Sound reference',
  P('20 MCU tunes use M300 frequency/duration pairs. Raspberry klinke/HDMI named events '
    'use original synthesized robot phrases with pitch swoops and longer replies, not movie recordings. '
    'An optional local cache of 16-bit mono WAVs avoids synthesis delay; if absent or damaged, '
    'the host synthesizes the same phrase. Build as the Klipper user with python3 tools/r2_audio_build.py; '
    'conflicting cache files are preserved and playback falls back to synthesis. '
    'Clicks remain short, alarms begin immediately; MCU tunes and print-time suppression are unchanged. '
    'Try PLAY_SOUND NAME=r2_done at low volume; actual sound depends on the Pi device and speakers. '
    'TOGGLE_SOUNDS on/off · TEST_SOUNDS plays them all (Maintenance &gt; Tests).'),
  TBL(['Group','Tunes'],[
   ['UI / dialogs','r2_click (menu ticks) · r2_confirm · r2_notice · r2_question (start dialog, repeats) · r2_pause · r2_resume'],
   ['Start stages','r2_start · r2_leveling · r2_heating · r2_hot (reached) · r2_printing (go!) · r2_leveled'],
   ['Tuning','r2_pid · r2_leveling'],
   ['Filament','r2_filament (change/runout, repeats) · r2_alarm'],
   ['Endings','r2_done (fanfare) · r2_sad (cancel) · r2_error (siren) · r2_happy'],
  ],[30*mm,134*mm]),
  P('Volume lives inside the tune triples (0.05-0.5 duty): soft ticks ~0, mid ~0, alarms/fanfares 0.45-0.5. '
    'Edit or add tunes in 02_sounds.cfg — 0 Hz = a pure pause.'))


chapter('18','Console messages',
  P('Since 26.37 automatic override/feature success chatter is quiet by default. '
    'SET_CONSOLE_VERBOSE ENABLE=1 temporarily enables diagnostics, ENABLE=0 turns them off. '
    'RAM only, restart defaults OFF. SHOW_STATUS reports the setting. '
    'Invalid values are rejected. Actual heater/fan/flow/speed/PA/retraction/shaper commands still run.'),
  P('Gated: file temperature redirects, M106, M204, M220 first-layer cap, M221 pre-print redirect, '
    'file PA/retraction and feature/shaper diagnostics. Existing feature-signature dedupe remains in verbose mode. '
    'Explicit live feedback, heating/wait notices, NOTIFY, warnings and errors stay visible. '
    'Klipper native command echoes, klippy.log Stats and watcher service logs are not filtered. '
    'Start-decision reminders remain every 16 seconds while waiting. No MCU timing cure claimed.'),
  CODE('[OK] success [i] info [!] warning !! error'),
  *B('RESPOND lines carry these prefixes in Mainsail; M117 mirrors the essence onto the LCD',
     'verbose only - temperature redirects log BOTH values: M104: 215C -&gt; OVERWRITE -&gt; 225C (layer 1)',
     'verbose only - M220 S100% capped to 65% (layer 1) — the file\'s preamble hit the L1 brake',
     'Layer 1: speed brake re-applied (65% after resume) — the resume fix at work',
     'Sequential print: next object (NAME) - back to LAYER-1 temperatures',
     'Temp tower: layer 21 -&gt; 215C — band control at work',
     'Print running (legacy file) - live tuning and overwrites ACTIVE',
     'state changes, planned pauses, skips, runout — everything announces itself'))


chapter('19','System: Klipper &amp; Pi',
  TBL(['Command','Effect'],[
   ['SYS_FIRMWARE_RESTART CONFIRM=1','Klipper restart (macros reload) — 2× press'],
   ['SYS_HOST_RESTART CONFIRM=1','Klipper host service restart — 2× press'],
   ['SYS_SHUTDOWN CONFIRM=1','heaters/fans off → Pi shutdown via moonraker (shutdown_machine)'],
   ['SYS_SAVE_CONFIG (2×)','guarded SAVE_CONFIG : refuses during a print, restarts anyway when nothing is pending (R2 settings save instantly), warns that the LCD goes DARK up to 2 min before restarting'],
   ['EMERGENCY_STOP','immediate halt (LCD System / console)'],
   ['HOST_CHECK','Pi health report: throttle/undervoltage flags (now + since boot), CPU temp, load vs. core count, RAM + swap, iowait, TOP CPU/RAM processes (top 5), swap residents BY NAME (VmSwap per process) + service states (avahi/crowsnest/sonar/OE/pigpiod) — honest verdict THROTTLED/SWAPPING/OVERLOADED/OK. LCD: System > Host check'],
   ['SET_MESH_TRAVEL SPEED=120','cap the mesh travel speed , 0 = off — the mesh phase is the fastest continuous motion of the whole print'],
   ['FILE_CHECK','g-code inventory: scans every file\'s tag version - current / old (upgradeable) / untouched (never processed) / plotter - each listed on the console with age + size. RETAG=1 (2x / CONFIRM=1) upgrades old + untouched files to the current markers: verified original snapshot first, idle only, max 20 per run. LCD: System > File check'],
  ],[58*mm,106*mm]),
  P('All destructive paths need TWO presses (arm + confirm, 60 s window). Serial link to the Pi: UART — see ch. B.5.'),
  P("Why FILE_CHECK exists: markers (APPLY_TYPE, extended _FILE_INFO, measured per-feature speeds) grew over the "
    "versions - a file uploaded long ago prints, but the newer features (feature overrides, live preview, measured "
    "originals) stay blind to it. FILE_CHECK shows exactly which files those are, RETAG brings them up to date "
    "without a re-upload. Direct SSH variant (no Klipper needed): "
    "python3 tools/r2_postproc.py --file-check ~/printer_data/gcodes"),
  H2('19b. setup.sh / update.sh — wizards, backups, change modes'),
  P('<b>The hardware profile — a second variables file.</b> r2_hardware.cfg (next to printer.cfg, included by one line) '
    'carries everything that makes THIS printer tick: build volume (bed min/max X/Y, Z height), probe offsets, '
    'nozzle-clean (wipe) + part-presentation positions. Deliberately separate from '
    'variables.cfg: resetting your print settings can never lose machine compatibility — LCD-editable hardware values '
    'persist into it. HW_INFO (console / System &gt; Hardware info) shows it at any time.'),
  *B('<b>The wizards.</b> bash klipper-e3-r2d2/setup.sh asks every hardware value in English — each entry validated '
     'AND confirmed a second time (mistakes correctable before takeover), summary + final confirmation before the '
     'profile is written. The hardware wizard: section name · pin (SKR mini E3: PA8, '
     'EBB42 CAN: EBB:PD3) · legacy electrical reference only; R2 LED control is removed · COLOR ORDER (.84: the byte order of the chip - GRB = WS2812 Neopixel, '
     'RGB = WS2811 12V, BGR = APA102 dotstar, RGBW = SK6812-with-white; asked with a plain-English explanation + '
     'validation, for the main chain AND the EBB nozzle chain; a wrong order swaps colors, it breaks nothing) · '
     'status/bed/nozzle areas · EBB split chain · bed brightness. '
     'update.sh asks FIRST whether to KEEP the current settings (default) or re-run the wizards — and re-applies the '
     'hardware layout either way. Since .135 it also REFUSES an update zip '
     'without the klipper-e3-r2d2/ top-level folder BEFORE unpacking anything (the .134 zip was accidentally '
     'built flat: it scattered macros/, tools/ ... next to printer.cfg while the package stayed .133 - which '
     'is why .134 kept showing as .133 after that update), and it warns with the exact cleanup list when it '
     'finds those flat-zip remains in your config folder',
     '<b>Backup before anything.</b> Both scripts copy every file the run might change (printer.cfg, moonraker.conf, '
     'KAMP_Settings.cfg, r2_hardware.cfg, service unit) into r2_backups/&lt;ts&gt;-setup|-update/ '
     'and VERIFY each copy byte-identical (cmp) BEFORE a single modification — a failed verify aborts the run',
     '<b>Every change is shown first — four ways:</b> [1] automatic (lines inserted before the #*# block; your own '
     'conflicting lines only COMMENTED OUT — never deleted) · [2] commented only (# R2&gt; marker, you activate) · '
     '[3] separate txt r2_manual_changes.txt with target + position — SAFEST, your files are not touched · [4] skip',
     '<b>Object processing (moonraker):</b> current state shown + explained — ON = moonraker analyses every upload '
     'itself (files without slicer object data still get adaptive KAMP meshes + Skip Objects; fine on a strong host) · '
     'OFF = recommended on Pi Zero 2 W / Pi 3 (analysis costs RAM per upload; KAMP meshes full-bed, purge falls back '
     'to our own line). Keep / on / off — through the four modes above'))


chapter('20','Variables &amp; editing',
  H2('Hints from the macro comments (user adjustments)'),
  TBL(['Where','Hint (from the code comments)'],[
   ['01 INIT','runs 5 s after boot and fills only MISSING keys — your saved values are never overwritten'],
   ['05 presets','variable_presets are shipped defaults; your saved mat_&lt;material&gt;_&lt;key&gt; values always win — “Save as preset” makes yours permanent'],
   ['06 overrides','override ON → the temperature is redirected to YOUR value; OFF → the file value passes unchanged'],
   ['08 purge','purge ALWAYS (user rule) — the hotend heats to the LAYER-1 temperature first'],
   ['08 probe','_PROBE_STOW hook runs before every purge — dock your Klicky/Euclid probe there (uncomment DOCK_PROBE)'],
   ['08 dialog','AS LEGACY uses your selected material · AS SLICED takes the material from the file'],
   ['09 pause','idle timeout = “infinite” during a pause — Klipper must never turn heaters off mid-pause'],
   ['10 PA','with the PA override ON, a sliced-in SET_PRESSURE_ADVANCE cannot override your value'],
   ['11 gantry','your Z motors are wired in parallel on ONE driver — SYNC_GANTRY does the mechanical sync; watch the first run'],
   ['12 screws','screw positions live in [screws_tilt_adjust] in printer.cfg → ADJUST TO YOUR PRINTER'],
   ['15 objects','console users can always use Klipper’s native EXCLUDE_OBJECT as well'],
  ],[24*mm,140*mm]),
  P('Persistent settings live in ~/printer_data/variables.cfg — change them via LCD/console while Klipper runs; '
    'never edit the file while Klipper is running. Runtime state lives in _STATE (fast, not persisted).'),
  TBL(['Group (save_variables)','Keys'],[
   ['Material','material, mat_* (per-material presets)'],
   ['Mesh','mesh_always, mesh_adaptive, mesh_auto_save, mesh_last_profile, legacy_level'],
   ['Print behavior','first_layer_speed (75), unload_length (90), pid_fan_percent'],
   ['Overrides','all ov_* keys + ov_*_on switches (ch. 15)'],
   ['PA calibration','pa_cal_* (temp, bed, start, step, lines, len, slow, fast, accel, layer, spacing)'],
   ['Flow / tower / ironing','flow_cal_meas/result/target · tt_start/end/step/band/active · iron_cal_temp'],
   ['Cold pull / misc','cold_pull_hot, cold_pull_pull, cooldown_fan_time, heaters_off_at_end, motors_off_at_end'],
   ['System','sound_on, start_confirm, gantry_sync_boot/print, kamp_*, ishaper_*'],
     ],[42*mm,122*mm]),
  TBL(['File','Nice edit spots'],[
   ['05_materials.cfg','variable_presets — the shipped material defaults'],
   ['08_print_start_stop.cfg','_PRIME_LINE (flush 6 · width 1.2 · length 110 · margin 5 · direction right→x0) · _PROBE_STOW (dock hook) · waiting heights Z10/Z40'],
   ['09_pause_filament.cfg','_PARK_HEAD (corner logic · lift 5 mm · anti-ooze −3 mm)'],
   ['12_maintenance.cfg','CALIBRATE_PA + CALIBRATE_PA_SMOOTH defaults · IRONING_CAL zones (F1..F3/S1..S3) · TEMP_TOWER defaults'],
   ['02_sounds.cfg','tunes — triples freq:ms:volume (0 Hz = pause)'],
   ['01_state.cfg','variable_version · INIT defaults (fresh installs)'],
  ],[42*mm,122*mm]),
  CODE('Golden rules: single braces {…} (NEVER {{ }}) · {% … %} for logic · no {# #} inline comments\n'
       'in gcode · SAVE_VARIABLE names lowercase · True/False capitalized · keep rename_existing: lines\n'
       '(the M99xxx base commands live behind them!)'))


chapter('21','What happens when a macro executes',
  P("<b>The idea in one sentence: the printer understands its files.</b> Four building blocks: (1) a service on "
    "the Pi scans eligible files in the gcodes folder — layer comments, ;TYPE: feature comments, slicer "
    "header, object definitions, temperatures, speeds; (2) it TAGS the file — ; R2-POSTPROC v4, a _FILE_INFO "
    "parameter block, LAYER_MARK before every layer, APPLY_TYPE after every ;TYPE:; (3) the markers carry "
    "FEATURE knowledge — selecting the file replays _FILE_INFO into the preview, volumetric Marlin files get "
    "flagged; (4) during the print the markers TRIGGER macros: LAYER_MARK counts layers (layer 2 = L2 temps, "
    "fan back, full speed), APPLY_TYPE switches the live overrides to the feature printing right now, "
    "PRINT_START/PRINT_END run the choreography. File NAMES switch modes too (photo.png selected → pen plot) and "
    "the nonce counters trigger the five generators of chapter 5. Nothing is baked in: AS SLICED runs the file "
    "1:1, every automatic rule is a switch."),
  H2('21.1 Execution mechanics'),
  *B('<b>1 Render before execute:</b> Klipper evaluates the whole template FIRST, then runs plain gcode — a macro '
     'cannot see values it just set. Verification phases run as delayed_gcode (_LEGACY_PREP2 1.5 s, _OBJECT_PREP 2 s) '
     'and render FRESH.',
     '<b>2 rename_existing interception:</b> M104/M106/M140/M190/M204/M220/SET_PRESSURE_ADVANCE/SET_RETRACTION are '
     'OUR macros; the real commands live on as M99104 … M99220 and receive the redirected values.',
     '<b>3 delayed_gcode</b> = \"run once in N seconds\". _STATE_WATCHER re-schedules every second.',
     '<b>4 State lives twice:</b> fast runtime state in _STATE variables · persistent settings in save_variables.',
     '<b>5 {action_…} calls</b> become host actions — the Pi shutdown is literally moonraker\'s method.',
     '<b>6 Errors abort the chain</b> — risky sequences are split into phases: a hard error in phase 1 cannot kill '
     'phase 2; it just never runs. Look ABOVE in the console for the first real error.'))


chapter('22','Troubleshooting',
  P('Diagnostics: SHOW_STATUS · SELF_TEST · HOST_CHECK (Pi health) · _CHECK_INSTALL (boot) · Maintenance &gt; Tests.'),
  TBL(['Symptom','Cause → fix'],[
   ['Must home axis first','real error is ABOVE in the console'],
   ['L1 speed off (legacy)','file M220 S100 — capped, re-asserted after resume'],
   ['L2 never after obj change','frozen layer counter — fixed (Z re-anchors)'],
   ['Purge line came out empty','heat soak + wait since then; check tension/clog'],
   ['Values "not applied"','override OFF or 0 — or AS SLICED (SHOW_STATUS)'],
   ['LCD value invisible','fixed — labels ≤ 16 characters (test-enforced)'],
   ['Retraction LCD stale','live mirror since then'],
   ['Accel changed unasked','old forced 4000 — now only ON + value > 0'],
   ['Probe samples > tol.','dirty point → clean bed; samples_tolerance 0.15'],
   ['Unknown profile r2','mesh was session-only → "Save after print" ON'],
   ['VARIABLE upper case','ancient version → upload the complete package'],
   ['LCD entries missing/mixed','old lcd_menues.cfg → upload the complete folder'],
   ['No sounds','[pwm_cycle_time beeper] missing · TOGGLE_SOUNDS off?'],
   ['Pi shutdown does nothing','moonraker not reachable — SYS_SHUTDOWN logs clearly'],
   ['Probe hit the bed edge','probe-safe line since then; KAMP LINE skipped (offset &gt; 10 mm)'],
   ['"Cruise ratio not applied"','it IS passed (SET_VELOCITY_LIMIT) — console confirms since then'],
   ['SYNC_GANTRY: force_move','[force_move] enable_force_move: True in printer.cfg'],
   ['sudo + watcher check: 2-3 hits','measurement artifact (.136d): pgrep -f matches the sudo+pgrep pair itself; self-match-proof: pgrep -af \'[r]2_postproc.py\' → exactly ONE; update.sh prints the census; a 2nd watcher cannot start (flock)'],
   ['403 on web-LCD commands','fixed .136e/.136f: nginx strips Origin (moonraker 403-rejects unknown origins; browsers send Origin on every POST, GETs not); case-insensitive same-origin check; installer self-test proves the guard is LIVE after every reload'],
   ['403 already on OPENING the page','fixed .136g: nginx (www-data) could not read the page under /home/pi - serve-path perms can flip on any update. Page now served from /var/www/r2lcd, synced on every update; self-test also GETs the page'],
   ['web-LCD: page loads but NOTHING clicks (menu stuck at __main)','fixed .136h: the JSON embed left a stray null = JS syntax error - the page script NEVER ran since .136; also the moonraker {"result":...} envelope was not unwrapped and the live poll started too early. Integration test (node runs the real page against the real component response) now guards the whole chain'],
   ['web-LCD: raw save-variables labels, menus the LCD hides (OctoPrint/Temperature/Live Tuning), no way BACK','fixed .136i: the live snapshot failed and its reason was thrown away (badge always said Klipper nicht bereit); enable strings ship WITH braces which the evaluator parsed as a dict literal - so NOTHING was ever hidden; and the sender would have POSTed raw templates (968 of 1964 commands carry jinja). Now: reason surfaced, per-object retry, enables evaluated through their braces (per-ID parity vs the display), every command RENDERED before sending, back button + clickable breadcrumb, M117 history, console, status dashboard'],
   ['web-LCD: badge shows a REASON (e.g. Server object has no attribute lookup_object)','fixed .136j: the .136i badge paid off immediately - the component had called moonraker with the klipper-style lookup_object; the moonraker API is lookup_component. Every live poll had failed since the extension existed, masked by an offline fake that implemented the wrong method. Now the fake mirrors only the REAL moonraker API surface (pinned by T2d)'],
   ['web-LCD: Tools menu + SD list empty although the badge says live=ok','fixed .136k: a status snapshot carries objects WITHOUT their values until one is set - the page existence tests answered no and hid the rows. The live answer now carries available (plain names) next to objects; the page materializes them as empty objects. Field-bug class #19: VALUELESS SNAPSHOTS'],
   ['LCD: FILE_CHECK / RETAG not reachable','R175b had buried File check as a COMMAND with children under Pre-Print > Fixes - the display menu never opens a command children (the web menu did, which is why the web tests stayed green). Back as a LIST under System > File check (.136k): Scan now, How it works, Retag old 2-press, Re-fix types 2-press'],
   ['MCU "Timer too close"','An MCU event arrived too late; the message alone does not establish the cause. Check Klipper logs, host load and swap, power/throttling, MCU connection and timing/configuration. Host check reports symptoms, not a definitive diagnosis. The previously reported shutdown remains unexplained.'],
   ['Mesh is full bed although "adaptive"',' says so honestly ("no object data"). Since then the mesh before a held file is adaptive: the watcher replays the file\'s EXCLUDE_OBJECT_DEFINE at selection; Orca files carry them ("Label objects" on); plot/label/bridge files bring their own polygon'],
   ['KAMP meshes the whole bed','check KAMP_Settings.cfg margin — AND the file needs object data (row above)'],
   ['Dialog/menus "did nothing"','fixed (waiter); dead watcher: WATCHDOG'],

   ['Pause + L1 mid-object','z-hops ≤1 mm ignored, zone &lt;0.75 mm '],
   ['Hotend oozing during mesh','AS LEGACY standby 170C, re-heats '],
   ['Movement file / ran early','fixed: M25 hold at 0; probe -> home+heat+purge'],
   ['switch_sensor not valid','SET_FILAMENT_SENSOR takes the SECTION name (ch. 7,)'],
   ['"Save config froze the printer"','NOT a crash by design: SAVE_CONFIG restarts Klipper, the LCD keeps its last image until the MCU reconnects (up to ~2 min on the Pi Zero 2).: System &gt; Save config warns first, boot beep + R2 ready confirm success. Still dark + Mainsail error after 2 min -> FIRMWARE_RESTART via Mainsail or sudo service klipper restart, then send klippy.log (never power-cycle the Pi!)'],
  ],[58*mm,106*mm]))


chapter('23','Limits &amp; known behavior',
  *B('nozzle diameter = printer.cfg truth: every generator reads [extruder] nozzle_diameter - line widths, E-per-mm and hatch spacing derive from it (fallback 0.6)',
     'sequential detection needs the previous object ≥ 1.6 mm tall (protects by-layer prints from z-hop false alarms)',
     'by-feature factors are gone : the old SET_* commands are compatibility stubs — SET_GLOBAL_SPEED / SET_GLOBAL_ACCEL / SET_FLOW_RATE are the real controls',
     '"State re-synced" after object-change resumes: cosmetic self-healing (double resume through _OBJECT_PREP)',
     'AS SLICED = no injections, but homing/mesh/prime still run BEFORE the file (start choreography, not a file change)',
     'temperature tower holds the last temperature at the end — stop it or set the preset afterwards',
     'a2d/accel_to_decel no longer exists — minimum_cruise_ratio replaced it everywhere (LCD + overrides + live)',
     '<b>R92: the real bed is NOT position_max</b> - the steppers are lifted on purpose (micro probe + mesh rides '
     'beyond the plate). Generators, prime line and park corners read [r2_postproc] in printer.cfg '
     '(bed_min_x/bed_max_x/bed_min_y/bed_max_y); without it the Ender-3 default 220x220 applies (console note)',
     'color-change purge = flat strip beside the objects (never a park-corner blob the probe could catch)'))


chapter('24','Cheat sheet: LCD paths &amp; Mainsail commands',
  H2('LCD quick paths'),
  TBL(['I want to…','LCD path'],[
   ['print with my overrides','Start Print? &gt; AS LEGACY'],['print exactly as sliced','Start Print? &gt; PRINT AS SLICED'],
   ['system takeover of a sliced file','Start Print? &gt; PRINT AS LEGACY'],['adjust Z live','Live Tuning &gt; Z +0.04/−0.04'],
   ['hotend/bed/fan/Z-offset fast','Live Tuning &gt; Hot / Bed / Fan / Zoff'],['slow everything down','Live Tuning &gt; Spd per feat &gt; Glob'],
   ['machine limits live','Live Tuning &gt; Velocity'],['change flow/PA/retraction live','Live Tuning &gt; Extrusion'],
   ['pause at layer 17','Live Tuning &gt; Pause &amp; Control &gt; Pause@: 17'],['skip an object','Live Tuning &gt; Objects (2× confirm)'],
   ['change material preset','Pre-Print &gt; Material &gt; LOAD NOW'],['see ALL file parameters','Pre-Print / Live Tuning &gt; File (G-code)'],['compare with the file values','Pre-Print &gt; Temps &gt; File H:/File B:'],
   ['first layer slower/faster','Pre-Print &gt; 1st layer %'],['calibrate flow','Maintenance &gt; Flow Cal.'],
   ['run a temperature tower','Maintenance &gt; Temp Tower'],['test ironing','Maintenance &gt; Ironing Cal.'],
   ['print cable ties','Tools &gt; Cable ties &gt; Create (press 2x)'],
   ['print building bricks','Tools &gt; Bricks &gt; Katalog &gt; Teileliste &gt; Praxis-GCode 2x'],
   ['sliced file -> brick kit','Tools &gt; Bricks &gt; Kit from file &gt; CREATE kit'],
   ['print figures','Tools &gt; Bricks &gt; Figures &gt; Scale/Count &gt; CREATE figure'],
   ['print a color picture','Tools &gt; ColorPic &gt; Images - slot press, swap at every beep'],['cable/lamp hole in a range part','Pre-Print &gt; Range/Stop &gt; Fl.hole / Top hole'],
   ['printer off, Pi stays on','PRINTER_POWER_OFF (console — relay, ch. 26)'],
   ['print an angle bracket','Tools &gt; Angles+Flat &gt; Mode &gt; Angle, Settings, Create'],
   ['join two boards flush','Tools &gt; Angles+Flat &gt; Mode &gt; Flat splice, Left/Right, Create'],
   ['purge manual / cold pull','Macros &gt; Purge · Maintenance &gt; Filament'],['shutdown the Pi','System &gt; Shutdown (2×)'],
  ],[64*mm,100*mm]),
  H2('Mainsail console — the 20 you will actually use'),
  CODE('SHOW_STATUS · SET_MATERIAL MATERIAL=PLA · SET_OVERRIDE_VALUE NAME=… VALUE=… · TOGGLE_OVERRIDE NAME=…\n'
       'CLEAR_OVERRIDES · PRINT_AS_SLICED / PRINT_WITH_OVERRIDES / PRINT_AS_LEGACY\n'
       'SET_GLOBAL_SPEED · SET_GLOBAL_ACCEL · SET_LIVE_VELOCITY · SET_LIVE_MINIMUM_CRUISE_RATIO\n'
       'SET_LIVE_PRESSURE_ADVANCE · SET_LIVE_RETRACTION · SET_FLOW_RATE · SET_GLOBAL_ACCEL_PERCENT PERCENT=150\n'
       'PAUSE · RESUME · CANCEL_PRINT (2×) · PAUSE_AT_LAYER LAYER=n · SKIP_OBJECT NAME=name\n'
       'GEN_LABELS TEXT=\"A|B\" W=60 H=30 · GEN_CABLE_TIES COUNT=6 LENGTH=120 VARIANT=LOOP ·\n'
       'GEN_ANGLES ANGLE=90 WIDTH=25 WALLS=4 INFILL=60 IRONING=1 ·\n'
       'GEN_FRAME PRESET=10x15 DEPTH=8 CLOSURE=BACK HANG=TOP STAND=1 ·\n'
       'TEXTURE_APPLY FILE=part.gcode MODE=BUMPS PATTERN=WAVES SCALE=10 AMP=0.35 ·\n'
       'FILE_CHECK · FILE_CHECK RETAG=1 CONFIRM=1 ·\n'       'SET_LAYER_RANGE FLOOR=3 FLOOR_HOLE=15 TOP_HOLE=28 · SET_NOZZLE_SPLIT STATE=1\n'
       'CALIBRATE_PA · CALIBRATE_PA_SMOOTH · PA_SMOOTH_RESULT SEG=n · FLOW_CAL MEASURE=0.46 ·\nTEMP_TOWER_START START=200 END=230 STEP=5 BAND=10'),
  H2('Web-LCD — the menu tree in the browser, with live values'),
  P("web/index.html navigates the complete menu tree of the 12864 LCD in the browser - same "
    "structure, breadcrumb, type badges. On the printer's host it loads the live tree "
    "(web/r2_menu.py Moonraker extension, GET /server/r2_menu/tree) and, since .136, EVALUATES "
    "the menu templates live: every 3 s it fetches a pruned printer snapshot (GET "
    "/server/r2_menu/live - all gcode-macro objects + save_variables, fat lists like the SD "
    "tree pruned) and renders names exactly as the LCD does - same jinja dialect, "
    "cross-checked against the 1.910 render tests. The poll is CHEAP by design: the extension "
    "queries only the ~12 objects the menu templates actually reference (not every macro "
    "object), fat lists are pruned, and a 2.5 s cache shares one query across tabs. "
    "Rows whose enable condition is false are "
    "hidden, exactly like the LCD. Since .136k the dashboard values sit in a "
    "responsive GRID (2-3 rows, fonts up two sizes) so the WHOLE page "
    "including the console fits without scrolling, and the console carries a "
    "toolbar like Mainsail: clear, live search filter, autoscroll toggle. "
    "Since .136l the page NEVER scrolls at all (100dvh layout, only the console "
    "scrolls inside its own box, the G-code input line sits UP with the console "
    "buttons) and the header carries global A+/A- font buttons plus separate "
    "size dials for notifications, file browser + send menu and console - LCD "
    "notification text 3-4 sizes up, detail text 2 up, file browser 1 up. "
    "Since .136m the live area is STACKED: topic columns (mode + file, "
    "temperatures, speed, flow + PA, times + progress %) and ONE full-width "
    "layer + feature line at the very bottom - same poll, zero extra "
    "requests, the MCU load does not change. "
    "Opened from anywhere else "
    "it falls back to the embedded JSON snapshot (raw template view). Commands go through Moonraker's own "
    "/printer/gcode/script endpoint. Install is ONE command (SSH on the Pi): "
    "bash ~/printer_data/config/klipper-e3-r2d2/web/install_web.sh - it copies the "
    "extension, adds the [r2_menu] section (with a moonraker.conf backup) and sets up "
    "its own small nginx site on a free port (7126/7186/7196 - the Mainsail nginx "
    "config is never touched; --uninstall removes everything). Then open the printed "
    "URL: http://<pi-ip>:7126/r2lcd/ - bookmark it on your phone. After menu changes: "
    "the 'Export neu laden' button on the page, or python3 tools/menu_json_export.py "
    "(plus --embed web/index.html). "
    "A second DISPLAY, not a second brain: values always come "
    "from the printer; file management and the G-code viewer stay with Mainsail."),
  H2('Abbreviation decoder — the short codes the console, M117 and the LCD use'),
  TBL(['Code','Means','Code','Means'],[
   ['L1 / L2','layer 1 / layer 2 (temp + fan system)','PA','pressure advance'],
   ['OW / IW','outer wall / inner wall','SP / SO','sparse infill / solid infill'],
   ['TP / BT','top surface / bottom surface','BR / GP','bridge / gap fill'],
   ['SU / IR','support / ironing','SK / BM','skirt / brim'],
   ["FS_* / FA_*","file's measured speed / accel per feature",'o:ON',"that feature's override is ON"],
   ['Src:','value source: file / overwrite / live','Now:','the feature printing right now'],
   ['LH','layer height','CS','countersink (generator holes)'],
   ['Vers / V01..','generated file version','CLA / LOO','CLASSIC / LOOP closure (cable ties)'],
   ['Boss','thick wall ring around a generated hole','Bridge-first','cap layer 1 anchors the top hole edge'],
   ['Zoff','Z offset (babystepping total)','RetLen / RetSpd / Unret','retract length / speed / unretract'],
   ['MCR','minimum cruise ratio','SCV','square corner velocity'],
  ],[30*mm,54*mm,26*mm,54*mm]),
  Spacer(1,12*mm),Paragraph('Built and tested for one purpose: printing happily — with R2-D2 keeping watch. Have fun!',S['end']),
  Spacer(1,4*mm),Paragraph('R2-D2 Macro System · %s' % _R2VER,S['cap']))

# Use the same complete, regenerated index as MANUAL.md. Keeping a second
# hand-escaped JSON copy here both drifted and made PDF builds fail at runtime.
from collections import OrderedDict
from xml.sax.saxutils import escape
from html import unescape
from r266_manual_index import zellen_aus_handbuch
with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'MANUAL.md'), encoding='utf-8') as _index_handle:
    _man_index = _index_handle.read()
_man_index = _man_index.split('## 25. Complete macro index', 1)[1].split('## 26.', 1)[0]
_index_groups = OrderedDict()
for _name, (_params, _purpose, _heading) in zellen_aus_handbuch(_man_index).items():
    _index_groups.setdefault(_heading, []).append([
        _name, escape(unescape(_params.replace('`', ''))), escape(unescape(_purpose.replace('`', '')))])
_MIDX = list(_index_groups.items())
_flow29=[]
for _t,_rows in _MIDX:
    _flow29.append(H2(_t))
    _flow29.append(TBL(['Macro','Parameters (default)','What it does'],[[_n,_p,_d] for _n,_p,_d in _rows],[48*mm,56*mm,60*mm]))

chapter('25','Complete macro index — all macros with parameters',
  P('%d entries from the current MANUAL.md macro index. Public commands and internal hooks are grouped by module.' % sum(len(rows) for _, rows in _MIDX)), *_flow29)

chapter('26','Electronics &amp; expansion — U2C + EBB42 + Relay V1.2',
  P("One four-wire harness to the toolhead instead of a thick bundle, the printer switchable off while "
    "the Pi stays on. All OPTIONAL — the system runs unchanged on a bare "
    "SKR Mini E3 V3. Pin data from BigTreeTech's GitHub (EBB repo, Relay V1.2 manual) and Klipper's "
    "sample-bigtreetech-ebb-canbus-v1.2.cfg."),
  CENT(d_wiring()),CAP('The whole architecture: relay in the 230V phase, Pi on its own PSU, U2C as the CAN bridge, one 4-wire harness to the EBB42'),
  H2('26.1 The architecture — and why'),
  *B('<b>Pi Zero 2 on its OWN 5V USB PSU</b> (2.5A+ headroom) — the relay kills the printer, the Pi stays. '
     'Remove the old 5V-from-SKR line (never two sources!).',
     '<b>U2C V2.1</b> on the Pi USB (powered by the Pi, stays alive) — USB to CAN, 120R jumper ON (one end of the bus).',
     '<b>EBB42 CAN V1.2.1 at the extruder stepper</b> — one 4-wire harness replaces heater + 2 fans + probe + '
     'stepper cables. 120R ON (the other end) — exactly TWO terminators total.',
     '<b>Relay V1.2 in the 230V phase</b> — 10A/250VAC vs ~1.5A printer load. Control input (3.3–5V logic) from '
     'a free SKR pin held HIGH by Klipper: Klipper dead = printer OFF (fail-safe). Your DC-DC 5V module is '
     'not needed here — keep it as a spare.',
     '<b>UART stays</b> (the Pi Zero\'s only USB data port is used by the U2C) — add 10k in series with each '
     'UART line so the always-on Pi cannot phantom-power the unpowered SKR through its RX pin.'),
  H2('26.2 The cable list — EBB at the extruder stepper'),
  P("Measure along the real route (carriage, X extrusion, chain, electronics bay); proven starting points "
    "for an Ender-3 class frame:"),
  TBL(['#','Cable','From → To','Type / gauge','Length','EBB connector'],[
   ['1','24V + GND','PSU out (switched) → EBB','2× silicone 0.5mm² (20AWG)','~1.4 m','VIN terminal (polarity + fuse)'],
   ['2','CAN-H / CAN-L','U2C → EBB','twisted pair 0.14–0.25mm²','~1.4 m','4-pin CAN (H, L, GND — check BOTH silkscreens)'],
   ['3','Extruder stepper','motor → EBB','existing 4-pin, shortened','10–15 cm','motor header (TMC2209 onboard)'],
   ['4','Hotend heater','cartridge → EBB','existing silicone, shortened','15–20 cm','HE (40W = 1.7A; EBB allows 5A)'],
   ['5','Thermistor','→ EBB','existing, shortened','15–20 cm','TH0 (PA3)'],
   ['6','Hotend fan','→ EBB','existing, shortened','~15 cm','FAN (PA1), max 1A'],
   ['7','Part fan','→ EBB','existing, shortened','~20 cm','FAN (PA0), max 1A'],
   ['8','MicroProbe','→ EBB','BLTouch-style, shortened','20–25 cm','probe: PB8 signal, PB9 control/power'],
      ['10','Filament sensor (opt.)','→ EBB','2-pin','~20 cm','PB4 (switch) / PB3 (motion)'],
  ],[8*mm,34*mm,38*mm,38*mm,16*mm,32*mm]),
  P("Stays where it is: X endstop (stationary on the gantry — SKR), "
    "chain_count 4 after the split), bed + Z + Y. Reuse existing cables by SHORTENING them at the toolhead "
    "end — the long run to the bay is only the 4-wire harness."),
  H2('26.3 Firmware: flashing the EBB42 (once)'),
  CODE('cd ~/klipper && make menuconfig\n'
       '  STM32 / STM32G0B1 / 8MHz crystal / CAN bus (PB0/PB1) / 1000000 baud\n'
       '  8KiB bootloader (katapult)\n'
       'make            # then DFU: USB-power jumper, RESET+BOOT, lsusb, make flash\n'
       '/etc/network/interfaces.d/can0:  bitrate 1000000   (must match the firmware!)\n'
       '~/klippy-env/bin/python ~/klipper/scripts/canbus_query.py can0\n'
       'Found canbus_uuid=...   -> [mcu EBB] in printer.cfg (template: printer.cfg.example)'),
  H2('26.4 printer.cfg changes'),
  P("Move to the EBB: extruder (PD0 / !PD1 / !PD2, TMC2209 UART PA15), heater PB13, thermistor PA3, part "
    "fan PA0, hotend fan PA1, MicroProbe PB8/PB9, optional filament sensor PB4."),

  H2('26.5 Relay V1.2 — printer OFF, Pi stays on'),
  P("Mains L through the relay to the PSU (N + PE direct). 5V_IN + GND from the SKR\'s [output_pin "
    "power_hold] (value: 1, shutdown_value: 0). The relay button = manual power-on. PRINTER_POWER_OFF "
    "(template in printer.cfg.example): refuses while printing, heaters off, pin drops. After a relay-off: "
    "button, then FIRMWARE_RESTART — the MCUs were completely off."),
  P('<b>SAFETY:</b> 230V is lethal — plug pulled, or an electrician. Never switch or interrupt PE; only L '
    'goes through the relay. Ferrules + strain relief on the mains side. Do NOT use the 10A relay on the '
    '24V side — the bed alone draws ~10A DC (arcing). The relay PCB carries live power on open pads — '
    'enclosed bay only. Termination check with everything off: CAN-H to CAN-L = ~60 ohm (two 120R).'))

chapter('A','Appendix A: Installation (detailed)',
  H2('3.1 Requirements'),
  *B('Klipper + Moonraker + Mainsail (or Fluidd), path ~/printer_data/','the 15 macro modules + menus/lcd_menues.cfg',
     '[save_variables] — the memory (survives restarts)'),
  H2('3.2 printer.cfg checklist (see printer.cfg.example)'),
  TBL(['Section','Why / Notes'],[
   ['[save_variables]','ALL settings/presets live here — exact path matters'],
   ['[virtual_sdcard] [pause_resume] [display_status] [respond] [exclude_object]','infrastructure; exclude_object unlocks adaptive mesh + object skip + smart parking'],
   ['[idle_timeout] timeout: 3600','pause management saves/restores this'],
   ['[firmware_retraction]','live retraction + retraction overrides + test'],
   ['[filament_switch_sensor filament_sensor]','runout handling — NAME matters, pause_on_runout: False'],
   ['[pwm_cycle_time beeper] pin PB5','sounds — pwm_cycle_time NOT output_pin (runtime frequency!)'],
      ['[display] (st7920)','LCD menus (12864, 16 characters per line)'],
   ['[force_move] enable_force_move: True','SYNC_GANTRY needs SET_KINEMATIC_POSITION'],
   ['[screws_tilt_adjust] / [bed_mesh] + adaptive_margin: 5','leveling / meshing'],
   ['[probe] / [resonance_tester]+[adcx345]','see 3.3 / optional shaper calibration'],
  ],[62*mm,102*mm]),
  CODE('[include klipper-e3-r2d2/macros/01_state.cfg]\n... 02 .. 15 ...\n[include klipper-e3-r2d2/menus/lcd_menues.cfg]\n'
       '-- at the END of printer.cfg; macros first, menus last'),
  H2('3.3 Z-probe variants'),
  *B('Stock probe with offsets (MicroProbe !PC14, x/y offset): works 1:1',
     'BLTouch/3DTouch: [probe] with pin + offsets; samples_tolerance 0.15-0.2 against single dirty points',
     'Inductive/capacitive: same section; mind the sensing distance on PEI spring steel',
     'Klicky/Euclid: works — docking macros are yours; mesh runs via BED_MESH_CALIBRATE',
     'No probe: mesh + LEVEL_BED_SCREWS unavailable; level via [bed_screws], Z-offset by hand'),
  H2('3.4 Filament sensor variants'),
  CODE('[filament_switch_sensor filament_sensor]\nswitch_pin: !PC15 # YOUR pin\npause_on_runout: False\n'
       'runout_gcode: _FILAMENT_RUNOUT\ninsert_gcode: _FILAMENT_INSERTED'),
  *B('Motion sensors (BTT Smart) may add runout_distance: 3.0',
     'Without a sensor everything else runs fine — runout simply never triggers'))


chapter('B','Appendix B: Power &amp; electrics (SKR mini E3 v3.0, Pi)',
  P('Voltage domains, safe supply for the Pi Zero 2 W and Neopixels, the UART serial link, multi-PSU ground rules '
    'and silent-fan mods. Based on the BTT wiring guide and BTT/community findings; verify every rail with a '
    'multimeter before connecting anything.'),
  H2('4.1 The voltage map'),
  CENT(d_power_tree()),CAP('Everything starts at one 24 V PSU. The question is only: who builds the 5 V rails?'),
  H2('4.2 What the onboard 5 V buck can (not) do'),
  *B('<b>Onboard buck of the SKR mini E3 v3.0: ~1 A max</b> (community consensus; BTT\'s wiring guide says the board '
     'is NOT capable of powering a Raspberry Pi — their UART diagram explicitly says "power it separately with 5 V").',
     'Pi Zero 2 W + 5 Neopixels from the board 5 V sits right at that limit — the instability you see matches a '
     'marginal 5 V rail (brown-out → SD corruption risk).',
     '<b>Official upgrade path:</b> the green <b>Neo-PWR1 jumper</b> selects the 5 V source — onboard buck OR the '
     'plug-in <b>BTT DCDC Mode V1.0 module</b> (MP1584, ~3 A ideal; BTT documents up to 30 Neopixel). Alternative: '
     'any good external 24V→5V buck ≥3 A from the 24 V rail.'),
  H2('4.3 Target wiring: one 24 V source, dedicated 5 V rails, one ground star'),
  CENT(d_supply_target()),CAP('Recommended: DCDC/buck from the 24 V PSU for the Pi — no second mains device, star ground stays simple'),
  CODE('MULTI-SUPPLY GOLDEN RULES\n'
       '1 Tie ALL V- (GND) of every supply/buck to ONE star point — common reference\n'
       '2 NEVER parallel the +5 V (or +24 V) of two different sources — undefined currents, dead regulators\n'
       '3 SW_USB jumper on the SKR: REMOVE — stops USB-5 V fighting the board 5 V (backfeed)\n'
       '4 Fuse each 5 V rail; Pi wiring >= 24 AWG, wiring short + thick\n'
       '5 Measure every rail BEFORE first connect: 5.0-5.2 V, correct polarity, no shorts to GND\n'
       '6 External 5 V PSU instead of a buck? Same rules — and its housing must not bridge the DC rails'),
  H2('4.4 Powering the Pi Zero 2 W — the three options'),
  TBL(['Option','How','Verdict'],[
   ['from the SKR 5 V','5 V + GND from the board','✗ ~1 A limit is already spent — NOT recommended (that is your instability)'],
   ['USB PWR-IN (micro-USB)','5 V >= 2.5 A from the buck/PSU','✓ cleanest: own cable, keeps the Pi-side polyfuse path, no GPIO pins loaded'],
   ['GPIO pins 2 (5V) + 6 (GND)','direct into the header','✓ ok from a measured, well-regulated rail — bypasses the Pi polyfuse: only with a fused/steady source'],
  ],[44*mm,52*mm,68*mm]),
  H2('4.5 UART instead of USB (TX/RX link)'),
  CENT(d_uart()),CAP('Pi GPIO14/15 cross over to the TFT port of the SKR mini E3 v3.0 — 3 wires, no flaky USB cable'),
  CODE('# Pi: /boot/config.txt -> enable_uart=1\n'
       '# dtoverlay=disable-bt (PL011 UART on GPIO 14/15)\n'
       '# /boot/cmdline.txt -> remove: console=serial0,115200\n'
       '# (or: sudo raspi-config -> Interface -> Serial -> hardware YES, login shell NO)\n'
       '\n'
       '# Klipper MCU firmware (make menuconfig):\n'
       '# STM32 -> STM32G0B1 -> Serial (on USART2 PA3/PA2) -> bootloader 28 KiB\n'
       '\n'
       '[mcu]\nserial: /dev/ttyAMA0\nbaud: 250000\nrestart_method: command'),
  P('Flash the UART firmware once via SD card (BTT GitHub ships prebuilt images). Afterwards the USB-C port is only '
    'needed for recovery. Pin numbers: verify against the BTT pinout PDF of your board revision.'),
  H2('4.6 Neopixels safely on external 5 V'),
    *B('<b>1000 µF electrolytic</b> across +5 V/GND at the first pixel — eats the inrush when the strip lights up',
     '<b>330-470 Ω series resistor</b> right before DIN — protects pixel 1 from data ringing',
     '<b>common ground with the SKR is mandatory</b> — otherwise the 3.3 V data has no reference and pixels glitch',
     'long wires or ghost pixels → add a 74AHCT125 level shifter (3.3 → 5 V data)',
     'your 5 pixels: worst case 5 × 60 mA = 0.3 A (full white) — a ≥3 A buck has plenty of headroom for more'),
  H2('4.7 Silent fan mods'),
  TBL(['Mod','Wiring','Notes'],[
   ['24 V silent fans','plug &amp; play into FAN0/1/2','simplest — FAN ports run at the 24 V input rail'],
   ['12 V fans (Noctua…) via buck','buck 24V→12V; fan+ from the buck, fan− into the board FAN port (low-side switched)','common ground comes free (same PSU) — verify polarity with a multimeter first'],
   ['electronics-bay fan','small fan on the electronics housing','keeps drivers + buck cool — cheap insurance for long prints'],
  ],[44*mm,66*mm,54*mm]),
  P('Hotend heatsink fan: keep it at 100% whenever the hotend is hot (the macro system already enforces this) — a '
    'slowed silent fan there buys heat-creep jams.'),
  H2('4.8 First-power-on checklist'),
  *B('buck output measured: 5.0-5.2 V BEFORE the Pi or any pixel is connected',
     'continuity: every V− lands on the star point (GND-Pi ↔ GND-SKR beeps)',
     'NO continuity between separate +5 V rails','SW_USB jumper removed, Neo-PWR1 set to your 5 V source',
     'all joints soldered + heat-shrunk; no stray strands; wires not pinched in the frame',
     'boot order: 24 V PSU → SKR → buck rails stable → Pi'),
  H2('4.9 Where do I connect what? (quick reference)'),
  TBL(['Signal / Load','Comes from','Goes to','Watch out'],[
   ['Pi Zero 2 W, 5 V','DCDC/buck 5 V (>=2.5 A)','micro-USB PWR (best) or GPIO 2+6','GPIO path bypasses the Pi polyfuse'],
      ['Neopixel data','SKR pin PA8 (3.3 V)','330-470 Ohm -> DIN of pixel 1','74AHCT125 for long wires'],
   ['UART serial','Pi GPIO 14/15','TFT port RX/TX (crossover)','GND mandatory - verify BTT pinout'],
   ['Filament sensor','5 V + GND (SKR)','signal -> !PC15','pause_on_runout: False'],
   ['Silent fans 12 V','buck 24V->12V','fan+ from buck, fan- to FAN port','low-side switching - polarity!'],
  ],[36*mm,38*mm,48*mm,42*mm]))


chapter('C','Appendix C: First start &amp; updates',
  *B('upload the folder → includes at the end of printer.cfg → RESTART',
     'console: "Macro system OK: all 19 modules loaded and current (build %s)"' % _R2VER,
     '~10 s later: boot sound','SHOW_STATUS → mode, material, overrides',
     'Maintenance &gt; Tests &gt; Sound demo / Self test'),
  H2('Updating to a new build'),
  *B('Stop the printer, Klipper and all package writers; make an independent backup first.',
     'Use the standalone tools/r2_safe_update.py bootstrap for older installations or update.sh --safe from .107c onward. Supply the explicit ZIP, independently checked SHA-256, expected version, package directory and maintenance confirmation.',
     'The staged updater retains the previous package and validated ZIP. It does not restart services; its two renames are not an atomic exchange. See docs-notes/UPDATE-TRANSAKTION.md for commands and recovery.',
     'The legacy update.sh invocation without --safe is a different, non-transactional path.'),
  H2('Daily health check'),P('SELF_TEST (sound, sensor, probe) + SHOW_STATUS before long prints.'))


chapter('R','Current release: offline corrections',
  P('Version ' + _R2VER + ': source and tests reconciled; physical printer acceptance remains separate.'),
  H2('Generator queue and image selection'),
  P('A waiting job remains in the queue while printer and RAM status are checked. Clear removes waiting jobs but leaves a dispatched build running. STOP requests cooperative cancellation and also clears waiting jobs. A build can fail to reach a cancellation point and partial files can remain; inspect them before use. This is not a printer-wide reservation against outside clients.'),
  P('Defekte Auftraege: N means saved queue records cannot be read or have an invalid format. Their records and private inputs are retained for inspection; other valid jobs can continue. The watcher log identifies affected jobs. The read-only tools/r2_durable_queue.py --data-dir ~/printer_data lists up to 100 recent jobs and does not repair them. Explicit Clear or STOP can remove waiting jobs and their private copies; back up anything needed for inspection first. A damaged or inaccessible database can still block the whole queue.'),
  P('Lithophane, ColorPic and Stencil confirmation is bound to the displayed slot and image name. If the list changes, confirm the new image again. Unsafe names and final symbolic links are refused at the covered paths. A different image can still replace a file under the same name; this is not an image-revision lock.'),
  P('Texture MAP image selection: Img: next/clear cycles the current root image page. Wait for the image-ready confirmation before Apply; a newer request invalidates the previous browser pick. After failure or a watcher restart during selection, select again. Legacy unconfirmed browser picks must be reselected. The queue compares the confirmed image revision and SHA-256 with the copied bytes; if they differ, select it again. This is not a file reservation. An explicit MAP parameter or stored texture_map remains unchanged.'),
  P('Image input limits: Lithophane, Stencil, ColorPic, StringArt PHOTO and raster Plotter read regular files up to 16 MiB, 2,000,000 source pixels and 8192 pixels per side. Decoded output is limited to 1,000,000 pixels; Plotter is full resolution. PNG supports ordinary and Adam7-interlaced images: grayscale 1/2/4/8/16 bits, palette 1/2/4/8 bits, RGB and alpha 8/16 bits. The generators reduce 16-bit samples to 8-bit RGB before further processing. Transparent PNG pixels and partially transparent edges are composited on white, also for Texture MAP. JPEG must be 8-bit with one or three components; baseline uses a coefficient-plane limit, and progressive uses Pillow from the normal update dependencies. Successful decoding cannot guarantee that all progressive scans are present: an artificially terminated damaged file can be accepted as a partial image. Texture MAP uses Pillow and has the same file, side and source limits, but no subsampling so the 1,000,000-pixel output limit applies. Resize or export unsupported images. Limits do not guarantee performance or file provenance; inspect partial outputs after errors.'),
  P('Shutdown evidence: the temperature-logging watchdog no longer issues independent firmware restarts. The separate MCU recovery ladder can restart eligible faults when enabled; SET_RECOVERY MODE=off disables that ladder. Old installations may still have the independent restart. Temperature logs do not prove electrical safety.'),
  P('The SD listing guard retries a vanished entry without deleting files or links. Other I/O errors refuse selection. update.sh installs the guard link before restart; manual extraction requires python3 tools/r2_install_sd_guard.py first. Offline tests do not replace physical validation.'),
  P('Shutdown snapshots have a raw log and a comment-only .log.gcode download copy. Do not select diagnostic files for printing. A .gcode suffix is not a print lock. The watcher needs disk space and write access. The generated LCD list is rechecked after Klipper restarts when idle.'),
  H2('Perspektivische Bahn- und Stiftvorschau (.85)'),
  P('Nach einem Generator- oder Pre-Print-Auftrag liegt das Bild nach Möglichkeit neben dem Ergebnis: '
    'zu Teil.gcode gehört Teil.gcode.png.gcode. In Mainsail herunterladen und nur die letzte Endung '
    '.gcode entfernen; das Bild lässt sich dann als PNG öffnen. Das Bild ist keine Druckdatei und '
    'wird aus dem internen Browser und der LCD-Druckdateiliste ausgeblendet. OBJ-Bilder zeigen '
    'die Kanten des exportierten Netzes.'),
  P('Die Ansicht zeigt erkannte Extrusionsbahnen in Perspektive, ohne künstliche Glättung. '
    'Bei R2-Stiftplots zeigt sie Zeichenlinien und Punkte statt Filament; angehobene Fahrten fehlen. '
    'Eine orange Leiste weist auf unbekannte Maschinenzustände oder veränderbare Stifteinstellungen hin. '
    'Große Bahndaten und OBJ-Punkte werden vorübergehend auf Datenträger ausgelagert. '
    'Mehr Beispiele, Namensregeln und Fehlersuche stehen in VORSCHAU.pdf.'),
  P('Legacy 26.36 output names keep their tool in the new history. Unknown old parameters are marked TexX, Runknown, BlkX or FrmX, not guessed. Existing files are not renamed.'),
  H2('Retraction priority and start errors'),
  P('Live &gt; Retraction &gt; Retract priority releases individual pins or all pins. Release does not change the current native value; a later applicable file or profile command may change it. Pins also clear at print start and cleanup via _LIVE_RESET, and on firmware restart.'),
  P('A partial heating failure with a held SD reader can leave heater targets set; inspect the printer, file and targets. The offline M117 simulation does not prove that every installed firmware accepts the message text.'),
  H2('File preview and start context'),
  P('Preview cards now replace missing values instead of keeping another file\'s values. Deferred selection previews '
    'are checked against the current dialog, file revision and held reader before they are applied. If a selection '
    'changed, select the intended file again. This is not an exclusive lock against outside writers and has not '
    'been validated on a physical printer.'),
  H2('26.67 Smooth: real Virtual-SD calibration'),
  P('The Smooth LCD entry now queues a separately confirmed SD file: one slow solid adhesion layer with '
    'a contacting 2mm brim, followed by the original XY/E/feed measuring strokes on layer two. '
    'Creation does not heat, select or start a file. The existing FLOW error hook is mandatory. '
    'The top-level Kalib SD controls provide real Pause/Resume/Cancel, bounded Z adjustment and fan. '
    'Completed-result math uses the successful file snapshot, not subsequently edited menu values. '
    'The legacy direct console macro remains, and other calibration tools are NOT all migrated. '
    'See docs-notes/SMOOTH-SD-26.67.md. No physical adhesion or printer acceptance claim.'),
  H2('26.66 Smooth calibration: balance each line retraction'),
  P('The legacy direct Smooth macro now restores the preceding two millimetre retraction after travel '
    'and before the next measuring stroke. The first stroke is already primed and receives no extra recovery. '
    'Measuring geometry, PA/Smooth values, test feeds and the final retract remain unchanged. '
    'This does not complete the general calibration Virtual-SD, brim or live-control migration, '
    'and is not a hardware acceptance claim.'),
  H2('26.65 Exact disjoint-component support intersections'),
  P('Previously rejected large MultiPolygon intersections may now use a conservative spatial index over existing '
    'disjoint polygon components. Each candidate pair is intersected exactly, under unchanged native per-pair '
    'and cumulative budgets. Exact reassembly is bounded, boundary-only contacts and holes are retained. '
    'No source ring is split, simplified or snapped; no fragment is dropped. Small admitted overlays keep '
    'their original native path. This is not a complete Botanicals set approval.'),
  H2('26.64 Full update package and support-mask resource guards'),
  P('The update is a full committed product snapshot under klipper-e3-r2d2/, not a Bricks-only difference checkpoint. '
    'Version stamps and SHA256 sidecar belong to the same archive. Support-mask overlays have explicit '
    'coordinate/work/storage budgets; rejected candidates are not simplified or truncated. ALL Botanicals '
    'remain the task. No complete original set is approved, no printer was contacted or started.'),
  H2('Botanicals, Blocks and the host robot personality'),
  P('Bricks > Botanicals: select plant, posture and quantity, then choose Teile erzeugen twice. '
    'The separate Bricks > Botanicals Sets menu leads to loading the source-set search, not assembly instructions. '
    'Available catalogue parts are queued as separate plate jobs; missing parts, quantities and reasons '
    'are listed in the batch README and manifest. A report is retained even if no part can be created. '
    'Freigabe: the user released all original Botanicals on 2027-01-02. The catalogue lists 46 sets; 41 have a stored '
    'parts list, and for 5 sets (10371-1, 11515-1, 11516-1, 11519-1, 11522-1) it is missing until an online fetch; '
    'missing parts are reported as missing in the batch README. '
    'Teilebericht and R2 Eigenentwurf remain separate options. No print starts automatically.'),
  P('Bricks > Online > Formel 1 (Sets) lists 44 sets: the themes Formula 1 Series 1 and 2 plus every set with "Formula 1" in its name. Sets are queued like the other catalogues; the list is filled after Quelle laden.'),
  P('Tools > Blocks offers STL model or direct print. STL voxelizes deposited toolpaths with strict modal state. '
    '1..8 mm per axis, 0.1-mm grid. Excludes tagged auxiliary structures, refuses unknown state/arcs. '
    'Model only: inspect/repair, re-slice, regenerate supports. No original support G-code replayed.'),
  P('Host audio has 21 event/mood names and 33 conversational variants, based on the approved .33 timbre. '
    'No MCU beeper-pin commands on host paths, including missing-helper paths. '
    'SET_IDLE_SOUNDS ENABLE=1 opts into rare cold-idle chatter, guarded and OFF by default. '
    'First call after 30 cold-idle minutes, later intervals 30-90 minutes. '
    'SET_SOUND_THEME ENABLE=1 selects an original space fanfare, not a movie recording.'),
  H2('26.36: additive filename migration'),
  P('Direct Range/Texture exports: Range-V03a-Object--L2-8--TX.gcode or '
    'Texture-V04a-Object--L2-8.gcode. Tool first, no underscores, prior tags at the back. '
    'Double hyphens delimit history; a source named Part-L2-5 is not misread as a prior Range. '
    'Full names retained; a/b/c variants, then aa/ab, never overwrite existing results. '
    'A private temporary file is completed before atomic no-clobber publication. '
    'Filesystems without hard links fail explicitly. Old files remain selectable and counted. '
    'Pilot only: other generators, Cake, previews and Toolchain final names remain legacy. '
    'No existing files or user presets renamed; register task 20 is NOT fully closed.'),
  H2('Texture library'),
  P('113 patterns, 216 fixed presets: many include a gentler sanft variant. '
    'Variants change scale and amplitude, not merely a random seed. See TEXTURING.pdf for '
    'actual preset tables and rendered pattern previews.'),
  H2('Audio and live tuning'),
  P('Setup/Update: Keep, Beeper, Jack or HDMI. System > Audio changes the persisted runtime source. '
    'Jack/HDMI use host expressive signed 16-bit mono WAV, 22050 Hz, with ALSA device selection. Missing devices warn; '
    'they do not fall back to MCU PWM. Optional service environment: R2_AUDIO_KLINKE_DEVICE / R2_AUDIO_HDMI_DEVICE.'),
  P('Live Speed (%) scales feed rates; Velcap (mm/s) is independent. FILE_INFO reports length-weighted '
    'dominant feature feeds, not guaranteed physical speed. Fan modes: SCALE and HARD. Clamp/bridge boost '
    'are retired; legacy settings are retained only for compatibility.'),
  H2('Zwischenstand .107v - limited offline tests only'),
  P('Range, Blocks and Texture now use an asynchronous durable intake before the watcher. Only the saved confirmation acknowledges a commit. Other generators are not covered. The Range spiral index and generator hold were corrected. See docs-notes/ZWISCHENSTAND-107v.md. No printer or power-loss validation.'),
  H2('Historical intermediate .107u'),
  P('Selected offline tests cover parser, queue recovery and one synthetic spiral. This is not printer validation. Pre-confirmation queue intake remains lossy. See docs-notes/ZWISCHENSTAND-107u.md.'),
  H2('Historical intermediate .107t'),
  P('Range, Blocks, Texture, Scale, Twist, Mirror, Cake, Mold, Toolchain, Stencil, Lithophane, ColorPic and plot sources use a persistent queue after the saved confirmation. An interrupted running job is not replayed. Other generator requests can still be lost before they are handled. Verify the selected output and machine settings for your test.'),
  H2('Generators, textures, Range and Web'),
  P('Eight active label fonts; retired PIXEL maps to SMOOTH. No Label Flip. Frame backplate is exactly '
    'three layers; fit uses 0.15 mm clearance per side. Spiral-vase angle unwrap and per-object texture state are implemented but not printer-validated; '
    '5x5 blur and MAP tiling are available. Range layer detection is an estimate; end layers beyond the detected count are rejected. WebSocket uses JSON-RPC 2.0, '
    'full object names and merged deltas; HTTP fallback after a missing 3-second handshake.'),
  P('The R2 LED subsystem is removed. Hardware appendix wiring is legacy electrical reference only. '
    'Current-release notes supersede older historical UI descriptions. See MANUAL.md for the current detailed reference.'))

doc=Doc(os.environ.get('R2_MANUAL_PDF_OUTPUT') or os.path.join(os.path.dirname(__file__),'..','docs','handbuecher','MANUAL.pdf'))
doc.build(E)
print('MANUAL.pdf built (illustrated user handbook, %s)' % _R2VER)
