#!/usr/bin/env python3
"""Build the user-facing guide and a schematic from the active giftbox layout."""
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from r2_giftbox_geometry import _layout

ROOT = Path(__file__).resolve().parents[1]


def make(path):
    c = canvas.Canvas(str(path), pagesize=A4)
    W, H = A4
    c.setTitle('Geschenkverpackung - Bedienung und Faltentwurf')
    c.setFont('Helvetica-Bold', 21); c.drawString(43, H-55, 'Geschenkverpackung')
    c.setFillColor(colors.HexColor('#4b6073')); c.setFont('Helvetica', 11)
    c.drawString(44, H-75, 'Ein flach gedruckter Zuschnitt - Schachtel oder Tasche')
    c.setFillColor(colors.black); y = H-104
    def line(text, bold=False, indent=0):
        nonlocal y
        c.setFont('Helvetica-Bold' if bold else 'Helvetica', 9.5)
        c.drawString(45+indent, y, text); y -= 15
    line('1  Am Drucker auswaehlen', True)
    line('Generator > Gift packages: Box, Box mit Stecklaschen, Tasche oder Tasche mit zwei Laschen.', indent=10)
    line('Drei Groessen-Presets stehen bereit. Breite, Tiefe und Hoehe sind Nennmasse der', indent=10)
    line('Faltseiten, keine vermessenen Innenmasse. Das zuletzt geaenderte Mass hat Vorrang.', indent=10)
    line('Bei Bedarf verkleinert die Bettanpassung andere Masse oder dreht den Zuschnitt.', indent=10)
    y -= 6
    line('2  Falzen und Steckspiel einstellen', True)
    line('Fold auto waehlt die doppelte Duesenbreite. Wahlweise 0,2 bis 4 mm Falzzonenbreite.', indent=10)
    line('Der reale Wert ist mindestens eine Duesenbreite. Falzzonen bleiben eine Schicht dick;', indent=10)
    line('bei nur einer Schicht ist der ganze Zuschnitt gleich dick. Slot gap: 0 bis 2 mm.', indent=10)
    line('Slot gap ist eine Zugabe zur Schlitzgroesse; Duesenminimum und Raster runden diese.', indent=10)
    line('Layers, Material, Geschwindigkeit, Haftung und Ironing sind gesondert einstellbar.', indent=10)
    y -= 6
    line('3  Erzeugen und falten', True)
    line('Build blank speichert einen eigenen Queuejob. Das Ergebnis liegt im Ordner Giftbox.', indent=10)
    line('Nach dem Abkuehlen vorsichtig an den duennen Linien falten; Seiten und Boden schliessen.', indent=10)
    line('Die Laschen je nach Variante in die vorgesehenen Schlitze fuehren. Ohne Klebstoff geplant.', indent=10)
    line('Zuerst ein kleines Muster drucken und Verschluss, Biegbarkeit und Griff pruefen.', indent=10)
    y -= 9
    line('Beispielzuschnitt: BOXLOCK, W30 x T30 x H30 mm (schematisch)', True)
    layout = _layout(30,30,30,'BOXLOCK',.4,.5)
    x0,y0=50,140
    scale=min(490/layout['width'],185/layout['height'])
    c.saveState();c.translate(x0,y0);c.scale(scale,scale)
    c.setLineWidth(.5/scale);c.setFillColor(colors.HexColor('#dcebf5'));c.setStrokeColor(colors.HexColor('#234157'))
    for x1,y1,x2,y2 in layout['solids']:c.rect(x1,y1,x2-x1,y2-y1,stroke=1,fill=1)
    c.setFillColor(colors.white);c.setStrokeColor(colors.HexColor('#c65b47'))
    for x1,y1,x2,y2 in layout['holes']:c.rect(x1,y1,x2-x1,y2-y1,stroke=1,fill=1)
    c.setDash(3/scale,2/scale);c.setStrokeColor(colors.HexColor('#35669a'))
    for x in layout['folds_x']:c.line(x,layout['body_y'][0],x,layout['body_y'][1])
    for yy in layout['folds_y']:c.line(0,yy,layout['panel_x'][4],yy)
    c.restoreState();c.setFont('Helvetica',9);c.setFillColor(colors.black)
    c.drawString(48,122,'Blau: Falzpositionen (vereinfacht)   Rot/Weiss: Ausschnitte und Schlitze')
    c.setFont('Helvetica-Bold',9)
    c.drawString(48,99,'Entwurf: Passung, Haltbarkeit, Henkel und mehrfaches Falten sind materialabhaengig.')
    c.setFont('Helvetica',9)
    c.drawString(48,84,'Die Zeichnung ist nicht massstaeblich und ersetzt keine praktische Erprobung.')
    c.showPage();c.save()


if __name__ == '__main__':
    target=ROOT/'GIFTBOX.pdf';make(target);print('Wrote',target)
