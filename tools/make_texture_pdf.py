#!/usr/bin/env python3
"""TEXTURING.pdf — the documentation of the R2-D2 texture tool (user
request, .136m round): how the wall displacement works, the EXACT mapping
of every setting, the patterns with previews sampled from the REAL
pattern functions (tools/r2_texture.py _build_patterns - not redrawn,
the images ARE the code output), and the current library presets listed per
pattern (the counts and presets are read from the active code/config).

Content basis: tools/r2_texture.py (_build_patterns, apply_texture,
pattern() cylinder mapping, fuzzy disc), macros/17_generator.cfg
(_GEN_PRESET + variable_texture_lib - the preset values are READ from
the config, one truth), macros/12_maintenance.cfg (TEXTURE_APPLY),
menus/lcd_menues.cfg (Pre-Print > Mods > Texture).
"""
import ast
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame,
                                Paragraph, Spacer, Table, TableStyle,
                                PageBreak, CondPageBreak, KeepTogether)
from reportlab.platypus.flowables import Flowable, Image
from reportlab.lib.utils import ImageReader
from PIL import Image as PILImage, ImageDraw, ImageFont

# ---------------------------------------------------------------- fonts ----
FD = '/usr/share/fonts/truetype/dejavu/'
pdfmetrics.registerFont(TTFont('DVS', FD + 'DejaVuSans.ttf'))
pdfmetrics.registerFont(TTFont('DVSB', FD + 'DejaVuSans-Bold.ttf'))


def _tfont(sz, bold=False):
    return ImageFont.truetype(FD + ('DejaVuSans-Bold.ttf' if bold
                                    else 'DejaVuSans.ttf'), sz)

BLUE = colors.HexColor('#1c4e8c'); LBLUE = colors.HexColor('#e8f0fa')
ORANGE = colors.HexColor('#e07b00'); GRAY = colors.HexColor('#58595b')
LGRAY = colors.HexColor('#f2f2f2'); GREEN = colors.HexColor('#1e7d32')
RED = colors.HexColor('#b3261e'); PURPLE = colors.HexColor('#6a3fb5')
TEAL = colors.HexColor('#00706b')

S = {
 'title': ParagraphStyle('t', fontName='DVSB', fontSize=25, leading=30, textColor=BLUE, alignment=1),
 'sub':   ParagraphStyle('s', fontName='DVS', fontSize=13.5, leading=19, textColor=GRAY, alignment=1),
 'h1':    ParagraphStyle('h1', fontName='DVSB', fontSize=20, leading=26, textColor=BLUE, spaceBefore=12, spaceAfter=2, keepWithNext=1),
 'h2':    ParagraphStyle('h2', fontName='DVSB', fontSize=15, leading=21, textColor=BLUE, spaceBefore=16, spaceAfter=7, keepWithNext=1),
 'p':     ParagraphStyle('p', fontName='DVS', fontSize=12, leading=18, spaceAfter=7, allowWidows=0, allowOrphans=0),
 'b':     ParagraphStyle('b', fontName='DVS', fontSize=12, leading=17.5, leftIndent=12, spaceAfter=5, allowWidows=0, allowOrphans=0),
 'code':  ParagraphStyle('c', fontName='DVS', fontSize=10.6, leading=15.4, backColor=LGRAY, borderPadding=5, leftIndent=6, spaceAfter=8),
 'cap':   ParagraphStyle('cap', fontName='DVS', fontSize=10.3, leading=14.6, textColor=GRAY, alignment=1, spaceBefore=3, spaceAfter=8),
 'ts':    ParagraphStyle('ts', fontName='DVSB', fontSize=10.2, leading=13.8, textColor=colors.white),
 'tc':    ParagraphStyle('tc', fontName='DVS', fontSize=10.2, leading=13.8),
 'end':   ParagraphStyle('end', fontName='DVSB', fontSize=13, leading=18, textColor=BLUE, alignment=1),
}

def H1(t): return [CondPageBreak(60*mm), Paragraph(t, S['h1'])]
def H2(t): return [CondPageBreak(46*mm), Paragraph(t, S['h2'])]
def P(t):  return Paragraph(t, S['p'])
def B(*items): return [Paragraph('•&nbsp; ' + i, S['b']) for i in items]
def CODE(t): return Paragraph(t.replace('\n', '<br/>').replace(' ', '&nbsp;'), S['code'])
def CAP(t): return Paragraph(t, S['cap'])

def TBL(headers, rows, widths):
    data = [[Paragraph(x, S['ts']) for x in headers]]
    for row in rows:
        data.append([Paragraph(c, S['tc']) for c in row])
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), BLUE),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, LBLUE]),
        ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#9db3cc')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]))
    return t

class Doc(BaseDocTemplate):
    def __init__(self, fn):
        super().__init__(fn, pagesize=A4,
                         leftMargin=17*mm, rightMargin=17*mm,
                         topMargin=16*mm, bottomMargin=16*mm,
                         title='R2-D2 Texturing — Struktur-Prägung auf der Objektwand',
                         author='R2-D2 Macro System')
        f = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id='f')
        self.addPageTemplates([PageTemplate(id='pt', frames=[f], onPage=self._deco)])

    def _deco(self, canv, doc):
        canv.saveState()
        canv.setStrokeColor(BLUE); canv.setLineWidth(0.7)
        canv.line(17*mm, 285*mm, 193*mm, 285*mm)
        canv.setFont('DVS', 8.2); canv.setFillColor(GRAY)
        canv.drawString(17*mm, 287.2*mm, 'R2-D2 Macro System · Texturing — Struktur-Prägung auf der Objektwand')
        canv.drawRightString(193*mm, 287.2*mm, _R2VER)
        canv.setFont('DVS', 8.6)
        canv.drawCentredString(105*mm, 9.5*mm, 'Seite %d' % doc.page)
        canv.restoreState()


# ------------------------------------------------- the REAL pattern code ---
import r2_texture
from r2_version import VERSION as _R2VER

# the library presets, read from the ONE truth (macros/17_generator.cfg)
_here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_cfg = open(os.path.join(_here, 'macros', '17_generator.cfg'),
            encoding='utf-8').read()
_m = re.search(r'^variable_texture_lib: (.+)$', _cfg, re.M)
LIB = ast.literal_eval(_m.group(1))
SEAM_LIB = ast.literal_eval(re.search(r'^variable_texture_lib_seam: (.+)$', _cfg, re.M).group(1))
LIB.update(SEAM_LIB)

EXAMPLE_R = 30.0      # preview object: cylinder radius 30mm ...
EXAMPLE_H = 60.0      # ... and 60mm tall (stated in every caption)
CIRC = 2.0 * math.pi * EXAMPLE_R

def k_n_for(preset):
    """the exact k/n computation from apply_texture for the preset values"""
    k = max(1, min(240, int(round(CIRC / float(preset['texture_scale'])))))
    n = max(1, min(400, int(round(EXAMPLE_H / float(preset['texture_zsize'])))))
    return k, n

def _map_img():
    """a demo image for the MAP pattern (gradient + ring + lettering)"""
    im = PILImage.new('L', (220, 150), 128)
    dr = ImageDraw.Draw(im)
    for x in range(220):
        dr.line([(x, 0), (x, 150)], fill=int(70 + 120 * x / 220.0))
    for r in range(56, 20, -4):
        dr.ellipse([110 - r, 80 - r, 110 + r, 80 + r],
                   outline=int(30 + r * 2))
    try:
        fnt = ImageFont.truetype(FD + 'DejaVuSans-Bold.ttf', 40)
        dr.text((58, 96), 'R2', fill=240, font=fnt)
    except Exception:                                   # noqa: BLE001
        dr.text((70, 100), 'R2', fill=240)
    return im

def render_pattern(name, preset, width=220):
    """sample the REAL _build_patterns function of this preset into a
    shaded preview (light from top-left, dark = deep, bright = raised)"""
    k, n = k_n_for(preset)
    img = r2_texture._map_prepare(_map_img()) if name == 'MAP' else None
    # the preview image is the unwrapped cylinder: 330px ~ circumference,
    # 220px ~ height - pass the pixel aspect so form-true patterns
    # (parquet slats, laminate boards) keep their REAL shape (R265.2)
    W = int(width)
    H = round(W * 2 / 3)
    pats = r2_texture._build_patterns(k, n, int(preset['texture_seed']), img,
                                      ar=(H / max(1, n))
                                         / (W / max(1, k)))
    fn = pats[name]
    hm = [[0.0] * W for _ in range(H)]
    for py in range(H):
        t = 1.0 - py / float(H - 1)          # image top = pattern top
        for px in range(W):
            s = px / float(W - 1)
            hm[py][px] = max(-1.0, min(1.0, fn(s, t)))
    im = PILImage.new('L', (W, H))
    px_ = im.load()
    for y in range(H):
        for x in range(W):
            v = hm[y][x]
            # relief shading: base gray from the height, slope light
            dx = (hm[y][min(W - 1, x + 1)] - hm[y][max(0, x - 1)]) * 0.5
            dy = (hm[min(H - 1, y + 1)][x] - hm[max(0, y - 1)][x]) * 0.5
            g = 0.52 + 0.42 * v + 0.55 * dx + 0.55 * dy
            px_[x, y] = max(0, min(255, int(g * 255.0)))
    return im

