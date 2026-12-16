#!/usr/bin/env python3
"""Concise current Scale X/Y guide (uses only the reportlab runtime)."""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

ROOT=Path(__file__).resolve().parents[1]
def build():
    c=canvas.Canvas(str(ROOT/'SCALE.pdf'),pagesize=A4)
    c.setTitle('Scale X/Y - Bedienung und Grenzen')
    y=800
    def line(text='',bold=False):
        nonlocal y
        c.setFont('Helvetica-Bold' if bold else 'Helvetica',10 if not bold else 12)
        c.drawString(45,y,text);y-=17
    line('Scale X/Y: Bedienung und Wirkung',True);line()
    line('1. Im Dateimenue die Quelldatei auswaehlen. Pre-Print > Tools > Scale X/Y oeffnen.')
    line('2. X und Y am Drehknopf einstellen: 100 % laesst die jeweilige Groesse unveraendert.')
    line('   Top X/Y: 0 = gleicher Wert wie unten, sonst 25 bis 300 %.')
    line('   Middle X/Y: 0 = aus, sonst 25 bis 300 % am gewaehlten Hoehenanteil.')
    line('   Unter 25 % springt die Einstellung zwischen 0 und 25 %.')
    line('3. Middle pos und Kurve einstellen: linear oder weich (bezier / smoothstep).')
    line('   Bei Position 0 % ersetzt Middle den unteren Wert, bei 100 % den oberen.')
    line('4. Auftrag bestaetigen. Die Queue friert Quelldatei und Werte ein; Ausgabe in Scale/.')
    line('   Auch 100/100 kann verwendet werden und zentriert die Kopie auf dem Bett.')
    line();line('Was die Bearbeitung tut',True)
    line('Alle XY-Fahrten werden um die gemeinsame Quellmitte skaliert und auf dem Bett')
    line('zentriert. Der Hoehenverlauf nutzt den Bereich positiver Extrusionsbewegungen;')
    line('Z-Hops ausserhalb dieses Bereichs veraendern die gewaehlte Hoehe nicht.')
    line('Das Bett wird fuer die groessten Faktoren aus unten, Mitte und oben geprueft.')
    line('Die Ausgangsdatei bleibt erhalten. Neue Marker stehen vor aelteren; bei Kollision')
    line('wird B angehaengt, zum Beispiel Vase-S100165085.gcode.')
    line();line('Extrusion und Grenzen',True)
    line('Die geschaetzte Materialmenge fuer abgelegte XY-Zuege folgt dem lokalen')
    line('Flaechenfaktor X mal Y; die Schichthoehe wird nicht skaliert. Rueckzuege')
    line('und die zugehoerige explizite E-Rueckfoerderung bleiben unskaliert, auch')
    line('wenn die Rueckfoerderung mit einer XY-Bewegung oder einem Bogen kombiniert ist.')
    line('Bei Hoehenwechseln wird das Profil in kurzen Schritten ausgewertet.')
    line('Reine Z-Fahrten koennen einen zusaetzlichen XY-Reiseweg erhalten.')
    line('Hindernisse werden dabei nicht geprueft.')
    line('Firmware-Retracts (G10/G11) sind dabei nicht aus E-Werten ableitbar.')
    line('Boegen mit bekannter Position, auch I/J-Vollkreise und Z-Spiralen, werden in')
    line('G1-Sehnen zerlegt. Das ersetzt kein erneutes Slicen:')
    line('Duesenbreite, Wandzahl, Ueberhaenge und reale Haftung werden nicht neu berechnet.')
    line('Relative XYZ-Wege und kompakte Achswoerter werden intern umgerechnet.')
    line('Unbekannte Startachsen und manche Modi werden mit Fehler abgewiesen.')
    line('Bei stark veraenderten Massen ist ein kleines Testteil hilfreich.')
    c.showPage();c.save()
if __name__=='__main__':build()
