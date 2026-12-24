#!/usr/bin/env python3
"""Current Scale guide; examples render paths from the actual transformation."""
from pathlib import Path
import tempfile
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Image, Table, TableStyle, PageBreak
import r2_postproc as pp
from r2_path_preview import gcode_segments,render_png
from r2_version import VERSION

ROOT=Path(__file__).resolve().parents[1]
pdfmetrics.registerFont(TTFont('DVS','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
pdfmetrics.registerFont(TTFont('DVSB','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'))
styles=getSampleStyleSheet()
body=ParagraphStyle('scale-body',parent=styles['BodyText'],fontName='DVS',fontSize=10.2,leading=15,spaceAfter=7)
head=ParagraphStyle('scale-head',parent=body,fontName='DVSB',fontSize=15,leading=20,spaceBefore=9,spaceAfter=7,keepWithNext=True)
title=ParagraphStyle('scale-title',parent=head,fontSize=23,leading=29)
small=ParagraphStyle('scale-small',parent=body,fontSize=9,leading=13)


def _sample(folder):
    src=folder/'Beispiel.gcode'
    with src.open('w') as f:
        f.write('G90\nM83\nG0 X80 Y80 Z0.2\n')
        for layer in range(12):
            z=.2+layer*1.5
            f.write('G0 Z%.3f\nG0 X80 Y80\n'%z)
            for x,y in ((120,80),(120,120),(80,120),(80,80)):
                f.write('G1 X%d Y%d E1.0\n'%(x,y))
    specs=[('Ausgangsdatei',None),('Gleichmäßig X/Y 125 %',dict(sx=1.25,sy=1.25)),
           ('Unten 100 %, oben 60 %',dict(sx=1,sy=1,sxt=.6,syt=.6)),
           ('Unten/oben 100 %, Mitte 165 %',dict(sx=1,sy=1,scale_xy_mid_x=1.65,scale_xy_mid_y=1.65))]
    images=[]
    for i,(label,options) in enumerate(specs):
        output=src if options is None else Path(pp.apply_scale(str(src),out_dir=str(folder),**options)[0])
        seg,warnings=gcode_segments(output)
        if not seg:raise RuntimeError('sample has no rendered paths: '+label)
        img=folder/('scale-%d.png'%i);img.write_bytes(render_png(seg,256,incomplete=bool(warnings)))
        images.append((label,img))
    return images


def build():
    P=lambda text:Paragraph(text,body)
    H=lambda text:Paragraph(text,head)
    with tempfile.TemporaryDirectory(prefix='r2-scale-manual-') as d:
        images=_sample(Path(d))
        story=[Paragraph('Scale X/Y',title),P('Version: '+VERSION),P('Bedienung, Höhenprofil und Wirkung auf die Druckbahnen'),
          H('1 · Schnellstart'),
          P('Im Dateimenü die gewünschte G-Code-Datei auswählen. Pre-Print → Tools → Scale X/Y öffnen. X und Y stehen für die Faktoren am unteren Ende; 100 % entspricht der ursprünglichen Größe auf der jeweiligen Achse.'),
          P('X und Y am Drehknopf einstellen. Optional Top X/Y und Middle X/Y wählen. Zusätzlich können Punkt 2, 3 und 4 einzeln aktiviert und mit X, Y, Höhe und Kurve eingestellt werden. &gt; Apply drücken und die angezeigte Bestätigung ausführen. Die Queue friert Quelle und Einstellungen ein; das Ergebnis liegt im Ordner Scale. Die Ausgangsdatei bleibt erhalten.'),
          P('Beispiel: Ein 40 × 40 mm großer Querschnitt wird bei X 125 und Y 100 rechnerisch 50 × 40 mm groß. Die Z-Höhe bleibt unverändert. Auch 100/100 erzeugt eine eigene, auf dem Bett zentrierte Kopie und kann wiederholt oder verkettet werden.'),
          H('2 · Alle Regler'),
        ]
        rows=[('Regler','Werte und Bedeutung'),('X / Y','25–300 %, Schritt 5; Faktor unten, 100 % = ursprüngliche Größe.'),
              ('Top X / Top Y','0 = wie unten; sonst 25–300 % als Faktor oben.'),
              ('Middle X / Middle Y','0 = auf dieser Achse aus; sonst 25–300 % am Kontrollpunkt.'),
              ('Middle pos','0–100 % der extrudierten Höhe, Schritt 5; Standard 50 %.'),
              ('Middle curve','linear: geradliniger Übergang; bezier: weich auslaufender smoothstep-Übergang.'),
              ('Punkt 2 / 3 / 4','Einzeln AN/AUS; X und Y 25–300 %, Höhe 1–99 % und Eingang Linear oder Bezier.'),
              ('Oben','Linear oder Bezier für das letzte Teilstück, wenn zusätzliche Punkte aktiv sind.'),
              ('+ Add to chain','Einstellungen als Schritt zur Werkzeugkette hinzufügen; spätere Schritte verwenden das vorherige Ergebnis.')]
        table=Table([[Paragraph(a,small),Paragraph(b,small)] for a,b in rows],colWidths=[41*mm,130*mm],hAlign='LEFT',repeatRows=1)
        table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dcebf5')),('GRID',(0,0),(-1,-1),.35,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
        story.extend([table,P('Top und Middle springen beim Drehen über den Bereich 1–24 % hinweg zwischen 0 und 25 %. Ohne Middle wird zwischen unten und oben linear interpoliert. Bei Middle pos 0 bzw. 100 % übernimmt der Middle-Faktor den unteren bzw. oberen Endpunkt.'),PageBreak(),
          H('3 · Echte Beispielbahnen'),
          P('Für diese Abbildungen wurde ein einfacher geschichteter Prüfkörper beim Erstellen des Handbuchs durch den tatsächlichen Scale-Generator verarbeitet. Die Bilder zeigen die erzeugten extrudierenden Bahnen; jede Ansicht wird separat ins Bild eingepasst und ist deshalb kein Größenvergleich.'),
        ])
        diagrams=[]
        for label,img in images:
            diagrams.append([Paragraph(label,small),Image(str(img),width=67*mm,height=67*mm)])
        for i in (0,2):
            table=Table([[diagrams[i][0],diagrams[i+1][0]],[diagrams[i][1],diagrams[i+1][1]]],colWidths=[84*mm,84*mm],hAlign='LEFT')
            table.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('BOTTOMPADDING',(0,0),(-1,-1),4)]));story.append(table)
        story.extend([PageBreak(),H('4 · Höhenprofil praktisch einstellen'),
          P('<b>Gerade Vergrößerung:</b> X 120, Y 120, Top und Middle jeweils 0. Alle Höhen erhalten denselben XY-Faktor. <b>Konisch:</b> X und Y 100, Top X und Top Y 60, Middle 0. Der Faktor nimmt über die erkannte Druckhöhe linear ab.'),
          P('<b>Bauchform:</b> X und Y 100, Top 0, Middle X und Y 165, Middle pos 50 und Middle curve bezier. Der Faktor steigt zur Mitte auf 165 % und geht zum oberen Ende auf 100 % zurück. Für eckigere Übergänge linear wählen. Änderungen an X und Y lassen sich unabhängig kombinieren.'),
          P('Der Höhenbereich stammt aus Bewegungen mit positiver Extrusion; reine Z-Hops außerhalb dieser Grenzen verändern den Verlauf nicht. Ohne bestimmbaren Höhenbereich kann kein sinnvoller Höhenverlauf entstehen. Das Bett wird gegen alle größten eingestellten Faktoren geprüft. Linear verläuft gerade zwischen zwei Punkten, Bezier verwendet eine weich an den Enden auslaufende kubische Kurve; frei verschiebbare Tangentengriffe gibt es nicht.'),
          P('<b>Weitere Formpunkte:</b> Punkt 2 auf AN, X 130, Y 110, Höhe 25 und Eingang Linear; Punkt 3 auf AN, X 80, Y 130, Höhe 70 und Eingang Bezier. Das System sortiert die Punkte nach Höhe. Die Eingangskurve bestimmt den Übergang vom vorherigen Punkt zum gewählten Punkt; Oben bestimmt den letzten Übergang, auch wenn keine Zusatzpunkte gewählt sind. Zwei Punkte dürfen nicht auf derselben Höhe liegen. Middle bleibt unabhängig verfügbar; falls bei Middle nur eine Achse eingestellt ist, wird die andere an dieser Höhe aus dem linearen Grundprofil ergänzt. Bei aktiven Zusatzpunkten muss Middle zwischen 1 und 99 % liegen. Ältere Einstellungen ohne gespeicherte Oben-Kurve behalten ihren bisherigen Verlauf.'),
          H('5 · Was mathematisch passiert'),
          P('XY-Koordinaten werden um die gemeinsame Quellmitte verändert und das Ergebnis auf dem konfigurierten Bett zentriert. Auch Fahrten werden mitverändert. Abgelegte Extrusion wird näherungsweise mit dem lokalen Flächenfaktor X × Y angepasst; Schichthöhe bleibt unverändert. Bei 120/120 ergibt das näherungsweise 1,2 × 1,2 = 1,44-fache Extrusion für betroffene abgelegte Züge.'),
          P('Explizite Rückzüge und ihre zugehörige Rückförderung bleiben unskaliert. Bögen mit bekannten Zuständen, einschließlich Vollkreisen und Z-Spiralen, werden in gerade G1-Sehnen zerlegt. Höhenabhängige Faktoren werden entlang eines Zuges ausgewertet. Firmware-Retracts G10/G11 sind nicht aus E-Werten ableitbar.'),
          H('6 · Ergebnis finden und prüfen'),
          P('Der Name trägt einen Scale-Marker, beispielsweise Vase-S100165100.gcode für unten/oben 100 und Mitte 165. Der neueste Marker steht vor älteren; bei Namenskollision wird B ergänzt. Die zusätzlichen Punkte und Kurven stehen im Kopf der Ergebnisdatei, nicht vollständig im kurzen Dateinamen. Ein Bild namens Ergebnis.gcode.png.gcode kann in Mainsail heruntergeladen werden: dort das letzte .gcode entfernen. Die orange Leiste markiert unvollständig erkennbare Zustände; siehe VORSCHAU.pdf.'),
          P('Scale ersetzt keinen neuen Slicer-Lauf: Düsenbreite, Wandzahl, Überhänge und Haftung werden nicht neu berechnet. Zusätzliche XY-Reisewege bei Höhenwechseln prüfen keine Hindernisse. Unbekannte Startachsen und manche Koordinatenzustände werden abgewiesen. Bei größeren Änderungen empfiehlt sich ein kleines Prüfteil.')])
        SimpleDocTemplate(str(ROOT/'docs'/'handbuecher'/'SCALE.pdf'),pagesize=A4,leftMargin=19*mm,rightMargin=19*mm,topMargin=17*mm,bottomMargin=17*mm,title='Scale X/Y – Bedienung und Wirkung').build(story)

if __name__=='__main__':build()