def pat_img(name, preset, width_mm=118, pixels=220):
    import io
    im = render_pattern(name, preset, width=pixels)
    buf = io.BytesIO()
    im.save(buf, format='PNG')
    buf.seek(0)
    aspect = im.size[1] / float(im.size[0])
    img = Image(buf, width=width_mm * mm, height=width_mm * mm * aspect)
    img.hAlign = 'CENTER'
    return img


# ----------------------------------------------------- pattern texts ------
PAT_TXT = {
 'RIDGES': 'Vertikale Rippen um den Umfang, deren Tiefe sanft mit der Höhe '
   'atmet (zwei Wellen über die Objekthöhe). <b>k</b> Rippen exakt verteilt, '
   'nahtlos am Umfang. Der Klassiker für Lampenschirme und Vasen.',
 'WAVES': 'Schräge Wellen: Sinus über (s·k + t·n) - die Wellen laufen spiralförmig '
   'um das Objekt, überlagert von einer breiten Grundwelle in Z. Organisch, '
   'wie Wasser am Zylinder.',
 'GRID': 'Kreuzgitter: Sinus in s × Sinus in t - erhabene Kreuzpunkte mit '
   'tiefen Feldern dazwischen. Regelmäßige Polster-Optik.',
 'HATCH': 'Diagonale Schraffur (Dreieckwelle, weich geklemmt), Richtung k/n - '
   'Strichbündel in einer Ebene, leicht moduliert über die Höhe.',
 'CHECKER': 'Weichkantiges Schachbrett: 2k × 2n Zellen, Parität entscheidet '
   'hoch/tief, Kanten per Smoothstep in BEIDEN Achsen (druckbar - keine '
   'harten Stufen). Der Umfangs-Versatz trifft genau eine Zellgrenze.',
 'HEX': 'Überlagerte Sinusse in s und t (t mit Kosinus-Versatz) - ein '
   'fließendes, wabenartiges Moiré ohne harte Kanten.',
 'HONEYCOMB': 'Echte sechseckige Zellen mit regelmäßiger Hex-Distanznorm; '
   'innen erhabene Fläche, außen klare Fuge. Gerade Perioden schließen '
   'sowohl den Zylinderumfang als auch die Z-Höhe.',
 'BASKET': 'Geflochtenes Muster: Zellparität (Zelle in s + Zelle in t) '
   'entscheidet über/unter, Kanten ausgeprägt - Korboptik mit sichtbarem '
   'Kreuz der Latten.',
 'ROPE': 'Gedrehtes Seil: DREI Stränge (R224), tanh macht flachgewölbte '
   'Stränge mit tiefen runden Rillen - der Schlag kommt über n Umläufe '
   '(Z-Größe).',
 'PLANKS': 'Längsbretter mit tiefen vertikalen Rillen, versetzten '
   'Stoßfugen je Brett und zurückhaltender, nach oben gestreckter Maserung.',
 'BRICKS': 'Ziegel: 2n Reihen, gerader und versetzter Verband im Wechsel, '
   'Steinfläche erhaben, Fugen tief, plus raue Noise-Textur pro Stein.',
 'SANDSTONE': 'Geschichteter Sandstein: zwei überlagerte, geseedete Noise-'
   'Bänder (grob k×n + fein 5k×5n). Körnig, mineralisch, reproduzierbar '
   '(gleicher Seed = gleiches Bild).',
 'CONCRETE': 'Sichtbeton: Grundrauschen plus Poren-Noise - Werte über 0.86 '
   'stanzen Löcher in die Fläche (Auswaschungen).',
 'CLAY': 'Handgeformte Tonerde: drei breite, weiche Dellen (Gauß-Kreise) auf '
   'dem periodischen Gitter - die Dellen schließen über die Naht, plus '
   'Grundversatz.',
 'CREPE': 'Crepe-Papier: feines Noise (4k×4n), amplitude moduliert mit der '
   'Diagonalwelle - körniger Griff mit Richtung.',
 'FABRIC': 'Gewebe: Sinus hoch 3 (scharfkantige Rillen) in s, plus 15 % '
   'Noise-Aufrauung - Leinen-/Köperstruktur in Umfangsrichtung.',
 'PLUSH': 'Plüsch: feines, hochfrequentes Noise (5k×5n, mindestens 6) um den '
   'Neutralpunkt 0.42 - dichtes, kurzfloriges Pelz-Muster.',
 'HILBERT': 'ECHTE HILBERT-KURVE (R265): die fraktale raumfüllende Kurve '
   'der Ordnung 3 als durchgehende Wandlinie, gekachelt über das Feld - '
   'die Gänge zwischen den Wänden bilden ein zusammenhängendes Labyrinth, '
   'die Kurve schließt sauber über alle Kachelgrenzen.',
 'SCRATCH': 'Anisotrope Kratzer: gestrecktes grobes Noise quer + feines '
   'Noise längs (k/2 × 4n und 2k × 6n) - gebürstetes, verkratztes Metall.',
 'GLITCH': 'Digitale Fehler: pro Band (Zeile) ein geseedeter KONSTANTER '
   'Versatz - ganze Schichten stehen versetzt („geschmolzene" Layer). '
   'Bänder ohne Fehler (r2 &gt; 0.45) bleiben glatt.',
 'KNIT': 'GESTRICKT (R238): geschachtelte V-Schleifen in versetzten '
   'Spalten - die Beine jeder Masche wölben sich über die Reihe darunter. '
   'Optionaler Musterwinkel 3°; standardmäßig ohne Tilt.',
 'FLUTED': 'GERIFFELT (R238): vertikale halbrunde Kanneluren - läuft der '
   'Länge nach, killt Z-Banding auf Zylindern (antike Säulenoptik).',
 'BARK': 'BAUMRINDE: wandernde Längsfissuren teilen breite erhöhte '
   'Borkenplatten; langsame periodische Verformung und sparsame '
   'Querbrüche vermeiden bloße Sinusstreifen.',
 'SCALES': 'SCHUPPEN (R238): versetzt überlappende gewölbte Schindeln - '
   'Reptilienlook mit griffiger Haptik.',
 'FACETS': 'FACETTEN (R238): Rauten-Relief - vier weiche Dreiecke pro '
   'Zelle treffen sich auf einem Gratkreuz. Modern, clean, futuristisch.',
 'MACRAME': 'MAKRAMEE (R238): zwei gedrehte Schnur-Familien kreuzen sich '
   'zum Netz - eine Familie windet auf, die andere ab, die Kreuzungen '
   'lesen sich als Knoten.',
 'STONEWALL': 'NATURSTEINMAUER (R265): unregelmäßige Blockbreiten in '
   'acht Bettreihen, Stoßfugen versetzt - Bett- und Stoßfugen als tiefe '
   'Mörtelrille, Steinoberflächen leicht gewölbt und per Noise getönt.',
 'RUBBLE': 'BRUCHSTEIN (R265): Voronoi-Zerlegung in unregelmäßige '
   'Findlinge mit breitem Mörtelbett - jeder Stein eine gewölbte Fläche '
   'mit eigenem Ton, Fugen tief und unregelmäßig wie natürlicher Bruch.',
 'TILES': 'FLIESEN (R265): plane Steinflächen mit angefasten Kanten auf '
   'tiefer Fuge - der Heller-Dunkele-Umschlag sitzt NUR auf der Fliese, '
   'die Fuge bleibt sauber ausgespart (kein Ton in der Fuge).',
 'PARQUET': 'PARKETT CHEVRON (R265): Fischgrät-Diagonalbretter, deren '
   'Richtung je Spalte kippt - V-Fugen an den Stößen, Kantenfugen entlang '
   'der Diagonalen, ruhige Holzfläche dazwischen.',
 'LAMINATE': 'LAMINAT (R265): regelmäßige Dielen mit V-Fase an den '
   'Längskanten, versetzten Stoßfugen und feiner Längskörnung - der '
   'saubere, schmale Bruder der PLANKS-Bretter.',
 'MAZE': 'LABYRINTH (R265): echter Irrgarten - ein zufälliger Spannbaum '
   'über das Zellgitter, die stehengebliebenen Wände werden zu erhabenen '
   'Graten; ALLE Gänge hängen zusammen (perfektes Labyrinth), nahtlos '
   'über die Periodengrenzen.',
 'PERFORATION': 'LOCHBLECH (R265.3): runde Dellen im versetzten Raster '
   '- die Sieb-/Trittplatten-Optik. Bewusst Dellen statt Durchbrüche: '
   'die Wand bleibt geschlossen, der Druck bleibt dicht.',
 'VENT': 'LÜFTUNGSGITTER (R265.3): quadratische Aussparungen im '
   'versetzten Raster - Gehäusebelüftung, Lautsprecherabdeckung. Das '
   'Gegenstück zu FLIESEN: vertieft statt erhaben, versetzt statt '
   'bündig.',
 'CARBON': 'CARBON 2/2-KÖPER (R265.3): diagonale Webbänder mit '
   'Glanz-Wechsel - die klassische Carbonfaser-Twill-Optik. Zell- und '
   'Bandperioden schließen auf beiden Nähten exakt.',
 'PINDOTS': 'NOPPENMATRIX (R265.3): echte Halbkugel-Kappen im '
   'quadratischen Raster auf flachem Grund - griffige Deko- und '
   'Bedienfeld-Optik. Kappenprofil mit endlicher Randsteigung '
   '(druckbar, keine Senkrechte).',
 'OCTAGONS': 'OKTAGON-ZELLEN (R265.3): die 4.3.8.4-Kachelung - '
   'erhabene Oktagone mit angefasten Rändern, kleine Quadrat-Inseln in '
   'den Ecken, tiefe Fugen dazwischen. Geseedete Größenvariation '
   '(variabler Zelldurchmesser).',
 'CHAINLINK': 'MASCHENDRAHT (R265.3): zwei Drahtfamilien unter 45°, '
   'an den Kreuzungen über/unter verwoben (Korb-Parität je Raute) - '
   'der klassische Zaun-Look, rund gewölbte Drähte, tiefe Maschen.',
 'NETGRID': 'NETZGEWEBE (R265.3): runde Fäden umlaufend und hoch, '
   'Knoten an den Kreuzungen, dazwischen tiefe offene Maschen - '
   'Fischnetz-Optik. (MAKRAMEE ist dicke gedrehte Schnur, GRID ein '
   'flaches Kreuzgitter.)',
 'RINGS': 'JAHRESRINGE (R266.2): Holz QUER - die Wachstumsringe laufen als '
   'horizontale Bänder um das Objekt (der Stamm von der Seite). Jeder Ring '
   '= weites Frühholz + schmale dunkle Spätholzrinde; die RingGRENZEN '
   'wandern (dünnes Jahr neben dickem), feine Strahlen ziehen um den '
   'Umfang. ZSIZE bestimmt den Ringabstand.',
 'OAK': 'EICHE GROB (R266.2): Die Faser läuft hoch, kräftige wandernde '
   'PORENSTRICHE bündeln sich und teilen sich - das Eichen-Signatur-Merkmal '
   '- über breiten Flammenwellen. Poren als Schwellwert-Rillen (tief, '
   'sparsam), das ganze Porenfeld wandert seitlich.',
 'BEECH': 'BUCHE FEIN (R266.2): Das stille Holz - sehr feine dichte '
   'vertikale Faser, fast keine Poren, eine sanfte weite Undulation. Von '
   'weitem glatt, aus der Nähe fein masert. Kleinere Tiefe als Eiche.',
 'KNOT': 'MASERWIRBEL (R266.2): Die vertikale Faser weicht um geseedete '
   'Astrieb aus; jeder Ast trägt eigene konzentrische Ringe. Torus-'
   'Distanzen (mm-echt via AR) + Gauß-Wirbel - die Maserung fließt um den '
   'Knoten wie echtes Holz.',
 'OLDBARK': 'ALTER BAUMSTAMM (R266.2): Lange ausgefranste Rindenplatten in '
   'TIEFEN Furchen - das Deep-Relief-Schaustück (R266: mit Tiefe 2-3.5mm '
   'fahren, relatives E reitet die Flanken). Anisotropes Wrapped-Voronoi: '
   'Zellen strecken sich entlang der Faser, Kanten wandern, Platten '
   'splittern (Querbrüche).',
 'LEATHER': 'LEDER GEPOLSTERT (R266.2): Rauten-Steppung - geschwollene '
   'Kissen zwischen den Nähten, eine Rille entlang jeder Naht, feines '
   'Narben-Korn überall. mm-echte 45-Grad-Diagonalen (AR-skaliert); beide '
   'Gitterphasen ganzzahlig periodisch in s UND t.',
 'ORANGE': 'ORANGENHAUT (R266.2): Bewusstes MIKRO-Relief - unregelmäßige '
   'Dellen, wo zwei Noise-Oktaven übereinstimmen, dazwischen weite ruhige '
   'Plateaus. Kein Raster (PINDOTS) und kein Samt (PLUSH): die '
   'einseitigen Schwellwert-Dellen machen den Schief-Kick. Kleine Tiefe '
   'fahren (0.10-0.25mm)!',
 'CRACKS': 'TROCKENRISSE (R266.2): Schlamm-Netz - die Platten wölben sich '
   'sanft, die Risse sind SCHMALE tiefe V-Furchen mit wandernder Breite '
   '(je Punkt gedithert - Schlamm reißt nie im Raster). Die Fuge ist der '
   'Star: anders als MAZE (gleiche Gänge überall) dominieren die Platten '
   'die Fläche.',
 'WRINKLE': 'GROBE KNITTERFALTEN (R266.2): Große weiche Falten mit SCHARFEN '
   'Graten - zwei Oktaven Ridged-Noise (|n-0.5| = Messer-Kämme), längs '
   'gestreckt, von einer langsamen ganzzahligen Diagonal-Welle geneigt. '
   'CREPES lautes Geschwister: ~8x längere Autokorrelation.',
 'HEARTS': 'HERZMUSTER (R266.3): Erhabene Herzen im versetzten Raster - das '
   'Zuckerkisten-Ornament. Das Herz ist die implizite Klassik '
   '((x²+y²-1)³ - x²y³ < 0), in mm-quadratischen Zellen gemessen und mit '
   'Smoothstep angeschrägt (druckbar). Der Inhalt bleibt klar der '
   'Zeilengrenze fern - der Stagger springt am Z-Wrap nicht.',
 'GOLF': 'GOLFBALL (R266.3): Dichte halbkugelige Dimples, versetzt, ohne '
   'Saum - die aerodynamische Haut. Geschwister-Sortierung: '
   'PERFORATION = kleine Löcher mit Saum, PINDOTS = erhabene Kappen, '
   'GOLF = die Dellen dominieren. Kappenprofil (1-d²)^0.62 hält die '
   'Steigung am Rand endlich.',
 'BASKETBALL': 'BASKETBALL (R266.3): Glatte breite KANÄLE über feinem '
   'Noppengrus. Die Kanäle schlängeln sich sanft (nur ganzzahlige '
   'Wobble-Frequenzen - der Wrap bleibt zu), die Noppen sind '
   'geschwellter Value-Noise (rund, nahezu gleichhoch, dichter und '
   'weicher als ORANGENHAUT).',
 'RAUFASER': 'RAUFASER (R266.3): Der deutsche Klassiker - flache '
   'Papierfläche mit spärlichen kurzen Faser-Chips in zwei Skalen, '
   'zufällig orientiert (eine Familie längs, eine quer). Von fern '
   'ruhig, in der Hand griffig; bewusst NICHT Noise-überall (das ist '
   'SANDSTEIN).',
 'ROOFTILES': 'DACHZIEGEL (R266.3): Überlappende Reihen mit Falz - '
   'Panzerziegel-Look. Jede Lagerfuge ist ein steiles Schattental, der '
   'Bauch dazwischen schwillt an, und der Seitenfalz läuft als '
   'durchgehende Nut mit Wulst daneben - kerzengerade durch ALLE '
   'Lagen (kein Versatz: der Unterschied zu ZIEGELMAUER).',
 'CROCHET': 'HÄKELWERK (R266.3): Bulky Handarbeit - runde Knoten im '
   'versetzten Raster, weiche Arme, die zum Maschengitter spannen, und '
   'TIEFE Maschenaugen dazwischen (die Garnaussparungen, die Häkeln '
   'neben STRICKMASCHE offen machen). Alles gerundet, Stagger gerade '
   'gezogen, Inhalt fern der Zeilengrenze.',
 'MAP': 'Bildprägung: automatische Hintergrundklassifikation (Otsu + Rand-Voting) - '
   'die Hintergrundmaske ergibt Nullversatz; ein weicher Übergang '
   'federt das Motiv zum Hintergrund aus. '
   'TILE = endlose gespiegelte '
   'Wiederholung, ONCE = einmal komplett herum, seitenverhältnis-echt, '
   'Position oben/mittig/unten.',
}
# Runtime/LCD catalogue is the source of truth, not a frozen 55-pattern list.
def _catalogue_value(name):
    return ast.literal_eval(re.search(r'^variable_' + name + r':\s*(\[.*?\])', _cfg, re.M | re.S).group(1))

