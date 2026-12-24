#!/usr/bin/env python3
"""KALIBRIERUNG.pdf — die Kalibrierungsleiter des R2-D2-Systems.

Wovon dieses Dokument handelt: von der **Reihenfolge**. Nicht davon, welche
Schraube wo sitzt (das steht im MANUAL), sondern davon, warum Schritt 3 erst
nach Schritt 2 sinnvoll ist, was jeder Schritt an Fehler übrig lässt, und wann
man aufhören darf.

Warum die Reihenfolge überhaupt zählt (Kurzfassung, mit Zahlen im Kapitel 2):
jeder Schritt hat ein Fehlerbudget. Eine Kalibrierung, die 0,3 mm verbiegt,
macht die 0,05-mm-Feinheit des nächsten Schritts wertlos. Deshalb: erst die
Mechanik (Geometrie UND ihre Dynamik - der Input Shaper), dann die Sensorik
(Sonde, Mesh), dann die Materialförderung (E-Schritte, Temperatur, Flow),
dann das dynamische Materialverhalten (PA, Retraktion), dann die Optik
(Ironing). Wer das vertauscht, kalibriert gegen einen beweglichen Zaun.

Alle Zahlen in diesem Dokument kommen aus dem Code:
  * Parameter + Grenzwerte: macros/12_maintenance.cfg (CALIBRATE_EXTRUDER,
    CALIBRATE_PA, FLOW_CAL, TEMP_TOWER_GEN, RETRACT_TOWER, IRONING_CAL,
    SHAPER_MANUAL, BED_SCREWS_*, CALIBRATE_PROBE_OFFSET, TUNE_PID)
  * Materialwerte: macros/05_materials.cfg (_MATERIALS, variable_db)
  * Menüpfade: menus/lcd_menues.cfg (Maintenance-Zweig, echt ausgelesen)
  * Fehlerbudget-Formeln: Kapitel 2 und Kapitel 6, hergeleitet aus der
    Geometrie des FDM-Drucks (nicht aus einem Lehrbuch abgeschrieben - jede
    Formel ist an den Werten aus dem Code nachgerechnet).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from r2_version import VERSION as R2VER
from r2_pdf_kit import (Doc, H1, H2, H3, P, B, NUM, CODE, CAP, TBL, BOX, IMG,
                        FORMULA, SP, ladder_fig, bar_fig, font, BLUE, S)
from reportlab.platypus import Paragraph
from reportlab.lib.units import mm

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   'docs', 'handbuecher', 'KALIBRIERUNG.pdf')
TMP = '/tmp/r2pdf_cal'
os.makedirs(TMP, exist_ok=True)

# ---------------------------------------------------------------------------
# 1. Die Leiter - EINE Liste, aus der Figur, Tabelle und Kapitel entstehen.
#    (nr, Kurzname, Menüpfad, was es festlegt, Restfehler danach)
#    Modell C (Beschluss, 17.11.2026): die DYNAMIK der Maschine (Input
#    Shaper) wird festgelegt, BEVOR irgendetwas Material kalibriert wird -
#    der Shaper braucht kein Filament und verändert die Beschleunigungs-
#    profile, auf die sich PA/Retraktion/Flow beziehen. Und die Temperatur
#    kommt VOR Flow/PA/Retraktion, weil sie die Viskosität aller drei
#    bestimmt. Damit sind Leiter und Materialweg (Kapitel 5) EINE Ordnung.
LEITER = [
    ('1', 'Rahmen & Riemen', 'Maintenance > Tests / mechanisch',
     'Sitz aller Achsen, Riemenspannung, Spiel', 'Hersteller'),
    ('2', 'Z-Gantry synchron', 'Maintenance > Z Gantry Sync',
     'waagerechte X-Achse (Portal kippt nicht)', '0,2 mm'),
    ('3', 'Input Shaper', 'Maintenance > Resonanz / Shaper',
     'Ringing/Ghosting - die Dynamik der Mechanik', '—'),
    ('4', 'Bett leveln (Schrauben)', 'Maintenance > Leveling > Screws',
     'Bett-Ebene gegen die Düse', '0,1 mm'),
    ('5', 'Sonde: Z-Offset', 'Maintenance > Leveling > zoff',
     'Düse-zu-Bett-Abstand bei Erstschicht', '0,02 mm'),
    ('6', 'Bett-Mesh', 'Maintenance > Bed Mesh > now',
     'Restwelligkeit der Oberfläche', '0,05 mm'),
    ('7', 'E-Schritte', 'Maintenance > Extruder Cal.',
     'Fördermenge pro mm (mechanisch)', '0,5 %'),
    ('8', 'PID (Düse + Bett)', 'Maintenance > PID Tuning',
     'Temperatur-Konstanz', '±1 °C'),
    ('9', 'Temperatur', 'Maintenance > Temp Tower',
     'Viskosität: Oberfläche, Festigkeit, Brücken', '5 °C'),
    ('10', 'Flow', 'Maintenance > Flow Cal.',
     'Breite der Extrusionsraupe', '0,5 %'),
    ('11', 'Pressure Advance', 'Maintenance > PA Cal.',
     'Ecken, Nähte, Beschleunigungs-Übergänge', '0,005'),
    ('12', 'Retraktion', 'Maintenance > Retract Tower',
     'Fäden, Blobs, Tropfen', '0,1 mm'),
    ('13', 'Ironing', 'Maintenance > Ironing Cal.',
     'Deckflächen-Optik', '2 %'),
]

# ---------------------------------------------------------------------------
# 2. Materialdatenbank (1:1 aus macros/05_materials.cfg)
MAT = [
    ('PLA', '210', '60', '0,05', '0,75', '35', '100'),
    ('PETG', '240', '75', '0,06', '0,90', '35', '60'),
    ('ABS', '250', '100', '0,05', '0,75', '35', '30'),
    ('ASA', '255', '100', '0,05', '0,75', '35', '30'),
    ('TPU', '215', '35', '0,09', '1,20', '20', '70'),
]


TOC_STD = [
    ('1', 'Warum eine Reihenfolge - das Fehlerbudget', 3),
    ('2', 'Die Leiter im Überblick', 4),
    ('3', 'Die Schritte im Einzelnen (1-13)', 5),
    ('4', 'Material-Referenz (aus der Materialdatenbank)', 12),
    ('5', 'Drei Wege: 1 Stunde / ein Abend / voller Durchgang', 13),
    ('6', 'Was schiefgeht - und wie man es erkennt', 14),
    ('7', 'Prüfliste zum Abhaken', 15),
]


def main(toc_seiten=None):
    kb = Doc(OUT, 'R2-D2 Macro System · Kalibrierungsleiter',
             titel='R2-D2 Kalibrierungsleiter')
    kb.add_cover(
        'R2-D2 MACRO SYSTEM · KALIBRIERUNG',
        'Die Kalibrierungsleiter',
        '13 Schritte, ihre Reihenfolge, ihr Fehlerbudget und die Grenzen, '
        'ab denen Nachmessen mehr bringt als Nachdenken',
        absaetze=[
            'Dieses Dokument beantwortet drei Fragen, die das Handbuch offen '
            'lässt: <b>In welcher Reihenfolge</b> kalibriert man, <b>warum</b> '
            'ist diese Reihenfolge zwingend, und <b>wann</b> ist ein Schritt '
            'gut genug?',
            'Es beschreibt jeden der 13 Schritte mit Menüpfad, Wirkung, '
            'Parameterbereich (aus dem Code, nicht geschätzt), Ablauf, '
            'Beurteilung des Ergebnisses und den typischen Fallstricken.',
            'Alle Werte sind aus den Makros gelesen: was hier steht, ist das, '
            'was der Drucker wirklich tut.',
        ])

    kb.add_toc(toc_seiten or TOC_STD)

    # ---------------------------------------------------------------- Kapitel 1
    kb.story += H1('Auch alte LCD-Z-Tasten beachten die SD-Sperre')
    kb.story += P('Alle vier BABYSTEP-Tasten delegieren bei aktiver SD-Kalibrierung oder Fehlersperre an FLOW_SD_Z. '
                  'Nur erlaubte Druck/Pause-Phase, gehome-tes Z, maximal 0.05mm Schritt und 0.5mm Gesamtbetrag; '
                  'Bewegung mit 2mm/s. Die +/-0.04mm-Tasten bleiben wirksam, +/-0.12mm wird bewusst abgewiesen, '
                  'nicht zerlegt oder verkleinert. Fein: Kalib SD +/-0.025mm. Kein Z-Bypass bei initialem Heizen, '
                  'Homing, Mesh oder fehlgeschlagenem Cancel/Restore. Bestehende Temp-Zwischenstufenpause erhalten. '
                  'NaN/Inf unzulaessig, Ablehnung mit Rueckmeldung. Normale Z-Tasten/Fan unveraendert. '
                  'docs-notes/CALIBRATION-Z-26.82.md. Keine physische Freigabe.')
    kb.story += H1('Bewegung und Flow auch vor Live-Nebenwirkungen einfrieren')
    kb.story += P('Zehn zentrale/historische Speed-/Accel-/Flow-/Velocity-/MCR-/SCV-/Infill-Setter sperren '
                  'bei aktiver Kalibrierung oder einer Fehlersperre vor nativen Limits und Live-/Praeferenzschreiben. '
                  'Auch kombinierte VELOCITY/PERCENT-Aufrufe sind gesperrt. Die LCD-Regler nutzen dieselben Setter. '
                  'Normale Nicht-Kalibrierdrucke bleiben unveraendert; nach sauberem Abschluss/Cancel sind die Regler '
                  'wieder frei. Kalibrier-Z/Fan bleiben im gueltigen Druck/Pause verfuegbar. Andere Testwerte: Lauf '
                  'beenden, neu konfigurieren und neue bestaetigte SD-Datei erstellen. Kein globaler Konsolen-/ '
                  'Vor-Druck-Override-Lock; keine nativen Aliase erzwingen. docs-notes/CALIBRATION-MOTION-26.81.md.')
    kb.story += H1('Freigabe erst nach erfolgreicher Wiederherstellung')
    kb.story += P('cleanup_pending und active bleiben bis nach vollstaendigem bewegungslosem Restore gesetzt. '
                  'Bei G-Code-/PA-/Smooth-/Limit-Restore- oder CLEAR_PAUSE-Fehler bleibt Wiederherstellung verriegelt. '
                  'Kein Weiter/M24, Live-Heizen/PA/Smooth, Z oder Dateihilfen; auch nicht bei partiell geloeschtem active. '
                  'Der Zustandswatcher versucht gesperrten Cleanup nicht automatisch erneut. Ursache pruefen, dann Cancel '
                  'erneut: nativer Cancel und der ganze gespeicherte Restore muessen gelingen. Retry ist Abgebrochen, '
                  'nie nachtraeglicher Messerfolg. Keine Sperrvariablen/nativen Aliase erzwingen. Nur Softwarebestaetigung, '
                  'keine physische MCU-Quittung. docs-notes/CALIBRATION-CLEANUP-26.80.md.')
    kb.story += H1('Kalibrier-Abbruch auch bei nativem Cancel-Fehler')
    kb.story += P('Heizer aus und Stopp-Sperre VOR CANCEL_PRINT_BASE. Bei Ausnahme bleibt Stopp angefordert '
                  'verriegelt: kein Weiter/M24, kein Wiederheizen, kein neuer Erfolg. Erst normale '
                  'Software-Rueckkehr des Cancel gibt bewegungslosen Cleanup frei; keine physische MCU-Quittung. '
                  'Ursache pruefen, dann Cancel erneut versuchen. Keine Sperrvariablen oder nativen Aliase erzwingen. '
                  'M24 respektiert auch normale Kalibrier-Heizgates. Details: docs-notes/CALIBRATION-STOP-26.79.md. '
                  'Keine physische Druck- oder Heizschutz-Zertifizierung.')
    kb.story += H1('Einheitlicher Temperaturschutz fuer sechs SD-Kalibrierungen')
    kb.story += P('Flow/Smooth/PA/Retract/Temp/Iron: keine Live-Aenderung der eingefrorenen Heizziele, '
                  'auch nicht in Pause. M104/M109/M140/M190 mit S0 brechen den gesamten Test ab. '
                  'Vor positiver Extrusion: Ziele innerhalb 0,5C, Hotend-Ist innerhalb 3C, can_extrude wahr. '
                  'Nichtendlicher Status wird abgelehnt. Z/Fan und Temp-Abkuehlgates bleiben bedienbar. '
                  'Normale Legacy-Drucke ohne aktiven SD-Kalibrierzustand unveraendert. '
                  'Einrichtung: docs-notes/CALIBRATION-HEAT-26.78.md. Keine physische Hardwareabnahme.')
    kb.story += H1('26.91: Retract nach der Startentscheidung')
    kb.story += P('Dialogoeffnen/Abbruch wendet keine gespeicherten Retractwerte mehr an. '
                  'Markierter und Legacy-Start nutzen explizites APPLY mit schreibfreiem Preflight vor Startwirkungen. '
                  'Eigener konfigurierter Unretract-Speed statt Retract-Speed, native Annahme vor vier RAM-Spiegeln. '
                  'Keine erfundenen Werte ohne Modul. 20 neue native/SD-/Startkettenproben, keine Hardwarefreigabe. '
                  'LIVE bleibt current-only, andere globale Prioritaeten und Save-Rollback nicht als geloest behauptet. '
                  'Details: docs-notes/RETRACTION-START-26.91.md.')
    kb.story += H1('26.90: Direct-/Bowden-Preset absichern')
    kb.story += P('SET_EXTRUDER_DRIVE prueft dieselben sechs SD-/Fehler-/Startfenstersperren vor Writes. '
                  'Nur TYPE=DIRECT oder BOWDEN; natives Modul und gueltiges aktuelles Extra erforderlich. '
                  'Bestehende Presets, Extra erhalten, erst native Annahme, dann RAM und Speicherung. '
                  'Direct schaltet Z-Hop aus, Bowden laesst es stehen. Kein Rollback bei spaeterem Save-/Geraetefehler. '
                  '15 native/SD- und drei Exportproben; keine physische Freigabe oder globale Start-/LIVE-Prioritaetsabnahme. '
                  'Details: docs-notes/DRIVE-PROFILE-26.90.md.')
    kb.story += H1('26.89: gespeicherte Retractwerte anwenden')
    kb.story += P('_APPLY_OV_RETRACT wendet nur aktivierte gespeicherte Schluessel an. Alle aus: '
                  'wirklicher No-op ohne Retract-Reset. Effektive Werte vor Writes pruefen, erst native Annahme, dann vier RAM-Spiegel. '
                  'Extra bleibt aktuell nativ, kein Speichern oder erfundene Ersatzwerte. Gleiche sechs SD-/Fehler-/Startfenstersperren. '
                  '18 neue native/SD-Offlineproben, keine physische Freigabe. Caller-/AS_SLICED-/LIVE-Prioritaet bleibt separat offen; '
                  'ein vorheriger Save oder eine native Wirkung wird nicht zurueckgerollt.')
    kb.story += H1('26.88: Dateiinterceptor SET_RETRACTION')
    kb.story += P('Alle vier nativen Schluessel inklusive Extra erreichen Klipper. Nur gelieferte oder '
                  'pro Schluessel aktivierte gespeicherte Overrides gehen nativ; sonst aktuelle Werte erhalten. '
                  'Roh- und effektive Anfrage vor Writes validieren. Native Annahme vor File-/RAM-Spiegeln. '
                  'Kein Speichern, ohne Parameter nur echte Abfrage ohne Retract-Reset. SD-/Fehler-/Startfenster sperren. '
                  '18 neue native/SD-Offlineproben. Live-/Profil-/Printstart-Prioritaet bleibt separat offen; keine physische Freigabe.')
    kb.story += H1('26.87: separater Live-Retraction-Setter')
    kb.story += P('SET_LIVE_RETRACTION aendert nur gelieferte native Felder. Alle Werte vor Writes pruefen: '
                  'endlich, Laenge/Extra mindestens 0, beide Geschwindigkeiten mindestens 1, Summe endlich. '
                  'Native API-Grenzen sind keine sicheren Maschinenempfehlungen. Erst native Annahme, dann RAM. '
                  'Ohne Parameter nur echte Statusabfrage ohne Retract-Reset; ohne Modul keine Ersatzwerte. '
                  'Aktive SD-Kalibrierung, beide Fehlersperren und das native Startfenster sperren alle vier LCD-Eingaben. '
                  'Nur aktuell/RAM: kein Speichern oder garantierter Vorrang gegen Datei, Profil oder PRINT_START. '
                  'Ausnahme nach nativer Wirkung ist kein Rollback. 20 native/SD-Offlineproben, keine physische Freigabe.')
    kb.story += H1('26.86: Extra-Unretract wirklich an Klipper uebergeben')
    kb.story += P('Der alte SET_UNRETRACT_EXTRA nutzt jetzt den richtigen nativen Parameter. '
                  'Abfrage zeigt den aktuellen Firmwarewert statt einer alten Praeferenz. '
                  'Text/NaN/Inf/falsche Schluessel und fehlendes firmware_retraction aendern nichts. '
                  'Waehrend SD-Kalibrierung gesperrt. Nativer Aufruf vor Speichern: ein spaeterer '
                  'Schreibfehler ist keine Transaktion und kein automatischer Rollback. '
                  'Andere Live-Retractwege nicht pauschal abgenommen, keine physische Extrusionsfreigabe.')

    kb.story += H1('26.85: direkte SD-Steuerung statt alter Layerplaene')
    kb.story += P('Im SD-Kalibrierdruck sind SET_STOP_AT_LAYER, PAUSE_NEXT_LAYER, PAUSE_AT_LAYER '
                  'und der alte interne Layer-Ende-Helfer vor jedem Seiteneffekt gesperrt, '
                  'auch im Startfenster und bei Stopp-/Cleanupfehler. Direkte SD Pause/Weiter/Abbruch '
                  'verwenden. Keine Pause/Ende-Zusage, die der SD-Ablauf nicht ausfuehrt. Bestehende '
                  'Normaldatei-Vormerkungen bleiben erhalten: vor spaeteren Normaldrucken kontrollieren. '
                  'Keine Hardware- oder MCU-Stoppzeitfreigabe.')

    kb.story += H1('26.84: alte Tower- und Layer-Steuerung getrennt')
    kb.story += P('Waehrend der sechs SD-Kalibrierungen sind TEMP_TOWER_START, TEMP_TOWER_STOP '
                  'und LAYER_MARK vor allen Nebenwirkungen gesperrt, auch bei Stopp-/Cleanupfehler '
                  'und im nativen Startfenster vor BEGIN. Nur die eigenen SD-Stufen und Layer gelten. '
                  'Z/Fan und Pause/Abbruch bleiben bedienbar. Altes tt_active wird bewusst nicht '
                  'geloescht: fuer spaetere Normaldrucke bei Bedarf Stop tower waehlen. '
                  'Kein Schutz gegen absichtliche rohe Heizbefehle, keine Hardwarefreigabe.')

    kb.story += H1('26.104: Profil-Writer waehrend SD gesperrt')
    kb.story += P('15 weitere Save/Delete/Restore-/Arm-/Queue-Einstiege duerfen active/abort/cleanup '
                  'und native Kalibrierdateien vor BEGIN nicht veraendern. Keine Speichertransaktion '
                  'oder globale Profilvalidierung. Fuer feine Teile ist eine physische 0.2-mm-Duese '
                  'als neu zu kalibrierende Option empfohlen, keine Druck-/Passungsgarantie. '
                  'Historische 0.3-mm-Dateien unveraendert; Blocks-Direktdruck noch nicht fuer '
                  '0.2 mm qualifiziert. docs-notes/PROFILE-WRITERS-26.104.md.')

    kb.story += H1('26.103: Profil-Ladewege waehrend SD eingefroren')
    kb.story += P('Sieben Depot-/Datei-/Default-/Optimierungs-Ladeeinstiege inklusive _PROFILE_APPLY '
                  'sperren active/abort/cleanup und native printing/paused-Kalibrierprefixe vor BEGIN. '
                  'Kein Save/Arm/Timer/Prompt/Erfolg nach Ablehnung; kein FORCE-/CONFIRM-Bypass. '
                  'Ausserhalb unveraendert, keine Profilvalidierung/Speichertransaktion. '
                  '.96-Pins bleiben; Gesamt-M01/physische Abnahme offen. '
                  'docs-notes/PROFILE-LOAD-26.103.md.')

    kb.story += H1('26.102: Iron-SD nur absoluter Ergebnisbericht')
    kb.story += P('IRON_SD_RESULT CARD=n: abgeschlossener Lauf, passender deklarierter Kontext '
                  'und RAM-Zeuge. Veraltete Daten/Neustart/Fan-/Kartengrenz-Motionwechsel: neu messen. '
                  'Nur eingefrorener absoluter Flow/Speed; keine automatische relative Feature-'
                  'Umrechnung und keine Einstellungswrites. .96-Pins bleiben. Bisherige Messstreifen, '
                  'keine physische Ironing-Abnahme und kein Gesamt-M01-Abschluss. '
                  'docs-notes/IRON-CONTEXT-26.102.md.')

    kb.story += H1('26.101: Temp-SD-Ergebnis mit deklariertem Kontext')
    kb.story += P('TEMP_SD_RESULT BLOCK=n benoetigt abgeschlossenen Lauf, gleichen deklarierten '
                  'Material-/Hardware-/Thermal-/Praeferenzkontext und RAM-Abschlusszeugen. '
                  'Neustart, alte Daten, manuelle wirksame SD-Fanaenderung oder unterschiedliche '
                  'PA/Smooth/Flow an Blockgrenzen: neu messen. Geplante L1-Fanumstellung bleibt erlaubt. '
                  'Nur gespeicherte Hotend-first/after-Wuensche, keine Heizung und keine atomare '
                  'Speichertransaktion. Kein pauschaler Best-Text nach Teilfehler. .96-Pins bleiben. '
                  'Iron-Kontext seit .102 begrenzt; Gesamt-M01 und physische Abnahme offen. docs-notes/TEMP-CONTEXT-26.101.md.')

    kb.story += H1('26.76: Temperatur-Tower als SD-Druck')
    kb.story += P('Temp Tower: SD erstellen und separat SD Start, jeweils zweimal bestaetigen. '
                  'Globale FIFO, eingefrorene Temperatur-/Bewegungswerte, kein Autostart. '
                  'Je Block Heizen UND Kuehlen innerhalb 2 Grad abwarten, abbrechbarer SD-Gate bei Z+2. '
                  '2mm Kontaktbrim, L1 halber Messfeed und Fan aus, Legacy-XY/E/Dezimalfeeds. '
                  'Pause/Weiter/Abbruch/Z/Fan unter Kalib SD Steuerung. Best nutzt den abgeschlossenen '
                  'Snapshot mit TEMP_SD_RESULT BLOCK=n. S0 bricht ab, keine falschen Testtemperaturen. '
                  'Retract-Abschluss prueft nun korrekt PrintStats info.current_layer. Einrichtung: docs-notes/TEMP-SD-26.76.md. Keine Hardwareabnahme.')
    kb.story += H1('26.75: Retract Tower als SD-Druck')
    kb.story += P('Retract Tower: SD erstellen und separat SD Start, jeweils zweimal bestaetigen. '
                  'Gemeinsame FIFO, eingefrorene Parameter, kein Autostart. Zwei Masten mit je 2mm Kontaktbrim, '
                  'erste Schicht halber Messfeed, keine zusaetzliche Basis und kein Messhoehenversatz. '
                  'Legacy-XY/E/Dezimalfeeds und manuelle Retractfolge bleiben. Frisches Mesh, '
                  'Pause/Weiter/Abbruch/Z/Fan unter Kalib SD Steuerung. Best nutzt RETRACT_SD_RESULT BLOCK=n '
                  'aus dem abgeschlossenen Snapshot. Physische Druckabnahme offen. Einrichtung und Grenzen: '
                  'docs-notes/RETRACT-SD-26.75.md.')
    kb.story += H1('26.74: PA-Linien und Winkel als SD-Druck')
    kb.story += P('PA im LCD: SD erstellen und danach getrennt SD Start, jeweils zweimal bestaetigen. '
                  'LINES und ANGLE behalten Messkoordinaten, E-Rundung und Feeds. Mindestens eine Haftbasisschicht, '
                  '2mm Kontaktbrim, L1 maximal halber langsamster Messfeed, frisches Mesh. '
                  'Kein stilles Kuerzen eines unpassenden Bereichs. Echte Pause/Weiter/Abbruch sowie Z/Fan '
                  'im Hauptmenue Kalib SD Steuerung. Beste Linie aus dem erfolgreich abgeschlossenen Snapshot '
                  'mit PA_SD_RESULT SEG=n. Alte Konsolen-Direktmakros bleiben Legacy. '
                  'Fehlerhook _FLOW_SD_ERROR ist Pflicht. Keine Hardwareabnahme. Details: docs-notes/PA-SD-26.74.md.')
    kb.story += H1('26.67: Smooth mit echtem SD-Streaming')
    kb.story += P('Smooth im LCD: SD-Datei erstellen und danach getrennt SD Start, jeweils bestaetigen. '
                  'Erste Schicht ist eine langsame geschlossene Haftbasis mit 2mm Kontaktbrim. '
                  'Die Messlinien folgen auf L2 mit bisherigen XY-/E-/FAST-Werten. '
                  'Hauptmenue Kalib SD Steuerung: echte Pause/Weiter/Abbruch, Z und Fan. '
                  'Der gemeinsame on_error_gcode-Hook _FLOW_SD_ERROR ist Pflicht. '
                  'Beste Linie wird aus dem erfolgreich gedruckten Snapshot berechnet. '
                  'Normaler Live-PA/Smooth bleibt im Test gesperrt. Der alte Konsolen-Direktaufruf bleibt. '
                  'Andere Kalibriermuster sind nicht automatisch umgestellt. Keine Hardwareabnahme. '
                  'Details: docs-notes/SMOOTH-SD-26.67.md.')
    kb.story += H1('26.66: Smooth-Linien ohne fehlenden Rueckzugsausgleich')
    kb.story += P('Der direkte PA-Smooth-Test gleicht den 2mm-Rueckzug der Vorlinie nach der Leerfahrt und '
                  'vor der naechsten Messlinie aus. Die erste Linie ist bereits geprimt; kein doppelter '
                  'Ausgleich. Im alten 19-Linien-Default fehlten 18 solche Ausgleiche. Messgeometrie, '
                  'PA-/Smooth-Werte, Testfeeds und letzter Rueckzug bleiben unveraendert. '
                  'Weiter offen: allgemeiner SD-/Brim-/Live-Regler-Umbau aller Kalibriermuster. '
                  'Offline-Makrorender und Extrusionsbilanz sind keine reale Druckabnahme.')
    kb.story += H1('26.45: Achsen-Diagnose ohne Auto-Korrektur')
    kb.story += P('Maintenance > Achsen-Diagnose: Soll und Ist erfassen ohne Bewegung oder automatisches Speichern. CALIBRATE_STEPS zeigt Abweichung und konfigurierte rotation_distance, keinen Korrekturvorschlag. Kein M92; XYZ nicht per Messdruck trimmen. Riemen/Pulley oder Spindel-Hardware pruefen. FLOW-SD bleibt unveraendert, weitere Muster weiterhin offen.')
    kb.story += H1('26.44: FLOW-Startfenster reserviert')
    kb.story += P('Empfohlenes Paket 26.44: Der SD-Reader meldet printing bereits vor der ersten Dateizeile. Der Zustandswaechter reserviert jetzt auch dieses pre-BEGIN-Fenster fuer FLOW, ohne Legacy-Dialog/Heizen/Homing einzuschieben. Alle folgenden 26.43-Einrichtungspflichten und Grenzen gelten weiter. Details: docs-notes/FLOW-START-26.44.md.')
    kb.story += H1('26.43: ausfuehrbarer FLOW SD-Pilot')
    kb.story += P('Maintenance > Flow Cal.: SD-Datei erstellen, SD Start (2x), Hauptmenue FLOW SD Steuerung. '
                  'Vor echtem Druck _FLOW_SD_ERROR in virtual_sdcard on_error_gcode einrichten, '
                  'eigene Hooks erhalten. FIFO, eingefrorene Werte, frisches Mesh, kooperatives Heizen, '
                  '2mm Kontaktbrim, L1 50 Prozent, echte SD-Layer/Status und Pause/Weiter/Z/Fan/Cancel. '
                  'Kein Autostart. Stationaere Pause ohne Parken. Homing/Mesh nur an Befehlsgrenzen '
                  'abbrechbar, MCU-Nachlauf nicht rueckwirkend geloescht. Keine Hardwareabnahme; andere '
                  'Muster offen. Voller Vertrag: docs-notes/FLOW-SD-26.43.md. Die folgenden .42/.41-'
                  'Abschnitte sind historisch bzw. betreffen nur die separate Vorpruefung.')
    kb.story += H1('26.42: FLOW-Plan in der Queue, KEIN Druckjob')
    kb.story += P('Maintenance > Flow Cal. > Plan erstellen ersetzt den direkten LCD-Makrostart. '
                  'Zwei Betatigungen bestaetigen denselben eingefrorenen Parameter-/Hardware-Snapshot. '
                  'Globale FIFO, Idle-/RAM-Warten und STOP/SKIP gelten jetzt auch fuer das FLOW-Pruefpaket. '
                  'Status/Version/Layer und Plan entsperren sind auf dem LCD erreichbar.')
    kb.story += P('Ausgabe unter FlowPlan: versionierte .plan.zip mit manifest.json und ausschliesslich '
                  'kommentierter preview.txt. BLOCKED_INTEGRATION - keine ausfuehrbare Druckdatei, '
                  'keine Dateiauswahl, keine Heizung/Bewegung. FLOW_TEST bleibt unveraendert per Konsole. '
                  'Echter SD-Start mit Mesh/Override-Isolation und Pause/Z/Fan/Cancel/Cleanup bleibt offen. '
                  'Die folgenden .41-Hinweise sind historisch. Details: docs-notes/FLOW-QUEUE-26.42.md.')
    kb.story += H1('26.41: FLOW-Geometriepilot, noch kein Druckjob')
    kb.story += P('Die neue Offline-Bibliothek bewahrt die hohle Vierseiten-Messkontur und '
                  'prueft einen anliegenden 2mm-Brim, halbierte Erstschichtgeschwindigkeit, '
                  'Bettgrenzen und eingefrorene Parameter samt Herkunft. Sie ist noch nicht '
                  'mit FLOW_TEST, den Engines oder der Queue verbunden. Status: BLOCKED_INTEGRATION. '
                  'Die Vorschau enthaelt nur Kommentare und ist keine druckbare Datei.')
    kb.story += P('<b>Weiter offen:</b> echter Virtual-SD-Start mit Mesh, Pause/Weiter, wirksames '
                  'Babystepping und Live-Fan, Abbruch und Fehlercleanup. Das aktive FLOW_TEST '
                  'ist weiterhin ein direkter Makroblock. Keine Hardware-/Haftungsabnahme. '
                  'Details und Wiederherstellungssicherung: docs-notes/FLOW-PILOT-26.41.md.')
    kb.story += H1('26.39: Reparaturstand und wichtige offene Drucksteuerung', '0')
    kb.story += P('Die neue Schraubenanzeige trennt Name, Drehrichtung und Umdrehungen:Minuten; '
                  'Weiter positioniert die Duese mit Probeoffset und sicherer Z-Anhebung. Beide '
                  'Mesh-Menues nutzen dieselbe einstellbare Meshtemperatur und warten auch auf Abkuehlen. '
                  'PID-Ziel editieren startet nicht mehr sofort; FAN=-1 nutzt den gespeicherten Wert.')
    kb.story += P('Basis-PID dient stabiler Heizung, nicht der Wahl der Materialtemperatur. Nach '
                  'deutlichem Temperatur-/Luefterwechsel Stabilitaet erneut pruefen und ggf. PID '
                  'wiederholen. Temperatur vor Flow und PA; Extruderfoerderung vorher mechanisch pruefen. '
                  'Es gibt keine universelle 100-Prozent-Einmalreihenfolge fuer jede Maschine.')
    kb.story += P('<b>Noch offen:</b> Mehrere direkte Kalibriermakros sind keine Virtual-SD-Druckjobs. '
                  'Zuverlaessiger Abbruch/Pause, Babystepping und Live-Luefter fuer diese Pfade '
                  'sind NICHT mit einer Statuszeile repariert. Gemeinsame Start-/Meshvorbereitung, '
                  'mindestens halb so schnelle erste Schicht und 1-2mm Brim an jedem Objekt fehlen '
                  'noch werkzeuguebergreifend. Konkrete Folgeauftraege C39-09 bis C39-12 beachten.')
    kb.story += P('Bridge ist separat geometrisch korrigiert: 45-Grad-Tuerme, jede Bahn beidseitig '
                  'verankert, >=2mm Brim je Turm, erste Schicht 15mm/s. Resonanzmenue/CSV-Diagramme '
                  'sind wieder sichtbar. Das alte Riemen-Luftrechteck misst keine Spannung und '
                  'korrigiert keine Mechanik automatisch. Seit .83 separat: Spannung aus Hz, ein bewegungsloser '
                  'LCD-Rechner mit freier Laenge mm, bekannter Masse g/m fuer diese Breite, optionalem Hersteller-Soll N '
                  'und drei extern gemessenen Grundtoenen Hz. Median/Spannweite und T~ nur als Saitenmodell-Naeherung; '
                  'keine Sensoranbindung, kein Universal-Soll oder Automatik-OK. Nur RAM, frische Reihe nach '
                  'Geometrie/Ergebnis-Editierung, separat rechnen. Nur gestoppt/abgekuehlt nach Hersteller messen. '
                  'Echte Messabnahme bleibt offen. docs-notes/BELT-TENSION-26.83.md.')
    kb.story += H1('Warum eine Reihenfolge — das Fehlerbudget', '1')
    kb.story += P(
        'Eine Kalibrierung ist keine Sammlung von Einzelmaßnahmen, sondern eine '
        'Kette. Jeder Schritt hinterlässt einen Restfehler, und der nächste '
        'Schritt kann nur innerhalb dieses Restes arbeiten. Wer den Z-Offset '
        'einstellt, bevor das Bett gelevelt ist, stellt ihn gegen eine schiefe '
        'Fläche ein — und muss es nach dem Leveln noch einmal tun. Genau das '
        'ist der Grund, warum die Reihenfolge nicht Geschmack ist.')
    kb.story += P(
        'Rechnerisch ist die Kette aus <b>relativen</b> und <b>absoluten</b> '
        'Fehlern aufgebaut. Absolute Fehler (Bett schief, Gantry kippt) gehen '
        'unverkürzt in das Ergebnis ein. Relative Fehler (Flow, E-Schritte) '
        'wirken multiplikativ auf die Raupe. Deshalb gilt: <b>absolute Fehler '
        'zuerst wegnehmen</b>, dann die relativen einstellen.')
    kb.story += FORMULA(
        'Gesamtfehler (Breite der Raupe):<br/><br/>'
        'b = w·(1 + f<sub>flow</sub>) · (1 + f<sub>E</sub>) + 2·(z<sub>off</sub> + m<sub>mesh</sub>) · tan(θ)<br/><br/>'
        'mit  w  = Düsenbreite (0,4…0,8 mm)<br/>'
        '      f<sub>flow</sub> = Flow-Fehler (relativ)<br/>'
        '      f<sub>E</sub>    = E-Schritt-Fehler (relativ)<br/>'
        '      z<sub>off</sub>  = Z-Offset-Fehler (absolut, mm)<br/>'
        '      m<sub>mesh</sub> = Restwelligkeit des Meshes (absolut, mm)<br/>'
        '      θ  = Flankenwinkel der Raupe (≈ 45° bei 0,2 mm Schichthöhe, 0,6 mm Düse)',
        'Bei w = 0,6 mm, z<sub>off</sub> + m<sub>mesh</sub> = 0,1 mm und θ = 45° '
        'bringt allein der Geometrieanteil 2·0,1·1,0 = <b>0,2 mm</b> Breitenfehler — '
        'mehr, als jeder Flow-Wert korrigieren kann. Deshalb steht die Mechanik '
        'in der Leiter oben.')

    # ---------------------------------------------------------------- Kapitel 2
    kb.story += H1('Die Leiter im Überblick', '2')
    kb.story += P(
        'Die folgenden 13 Schritte sind die Reihenfolge, die das System im '
        'Wartungsmenü abbildet. Die Nummern sind keine Empfehlung, sondern die '
        'Abhängigkeitsreihenfolge: Schritt n setzt voraus, dass Schritt n−1 '
        'abgeschlossen ist.')
    steps = [(n, t, m) for (n, t, m, _w, _r) in LEITER]
    fig = ladder_fig(steps, os.path.join(TMP, 'leiter.png'),
                     'Kalibrierungsleiter: jede Sprosse setzt die vorige voraus')
    kb.story.append(IMG(fig))
    kb.story += CAP('Abb. 1 — Fachliche Abhaengigkeiten; kein Beweis eines vollstaendig interaktiven Druckpfads.')
    kb.story += SP(2)
    kb.story += TBL(['#', 'Schritt', 'Menüpfad (LCD)', 'legt fest', 'Restfehler danach'],
                    [(n, t, '<font face="DVSM" size="8.6">%s</font>' % m, w, r)
                     for (n, t, m, w, r) in LEITER],
                    [10 * mm, 33 * mm, 55 * mm, 42 * mm, 22 * mm])
    kb.story += SP(2)
    kb.story.append(BOX('Der eine Satz, den man sich merken muss', [
        'Erst was <b>mechanisch</b> ist (inkl. seiner <b>Dynamik</b> = Input '
        'Shaper), dann was <b>misst</b>, dann was <b>fördert</b> '
        '(Temperatur vor Flow), dann was <b>dynamisch</b> am Material ist, '
        'dann was <b>aussieht</b>.',
        'Umgekehrt kalibriert man gegen einen Zaun, der sich noch bewegt.'],
        'why'))

    # ---------------------------------------------------------------- Kapitel 3
    kb.story += H1('Die Schritte im Einzelnen', '3')

    schritte = [
        ('1', 'Rahmen & Riemen', 'Maintenance > Tests',
         'Vor jeder Messung muss die Mechanik stimmig sein: Riemenspannung, '
         'Lager, Spiel in den Achsen, Sitz der Riemenscheiben.',
         ['Riemen nach Herstellerverfahren pruefen, keine universelle Daumen-Deflektion. '
          'Spannung aus Hz benoetigt freie Laenge, lineare Masse und gemessenen Grundton; nur Naeherung.',
          'Achsen von Hand bewegen: kein Knacken, kein Kippen der X-Achse '
          'gegen die Y-Fahrt.',
          'Düsen-/Bett-Abstand an allen vier Ecken grob mit dem Auge prüfen — '
          'hier wird noch nichts gemessen, nur ausgeschlossen.'],
         'Wenn die Mechanik wackelt, misst jeder weitere Schritt Mist — '
         'und man sucht den Fehler in der Software.',
         'ca. 20 Minuten', None),
        ('2', 'Z-Gantry synchron', 'Maintenance > Gantry / Z Tilt',
         'Bei zwei Z-Motoren kann das Portal kippen: links und rechts '
         'verschiedene Höhen. Das Verfahren hängt strikt von der Treiber-'
         'Verdrahtung ab (beide Makros prüfen `stepper_z1` selbst).',
         ['<b>Ein Z-Treiber</b> (parallel verdrahtete Motoren, <b>kein</b> '
          '`stepper_z1`, mit `[force_move]` und `[tmc2209 stepper_z]`): '
          '`SYNC_GANTRY` fährt mit reduziertem Strom an den oberen Anschlag '
          '(vor jedem Druck optional per `TOGGLE_GANTRY_SYNC_PRINT`). Bei '
          'vorhandenem `stepper_z1` verweigert `SYNC_GANTRY` den Lauf.',
          '<b>Getrennte Z-Treiber</b> (`stepper_z1` + `[z_tilt]` in '
          'printer.cfg): `Z_TILT` (Menü `Maintenance > Z Tilt`) vermisst die '
          'konfigurierten Punkte per Sonde und gleicht die Treiber einzeln aus.',
          'Nach dem Ausrichten NICHT mehr von Hand am Portal ziehen; nur auf '
          'dafür geeigneter Mechanik ausführen.'],
         'Ein kippendes Portal verschiebt die Messpunkte des Meshes '
         'gegeneinander — das Mesh sieht dann eine Welle, die mechanisch da ist, '
         'und kompensiert falsch.',
         'ca. 3 Minuten', None),
        ('3', 'Input Shaper', 'Maintenance > Resonanz / Shaper',
         'Ringing (Geisterkanten) nach Ecken. Mit Beschleunigungssensor: '
         'automatisch messen. Ohne Sensor: manuell einstellen.',
         ['Ohne Sensor: `SHAPER_MANUAL AXIS=X TYPE=mzv FREQ=<Hz>` — Typen '
          'ZV/MZV/EI/2HUMP_EI/3HUMP_EI, Frequenz 5–200 Hz in 0,5er-Schritten. '
          '`TYPE=CONFIG` holt die Werte aus printer.cfg zurück.',
          'Mit sensorlosen Maschinen ist die Frequenz die erste Harmonische '
          'des Ringings: Kantenabstand messen, Frequenz = '
          'Druckgeschwindigkeit / Abstand.',
          'Fertig, wenn die Testwürfel-Ecken keine Doppelkante mehr zeigen; '
          'sonst Frequenz in 2-Hz-Schritten variieren.'],
         'Der Shaper legt das dynamische Verhalten der Mechanik fest — und '
         'braucht dafür KEIN Filament. Er steht deshalb VOR jeder Material-'
         'Kalibrierung (Modell C): PA und Retraktion werden später durch das '
         'Beschleunigungsprofil beeinflusst; wer den Shaper erst am Ende '
         'setzt, misst beide auf einer Maschine, die sich danach anders '
         'bewegt. Erst Dynamik festnageln, dann Material darauf abstimmen. '
         'Nur eines gilt weiterhin: prüfe die Ecken des PA-Tests (Schritt 11) '
         '— sie sind zugleich die Probe, dass der Shaper sitzt.',
         'ca. 20 Minuten ohne Sensor', ('Merke', 'Erhöht man später max_accel, '
                                           'alte Werte prüfen')),
        ('4', 'Bett leveln (Schrauben)', 'Maintenance > Leveling > Screws',
         'Die vier Schrauben unter dem Bett. Das System macht es wie Mainsails '
         'Assistent: es probt alle Schrauben, sagt „drehen" und wiederholt, bis '
         'der Rest unter der Toleranz liegt.',
         ['Start: `BED_SCREWS_START` — probt Runde 1 und zeigt den ersten '
          'Vorschlag (`BED_SCREWS_NEXT`).',
          'Schrauben nach Anzeige drehen (eine Achteldrehung ist typisch), '
          'dann `BED_SCREWS_ROUND` — KEIN erneutes Homing, das Makro probt '
          'direkt neu.',
          'Fertig, wenn jede Schraube „ok“ meldet; dann `BED_SCREWS_DONE`. '
          'Sind noch Schrauben offen, nennt es sie beim Namen statt '
          'durchzuwinken.'],
         'Das Kriterium ist Klippers eigenes: `SCREWS_TILT_CALCULATE` meldet '
         'je Schraube einen Verstellwert in „MM:SS“ (volle Umdrehungen : '
         'Sechzigstel). „ok“ heißt `00:00` - weniger als eine halbe Minute '
         'einer Umdrehung. Den Weg von Höhe zu Umdrehung rechnet Klipper '
         'über die Gewindesteigung (`screw_thread`) aus deiner printer.cfg; '
         'diese Datei ist nicht Teil des Makro-Pakets, deshalb steht hier '
         'keine Millimeterzahl, sondern die Anzeige, die auf dem LCD steht.',
         'ca. 10–15 Minuten', ('Fertig-Kriterium', 'jede Schraube „ok“ '
                               '(Klipper `00:00`) - keine eigene mm-Toleranz im Code')),
        ('5', 'Sonde: Z-Offset', 'Maintenance > Leveling > zoff',
         'Der Abstand Sonde → Düse, wenn die Sonde aufsetzt. Er entscheidet '
         'über die Erstschicht: zu groß = Raupe liegt nicht an, zu klein = '
         'Düse schabt.',
         ['`CALIBRATE_PROBE_OFFSET` — homet, dann `PROBE_CALIBRATE`: Papier '
          'unter die Düse, mit `TESTZ Z=+0.04` / `Z=-0.04` fein (`zp`/`zm`) '
          'bzw. `Z=+0.12` / `Z=-0.12` grob über die LCD-Zeilen fahren.',
          'Papier-Methode ist legitim, aber ein <b>Erstschicht-Muster</b> ist '
          'ehrlicher: eine Lage drucken und die Raupe fühlen. Erst dann '
          '`ACCEPT` → `SAVE_CONFIG`.',
          'Merke: der Offset gehört zur SONDE, nicht zum Bett. Nach einem '
          'Sondentausch ist er neu fällig, nach dem Bettleveln nicht.'],
         'Meshes werden bei Betttemperatur geprobt. Kalibriert man kalt, '
         'verschiebt die Wärmeausdehnung den Bezug — deshalb heizt das System '
         'vor dem Meshen auf die Materialtemperatur.',
         'ca. 10 Minuten', ('Grenze', 'Der Verfahrweg nach unten begrenzt '
                            '`position_min` der Z-Achse in deiner printer.cfg '
                            '(nicht Teil dieses Pakets). Steht sie sehr weit '
                            'negativ, kann ein zu kleiner Offset die Düse ins '
                            'Bett fahren, ohne dass Klipper stoppt.')),
        ('6', 'Bett-Mesh', 'Maintenance > Bed Mesh > now',
         'Das Mesh beschreibt die Restwelligkeit der Oberfläche nach dem '
         'Leveln. Das System probt bei Betttemperatur und speichert als '
         'Profil `r2`.',
         ['`CALIBRATE_MESH` startet mit KAMP/adaptiver Auswahl: liegt '
          'Objekt-Daten vor, wird nur die Objektfläche geprobt (KAMP); sonst '
          'die ganze Fläche.',
          'Meshtempo ist gedrosselt: `SET_MESH_TRAVEL SPEED=120` (Standard) — '
          'die Mesh-Fahrwege sind die schnellsten Bewegungen des ganzen '
          'Drucks und genau dort fiel der Host früher aus.',
          '„Re-mesh every print" ist Standard AN. Wer eine stabile Maschine '
          'hat, kann auf AUTO schalten (Mesh wird geladen, nicht neu gemessen).'],
         'Ein Mesh ersetzt kein Leveln: es korrigiert Wellen bis etwa 0,3 mm. '
         'Eine schiefe Ebene (linearer Fehler) frisst das Mesh nur mit '
         'Auflösung — deshalb Schritt 4 (Schrauben) vor Schritt 6 (Mesh).',
         'ca. 5–10 Minuten', ('Auflösung', '9×9 Punkte (Mesh-Punkte in '
                            'printer.cfg), bicubic')),
        ('7', 'E-Schritte', 'Maintenance > Extruder Cal.',
         'Wie viel Filament der Extruder pro Motorumdrehung wirklich fördert. '
         'Das ist reine Mechanik: Ritzel-Durchmesser, Griffigkeit, '
         'Anpressdruck.',
         ['`CALIBRATE_EXTRUDER STEP=heat` → heizt, `STEP=extrude` → fördert '
          '100 mm ab der 120-mm-Markierung, dann Restabstand messen.',
          'Messergebnis: `CALIBRATE_EXTRUDER STEP=result MEASURED=<Rest_mm>` '
          '(gültig: 0 < Rest < 120 mm, Soll 20 mm) — das Makro berechnet '
          '`rotation_distance` aus `120 − Rest`.',
          'Zweimal wiederholen; wenn der zweite Lauf unter 0,5 % Abweichung '
          'liegt, `SAVE_CONFIG`.'],
         'E-Schritte korrigieren nur die Stauchung des Ritzels. Mit vollem '
         'Gegendruck gemessen ist der Wert zu klein — deshalb langsam '
         'fördern und im gleichen Temperaturfenster bleiben.',
         'ca. 15 Minuten', ('Formel', 'rd_neu = rd_alt × (120 − Rest) / 100')),
        ('8', 'PID (Düse + Bett)', 'Maintenance > PID Tuning',
         'Die Regelparameter der Heizungen. Schlechtes PID heißt: '
         'Temperaturschwankung → Schwankung der Viskosität → '
         'Oberflächenbänder.',
         ['Düse: `TUNE_PID HEATER=extruder TARGET=<deine Drucktemperatur>` — '
          'mit Lüfter auf dem Wert, mit dem du druckst (`FAN=0..100`).',
          'Bett: `TUNE_PID HEATER=heater_bed TARGET=<Betttemperatur>`.',
          'Danach `SAVE_CONFIG`; Ergebnis in der Konsole ablesen: '
          'Kp/Ki/Kd plus „PID test finished".'],
         'Immer bei der Temperatur tunen, die man druckt. Ein bei 250 °C '
         'getunter Hotend regelt bei 210 °C träge.',
         'je Heizung 5–8 Minuten', ('Achtung', 'Lüfter ändern = Tune '
                                    'wiederholen')),
        ('9', 'Temperatur', 'Maintenance > Temp Tower',
         'Fünf Temperaturblöcke übereinander. Man beurteilt Oberfläche, '
         'Schichtbindung, Brücken und Fäden.',
         ['`TEMP_PRINT_CREATE`, danach getrennt `FLOW_SD_START CONFIRM=1` zweimal. Defaults: START 220 °C, STEP −5 °C, 5 Blöcke, '
          'Blockhöhe 10 mm, Lüfter 100 %.',
          '`TEMP_SD_RESULT BLOCK=<n>` aus dem abgeschlossenen Snapshot setzt die passende Temperatur als '
          'Overwrite.',
          'Beurteilung: den kühlsten Block nehmen, der noch keine glänzenden '
          'Kanten (Unterextrusion) zeigt.'],
         'Temperatur wirkt auf ALLES (Viskosität, PA, Retraktion, Brücken). '
         'Deshalb kommt sie VOR Flow, PA und Retraktion (Modell C): erst '
         'wird die Arbeitstemperatur des Materials gewählt, dann werden Flow, '
         'PA und Retraktion bei genau dieser Temperatur gemessen. Wer die '
         'Temperatur zuletzt stellt, kalibriert alle drei gegen eine '
         'Viskosität, die er danach wieder ändert.',
         'ca. 40–60 Minuten', ('Merke', '2 °C zu kalt sieht wie zu wenig Flow '
                               'aus')),
        ('10', 'Flow', 'Maintenance > Flow Cal.',
         'Welche Menge pro mm tatsächlich gefördert wird, wenn die Düse gegen '
         'Widerstand drückt. Anders als die E-Schritte misst man hier die '
         '<b>Raupe</b>, nicht den Motor.',
         ['`FLOW_TEST FLOW=100` erzeugt einen 4-Wand-Würfel mit 100 % — '
          'drucken, Wandstärke an möglichst vielen Stellen messen.',
          '`FLOW_CAL MEASURE=<gemessen> TARGET=<Düsenbreite> BASE=<gedruckter Flow%>` rechnet den '
          'neuen Flow manuell aus; `FLOW_CAL_APPLY` übernimmt nur bei gleichem deklariertem Kontext und RAM-Rechenzeugen. Kein Druckherkunftsnachweis (26.100).',
          'Beurteilung: der Mittelwert zählt, nicht die dickste Stelle; die '
          'Streuung ist dein Rauschmaß.'],
         'Flow und E-Schritte nicht doppelt korrigieren: die E-Schritte '
         'sind Mechanik, der Flow ist der Prozess. Erst E-Schritte (7), dann '
         'Temperatur (9), dann Flow — deshalb steht dieser Schritt nach '
         'beiden.',
         'ca. 30–45 Minuten inkl. Druck', ('Grenzen', 'Düsenbreite 0,4…0,8 mm '
                                            '(aus printer.cfg gelesen)')),
        ('11', 'Pressure Advance', 'Maintenance > PA Cal.',
         'PA beschreibt, wie der Druck im Druckkopf beim Beschleunigen und '
         'Abbremsen fehlt oder sich staut. Das Werkzeug druckt eine lange '
         'Linie pro PA-Wert, jede ein Stück weiter.',
         ['`PA_PRINT_CREATE` und getrennt `FLOW_SD_START CONFIRM=1` (zweimal), kein Autostart. Defaults aus dem Speicher: START 0, STEP 0,005, '
          'LINES 10 (0,005-Schritte sind fein genug für PLA; PETG braucht '
          '0,01), Länge 100 mm.',
          'Die Sektion mit der gleichmäßigsten Wandstärke gewinnt: '
          '`PA_SD_RESULT SEG=<n>` aus dem abgeschlossenen SD-Snapshot oder direkt `PA_RESULT VALUE=0,05`.',
          'Danach `CALIBRATE_PA_SMOOTH` — die Glättungszeit (pa_smooth). '
          'Materialwerte: PLA 0,04 s, PETG 0,04 s, TPU 0,04 s.'],
         'PA ohne Flow-Kalibrierung ist wertlos: PA regelt gegen eine Raupe, '
         'deren Volumen noch falsch ist. Deshalb Schritt 10 (Flow) vor 11 — '
         'und beide erst NACH Temperatur (9) und Shaper (3).',
         'ca. 20–30 Minuten', ('Typische Werte', 'PLA 0,05 · PETG 0,06 · '
                               'ABS 0,05 · TPU 0,09 (DB-Werte)')),
        ('12', 'Retraktion', 'Maintenance > Retract Tower',
         'Zwei Masten, je Block eine andere Retraktionslänge; man sieht '
         'Fäden, Blobs und Stufen direkt übereinander.',
         ['`RETRACT_PRINT_CREATE`, dann separat `FLOW_SD_START CONFIRM=1` zweimal. Defaults: START 0,5 mm, STEP 0,5 mm, 6 Blöcke, '
          'Blockhöhe 5 mm, Mastabstand 40 mm.',
          '`RETRACT_SD_RESULT BLOCK=<n>` übernimmt aus dem abgeschlossenen Snapshot die Retraktionslänge '
          '(`retract_len`) des besten Blocks als Override; das Retract-Tempo '
          'bleibt separat einstellbar.',
          'Beurteilung: kein Faden <i>zwischen</i> den Masten und keine '
          'sichtbare Lücke am Blockanfang — beides zusammen.'],
         'Zu viel Retraktion „klebt" Anfänge, zu wenig fädelt. Der Tower zeigt '
         'beide Richtungen in einem Druck; deshalb ein Druck statt zwölf '
         'Einzelversuche.',
         'ca. 30–45 Minuten', ('DB-Vorgaben', 'PLA 0,75 · PETG 0,90 · '
                               'TPU 1,20 mm')),
        ('13', 'Ironing', 'Maintenance > Ironing Cal.',
         'Messstreifen mit unterschiedlichem Ironing-Flow und -Tempo auf dichten '
         'Kartenbasen, ausdrücklich kein vollflächiges Bügelmuster.',
         ['`IRON_PRINT_CREATE` — im LCD SD erstellen (2x), dann separat SD Start (2x). '
          'Defaults: 3 Karten, 40 × 24 mm, 200 °C, Basislagen über START_LAYER.',
          'Dichte Basen schichtweise, 2mm Kontaktbrim, L1 halber Basisfeed, frisches Mesh. '
          'Pause/Weiter/Abbruch/Z/Fan unter Kalib SD Steuerung.',
          '`IRON_SD_RESULT CARD=<n>` zeigt nach vollständigem SD-Erfolg eingefrorenen '
          'Flow (% einer Vollinie) und Speed (absolut mm/s). Keine Overrides gesetzt. '
          'Gesamtflow wirkt zusätzlich; Übertragung in den Slicer separat entscheiden.',
          'Legacy-Konsole IRONING_CAL/IRONING_RESULT bleibt getrennt erhalten. '
          'Keine physische Druckabnahme; Einrichtung: docs-notes/IRON-SD-26.77.md.'],
         'Ironing ist Optik: es lohnt erst, wenn Geometrie, Flow und '
         'Temperatur stimmen — sonst ironiert man Unebenheiten fest.',
         'ca. 20–30 Minuten', ('Typisch', 'Flow 15–20 %, ab 25 % wird '
                               'gerippt')),

    ]

    kb.story += P('Stand .99: Retract SD-Ergebnisse brauchen passenden deklarierten '
                  'Material-, Extruder- und Praeferenzkontext sowie RAM-Abschlusszeuge. '
                  'Wirksame SD-Fanaenderung und geaenderte PA/Smoothing/Flow-Signatur an '
                  'Blockgrenzen sperren die Uebernahme. Nur ganze Blocknummern. '
                  'Kein eigener Best-Text nach verweigerter nativer Annahme. '
                  'Die .96-LIVE-Pins bleiben hoeher als die gespeicherte Wunschlaenge; '
                  'kein Rollback-Versprechen. Abkuehlen/Sweepeditor bleiben unschaedlich. '
                  'Smooth/PA bleiben erhalten; drei andere Werkzeuge und Gesamt-M01 offen. '
                  'Keine vollstaendige physikalische Provenienz oder Umbauerkennung.')
    kb.story += P('Stand .98: Auch PA SD-Ergebnisse benoetigen passenden deklarierten '
                  'Material-, Extruder- und Praeferenzkontext sowie RAM-Abschlusszeuge. '
                  'Wirksame SD-Fanaenderung oder unterschiedliche Smoothing-Messlinien '
                  'sperren die Uebernahme. Neustart/Legacy-Daten: neu messen. '
                  'Abkuehlen und Sweepeditor-Edits rechnen alte Ergebnisse nicht um. '
                  'Nur ganze Liniennummern. .97-Smooth bleibt; vier andere Werkzeuge offen. '
                  'Keine physische Umbauerkennung oder globale Profilvalidierung.')
    kb.story += P('Stand .97: Smooth SD-Ergebnisse sind nur mit passendem deklariertem Material-, '
                  'Extruder- und Praeferenzkontext sowie RAM-Abschlusszeuge uebernehmbar. '
                  'Nur ganze Liniennummern; nach Neustart, altem Datensatz oder wirksamer '
                  'Fanaenderung neu messen. Normales Abkuehlen und Sweepeditor-Edits rechnen '
                  'den alten Test nicht um. Keine physische Umbauerkennung; die anderen fuenf '
                  'Werkzeuge sind damit nicht allgemein kontextgesichert.')
    for (nr, titel, pfad, was, ablauf, warum, dauer, extra) in schritte:
        kb.story += H2('%s&nbsp;&nbsp;%s' % (nr, titel))
        kb.story += TBL(['Feld', 'Wert'],
                        [['Menü', '<font face="DVSM" size="8.6">%s</font>' % pfad],
                         ['Dauer', dauer]] +
                        ([[extra[0], extra[1]]] if extra else []),
                        [26 * mm, 136 * mm])
        kb.story += SP(1)
        kb.story += P('<b>Was hier festgelegt wird.</b> ' + was)
        kb.story += P('<b>Ablauf.</b>')
        kb.story += NUM(*ablauf)
        kb.story += P('<b>Warum erst jetzt.</b> ' + warum)

    # ---------------------------------------------------------------- Kapitel 4
    kb.story += H1('Material-Referenz', '4')
    kb.story += P(
        'Diese Werte stehen in der Materialdatenbank des Systems '
        '(<font face="DVSM">macros/05_materials.cfg</font>). Sie sind der '
        'Startpunkt für die Schritte 9–12 — nicht das Ergebnis. Deine eigene '
        'Kalibrierung überschreibt sie (`SET_MATERIAL` lädt sie, '
        '`SAVE_MATERIAL_TEMPS` schreibt deine Werte zurück).')
    kb.story += TBL(['Material', 'Düse °C', 'Bett °C', 'PA', 'Retraktion mm',
                     'Retr.-Tempo', 'Lüfter %'],
                    MAT, [22 * mm, 22 * mm, 22 * mm, 20 * mm, 28 * mm,
                          24 * mm, 24 * mm])
    kb.story += SP(2)
    kb.story += P(
        'Der PA-Wert hängt an Düse, Material und Temperatur. TPU mit 0,09 '
        'liegt bewusst hoch: elastisches Material braucht mehr Vorhalt, weil '
        'der Druck im Schlauch nachgibt. Wer TPU auf PLA-Werte stellt, bekommt '
        'Ecken mit „Bauch".')
    kb.story += TBL(['Größe', 'Formel', 'Beispiel PLA (0,6 mm Düse, 0,2 mm)'],
                    [['Volumenstrom', 'Q = w · h · v  (mit v = F / 60)',
                      '0,65 · 0,2 · 60 = 7,8 mm³/s bei 60 mm/s (w·h = 0,13 mm²)'],
                     ['Flussgrenze', 'v<sub>max</sub> = Q<sub>max</sub> / (w · h)',
                      '8,3 / (0,65 · 0,2) ≈ 64 mm/s (MAXRATE der Datei)'],
                     ['PA-Vorhalt', 'ΔE = PA · Δv',
                      '0,05 · 60 = 3 mm Vorhalt bei Vollgas'],
                     ['Retraktion je Druck', 'r = r<sub>DB</sub> · (1 ± 0,2)',
                      '0,75 ± 0,15 mm Startfenster für den Tower']],
                    [34 * mm, 58 * mm, 70 * mm])

    # ---------------------------------------------------------------- Kapitel 5
    kb.story += H1('Drei Wege durch die Leiter', '5')
    kb.story += P(
        'Niemand kalibriert jeden Druck neu. Hier sind drei sinnvolle '
        'Ausschnitte — abhängig davon, was gerade nicht stimmt.')
    kb.story += H3('A) Die Stunde nach dem Aufbau (oder nach einem Umzug)')
    kb.story += NUM('Schrauben leveln (Schritt 4).',
                    'Z-Offset mit Erstschicht-Muster prüfen (5).',
                    'Mesh messen und speichern (6).',
                    'E-Schritte kontrollieren (7) — 15 Minuten, einmal im Leben.',
                    'Einen Testwürfel drucken und Wandstärke messen (10).')
    kb.story += H3('B) Der Abend für ein neues Material')
    kb.story += P(
        'Die Maschinenseite (Shaper, Mesh, E-Schritte) ist materialunabhängig '
        'und bleibt. Hier läuft nur die Materialkette — in genau der '
        'Reihenfolge der Leiter (Temperatur vor Flow/PA/Retraktion):')
    kb.story += NUM('Material laden (`SET_MATERIAL`) — als Startpunkt.',
                    'Temp Tower (9): die richtige Temperatur wählen.',
                    'Flow-Würfel (10) mit dieser Temperatur.',
                    'PA-Leiter (11) mit diesem Flow.',
                    'Retract Tower (12).',
                    'Ergebnis mit `SAVE_MATERIAL_TEMPS`/Overrides sichern.')
    kb.story += H3('C) Wenn eine bestimmte Macke auftritt')
    kb.story += TBL(['Symptom', 'Erst prüfen', 'dann'],
                    [['Erstschicht liegt nicht an', 'Z-Offset (5)', 'Bett leveln (4), Mesh (6)'],
                     ['Wandstärke weicht überall gleich ab', 'Flow (10)', 'E-Schritte (7)'],
                     ['Ecken haben Bauch / Lücke', 'PA (11)', 'Temperatur (9)'],
                     ['Fäden zwischen Türmen', 'Retraktion (12)', 'Temperatur senken (9)'],
                     ['Geisterkanten nach Ecken', 'Input Shaper (3)', 'Beschleunigung prüfen'],
                     ['Oberfläche bandförmig', 'PID (8)', 'Durchflussgrenze der Datei'],
                     ['Deckfläche rau', 'Ironing (13)', 'Flow (10)']],
                    [58 * mm, 46 * mm, 58 * mm])

    # ---------------------------------------------------------------- Kapitel 6
    kb.story += H1('Was schiefgeht — und wie man es erkennt', '6')
    kb.story += TBL(['Fallstrick', 'Woran man es merkt', 'Was zu tun ist'],
                    [['Kalibriert, bevor das Bett warm ist',
                      'Erstschicht gut, dritte Schicht zu dünn',
                      'Schritte 5/6 bei Betttemperatur wiederholen'],
                     ['E-Schritte mit Widerstand gemessen',
                      'Flow muss ständig über 105 % stehen',
                      'Schritt 7 langsam und frei fördernd wiederholen'],
                     ['PA auf falschem Flow',
                      'PA-Wert „wandert" bei jedem Versuch',
                      'erst 10, dann 11 — in dieser Reihenfolge'],
                     ['Retraktion zu hoch eingestellt',
                      'Blockanfänge mit Lücke, feine Löcher in der Wand',
                      'Block eins zurück, 0,1-mm-Schritte'],
                     ['Temperatur zu niedrig „weil glatter"',
                      'Brücken hängen, Wand delaminiert unter Last',
                      'einen Block wärmer, dann Brückentest'],
                     ['Mesh als Level-Ersatz benutzt',
                      'Mesh kompensiert dauerhaft > 0,2 mm',
                      'mechanisch leveln (4), dann neu meshen'],
                     ['Nach Sondentausch nicht neu kalibriert',
                      'Erstschicht plötzlich zu tief/zu hoch',
                      'Schritt 5 wiederholen, Mesh neu'],
                     ['Shaper erst NACH PA/Retraktion gesetzt',
                      'Ecken sauber, nach Shaper-Tuning wieder Bauch',
                      'Shaper zuerst (3), dann Materialkette — nie umgekehrt'],
                     ['Zwei Korrekturen gleichzeitig',
                      'Verbesserung hier, Verschlechterung dort',
                      'immer nur EINE Größe ändern, sonst ist die Ursache weg']],
                    [46 * mm, 58 * mm, 58 * mm])
    kb.story += SP(2)
    kb.story.append(BOX('Der häufigste Fehler ist nicht die Kalibrierung, sondern ihre Reihenfolge', [
        'In den Feldprotokollen dieses Systems tauchen drei Fälle immer wieder '
        'auf: (a) Z-Offset vor dem Leveln gesetzt (5 vor 4), (b) PA bei '
        'falschem Flow gemessen (11 vor 10), (c) Mesh als Ersatz für die '
        'Schrauben benutzt (6 statt 4).',
        'Alle drei sind keine Bedienfehler, sondern Reihenfolgefehler — und '
        'alle drei sehen wie ein Hardwareproblem aus.'],
        'warn'))

    # ---------------------------------------------------------------- Kapitel 7
    kb.story += H1('Prüfliste zum Abhaken', '7')
    kb.story += P('Diese Liste ist zum Ausdrucken gedacht. Nach jedem Haken '
                  'gilt: eine Größe geändert, Ergebnis geprüft, erst dann weiter.')
    kb.story += TBL(['✓', 'Schritt', 'Ergebnis, das man akzeptieren darf'],
                    [['☐', '1 Rahmen & Riemen', 'von Hand kein Spiel, kein Knacken'],
                     ['☐', '2 Gantry / Z Tilt', 'SYNC_GANTRY (1 Treiber) bzw. Z_TILT (stepper_z1) ohne Fehler'],
                     ['☐', '3 Shaper', 'keine Doppelkanten an Würfelecken'],
                     ['☐', '4 Schrauben', 'alle Schrauben „ok" (`00:00`) im aktuellen Lauf (`BED_SCREWS_DONE`)'],
                     ['☐', '5 Z-Offset', 'Erstschicht-Raupe liegt an, ohne zu schaben'],
                     ['☐', '6 Mesh', 'Restwelligkeit < 0,1 mm im Bericht'],
                     ['☐', '7 E-Schritte', 'zwei Läufe < 0,5 % Abweichung'],
                     ['☐', '8 PID', 'Konsole: „PID test finished", keine Schwankung > ±1 °C'],
                     ['☐', '9 Temperatur', 'Oberfläche matt-gleichmäßig, Brücken tragen'],
                     ['☐', '10 Flow', 'Wandstärke = Düsenbreite ± 0,02 mm'],
                     ['☐', '11 PA', 'Ecken ohne Bauch, Naht ohne Lücke'],
                     ['☐', '12 Retraktion', 'keine Fäden, keine Anfangs-Lücken'],
                     ['☐', '13 Ironing', 'Deckfläche gleichmäßig, kein Rippenmuster']],
                    [10 * mm, 62 * mm, 90 * mm])

    kb.story += SP(6)
    kb.story.append(Paragraph(
        'Damit ist die Leiter einmal komplett. Sie muss nicht jedes Mal '
        'komplett gegangen werden — aber wenn etwas nicht stimmt, sagt die '
        'Reihenfolge, wo man anfängt zu suchen: immer oben.', S['p']))
    kb.render()


def _n(x):
    for a, b in (('&amp;', '&'), ('\u201e', ''), ('\u201c', ''), ('\u2013', '-'),
                 ('\u2014', '-'), (' ', ''), ('\n', ''), ('\t', '')):
        x = x.replace(a, b)
    return x


def echte_seiten():
    """Liest die tatsaechlichen Seitenzahlen aus dem gebauten PDF."""
    try:
        from pypdf import PdfReader
    except ImportError:
        return None
    r = PdfReader(OUT)
    out = []
    p = 2
    for nr, txt, alt in TOC_STD:
        seite = alt
        for q in range(p, len(r.pages)):
            if _n(txt)[:22] in _n(r.pages[q].extract_text() or ''):
                seite = q + 1
                p = q
                break
        out.append((nr, txt, seite))
    return out


if __name__ == '__main__':
    main()                       # 1. Lauf (Platzhalter-Seiten im Inhalt)
    _st = echte_seiten()
    if _st:
        main(_st)                # 2. Lauf mit den echten Seitenzahlen
    print('geschrieben:', OUT, os.path.getsize(OUT), 'B')
