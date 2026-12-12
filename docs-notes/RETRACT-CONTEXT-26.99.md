# .99 – begrenzter deklarierter Kontext fuer Retract-SD-Ergebnisse

Nur `RETRACT_SD_RESULT BLOCK=<ganzer Block>`. Kein Gesamt-M01-/MASTER-
Abschluss. .97-Smooth, .98-PA und .96-Retract-LIVE bleiben erhalten; andere
Werkzeuge (Flow, Temp, Iron) und die ganze Profil-/Parameterhierarchie offen.

## Herkunft und Gueltigkeit

BEGIN erfasst Schema 1, eingefrorene Sweepwerte/Job, deklariertes Material,
Nozzle-/Filamentdurchmesser, rotation_distance/gear_ratio aus Klippers
Konfiguration sowie ausgewaehlte Temperatur-/Fan-/Flow-/PA-/Smoothing-/
Retract-Geschwindigkeitspraeferenzen und Materialvorgaben. Eine vorhandene
Drive-Deklaration ov_drive wird als DIRECT/BOWDEN mit eingefroren. Keine geratenen
Pflichtdaten: fehlende/defekte Angaben schaffen kein vertrauenswuerdiges Resultat.
`test` enthaelt Hotend-/Bettziele und initialen Fan; an Messblockgrenzen kommt
die erste wirkliche PA-/Smoothing-/Flowfaktor-Signatur hinzu. Der Jobhash bindet
den vollstaendigen eingefrorenen Producer-Request einschliesslich des manuellen
E-Tests. Keine neue native G10/G11-Testinterpretation.

Nur normaler FINISH nach allen Bloecken publiziert. Save-Datensatz und RAM-
Abschlusszeuge muessen identisch und der aktuelle deklarierte Kontext gleich
sein. Capture ist nur einmal am frischen aktiven Start erlaubt, nicht zur
spaeteren Neubenennung eines Resultats. Oeffentlich nur BLOCK, keine weiteren
Parameter. Ganze Bloecke, bestehende Laengenrange und eingefrorene Rechnung.

Wirksame Aenderungen ueber FLOW_SD_FAN verriegeln die Uebernahme, auch nach
Rueckstellen. Unterschiedliche PA-/Smoothing-/Flow-Signaturen an Messblock-
grenzen werden ebenso verriegelt. Wirkungsloser Fan-0-Befehl, normales Abkuehlen
und Sweepeditor-Edits rechnen den alten Lauf nicht um. Mehrere Bloecke desselben
aktuellen gueltigen Laufs bleiben nacheinander auswaehlbar.

Neustart ohne RAM-Zeuge, Legacy/defekte/extern geaenderte Daten, Kontextwechsel,
ungueltiger Block, aktiver/pausierter/native/VirtualSD-Druck oder Abbruch- und
Cleanup-Sperren lehnen vor Save/nativer Wirkung/Bewegung/Erfolgsmeldung ab.
Keine heimliche Heizung. Ohne firmware_retraction keine Uebernahme.

## LIVE bleibt hoeher; keine falsche Best-Anzeige

Der gueltige Wunsch geht unveraendert an SET_OVERRIDE_VALUE NAME=retract_len.
Der vorhandene .92/.96-Setter prueft das gesamte effektive native Set, nimmt
es nativ an, spiegelt erst danach und speichert die Wunschpraeferenz. Alle vier
LIVE-Pins bleiben hoeher: gespeicherte Wunschlaenge und nativer Wert koennen
absichtlich verschieden sein. Resultatauswahl ist KEINE Freigabe der Pins.
Native LIVE-Werte/-Maps sind deshalb keine zusaetzliche Kontextgleichheits-
bedingung. Das ist kein Nachweis physikalischer Uebereinstimmung aller
Testparameter mit jedem spaeter gepinnten nativen Wert.

Der fruehere eigene unbedingte `M117 Best...`-Nachlauf entfaellt. Ein fehlendes
Modul, defekte Pins oder verweigerte Annahme koennen dadurch kein falsches Best
mehr melden. Erfolgs-/Fehlermeldungen kommen aus dem vorhandenen Setter.
Native Fehler vor/nach Wirkung speichern keinen Erfolg. Ein Fehler nach
Wirkung kann den nativen Wert bereits geaendert haben; kein Rollback-Versprechen.
Zwei Save-Writes bleiben nichttransaktional, keine neue Storage-Transaktion.

## Nachweis und Grenzen

`tools/test_release101_retract_context.py`: 24 Methoden auf echtem gepinntem
GCode-/VirtualSD-/firmware_retraction-Dispatch, simulierte Motoren/Thermik.
SHA-fixierte .98-Fixture reproduziert Uebernahme nach regulaerem Materialwechsel
und den irrefuehrenden Best-Text ohne natives Modul. Aktuelle Gegenproben,
Neustart/korrupt/fehlend, native Fehler und alle 16 LIVE-Pin-Masken pruefen den
neuen Vertrag. Die bisherigen 23 Retract-Tests bleiben; nur deren erfolgreicher
Uebernahmefall bekommt bekanntes Material/rotation_distance statt erfundener
Produktionsdefaults. Fehlendes natives Modul wird weiter negativ getestet.
Qualifikation/CI/ZIP/PDFs: verification-26.99/summary.json nach Abschluss.

Keine physische Spulen-/Duesen-/Extrudererkennung oder vollstaendige physikalische
Provenienz aller Bedingungen. Vergleich aktueller Deklarationen, nicht jedes
vergangenen Profilwechsels. Motion-Vergleich an Blockgrenzen ist keine lueckenlose
Messung innerhalb eines Blocks. Fan-Latch nur fuer den unterstuetzten SD-Fanpfad;
kein beliebiger *_BASE-/Adminschutz. Explizite manuelle Rechner/Editoren bleiben
eigene Pfade. Keine allgemeine Profilvalidierung oder physische Druckfreigabe.

## Historische Evidenz ohne Datenverlust

.82/.83 workflow-06.txt.gz liegen verlustfrei als .gz.delta.xz vor: alter Git-
Blob und alte SHA256SUMS bleiben exakt pruefbar, keine ZIP-Loeschung/Logkuerzung.
Beispiel: `python tools/restore_evidence_delta.py docs-notes/verification-26.82/workflow-06.txt.gz.delta.xz NEUE_DATEI`.
Fuer .83 denselben Pfad mit verification-26.83 verwenden. Reviewlimits/Filter
unveraendert; rekonstruierte Container werden gegen Original-Git-SHAs geprueft.