PAT_ORDER = _catalogue_value('tx_codes')
for _code, _name, _desc in zip(PAT_ORDER, _catalogue_value('tx_names'), _catalogue_value('tx_descs')):
    PAT_TXT.setdefault(_code, _name + ': ' + _desc)



def presets_for(pattern):
    out = []
    for name in sorted(LIB):
        d = LIB[name]
        if d['texture_pattern'] == pattern and d['texture_mode'] == 'BUMPS':
            out.append((name, d))
    return out


def main():
    flow = []
    A = flow.append

    # ------------------------------------------------------------- cover --
    A(Spacer(1, 10*mm))
    A(Paragraph('R2-D2 Texturing', S['title']))
    A(Paragraph('Struktur-Prägung auf der Objektwand', S['sub']))
    A(Spacer(1, 6*mm))
    A(P('Dieses Handbuch dokumentiert das Texture-Werkzeug (Pre-Print &gt; '
        'Mods &gt; Texture): wie die Wandverschiebung arbeitet, das EXAKTE '
        'Mapping jedes Parameters, alle %d Muster mit Vorschaubildern - '
        'die Bilder sind direkt aus den echten Musterfunktionen gesampelt, '
        'nicht neu gezeichnet - und %d fertige Vorlagen einschließlich der separat angebotenen Z-Naht-Vorlagen. Die Vorschaubilder sind Algorithmus-Simulationen, keine '
        'Fotos und keine Zusage eines bestimmten Druckergebnisses.'
        % (len(PAT_ORDER), len(LIB))))
    A(P('<b>Experiment Oberseite:</b> Im Texture-Menü Oberseite AN wählen und '
        'BUMPS mit einem normalen prozeduralen Muster verwenden. Die tatsächlichen '
        'als Top surface markierten Extrusionsbahnen erhalten ein räumliches, '
        'mit der Wand geteiltes Materialfeld und bis zu 0,12 mm Z-Relief. '
        'Nicht mit FUZZY, DISPLACE, MAP, Nahtmustern, Tilt oder Blur kombinieren. '
        'Fehlende oder nicht unterstützte Slicer-Markierungen führen zu einer Fehlermeldung ohne Ergebnisdatei. Höhere '
        'Folgeextrusion und bestimmte kombinierte XYZ-Reisen werden abgelehnt. '
        'Druckbett, Bauteilhöhe, benachbarte Bauteile, Reisen, Düsenfreiheit und '
        'Firmware-Retract sind damit nicht allgemein kollisionsgeprüft. '
        'Vorschau prüfen, zunächst nur unter Aufsicht auf einem Teststück drucken; '
        'die physische Druckbarkeit ist nicht nachgewiesen.'))
    A(Spacer(1, 3*mm))
    A(TBL(['Ebene', 'Was'], [
        ['Modus FUZZY', 'Zufällige Wandverformung (Fuzzy-Skin): jeder '
         'Außenwand-Vertex wandert mit Wahrscheinlichkeit Dichte um bis zu '
         'Dicke in eine Zufallsrichtung. Kein Muster, reines Rauschen.'],
        ['Modus DISPLACE', 'Tiefer Wandversatz mit Delta bis 25 mm; Musterwahl wie bei BUMPS, Bildprägung über MAP. Siehe nächstes Kapitel.'],
        ['Modus BUMPS', 'Deterministische Musterfunktion verschiebt die '
         'Außenwand radial - %d Muster, gesteuert durch SIZE/ZSIZE/DEPTH/DIR/SEED.'
         % len(PAT_ORDER)],
        ['%d Muster' % len(PAT_ORDER), 'Gerichtete Reliefs und Materialfelder: Bretter, '
         'Rindenfissuren, Ziegel, Wellen, Hex-Zellen, Korb, Seil, Plüsch, '
         'Schuppen, Kanneluren sowie weitere textile, geometrische, '
         'Rausch- und Bildmuster.'],
        ['%d Vorlagen' % len(LIB), 'Fertige Looks unter Vorlagen im Texture-Menü - '
         'die Z-Naht-Vorlagen stehen im eigenen Menü, mit Größe, Z-Teilung, Tiefe '
         'und Seed; die separate FUZZY-Presetreihe bleibt bestehen.'],
    ], [30*mm, 126*mm]))
    A(Spacer(1, 4*mm))
    A(P('<b>Wo:</b> LCD Pre-Print &gt; Tools &gt; Texture (und der Web-LCD '
        'Spiegel). <b>Wann:</b> nach dem Slicen auf der fertigen, '
        'ungetaggten oder getaggten G-Code-Datei - das Werkzeug schreibt '
        'eine eigene Datei mit dem Zusatz des Musters. Eine erneute Anwendung '
        'erzeugt eine weitere Variante; bereits erzeugte Dateien bleiben erhalten.'))

    # This chapter intentionally precedes the large catalogue: it explains
    # the distinction between a displacement mode and a picture map.
    flow.extend(H1('Displacement und Bild-Mapping · Schritt für Schritt'))
    A(P('<b>Ja: DISPLACE ist ein vorhandener Modus des Texture-Werkzeugs.</b> '
        'MAP ist dagegen ein auswählbares Muster, das ein Bild benötigt. '
        'DISPLACE kann mit einem prozeduralen Muster wie BARK oder mit MAP '
        'verwendet werden; MAP funktioniert auch im Modus BUMPS. Es wird '
        'eine neue G-Code-Datei erzeugt, nicht das ursprüngliche 3D-Modell neu geslict.'))
    flow.extend(H2('A · Tiefes Relief aus einem Muster'))
    flow.extend(B('1. Quelldatei im Dateibrowser auswählen. Dann <b>Pre-Print &gt; Tools &gt; Texture</b> öffnen.',
        '2. Unter <b>Mode</b> „Displacement (Delta)“ auswählen; unter <b>Pat</b> ein Muster auswählen.',
        '3. <b>Delta</b> einstellen: am Drehknopf 0,5–25 mm in 0,5-mm-Schritten; ohne vorherigen Wert 2 mm. Zum Kennenlernen klein anfangen.',
        '4. Richtung IN/OUT und Seed bei Bedarf wählen. Mit <b>Apply</b> und erneuter Bestätigung in die Queue geben. Eine Toolchain kann den Schritt über <b>+ Add to chain</b> übernehmen.',
        '5. Auf die Queue-Fertigmeldung warten und die neu erzeugte Datei im Ausgabeordner prüfen; der ursprüngliche G-Code bleibt erhalten.'))
    A(P('Die Engine wertet ein Muster auf der Wand aus und verschiebt die XY-Bahn '
        'entlang einer geschätzten Wandnormalen. Die Größe Delta ist die '
        'Amplitude, nicht eine garantierte fertige Tiefe am Bauteil. '
        'Bei prozeduralen Mustern wird die Höhenphase im DISPLACE-Modus auf '
        'Z=0 festgehalten: derselbe Musterschnitt wird über die Höhe fortgesetzt. '
        'Das Bildmuster MAP ist davon ausgenommen und verwendet die Bildhöhe.'))
    A(P('Die Materialmenge wird für abgelegte XY-Züge anhand der geschriebenen '
        'und ursprünglichen Sehnenlänge angepasst. Explizite Rückzüge und '
        'Rückförderung werden gesondert behandelt; Firmware-Retracts und '
        'Makrobewegungen sind daraus nicht vollständig bestimmbar. Eine neue '
        'Wandzahl, Stütze oder ein neues Infill werden nicht geslict.'))
    flow.extend(H2('B · Eigenes Bild als Relief (MAP)'))
    flow.extend(B('1. Ein Bild im SD-Bildbrowser auswählen. Die Auswahl wird für das Werkzeug bereitgestellt; ein bereits eingetragenes Img kann durch Drücken zunächst gelöscht und danach die neue Auswahl übernommen werden.',
        '2. Wieder Texture öffnen, Mode <b>Displacement (Delta)</b> oder <b>Bumps</b> wählen und bei Pat <b>MAP</b> einstellen. Unter Img die gewählte Datei übernehmen.',
        'Das MAP-Bild darf höchstens 16 MiB groß sein. Die Queue kopiert es beim Speichern. Wird es dabei geändert, erscheint ein Fehler und der Auftrag wird nicht gespeichert; Bild neu auswählen und erneut starten.',
        '3. <b>Map: TILE</b> wiederholt und spiegelt das Bild über Umfang und Höhe. <b>Map: ONCE</b> legt es einmal um den Umfang; mit <b>Pos</b> oben, mittig oder unten platzieren.',
        '4. Bei DISPLACE Delta, bei BUMPS Depth einstellen; Richtung kontrollieren. Apply zweimal bestätigen und das erzeugte Ergebnis betrachten.'))
    A(P('Das Bild wird in Graustufen umgerechnet; Transparenz wird auf weißem '
        'Hintergrund zusammengesetzt. Ein Otsu-Schwellwert und die Helligkeit '
        'am Bildrand bestimmen automatisch die Hintergrundklasse. Die '
        'Vordergrundwerte werden gewichtet und mit einem weichen Filter '
        'behandelt. Daher bedeutet „weiß“ nicht allgemein „erhaben“: das '
        'Ergebnis hängt vom erkannten Hintergrund und von IN/OUT ab. Ein '
        'kontrastreiches Motiv mit ruhigem Rand ist leichter vorhersagbar.'))
    A(P('Der vorbereitete Hintergrund ergibt Nullversatz. An Motivkanten '
        'entsteht durch die weiche Filterung bewusst eine schmale '
        'Übergangszone. Bei ONCE können unterschiedliche Bildränder an '
        'der Umfangsnaht sichtbar werden; ein ruhiger Rand hilft.'))
    A(P('Bei ONCE bestimmt das Bildseitenverhältnis zusammen mit dem '
        'geschätzten Umfang die Bildhöhe; sie wird auf die Objekthöhe '
        'begrenzt. Bei TILE wird gespiegelt wiederholt. Projektion, Wandseite '
        'und ggf. Clamp an der Bettgrenze sind Schätzungen. Ein komplexes, '
        'konkaves oder mehrteiliges Objekt kann das Motiv verzerren.'))
    flow.extend(H2('C · Welche Vorlagen gibt es wirklich?'))
    A(P('Die integrierte Vorlagen-Bibliothek und die separat aufgeführten '
        'Z-Naht-Vorlagen sind BUMPS-Vorlagen, keine fertige DISPLACE- oder '
        'Bildsammlung. Beim Laden setzen sie den Modus auf BUMPS. Man kann '
        'eine Vorlage laden, anschließend DISPLACE erneut auswählen und '
        'Delta einstellen; das ist eine eigene Kombination, kein mitgeliefertes '
        'DISPLACE-Preset. Nachprüfen, welches Muster dabei aktiv ist.'))
    A(P('Unter <b>My presets</b> lässt sich die aktuelle Einstellung speichern '
        'und später laden. Gespeichert werden Modus, Muster, Delta, Richtung, '
        'Seed und die aufgeführten Grundwerte, aber derzeit <b>nicht</b> '
        'Bilddatei, TILE/ONCE, Bildposition, Blur oder Tilt. Diese Einstellungen '
        'nach dem Laden ausdrücklich prüfen und gegebenenfalls erneut wählen.'))
    A(P('Im DISPLACE-Modus sind Around, Height, Blur und Tilt im aktuellen '
        'LCD-Menü nicht eingeblendet. Bereits gespeicherte Werte können '
        'dennoch in die Berechnung eingehen; deshalb für reproduzierbare '
        'Ergebnisse diese Werte vor dem Umschalten in BUMPS kontrollieren. '
        'Größere Deltas können Bettgrenzen, Wandkontakt oder Überhänge '
        'problematisch machen; das Werkzeug führt keine vollständige '
        'Kollisions- oder Druckbarkeitssimulation durch.'))

    # ------------------------------------------------- how it works ------
    flow.extend(H1('1 · Wie die Prägung arbeitet'))
    A(P('Das Werkzeug läuft als Nachbearbeitung auf der G-Code-Datei. '
        'Grundprinzip in BUMPS: jeder Vertex der <b>Außenwand</b> wird '
        'entlang der Bewegungs-Normalen verschoben -'))
    A(CODE('nx = ox · pattern(x, y, z) · sign(amp)\n'
           'ny = oy · pattern(x, y, z) · sign(amp)'))
    A(P('mit (ox, oy) = Normale des jeweiligen Bewegungssegments. Das '
        'Muster wird in <b>Zylinderkoordinaten um das Objekt</b> '
        'ausgewertet:'))
    A(CODE('s = atan2(y - cy, x - cx) / 2pi      (Umfang 0..1)\n'
           't = (z - minz) / hoehe               (Hoehe 0..1)\n'
           'pattern(s, t)  ->  -1 .. +1'))
    A(P('(cx, cy) ist das Ausschluss-Objektzentrum (exclude-object center) '
        'oder der Wand-Schwerpunkt. Weil s und t normiert sind und die '
        'viele Musterfunktionen periodisch sind, können sie am Umfang '
        'und an der Oberkante geschlossen laufen. Bei MAP ONCE hängt '
        'die Naht vom Bild ab.'))
    A(P('Verschoben werden Außenwand-Züge (Outer wall und alle Aliase - '
        'Perimeter, External perimeter, Wall-outer). Bei BUMPS und DISPLACE '
        'können erkannte Innenwände dem Relief folgen. Ohne erkennbare Außenwand '
        'greift gegebenenfalls der Fallback für extrudierende Bahnen. Der Bettbereich klemmt alle verschobenen Punkte '
        '(clamped, wird gezählt und gemeldet).'))
    A(P('In FUZZY entscheidet ein geseedeter Zufallsgenerator pro Vertex: '
        'mit Wahrscheinlichkeit Dichte (% ) wandert der Punkt um bis zu '
        'Dicke (mm) in eine Zufallsrichtung innerhalb eines Kreises um die '
        'Originalposition. FUZZY braucht keine Z-Information, BUMPS '
        'erfordert Z-Bewegungen in der Datei (ehrliche Fehlermeldung '
        'sonst).'))

    # ------------------------------------------------------- mapping -----
    flow.extend(H1('2 · Das exakte Mapping der Einstellungen'))
    A(P('Umfang und Höhe des OBJEKTS werden geschätzt: Umfang aus gemessenen '
        'Wandschleifen, ersatzweise aus der gesamten Wandweglänge pro Schicht '
        '(Fallback 2·pi·8 mm), Höhe = '
        'Z-Spanne. Daraus und aus den vier Muster-Parametern folgen die '
        'Gittergrößen:'))
    A(CODE('k = clamp(round(Umfang / SIZE),     1, 240)   Rippen am Umfang\n'
           'n = clamp(round(Hoehe  / ZSIZE),    1, 400)   Wiederholungen in Z\n'
           'effektive Groesse = Umfang / k      (mm pro Rippe)\n'
           'effektive Hoehe   = Hoehe  / n      (mm pro Wiederholung)'))
    A(P('SIZE und ZSIZE sind Richtwerte: das Werkzeug setzt IMMER ganze '
        'Rippen bzw. Wiederholungen (deshalb nahtlos) und meldet die '
        'effektiven Größen im Abschlussbericht.'))
    A(Spacer(1, 2*mm))
    A(TBL(['Parameter (LCD)', 'Bereich', 'Wirkung'], [
        ['Modus', 'FUZZY / BUMPS / DISPLACE', 'Zufall, Muster oder tiefer Wandversatz'],
        ['Dicke (FUZZY)', '0.1-1.0 mm', 'Maximaler Zufallsversatz pro Vertex'],
        ['Dichte (FUZZY)', '10-100 %', 'Anteil der verschobenen Vertices'],
        ['Muster (BUMPS)', '%d Muster' % len(PAT_ORDER), 'Die Musterfunktion (Kapitel 3)'],
        ['Tilt', 'OFF / ON', 'Standard OFF (0°); ON aktiviert den expliziten Winkel des gewählten Musters, nahtsicher und bündig am Z-Ende'],
        ['Abtastung (BUMPS)', 'max. 1.5 mm', 'Lange lineare Wandzüge werden unterteilt; die Materialmenge wird an die neue Weglänge angepasst'],

        ['Around (SIZE)', '3-80 mm', 'Richtwert Umfang -> k Rippen (ganz)'],
        ['Height (ZSIZE)', '0.5-200 mm', 'Richtwert Höhe -> n Wiederholungen (ganz, oben bündig)'],
        ['Depth (DEPTH)', '0.05-4 mm',
         'Verschiebetiefe = Amplitude der Prägung; ueber 1 mm = DEEP RELIEF '
         '(E folgt der echten Pfadlaenge, Steilflanken werden feiner zerlegt)'],
        ['Richtung (DIR)', 'IN / OUT', 'Vorzeichen: erhaben nach außen oder eingezogen'],
        ['Seed', '1-999', 'Zufallsbasis: Noise-Muster, Fugen-Versatz (Planks/Bricks), Glitch-Bänder. Gleicher Seed = gleiches Bild'],
        ['Bild (MAP)', 'Auswahl', 'Bildprägung mit automatischer Hintergrunderkennung; Details im Displacement-Kapitel'],
    ], [34*mm, 24*mm, 98*mm]))
    A(Spacer(1, 2*mm))
    A(P('<b>Tilt:</b> standardmäßig AUS (0°). Optionales Einschalten wendet '
        'den hinterlegten Winkel pro Muster über eine ganzzahlige Zahl von '
        'Helix-Umläufen an; Umfangsnaht und Oberkante bleiben geschlossen. '
        '<b>Abtastung:</b> BUMPS teilt lange lineare Außenwandsegmente auf '
        'maximal 1.5 mm, damit ein grobes Vase-Mesh mehrere Texturwerte je '
        'Zug erhält. Das erhöht die G-Code-Zeilen; die Extrusion folgt der veränderten Weglänge.'))
    A(P('<b>Depth in der Praxis:</b> 0.15-0.30 mm für feine Struktur, '
        '0.35-0.50 mm für markante Optik, darüber wird die Wand bei '
        'kleinen Radien wellig. Die erste Lage bleibt unberührt '
        '(unterstützt die Haftung), Travels werden nicht geprägt. Richtung und Tiefe '
        'werden übernommen; Vorschau und Schichthaftung vor dem Druck prüfen.'))

    # ------------------------------------------------------- catalogue ---
    flow.extend(H1('3 · Muster-Katalog mit echten Vorschauen'))
    A(P('Jedes Vorschaubild ist mit der Original-Musterfunktion des '
        'Werkzeugs erzeugt - Beispielobjekt Zylinder Ø 60 × 60 mm '
        '(Umfang %.1f mm), die Parameter des jeweils ERSTEN gelisteten '
        'Vorlagen-Presets, Schräglicht von links oben (hell = erhaben, '
        'dunkel = vertieft). Es ist eine normierte Funktionsvorschau, keine Simulation '
        'der Schichtbreite, Objektgeometrie oder des realen Druckergebnisses.'
        % CIRC))
    A(Spacer(1, 2*mm))
    _nopreset = []
    for pname in PAT_ORDER:
        ps = presets_for(pname)
        if not ps:
            # R246d: a pattern WITHOUT a library preset used to be skipped
            # silently - the catalog showed 21 of 27 while the build message
            # claimed 27. Every pattern gets its page now; a preset-less one
            # is illustrated with the tool's own defaults and SAID to be so.
            _nopreset.append(pname)
            first, fd = '(no library preset yet)', {
                'texture_scale': 10.0, 'texture_zsize': 6.0,
                'texture_amp': 0.30, 'texture_seed': 7,
                'texture_dir': 'OUT', 'texture_mode': 'BUMPS',
                'texture_pattern': pname}
        else:
            first, fd = ps[0]
        k, n = k_n_for(fd)
        block = []
        block += H2('%s  ·  z. B. „%s"' % (pname, first))
        block.append(pat_img(pname, fd))
        block.append(CAP('„%s": SIZE %.1f / ZSIZE %.1f / DEPTH %.2f / SEED %d '
                         '-&gt; k=%d Rippen, n=%d Wiederholungen am Beispiel'
                         ' (effektiv %.1f × %.1f mm)'
                         % (first, fd['texture_scale'], fd['texture_zsize'],
                            fd['texture_amp'], fd['texture_seed'], k, n,
                            CIRC / k, EXAMPLE_H / n)))
        block.append(P(PAT_TXT[pname]))
        rows = [[nm, '%.1f' % d['texture_scale'], '%.1f' % d['texture_zsize'],
                 '%.2f' % d['texture_amp'], str(d['texture_seed'])]
                for (nm, d) in ps]
        block.append(TBL(['Vorlage', 'SIZE', 'ZSIZE', 'DEPTH', 'SEED'], rows,
                         [52*mm, 22*mm, 22*mm, 22*mm, 20*mm]))
        A(KeepTogether(block))

    # --------------------------------------------------------- presets ---
    A(PageBreak())
    flow.extend(H1('4 · Die Vorlagen-Bibliothek (%d Looks)' % len(LIB)))
    A(P('Texture-Menü &gt; Vorlagen und Z-Naht Vorlagen: %d fertige Looks, benannt nach dem ' % len(LIB) +
        '<b>optischen Erscheinungsbild</b> (der Name sagt, was man sieht - '
        '„Rattan", nicht „BASKET 6/6"). Vorlagen sind schreibgeschützt: '
        'Laden geht, Löschen nicht; speichert man unter einem '
        'Vorlagen-Namen, wird der eigene Entwurf durchnummeriert.'))
    flow.extend(B('<b>Laden passt die Settings an und zeigt sie:</b> der Ladevorgang '
        'schreibt alle neun Werte (Modus, Dicke, Dichte, Muster, Around, '
        'Height, Depth, Richtung, Seed) und antwortet mit einer '
        'Kurzfassung - z. B. „Rattan (library) loaded: mode=BUMPS, '
        'pattern=BASKET, scale=6.0, zsize=6.0, amp=0.30, dir=OUT".',
        '<b>Ältere eigene Presets</b> aus Zeiten vor neueren Settings '
        'kennen deren Schlüssel nicht - sie laden ihre Werte und der '
        'Abschluss nennt ehrlich, wie viele Settings unverändert blieben '
        '(„6 setting(s) not in this preset (older save - kept as-is)"). '
        'Das ist die Antwort auf den Bilderrahmen-Fall: das alte Preset '
        'enthielt die Maße schlicht nicht.',
        '<b>Eigene Presets</b> speichert man im selben Menü (Presets &gt; '
        'Save) - eigene und Vorlagen teilen sich die Liste, eigene '
        'gewinnen bei Namensgleichheit.'))
    A(Spacer(1, 2*mm))
    rows = []
    for nm in sorted(LIB):
        d = LIB[nm]
        rows.append([nm,
                     d['texture_mode'],
                     d['texture_pattern'] if d['texture_mode'] == 'BUMPS' else '-',
                     '%.1f' % d['texture_scale'],
                     '%.1f' % d['texture_zsize'],
                     '%.2f' % d['texture_amp'],
                     str(d['texture_seed'])])
    A(TBL(['Vorlage', 'Modus', 'Muster', 'SIZE', 'ZSIZE', 'DEPTH', 'SEED'],
          rows, [46*mm, 18*mm, 30*mm, 17*mm, 17*mm, 17*mm, 15*mm]))

    # Every saved library look gets its own code-sampled image, not merely
    # the first look of each pattern. No imaginary preview for random modes.
    A(PageBreak())
    flow.extend(H1('4a · Alle Vorlagen einzeln ansehen'))
    A(P('Jede Abbildung zeigt die reale Musterfunktion mit den SIZE-, ZSIZE- und Seed-Werten '
        'der benannten Vorlage auf demselben Beispielzylinder. Die Helligkeit ist normiert; '
        'DEPTH und Richtung stehen im Text und bestimmen die reale Verschiebung. '
        'Es sind algorithmische Ansichten, keine fertigen Druckfotos.'))
    for nm in sorted(LIB):
        d=LIB[nm]
        if d['texture_mode'] != 'BUMPS':
            A(P('%s: %s – keine deterministische Musteransicht.' % (nm, d['texture_mode'])))
            continue
        pattern=d['texture_pattern']
        block=H2(nm+' · '+pattern)
        block.append(pat_img(pattern,d,width_mm=90,pixels=140))
        block.append(CAP('SIZE %.1f mm · ZSIZE %.1f mm · DEPTH %.2f mm · Richtung %s · Seed %s' %
                         (d['texture_scale'],d['texture_zsize'],d['texture_amp'],d.get('texture_dir','OUT'),d['texture_seed'])))
        A(KeepTogether(block))

    # ---------------------------------------------------------- fuzzy ----
    flow.extend(H1('5 · Die FUZZY-Modi (Zufallstextur)'))
    A(P('FUZZY verschiebt Wandpunkte zufällig innerhalb der eingestellten Dicke. '
        'Dichte bestimmt, wie viele Punkte verändert werden. Der Seed legt den '
        'Zufallsgenerator fest; gleicher Eingang und gleicher Seed sind reproduzierbar. '
        'Für eine feine Oberfläche mit geringer Dicke und Dichte beginnen.'))

    # ------------------------------------------- 6 complex geometry (R224) --
    flow.extend(H1('6 · Komplexe Geometrie'))

    def fig_square(preset_seed=23):
        """A SQUARE cross-section textured by the REAL rope pattern: the
        angle-based mapping works for any outline, not just circles."""
        import io
        import math as _m
        W, H = 620, 430
        im = PILImage.new('RGB', (W, H), 'white')
        d = ImageDraw.Draw(im)
        cx, cy, half = W // 2, H // 2, 130
        pats = r2_texture._build_patterns(12, 1, preset_seed, None)
        fn = pats['ROPE']
        amp = 16.0

        def outline(displace):
            pts = []
            for i in range(4 * 48):
                # walk the square perimeter: side + position on side
                side, u = i // 48, (i % 48) / 48.0
                if side == 0:
                    x, y = -1 + 2 * u, -1
                    nx_, ny_ = 0.0, -1.0
                elif side == 1:
                    x, y = 1, -1 + 2 * u
                    nx_, ny_ = 1.0, 0.0
                elif side == 2:
                    x, y = 1 - 2 * u, 1
                    nx_, ny_ = 0.0, 1.0
                else:
                    x, y = -1, 1 - 2 * u
                    nx_, ny_ = -1.0, 0.0
                th = _m.atan2(y, x)
                s = (th / (2 * _m.pi)) % 1.0
                v = fn(s, 0.35) if displace else 0.0
                pts.append((cx + (x + nx_ * v * 0.09) * half,
                            cy + (y + ny_ * v * 0.09) * half))
            return pts

        # angle rays every 30 degrees, labeled with s
        for deg in range(0, 360, 30):
            a = _m.radians(deg)
            x2, y2 = cx + _m.cos(a) * (half + 62), cy + _m.sin(a) * (half + 62)
            d.line([(cx, cy), (int(x2), int(y2))],
                   fill=(214, 222, 235), width=1)
            lx = cx + _m.cos(a) * (half + 84)
            ly = cy + _m.sin(a) * (half + 84)
            d.text((lx - 16, ly - 9), '%d°' % deg, fill=(150, 150, 150),
                   font=_tfont(16))
        # original outline (gray, dashed feel: thin)
        d.line(outline(False), fill=(170, 170, 170), width=2)
        # textured outline (blue, thick)
        d.line(outline(True), fill=(28, 78, 140), width=5)
        # center + label
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=(227, 123, 0))
        d.text((cx + 9, cy + 7), 'Zentrum (cy)', fill=(227, 123, 0),
               font=_tfont(17))
        d.text((cx + 9, cy + 28), 's = atan2(y−cy, x−cx)/2π',
               fill=(28, 78, 140), font=_tfont(18, True))
        buf = io.BytesIO(); im.save(buf, format='PNG'); buf.seek(0)
        img = Image(buf, width=140*mm, height=140*mm*H/float(W))
        img.hAlign = 'CENTER'
        return img

    def fig_stack():
        """Outer + inner wall: the SAME displacement vector at the same
        angle keeps the gap at one line width (R224 task 15)."""
        import io
        W, H = 620, 330
        im = PILImage.new('RGB', (W, H), 'white')
        d = ImageDraw.Draw(im)
        f = _tfont(18); fb = _tfont(19, True)
        # top: original stack (two parallel lines, gap)
        y0, y1, x0, x1 = 70, 106, 70, 400
        d.line([(x0, y0), (x1, y0)], fill=(28, 78, 140), width=5)
        d.line([(x0, y1), (x1, y1)], fill=(106, 63, 181), width=5)
        d.text((x1 + 14, y0 - 10), 'Außenwand', fill=(28, 78, 140), font=f)
        d.text((x1 + 14, y1 - 10), 'Innenwand', fill=(106, 63, 181), font=f)
        d.text((x0, y1 + 16), 'Abstand = eine Linienbreite', fill=(90, 90, 91),
               font=f)
        # displacement arrows (same vector at the same angle)
        for xa in (140, 230, 320):
            d.line([(xa, y0), (xa, y0 - 40)], fill=(30, 125, 50), width=4)
            d.polygon([(xa, y0 - 50), (xa - 6, y0 - 36), (xa + 6, y0 - 36)],
                      fill=(30, 125, 50))
            d.line([(xa, y1), (xa, y1 - 40)], fill=(30, 125, 50), width=4)
            d.polygon([(xa, y1 - 50), (xa - 6, y1 - 36), (xa + 6, y1 - 36)],
                      fill=(30, 125, 50))
        d.text((150, 8), 'gleicher Winkel ⇒ gleicher Musterwert ⇒ '
               'gleicher Verschiebevektor', fill=(30, 125, 50), font=fb)
        # bottom: both shifted (parallel again, gap kept)
        y0b, y1b = 240, 276
        d.line([(x0, y0b), (x1, y0b)], fill=(28, 78, 140), width=5)
        d.line([(x0, y1b), (x1, y1b)], fill=(106, 63, 181), width=5)
        d.text((x0, y1b + 16), 'Abstand bleibt: eine Linienbreite (gemessen, '
               'nicht behauptet)', fill=(90, 90, 91), font=f)
        # gap arrows
        for xb in (110, 250, 380):
            d.line([(xb, y0b), (xb, y1b)], fill=(227, 123, 0), width=3)
        buf = io.BytesIO(); im.save(buf, format='PNG'); buf.seek(0)
        img = Image(buf, width=140*mm, height=140*mm*H/float(W))
        img.hAlign = 'CENTER'
        return img

    A(P('Die Muster-Bibliothek wirkt, als wäre sie für Rundkörper gemacht - '
        'Rillen, Seil, Waben um einen Zylinder. Tatsächlich arbeitet das '
        'Mapping <b>winkelbasiert um das Objekt</b>, nicht '
        'bogenlängenbasiert oder gar kreisspezifisch. Dieses Kapitel '
        'dokumentiert, was daraus für komplexe Geometrie folgt - und wo '
        'die Grenzen liegen.'))
    A(fig_square())
    A(CAP('Ein QUADRATISCHER Querschnitt, geprägt mit der echten ROPE-'
          'Funktion (3 Stränge, 1 Verdrehung): der Musterwert hängt nur vom Winkel um das '
          'Zentrum ab - grau die Originalkontur, blau die verschobene. '
          'Eckige, konvexe und konkave Querschnitte arbeiten alle '
          'gleich, weil s = Winkel/2π auf jeder Kontur definiert ist.'))
    flow.extend(H2('6.1 Zylinderkoordinaten um das Objekt'))
    A(P('Jeder Wandpunkt (x, y, z) wird in Zylinderkoordinaten um das '
        'Objektzentrum (cx, cy) gelegt: s = atan2(y−cy, x−cx)/2π (0..1 '
        'umlaufend) und t = (z−z_min)·n/H (0..1 über die Höhe). Das '
        'Muster ist eine Funktion f(s, t) - der Winkel sagt, <b>wo um '
        'den Körper</b> der Punkt liegt, die Höhe sagt, <b>wo im '
        'Wiederholungszyklus</b>. Ein Quadrat mit gleichem Winkelintervall '
        'bekommt dieselbe Musterphase wie ein Kreis - nur eben auf '
        'abgewinkelten Kanten auseinandergezogen.'))
    flow.extend(H2('6.2 Ganze Wiederholungen: die Naht-freiheit'))
    A(P('k (Rillen umlaufend) und n (Wiederholungen in Z) sind <b>ganze '
        'Zahlen</b>: k = round(Umfang/Size) im Bereich 1..240, n = '
        'round(Höhe/ZSize) im Bereich 1..400. Der_mm-Wert ist eine '
        'Richtlinie - das Werkzeug snappt auf ganze Wiederholungen und '
        'meldet die effektive Größe („seamless: 9 ridges × 2 Z-repeats '
        '(eff. 8.4mm × 2.9mm)“). Genau das macht die Textur nahtfrei: '
        'der Umfang schließt nach k ganzen Perioden, die Höhe endet '
        'nach n ganzen Perioden - keine halben Rillen, kein Versatz am '
        'Schluss.'))
    flow.extend(H2('6.3 Das Zentrum: zwei Quellen'))
    A(P('Das Drehzentrum (cx, cy) kommt aus der besten verfügbaren Quelle: '
        '<b>EXCLUDE_OBJECT_DEFINE CENTER</b>-Zeilen (vom Slicer '
        'geschrieben, die genaueste Wahl) - sonst aus dem '
        '<b>Außenwand-Vertex-Schwerpunkt</b> der Datei. Bei mehreren '
        'Objekten zählt das erste Zentrum; ein drastisch '
        'asymmetrisches Teil verschiebt die Musterphase, aber nie die '
        'Naht-freiheit (k bleibt ganz).'))
    flow.extend(H2('6.4 Bögen und Extrusion'))
    A(P('Bögen werden in kurze G1-Sehnen zerlegt. Bei FUZZY, BUMPS und '
        'DISPLACE folgt die Materialmenge dem Verhältnis der ausgegebenen zur '
        'ursprünglichen XY-Sehnenlänge. Explizite Rückzüge und ihre '
        'Rückförderung bleiben unverändert; Firmware-Retracts sind nicht aus '
        'E-Werten ableitbar. Absolute E-Werte bleiben über nachfolgende '
        'Bewegungen und G92 E hinweg konsistent.'))
    A(P('<b>Einzelachsen:</b> Bei bekannten XY-Positionen ergänzt die Engine '
        'fehlende X- oder Y-Werte in Geraden und Bögen; I/J-Vollkreise ohne '
        'XY-Endpunkt sind ebenfalls möglich. Noch unbekannte Startkoordinaten '
        'werden nicht erfunden. Auch bei mehreren kleinen Objekten bleiben '
        'Objektzuordnung und modale Anfahrposition erhalten.'))
    A(P('Relative XYZ-Wege mit bekannten Startachsen sowie kompakte Achswörter werden intern umgerechnet.'))
    A(P('<b>Sicherheitsgrenzen:</b> Unbekannte Startachsen, Koordinaten-'
        'Resets ausser G92 E, Units-/Offset-/Toolwechsel und Bögen mit '
        'unbekannter Position werden abgewiesen. Auch manche gültige '
        'Slicerdateien fallen darunter. Der '
        'Dateistand wird vor Veröffentlichung anhand Identität und SHA-256 '
        'geprüft, aber andere Schreiber werden nicht gesperrt. Konturseite, '
        'Wandstärke und Kanalabstand sind Schätzungen, keine Kollisions- oder '
        'Druckgarantie. Die Extrusion kann in allen Texturmodi verändert werden. Ausgabe '
        'im Viewer prüfen; keine Hardwarevalidierung durch Offline-Tests.'))
    flow.extend(H2('6.5 Dialekte: Vase, Cura, Prusa (R152)'))
    A(P('Orca/Elegoo schreiben im Normalmodus „;TYPE:Outer wall", im '
        '<b>Vasen-/Spiralmodus</b> aber „;TYPE:Wall outer" - beides wird '
        'erkannt, ebenso Cura WALL-OUTER (über das kanonische '
        'APPLY_TYPE) und PrusaSlicers „External perimeter". Eine '
        'Spiral-Vase bekommt ihre Textur dadurch durchgehend entlang '
        'der Spiralwand, nicht nur in den Rest-Ebenen.'))
    flow.extend(H2('6.6 Ohne jede Markierung: der Lithophan-Fallback'))
    A(P('Dateien ohne erkannte extrudierende Außenwand (z. B. Lithophane, rohe '
        'Extrusions-Kunst) laufen im R175-Fallback: <b>jeder Pfad ist '
        'die Geometrie</b> - Umfang, Höhe und Zentrum werden über ALLE '
        'Extrusionsbewegungen gemessen, und die Textur prägt jeden '
        'Pfad. Die Datei-Kopfzeile sagt es, damit niemand rätselt, warum '
        'auch die Füllung Muster trägt.'))
    flow.extend(H2('6.7 Z-Verfolgung: Muster leben von der Höhe (R186)'))
    A(P('Ein BUMP-Muster ist nach Höhe platziert - aber Slicer-Dateien '
        'tragen Z nur am Schichtwechsel, nicht auf jedem Wandpunkt. Das '
        'Werkzeug erbt deshalb die letzte gesehene Höhe (cur_z_e): '
        'jede Bewegung mit Z aktualisiert sie, jeder Wandpunkt wertet '
        'seine Musterfunktion mit dieser Höhe aus. Vor R186 wertete der '
        'ganze Text den Wert 0 aus - ein fester Ring statt '
        'Höhenvariation; Dateien ganz ohne Z verweigern BUMPS '
        'aufrichtig („needs the layer heights"), FUZZY geht weiter '
        '(braucht keine Höhe).'))
    flow.extend(H2('6.8 Innenwände folgen der Prägung (.136v, R224)'))
    A(P('Eine unberührte Innenwand liegt eine Linienbreite hinter der '
        'Oberfläche - und <b>kappt die Täler</b> einer tiefen DIR=IN-'
        'Textur: das Muster wirkt ausgewaschen, weil die glatte '
        'Innenwand durch die Senken scheint. Seit .136v <b>folgen die '
        'Innenwände der Prägung</b>: derselbe Winkel ergibt denselben '
        'Musterwert, und die Verschiebung läuft entlang derselben '
        'Segment-Normale - der Wandstapel bewegt sich als <b>ein '
        'Körper</b>. Der Punkt-zu-Punkt-Abstand bleibt exakt eine '
        'Linienbreite (messtechnisch verifiziert, nicht angenommen), '
        'die Täler werden voll ausgeprägt, und der Wandkontakt bleibt '
        'gehalten. Läuft der Slicer eine Innenkontur entgegengesetzt '
        'zur Außenkontur (eine Festigkeits-Option mancher Slicer), '
        'erkennt das Werkzeug die Windung pro Schicht und dreht die '
        'Folge-Verschiebung zurück - ohne diesen Ausgleich würde die '
        'Innenwand WEG von der Außenwand wandern.'))
    A(fig_stack())
    A(CAP('Wandstapel-Following: derselbe Verschiebevektor (grün) trifft '
          'Außenwand und Innenwand im selben Winkel - der Abstand bleibt '
          'eine Linienbreite (orange), der Stapel bewegt sich als ein '
          'Körper. FUZZY bleibt dagegen Orca-treu: nur die Außenwand '
          'zittert, exakt wie Orcas Fuzzy Skin.'))
    flow.extend(H2('6.9 Richtung, Anfahrt und Grenzen'))
    A(P('Die Verschiebung läuft entlang der <b>linken Normale der '
        'Bewegungsrichtung</b> - lokal, pro Segment, ohne globale '
        'Richtungskorrektur. DIR=OUT/IN kehrt das Vorzeichen. Der erste '
        'Vertex einer Kontur und Nulllängen-Neustarts bleiben unversetzt '
        '(keine Anfahrt = keine Richtung, nichts wird erfunden). Punkte, '
        'die durch die Verschiebung außerhalb des Betts lägen, werden an '
        'die Bettgrenze geklemmt und gezählt (clamped). Alles, was '
        'keine Außenwand (bzw. folgende Innenwand) ist - Füllung, '
        'Ironing, Stützen - druckt exakt wie vom Slicer gekommen.'))
    flow.extend(H2('6.10 Die drei Namens-Presets (R224)'))
    A(P('Die Feldrunde .136v hat außerdem die Muster-Namentreue '
        'geschärft: <b>ROPE</b> ist jetzt ein echtes Drehtampen-Seil '
        '(drei Stränge, flache Rücken, runde Furchen - vorher waren es '
        'bis zu zehn diagonale Rillen), <b>BASKET</b> ein echtes '
        'Geflecht (durchgehende Bänder mit Über/Unter-Verschränkung - '
        'vorher punktförmige Erhebungen) und <b>CHECKER</b> ein echtes '
        'Schachbrett (Zellen wechselnd mit weichen Kanten an JEDER '
        'Grenze - vorher stufenartig und mit Höckern an den Ecken). '
        'Dazu gibt es drei feste Presets im LCD (Fixed presets &gt; '
        'Rope / Basket / Chess), die den BUMPS-Modus mit dem kompletten '
        'Parametersatz setzen - dieselbe Disziplin wie die '
        'Vorlagen-Bibliothek.'))

    # ------------------------------------------------------------ end ----
    A(Spacer(1, 6*mm))
    A(Paragraph('Ende · R2-D2 Texturing · Stand %s' % _R2VER, S['end']))

    doc = Doc(os.path.join(_here, 'docs', 'handbuecher', 'TEXTURING.pdf'))
    doc.build(flow)
    # R246d: the message must not claim more than the pages hold. A
    # preset-less pattern is documented but carries no ready look - both
    # numbers are said out loud.
    print('[ok] TEXTURING.pdf: %d pages, %d patterns (%d with library '
          'presets), %d presets'
          % (doc.page, len(PAT_ORDER), len(PAT_ORDER) - len(_nopreset),
             len(LIB)))
    if _nopreset:
        print('     no library preset yet: %s' % ', '.join(_nopreset))


if __name__ == '__main__':
    main()
