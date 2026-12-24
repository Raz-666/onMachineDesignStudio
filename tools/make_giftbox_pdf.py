#!/usr/bin/env python3
"""Bedienhandbuch, Presettabelle und echte Layout-Skizzen des Giftbox-Generators."""
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, Flowable
from r2_giftbox_geometry import _layout
from r2_giftbox_plan import VARIANTS
from r2_version import VERSION

ROOT = Path(__file__).resolve().parents[1]
pdfmetrics.registerFont(TTFont('DVS','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
pdfmetrics.registerFont(TTFont('DVSB','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'))
styles=getSampleStyleSheet()
body=ParagraphStyle('gift-body',parent=styles['BodyText'],fontName='DVS',fontSize=10.3,leading=15,spaceAfter=7)
head=ParagraphStyle('gift-head',parent=body,fontName='DVSB',fontSize=15,leading=20,spaceBefore=9,spaceAfter=7,keepWithNext=True)
title=ParagraphStyle('gift-title',parent=head,fontSize=23,leading=29)
small=ParagraphStyle('gift-small',parent=body,fontSize=9,leading=13)

class Blank(Flowable):
    """Draw the actual layout rectangles (not an assembled package)."""
    def __init__(self, variant):
        Flowable.__init__(self);self.variant=variant;self.width=170*mm;self.height=71*mm
    def draw(self):
        layout=_layout(30,30 if self.variant.startswith('BOX') else 15,
                       30 if self.variant.startswith('BOX') else 35,self.variant,.4,.5)
        c=self.canv;scale=min(self.width/layout['width'],self.height/layout['height'])
        c.saveState();c.translate((self.width-layout['width']*scale)/2,(self.height-layout['height']*scale)/2);c.scale(scale,scale)
        c.setFillColor(colors.HexColor('#dcebf5'));c.setStrokeColor(colors.HexColor('#31516c'));c.setLineWidth(.4/scale)
        for x1,y1,x2,y2 in layout['solids']:c.rect(x1,y1,x2-x1,y2-y1,fill=1,stroke=1)
        c.setFillColor(colors.white);c.setStrokeColor(colors.HexColor('#c65b47'))
        for x1,y1,x2,y2 in layout['holes']:c.rect(x1,y1,x2-x1,y2-y1,fill=1,stroke=1)
        c.setStrokeColor(colors.HexColor('#35669a'));c.setDash(2/scale,2/scale)
        for x in layout['folds_x']:c.line(x,layout['body_y'][0],x,layout['body_y'][1])
        for y in layout['folds_y']:c.line(0,y,layout['panel_x'][4],y)
        c.restoreState()


def make(path):
    P=lambda x:Paragraph(x,body)
    H=lambda x:Paragraph(x,head)
    story=[Paragraph('Geschenkverpackungen',title),P('Version: '+VERSION),P('Vom flachen Druckteil zur faltbaren Schachtel oder Tasche'),
      H('1 · Schnellstart am Drehknopf'),
      P('Generator → Gift packages öffnen. Unter Style eine Bauart wählen; unter Preset mit Small, Wide oder Tall starten. Width, Depth und Height beschreiben die Nennmaße der Seiten in Millimetern, nicht vermessene Innenmaße.'),
      P('Mit Dimensions and info die angepassten Werte prüfen. Layers, Fold, Slot gap, Speed, Adhesion und Ironing nach Bedarf einstellen. Mit &gt; Build blank den Auftrag in die Warteschlange geben. Je nach Ausgabeeinstellung erscheint das fertige Ergebnis im Ordner Giftbox; die normale Ergebnisdatei zum Drucken wählen.'),
      P('Nach dem Abkühlen zuerst Haftungshilfen entfernen, die schmalen Biegezonen vorsichtig vorfalzen, die vier Seiten aufrichten und die seitlichen Haken in die passenden Schlitze führen. Kleine Seitenlaschen vor den größeren Boden- und Deckellaschen nach innen klappen. Bei Taschen die beiden Griffflächen zusammenführen.'),
      P('Die Konstruktion ist ein Faltentwurf. Passung, Tragfähigkeit und wiederholtes Biegen hängen von Material, Düse und Druck ab. Zuerst ein kleines Muster mit dem tatsächlich verwendeten Filament ausprobieren.'),
      H('2 · Alle Bauarten und Größenpresets'),
      P('Die Tabelle wird aus den aktiven Generator-Presets übernommen. Reihenfolge: Breite × Tiefe × Höhe. Die Bettanpassung kann die tatsächlichen Maße reduzieren oder den Zuschnitt drehen.'),
    ]
    names={'BOX':'Box tuck · Einsteckdeckel','BOXLOCK':'Box tabs and slots · Stecklaschen','BAG':'Handbag handles · ein Griffverschluss','BAGLOCK':'Bag double tabs · zwei Grifflaschen'}
    rows=[[Paragraph(x,small) for x in ('Style','Small *','Wide *','Tall *')]]
    for key in ('BOX','BOXLOCK','BAG','BAGLOCK'):
        vals=[' × '.join('%g'%v for v in dims) for dims in VARIANTS[key]['presets']]
        rows.append([Paragraph(names[key]+'<br/>('+key+')',small)]+[Paragraph(v,small) for v in vals])
    table=Table(rows,colWidths=[64*mm,36*mm,36*mm,36*mm],repeatRows=1,hAlign='LEFT')
    table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dcebf5')),('GRID',(0,0),(-1,-1),.35,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP'),('BOTTOMPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),7)]))
    story += [table,PageBreak(),H('3 · Den Zuschnitt verstehen')]
    for variant in ('BOX','BOXLOCK','BAG','BAGLOCK'):
        story.extend([KeepTogether([Paragraph(names[variant]+' ('+variant+')',head),Blank(variant),Paragraph('Generatorgeometrie, schematisch; blau gestrichelt: Faltpositionen, weiß/rot: Ausschnitte. Nicht als Maßzeichnung verwenden.',small)])])
    story.extend([PageBreak(),H('4 · Einstellungen und ihre Wirkung'),
      P('<b>Width / Depth / Height:</b> Die Bettanpassung berücksichtigt die am Drucker hinterlegte Bettfläche, Rand und Haftung. Das zuletzt geänderte Maß hat Vorrang; andere Maße können kleiner werden. Die Anzeige bei Dimensions and info vor dem Bauen prüfen.'),
      P('<b>Layers:</b> 1 bis 3, Standard 2. Die Faltbänder bleiben eine Schicht dick. Bei nur einer Schicht hat auch die übrige Fläche nur eine Schicht. Mehr Lagen ergeben kräftigere Flächen, nicht automatisch stärkere Faltstellen.'),
      P('<b>Fold:</b> 0 bedeutet Auto: etwa doppelte Düsenbreite. Einstellbar bis 4 mm; der Generator verwendet mindestens die effektive Düsenbreite. Breitere Bänder können das Falten verändern; zu schmale oder steife Bänder vorher erproben.'),
      P('<b>Slot gap:</b> 0 bis 2 mm, Standard 0,5 mm. Die Zugabe vergrößert passende Öffnungen; Raster und Mindestbreite beeinflussen die gedruckte Größe. Sitzt eine Lasche zu stramm, den Wert schrittweise erhöhen; sitzt sie zu locker, verringern und neu drucken.'),
      P('<b>Speed:</b> 10 bis 100 mm/s, Standard 30 mm/s. <b>Adhesion:</b> Off, Brim oder Skirt; beide beanspruchen zusätzliche Bettfläche und können daher die angepassten Abmessungen ändern. <b>Ironing:</b> optionale Oberflächenglättung; sie ist keine Passungskorrektur.'),
      H('5 · Beispiel und Fehlersuche'),
      P('Beispiel: Box tabs and slots → Small → Layers 2 → Fold auto → Slot gap 0,5 → Adhesion Off → Dimensions and info → Build blank. Den flachen Zuschnitt abkühlen lassen, Faltbänder langsam vorbiegen und zuerst die Seitennaht schließen. Dann Boden und Deckel nach innen falten und die passende Lasche vorsichtig in den Schlitz führen.'),
      P('<b>Maße kleiner als erwartet:</b> Der Zuschnitt einschließlich Rand passt sonst nicht auf das konfigurierte Bett. Info prüfen, gegebenenfalls ein anderes Preset, größere Bettfläche nur bei korrekter Maschinenkonfiguration oder weniger Haftungsreserve wählen.'),
      P('<b>Lasche passt nicht:</b> Slot gap in kleinen Schritten ändern und ein neues Muster drucken. Nicht mit Gewalt drücken. <b>Falte reißt:</b> ein anderes geeignetes Material oder eine andere Fold-Breite ausprobieren. <b>Griff zu schwach:</b> nicht belasten; Material und Entwurf erst für den vorgesehenen Zweck erproben.'),
      P('Das neben dem Ergebnis erzeugte .png.gcode ist ein Bild, keine Druckdatei. Zum Ansehen in Mainsail herunterladen und das letzte .gcode entfernen. Details zur Perspektivansicht und orangefarbenen Leiste: VORSCHAU.pdf.')])
    SimpleDocTemplate(str(path),pagesize=A4,leftMargin=19*mm,rightMargin=19*mm,topMargin=17*mm,bottomMargin=17*mm,title='Geschenkverpackungen – Bedienung').build(story)

if __name__=='__main__':
    target=ROOT/'docs'/'handbuecher'/'GIFTBOX.pdf';make(target);print('Wrote',target)
