# Projektstand und Restaufträge – Abgleich nach .63

> Neuer Teilabgleich der Ausgabegruppen: [Ausgabepublikation 2026-12-12](AUSGABEPUBLIKATION-ABGLEICH-2026-12-12.md); ersetzt keine vollständige Abnahme.

**Kurzantwort: Nein, ein vollständiger Abschluss aller jemals aufgeführten
Aufgaben ist noch nicht belegt.** Es gibt viele implementierte Teilblöcke,
überholte Altbefunde und auch noch echte Softwarearbeit. Eine sinnvolle Zahl
„noch X Aufgaben“ lässt sich aus den überlappenden Listen derzeit nicht seriös
ableiten. Diese Übersicht ist ein Arbeitsabgleich, keine neue parallele
Aufgabenquelle. Sie bezieht sich auf Quellstand `35c0349` (.63); die .64-Änderung
an StringArt ist unten zusätzlich genannt.

## Was diesmal tatsächlich verglichen wurde

- Das 81er-Register enthält die Nummern 1–81 ohne Lücke; sämtliche Themen sind
  unten in Gruppen referenziert. Der historische Text und dessen V/O/F-Status
  sind keine automatisch aktuelle Abnahme.
- Der Quellenindex `python3 tools/r2_task_source_index.py` fand auf .63
  2.934 sich überschneidende Quellen-/Reviewdatensätze: 512 Briefingblöcke,
  521 ältere Briefingzeilen, 93 Konzeptüberschriften, 101 Master-Checkboxen,
  32 alte Backlogpositionen sowie weitere Register-, Dokument- und
  Codehinweise. 777 Dateien lagen im geprüften Suchbereich. Das sind **keine
  2.934 unabhängigen oder offenen Aufgaben**. Treffer sind nicht alle einzeln
  fachlich gegen Implementierung und Nutzerentscheid verifiziert.
- Der Index fand einen `NotImplementedError` bei `_iter_source_pts` in
  `tools/r2_cake.py`; die aktuelle Quellsuche findet nur dessen Definition,
  die tatsächlich verwendete Verarbeitung liegt in `_scan_geometry`. Das ist
  ein unbenutzter Stub, kein Beweis eines aktiven Cake-Fehlers. Dynamische
  externe Aufrufe sind durch diese Suche nicht ausgeschlossen.
- Hier sind die 24 bestehenden A38-Pakete mit aktuellen Belegen und konkretem
  Rest zusammengeführt. Die Belege nennen vorhandenen Code und Tests; sofern
  nicht ausdrücklich eine Testzahl angegeben ist, bedeutet die Nennung
  **nicht**, dass die jeweilige komplette Testsuite in diesem Schritt lief.
  Die 101 Checkboxen/512 Briefingblöcke sind nicht vollständig einzeln
  abgenommen. A38-01 bleibt deshalb offen.

## Gegenstand und Entscheidungen

**T** = vorhandener Teil, aber Gesamtvertrag noch nicht nachgewiesen oder nicht
vollständig implementiert; **O** = konkrete Software-/Abgleicharbeit offen;
**Q** = externe Originaldaten/Referenz fehlen; **F** = reale Wirkung/Passung
noch nicht nachgewiesen; **D** = nach Nutzerentscheidung geparkt/abgelehnt.
Auch eine Zeile ohne F behauptet keine Hardwareprüfung. Verweise sind
Repository-Pfade, keine Behauptung einer lückenlosen Beweiskette.

| Paket | Aktueller Beleg/integrierter Teil | Weiter offen oder begrenzt |
|---|---|---|
| A38-01 | Quellenindex `tools/r2_task_source_index.py`; Originale in `analyse/`, MASTER, 81er-Register | **O:** einzelne Anforderungen aus allen Primärquellen auf geltende Nutzerentscheidung, aktiven Code und Nachweis abgleichen. Weder Checkboxen noch diese Tabelle schließen dies automatisch. |
| A38-02 | `tools/r2_botanical_catalog_data.json`, `tools/r2_bricks_job.py`, `tools/test_botanicals_queue.py`, `docs-notes/QUEUE-AUTOMATISCHE-FORTSETZUNG.md` | **T/Q/F:** Katalog ist Entwurf, nicht als vollständige Originalstückliste oder Montagebeweis bestätigt. Fehlende Originalquellen separat ausweisen; keine erfundene Geometrie. |
| A38-03 | `tools/r2_bricks_gcode.py`, `tools/test_release51_bricks_support.py`, `tools/test_release58_bricks_removal.py` | **T/Q/F:** genaue Original-Gelenke, Stützenkontakte, Entfernbarkeit und Montage nicht allgemein belegt. |
| A38-04 | `tools/r2_output_names.py`, `tools/r2_durable_output.py`, `tools/r2_durable_tree.py`, `.63` direkte Form-/Dichtungs-/Binder-/Winkel-Ausgabe | **T/O:** nicht alle direkten Writer auf gleiche atomare Namens-/Originalschutzregel migriert. Mehrdatei-Publikation und externe Writer sind nicht generell transaktional. Alte Dateien nicht umbenennen. |
| A38-05 | `tools/r2_imaging.py`, `tools/test_png_transparency.py`, `tools/test_png_advanced.py`, `tools/test_image_cleanup_integration.py` | **T/O/F:** Bildauswahl, Revision, Format-/Ressourcengrenzen und Fehlermeldung nicht über jeden Einstieg durchgängig abgenommen; keine beliebigen Formate oder unbegrenzte Bilder versprechen. |
| A38-06 | `tools/r2_queue_intake.py`, `tools/r2_durable_queue.py`, `tools/test_queue_automatic_retry.py`, `tools/test_queue_receipt_without_source.py` | **T/O:** dauerhafte Jobs, getrennte Platten, Wiederanlauf und Belege vorhanden. Familienübergreifende STOP/SKIP-/Zombie-/Nachrichtenzustell- und unabhängige Writer-Matrix nicht vollständig. Physischer Druck ist kein wiederaufgenommener Generatorjob. |
| A38-07 | `tools/r2_transform_safety.py`, `tools/test_object_bbox_modes.py`, `tools/test_texture_geometry_safety.py` | **T/O:** gemeinsame Instanz-/Helferidentität und alle By-Object-/Mehrfachobjekt-Kombinationen nicht durchgängig belegt; Modifier nicht wegen Objektzahl oder Herkunft pauschal sperren. |
| A38-08 | `tools/toolchain.py`, `tools/toolchain_steps.py`, `tools/test_toolchain_queue_branches.py`, `tools/test_mold_plate_queue.py` | **T/O:** Cake-/Mold-Verzweigungen und unabhängige Queuejobs sind implementiert; die alte Aussage „Multi-Output generell abgewiesen“ ist überholt. Nicht jede Generator-/Modellkette und jeder Abbruch-/Handoff-Fall ist geprüft. Kein zusätzlicher LCD-Editor beauftragt. |
| A38-09 | `tools/r2_transform_safety.py`, `tools/test_transform_modal_arcs.py`, `tools/test_scale_height_profile.py`, `tools/test_twist_height_flow.py` | **T/O:** relative Achsen bei bekanntem Start, Bögen und Höhenprofile sind teilweise unterstützt. Parserpfade, Offsets, Units, unbekannte Startzustände und Makrowirkungen bleiben nicht universell belegt. |
| A38-10 | `tools/r2_postproc.py`, `tools/test_feature_modal_oracles.py`, `tools/test_r2_shadow.py` | **T/O/Q:** Feature-/Support-/Patternrollen samt UNKNOWN mit versionierten realen Slicer- und Negativfällen vollständig zuordnen. |
| A38-11 | `tools/r2_shadow.py`, historische Analysen in `analyse/` | **O/Q:** kalibrierte Konfidenz, Ground Truth, Metriken und Fehlerbudget nicht nachgewiesen; kein Genauigkeitsversprechen aus synthetischen Beispielen. |
| A38-12 | `tools/r2_shadow.py`, `tools/test_shadow_analysis_audit_v2.py` | **T/O/F:** lückenlose Erhaltungs-/Schema- und Ressourcenbelege für alle Analysepasses und Ziel-Pi fehlen. |
| A38-13 | `macros/`, `tools/test_profile_validation.py`, `tools/test_release102_flow_context.py` | **T/O/F:** komplette Kalibrierungs-/Ergebnis-/Profil-/Anzeige-Matrix nicht erledigt; bestehende Teilpfade nicht als Gesamtmatrix ausgeben. |
| A38-14 | `tools/r2_postproc.py`, `tools/test_machine_snapshot_queue.py`, `macros/` | **T/O/F:** Maschinenraum, Park/Probe und Kinematik für alle Helfer nicht durchgängig belegt. Keine unaufgeforderte Änderung der Nutzerkonfiguration. |
| A38-15 | `tools/r2_queue_intake.py`, `tools/r2_postproc.py`, `tools/test_held_workflow.py` | **T/O/F:** Watcher bei wartendem Druck absichtlich pausiert, einmaliger Refresh vorhanden. Gesamte Poll-/Schreib-/RAM- und Pi-/MCU-Last nicht quantifiziert. |
| A38-16 | `menus/lcd_menues.cfg`, `web/menu_structure.json`, `tools/menu_sync_check.py`, `tools/test_output_browser.py` | **T/O/F:** LCD-/Web-Menüexport synchronisiert, Seitenbrowser seit .60. Gesamte Aktionen, Fehlermeldung, Verbindungsverlust und alternative Displays nicht vollständig belegt. |
| A38-17 | `MANUAL.md`, `MANUAL.pdf`, PDF-Generatoren, `docs-notes/` | **T/O:** historische Abschnitte widersprechen teils aktuellen Regeln. Vollständige inhaltliche Code-/PDF-/Bildparität fehlt; Stempel/Builder allein reichen nicht. |
| A38-18 | `tools/r2_postproc.py`, `tools/r2_giftbox_geometry.py`, `tools/r2_texture.py` | **T/O:** kreative Einzelwünsche aus Originalquellen und Nutzerentscheidungen noch einzeln disponieren. Geschenkbox ist experimentell, keine nachgewiesene mechanische Passung. |
| A38-19 | `tools/r2_postproc.py`, `tools/test_motion_fix_safety.py` | **T/O/F:** Quality-/Speed-Fix-Heuristiken, tatsächlich betroffene Oberflächen und Grenzfälle benötigen vollständige Zuordnung/Gegenbelege. |
| A38-20 | `tools/r2_texture.py`, `tools/test_texture_flow_modes.py`, `tools/test_texture_contour_normals.py`, `tools/test_toolchain_texture_queue.py` | **T/O/F:** Texturmodus/MAP und Ketteneingabe vorhanden. Innenkanäle, Wandstärke und alle Werkzeugkombinationen nicht pauschal nachgewiesen. |
| A38-21 | `tools/test_shutdown_watchdog_safety.py`, historische Shutdown-Analyse | **T/Q/F:** Ursachen wie Strom, Sensor, Host/MCU und Transport nicht pauschal gleichsetzen; konkrete reale Vorfälle ohne Daten nicht rekonstruierbar. |
| A38-22 | `tools/r2_extra_generators.py`, vorhandene begrenzte OBJ-/Blocks-Wege | **D:** universelle STL-/Organik-Rekonstruktion ausdrücklich geparkt; nicht als erledigt oder ohne neue Entscheidung reaktiviert ausgeben. |
| A38-23 | `tools/r2_audio_play.sh`, `tools/r2_audio_synth.py`, `tools/test_audio_voice.py` | **T/F:** Host/Beeper und gewählter Klangbestand erhalten; reale Ausgabe-/Idle-Wirkung nicht offline bewiesen. |
| A38-24 | Quellen für KI-/Sprachideen im historischen Register | **D:** spätere Idee, keine automatische neue Umsetzung ohne Nutzerauftrag. |

## Abdeckung des 81er-Registers

Dies ist eine Themenlandkarte, keine doppelte Zählung neuer Aufgaben; Details
und alte Einzelzeilen stehen in `REGISTER-81-26.31.md`.

| Nummern | Zusammenhang / heutige Einordnung |
|---|---|
| 1–7 | Layer, Features, Support, Vokabular und Anzeige → A38-09/10/11/12/16. Alte Tests sind Teilbelege, nicht vollständige Semantik. |
| 8–19 | Rahmen, Dichtungen, Labels, Generatoren und Mold → A38-03/04/06/18; Passung separat. |
| 20–29 | Namen, Bild, Range, Scale, Vasen und Toolchain → A38-04/05/07/08/09. Die historische Tool-Vnn-Regel ist durch die spätere B-/Marker-Regel ersetzt. |
| 30–35 | Lüfter, Flow, Motion, Retract, Geschwindigkeit und Konsolenlast → A38-13/15. |
| 36–43 | Textur/PDF/Naht/Blur und Vasenpipeline → A38-07/17/20. Einzelne alte Textursperren sind überholt; reale Oberfläche ist nicht simuliert. |
| 44–50 | Audio, LED und Hardwareprofile → A38-14/23; keine erneute pauschale LED-/Klangentscheidung ableiten. |
| 51–58 | Eine Engine, Ressourcen, Pfadoptimierung, Shutdown, Dateiliste, Reinigung → A38-04/15/16/21. Zweite Postproc-Datei ist Kompatibilitätseinstieg, keine separate produktive Engine. |
| 59–66 | Kalibrierung, Menü, Shell, STATE und Klassifizierer → A38-09/10/13/14. |
| 67–75 | Testhygiene, OBJ, Paket, Update und Doku → A38-04/06/17; selektive grüne Suiten sind kein grüner Gesamtlauf. |
| 76–81 | Gerätekonfiguration/Feldtest, geparkte STL-Rekonstruktion, Web, kreative Ideen und geparkte KI → A38-14/16/18/22/24. |

## Überholte Angaben nicht als neue Bugs wiederholen

- Alte Aussagen „keine Wiederaufnahme“ oder „Multi-Output generell gesperrt“
  sind durch die dauerhafte Queue und Kettenverzweigungen teilweise überholt;
  dies ist keine pauschale Abnahme aller Lebenszyklusfälle.
- Die ursprüngliche Scale-Wiederholungssperre und ein zusätzlicher Recovery-
  Latch wurden ausdrücklich verworfen; sie sind keine offenen Wiedereinbauten.
- Große Katalogpläne dürfen verfügbare Teile verarbeiten und zeitweise
  unerreichbare Quellen einzeln nachholen. Diese Quellen können erst bei
  ihrer Vorbereitung eingefroren werden; der Nutzer hat das akzeptiert.
- Kein dauerhafter Dateisystem-Watcher während wartender Drucke. Letzte
  Dateiauswahl bleibt bis zur ausdrücklichen Neuauswahl erhalten.
- Alte ZIPs sind Backups, nicht das Projektziel; kein erneutes historisches
  ZIP-Analyseprogramm daraus ableiten.

## Diese Runde (.64)

Direktes StringArt nutzt jetzt die gleiche kurze Marker-/B-Kollisionsregel
und veröffentlicht nach abgeschlossener Normalisierung ohne Überschreiben.
Der Queuepfad hatte bereits eigene sichere Ausgabe; er behält seinen
bisherigen Namen und sein eingefrorenes Bild. Andere direkte Alt-Writer bleiben
offen; .64 bedeutet **nicht** Gesamtabschluss der Namensmigration.

Ein breiter Zusatzlauf auf .60 mit `test_generator_selection_safety` und
`test_live_menu_usability` schlug fehl; derselbe Fehlersatz wurde auch auf der
unveränderten .59-Basis reproduziert. Teile dieser Tests erwarten den vom Nutzer
abgelehnten Recovery-Latch bzw. ältere Menüentscheidungen. Sie dürfen weder
als heutiger Gesamt-PASS verbucht noch ohne Prüfung als neuer .60-Fehler
bezeichnet werden. Test-/Vertragsabgleich bleibt bei A38-06/16/67 offen.

## Fortschritt .65: Bilddateien und Originalschutz

Öffentliche Direktaufrufe für Lithophane, Bildstempel mit separatem Griff und
ColorPic schreiben zunächst privat, prüfen die Bildrevision vor der Ausgabe
und publizieren ohne Überschreiben mit der vereinbarten Marker-/B-Regel.
Behandelte Gruppenfehler rollen eigene Links bestmöglich zurück; vollständige
Crash-Atomarität für zwei Dateien und Schutz vor beliebigen Fremdschreibern
werden nicht behauptet. Die Queue behält unabhängige Platten und ihre
dauerhaften Ausgabebelege. 187 gezielte Offline-Tests einschließlich Queue,
Bilddecoder, Fehler-/Revisions- und Kollisionsfällen bestanden. Andere Writer
und die Gesamtzuordnung der Quellen bleiben offen.

Releasebau .65: Das unveränderte 128-MiB-Quellreview-Limit wurde durch die
fortlaufenden Projektänderungen um rund 7 KiB überschritten. Die historische
Inventar-JSON `verification-26.63-work/all-61-inventory-requests.json`
wurde ausschließlich durch Entfernen von JSON-Whitespace verkleinert;
Inhalt, Reihenfolge und alle Stringbytes blieben erhalten, der gelesene
JSON-Inhalt wurde verglichen. Originaldatei in Git-Stand `05c7376`, alter
SHA-256 `a3b650769a9c4692237bba474614737f9aa7a9143701d94ff996597cd7fff76f`,
kompakter SHA-256
`54425e2e4505e4a1343d47fa21402050447d36f1ba0308e476263a431d836195`.
Der Grenzwert und die Release-/Review-Gates wurden nicht aufgeweicht.

## Fortschritt .66: direkte Kalibrierdateien

Bridge, Resonanzdiagramm (Druck/Plot) und Plot-Kalibrierung publizieren erst
nach vollständiger Erzeugung und ggf. Nachbearbeitung ohne Überschreiben.
Die kurzen Marker sind im Dateibrowser und für Modifier-Historien registriert.
Kollisionen, parallele Aufrufe, fehlerhafte Nachbearbeitung und defekte Symlinks
wurden offline geprüft. Die alten synchronen Anfragen sind dadurch keine
dauerhaften Queuejobs; Resonanz-CSV-Dateien werden hier nicht eingefroren.
Andere Alt-Writer und der Primärquellen-Einzelabgleich bleiben offen.

## Fortschritt .67: direkte Labels und Textstempel

Direkte Labels und Textstempel mit optional separat erzeugtem Griff werden
privat vorbereitet und als Satz ohne Überschreiben veröffentlicht.
Mehrplattennamen und `B`-Kollisionen sind einheitlich, Fehler und Abbruch
hinterlassen bei normaler Bereinigung keine sichtbaren Teilergebnisse.
Die dauerhafte Queue behält ihre eigenständigen Platten und Griffjobs.
Stromausfall kann Teilsätze oder verborgene Dateien hinterlassen. Der
Primärquellenabgleich und weitere Alt-Writer sind nicht abgeschlossen.

Ein älterer Testlauf `test_release36_names` schlägt mit acht Fällen fehl, die
u. a. die historische V-Nummernkonvention erwarten; die restlichen Ursachen
sind nicht einzeln abgeglichen. Er ist kein bestandener Gesamtlauf. Der Queue-Fehlerzustand nach temporärem
Linkfehler ist `retrying`; die dortige veraltete Testerwartung wurde angepasst.

## Fortschritt .68: Plotter-Ausgabe und alte Anfragewege

Alte Plot- und Textplot-Nonce-Anfragen werden nach Empfang mit Kopie der
Quelle und eingefrorenen Einstellungen dauerhaft gespeichert und über den
bestehenden Queue-Wiederanlauf ausgeführt. Der Nonce-Kanal selbst kann vor
dem Empfang weiterhin Ereignisse verlieren. Direkte Textkonvertierung
publiziert geschützt mit Plot-/B-Namen; die technische Bild-/Vektorkonversion
verlangt ein freies explizites Ziel und überschreibt weder Quelle noch Ziel.
Quelle wird beim Lesen und vor Veröffentlichung auf Revision geprüft, nicht
gegen jeden fremden Schreiber exklusiv gesperrt. Die bestehenden Grenzen
der unterstützten Formate, Größe und PDF-Vektorauswertung gelten weiter.
182 gezielte Tests einschließlich Queue, Wiederanlauf, Ausgabe und Bildpipeline
bestanden. Andere Alt-Writer und der Einzelabgleich der Anforderungen bleiben.

## Fortschritt .69: Rahmenplatten direkt und in der Queue

Direkte Rahmen- und Mehrplattenausgabe wird privat vorbereitet und nach der
Normalisierung ohne Überschreiben mit den Queue-Markern veröffentlicht.
Bei Kollision erhält ein direkt erzeugter Satz einheitlich `B`; aufgefangene
Fehler rollen eigene Links bestmöglich zurück. Die Endmeldung verweist auf die
andere Rahmenplatte statt auf einen vorab geratenen Dateinamen. Bei Stromausfall
ist die Satzpublikation nicht atomar. Getrennte Queueplatten behalten ihre
eigenen Auftragsdaten und Belege. 262 gezielte Tests einschließlich Queue,
Mehrplatten, Kollisionen, Abbruch, Nachbearbeitungsfehler und Ketten bestanden.
Mechanische Passung und vollständiger Abgleich der Primärquellen bleiben offen.

## Fortschritt .70: Gussformen und Blank-Grundkörper

Direkte quellbasierte und parametrische Gussformen schreiben zunächst privat
und veröffentlichen fertige Platten ohne Überschreiben. Ein direkt erzeugter
Mehrplattensatz erhält bei Kollision dieselbe B-Generation. Quellbasierte
Formen prüfen die Dateirevision vor Veröffentlichung und bewahren ältere
Werkzeugmarker. Blank Mold erzeugt weiterhin ausdrücklich seinen eigenen
parametrischen Grundkörper; die interne Konturdatei wird anschließend entfernt
und `blank.file` ist `None`, statt ein unsichtbares Druckergebnis vorzutäuschen.
Queueplatten bleiben unabhängig und dauerhaft. Stromausfall kann einen
Teilsatz oder verborgene Arbeitsdateien hinterlassen; die Revision ist kein
exklusiver Schutz vor beliebigen Fremdschreibern. 168 gezielte Tests zu
Formen, Wiederanlauf, Werkzeugketten und Ausgabe bestanden; die reale
mechanische Passung und der Primärquellen-Einzelabgleich bleiben offen.

## Fortschritt .71: Schablonensätze und Geschenkverpackung

Direkte Spray- und Collageplatten prüfen die Bildrevision bei Lese- und
Veröffentlichungsablauf sowie beim Planen und nutzen bei Kollision eine
einheitliche B-Generation für den Satz. Behandelte Fehler rollen eigene Links
bestmöglich zurück; Crash-Atomarität und Schutz vor beliebigen fremden
Schreibern werden nicht behauptet. Die Queue verarbeitet Platten weiterhin
als unabhängige dauerhafte Jobs. Direkte Geschenkverpackungen veröffentlichen
erst nach Normalisierung unter beschreibenden Namen ohne Überschreiben; ihre
mechanische Passung bleibt experimentell. 213 gezielte Tests einschließlich
Queue, Bilddecoder, Fehler-, Kollisions- und Abbruchfällen bestanden. Weitere
Alt-Writer und der Primärquellen-Einzelabgleich sind offen.

## Fortschritt .72: direkte eingebaute Bausteine und Figuren

Die parametrischen eingebauten Bricks-/Figuren-Generatoren schreiben direkte
Platten privat und publizieren fertige Sätze mit kurzen Markern ohne
Überschreiben. Kollisionen erhalten eine gemeinsame B-Generation,
aufgefangene Fehler rollen eigene Links bestmöglich zurück. Queueplatten
bleiben eigenständige dauerhafte Jobs. Bei Stromausfall sind Teilsätze oder
verborgene Arbeitsdateien möglich. 246 gezielte Tests zu Queue, Wiederanlauf,
Katalog, Werkzeugen und Platten bestanden; zusätzlich fünf direkte
Ausgabetests nach einer Kompatibilitätskorrektur für Iterator-Eingaben.
Dies ist kein Abschluss von Bricks/Botanicals: Originaldaten, Quellen- und
Passungsfragen bleiben wie oben dokumentiert offen.

## Fortschritt .73: G-Code-Bausteinsets

Direkte BrickKit-Sätze werden privat gebaut, vor Veröffentlichung gegen
gewöhnliche Quelländerungen geprüft und mit `Kit`-Markern sowie gemeinsamer
B-Kollisionsgeneration ohne Überschreiben veröffentlicht. Planung prüft
ebenfalls die Quellrevision. Die Prüfung ist keine exklusive Sperre;
Stromausfall kann Teilsätze oder versteckte Arbeitsdateien hinterlassen.
Dauerhafte Queueplatten behalten ihre eigenen eingefrorenen Quellen und
unabhängigen Jobs. BY_OBJECT packt jetzt auch bei sehr kleinen passenden
Betten mehrere Platten, statt einen passenden Teilauftrag abzulehnen.
216 gezielte Tests und sechs direkte Ausgabetests bestanden. Dies ist kein
Abschluss von Bricks/Botanicals, insbesondere nicht der Originalquellen oder
mechanischen Passung.

## Fortschritt .74: zusammengefasste Aufgabenblöcke

- Statusplot: private Erstellung, `StatusPlot`-Marker und kollisionssichere
  B-Ausgabe im Plot-Ordner; Meldung/Dateiauswahl verweisen auf das Ergebnis.
- PHOTO-StringArt: Bildrevision wird bei direkter Erzeugung bis unmittelbar
  vor der Veröffentlichung kontrolliert, Queuequellen bleiben eingefroren.
- Resonanz: gewöhnliche Änderungen der CSV während des Einlesens werden
  erkannt; anschließend verarbeitet der Generator die eingelesenen Daten.
  Weder Bild- noch CSV-Revisionsprüfung ist eine exklusive Fremdwriter-Sperre.
- Historische Blank-Mold-Geometrieprüfung auf die absichtlich private
  parametrische Referenz und aktuelle Namen aktualisiert: 22/22 Prüfungen.

158 gezielte Queue-, Generator-, Bild-, Plot- und Namenstests bestanden.
Status- und Resonanzplot bleiben synchrone Aufgaben, keine dauerhaften Jobs;
physische Druck- und Messvalidierung ist dadurch nicht ersetzt.

## Fortschritt .75: mehrere Queue- und Wiederanlaufblöcke

- Dauerhafte Dateiausgaben: doppelte Zielpfade vor der Belegerstellung
  abgewiesen, Stagingänderungen während begrenzter Kopie erkannt; ein
  abgebrochener Versuch kann ohne defekten Beleg erneut anlaufen.
- Dauerhafte Verzeichnisausgaben: Änderungen während des Hashens, fehlerhafte
  und doppelte Belege sowie zu viele Zusatzdateien erkannt.
- Neustartabgleich: unabhängige Aufräum- und Berichtsbereiche und einzelne
  alte Arbeitsordner blockieren einander bei behandeltem Fehler nicht mehr.

227 gezielte Queue-, Wiederaufnahme-, Bricks-/Botanicals- und Kettentests
bestanden; nach abschließenden Anpassungen 43 Integritäts-/Recovery-Tests erneut bestanden. Keine
exklusive Fremdwriter-Sperre oder Garantie gegen alle Stromausfall-Szenarien.

## Fortschritt .76: Bricksplatten, Kollisionen und Wiederanlauf

Dauerhafte praktische Platten übernehmen keine bloß zufällig vorhandene
Datei ohne eigenen Ausgabebeleg; sie veröffentlichen bei Kollision eine
B-Variante. Batch- und Nachholbericht tragen den tatsächlichen Ausgabepfad.
Wenn dieser Bericht nicht gespeichert werden kann, bleibt der Ausgabebeleg
für automatischen Retry erhalten; vorhandene Ergebnisse werden wiederverwendet.
Nebenberichte überschreiben keine Fremddateien. Eigene Strict-Platten
vertrauen nur ihrem geprüften Plattenbeleg statt unbestätigten Planpfaden.
239 gezielte Queue-/Bricks-/Botanicals-Tests bestanden, nach finalem fsync
85 relevante Tests erneut bestanden. Das löst nicht die weiterhin offenen
Originalquellen, Originaltreue oder mechanische Passung der Teile.

## Fortschritt .77: zusammengefasste größere Arbeitsblöcke

1. Direkte Gruppenausgaben: doppelte Zielpfade erkannt, Abbruch bei jeder
   Verknüpfung beachtet und unvollständiges Rollback ausdrücklich gemeldet.
2. Strict-Queueplatten: Ausgabebeleg begrenzt/revisionsgeprüft, Duplikate
   abgewiesen, Dateien beim begrenzten Hashen auf Änderungen geprüft.
3. Praxisplatten: B-Kollisionsvarianten im Ergebnisindex; Fortschrittsbelege
   dürfen nur zum betreffenden Batch gehörende reguläre Platten benennen.
4. Katalogberichte: begrenztes Lesen, Symlink-Zwischenpfade für Nachholpläne
   abgewiesen, Verzeichnissynchronisation auch beim idempotenten Retry.
5. Temporäre HTTP-408-/425- und DNS-EAI_AGAIN-Fehler: als Einzelposition
   nachholbar statt als bleibender Teilefehler, Cache nur mit Kennzeichnung.
6. Alte Modifier-/Flow-Dokumentation auf Kettenverzweigung, 100-%-Skalierung
   und höhenabhängiges Twist-Verhalten abgeglichen.

Drei parallele gezielte Läufe: 81 + 216 + 198 bestandene Testausführungen,
mit gemeinsamen importierten Fixtures. Nach abschließender Anpassung der
Strict-Beleglesung weitere 37 Tests bestanden. Offline kein Nachweis von
Hardwarepassung, lückenloser Fremdwriter-Exklusivität oder Crash-Atomarität
direkter Mehrdateisätze.

## Fortschritt .78: Queue-Quellkopien

Bei der Annahme werden Quelldateien jetzt höchstens bis zu ihrer anfangs
festgestellten Größe gelesen; ein gleichzeitig wachsender Eingang kann den
Kopiervorgang damit nicht endlos verlängern. Verkürzte oder während der Kopie
veränderte Dateien werden nicht bestätigt. Auch die Hashvergleiche bei einem
Wiederholungsversuch und zwischen den beiden Cake-Hälften lesen begrenzt und
prüfen die Dateirevision. 123 gezielte Queue- und Generator-Testausführungen
bestanden. Diese Änderung ersetzt nicht die noch offenen Aufgaben der
Projektübersicht oder die Erprobung auf dem Drucker.

## Fortschritt .79: Katalogzugang und weitere Einordnung

Die normale Setup-/Update-Routine bietet bei interaktiver Ausfuehrung fuer den
ermittelten r2-postproc-Dienstbenutzer das Behalten, Aendern oder explizite
Online-Testen eines vorhandenen Rebrickable-API-Schluessels an. Der Test
umgeht den Cache und unterscheidet Ablehnung von Nichterreichbarkeit. Eine
Eingabe ist optional, bleibt verborgen und wird ausschliesslich lokal in der
privaten Einstellungsdatei gespeichert. Fuer oeffentliche Katalogendpunkte ist
kein Kontopasswort im Drucker erforderlich. Sonderkonfigurationen der
systemd-Umgebung (HOME, R2_CATALOG_CONFIG, REBRICKABLE_API_KEY) muessen dort
separat gepflegt werden; ein Umgebungsschluessel hat Vorrang. --check und
unbeaufsichtigte Aufrufe fragen nicht und testen nicht online.

Die im Arbeitsbaum vorhandenen Diagnose-Zusammenfassungen nennen keinen
belegten erfolgreichen Rebrickable-API-Zugriff. Ein funktionierender
Schluessel auf dem konkreten Drucker ist hier nicht nachgewiesen; die Umgebung
hat keinen Zugriff auf Rebrickable. Bricks-Originaltreue bleibt geparkt. Die
obige Quellenlandkarte bleibt ein thematischer Abgleich, keine abgeschlossene
Einzelabnahme aller historischen Anforderungen.

## Fortschritt .80: Plot-Ketten und Rahmenliste

- Plot-Ketten pruefen absolute lineare Pen-Bewegungen nun auch bei kompakten
  und kleingeschriebenen G-Code-Woertern; Extrusion, Moduswechsel, Boegen,
  doppelte oder ungueltige Koordinaten und verschobene XY-Ziele ausserhalb des
  Bettbereichs werden erkannt. Eingefrorene Startwerte werden ohne grobe
  `%g`-Rundung geschrieben; Kommentare am Plotstart bleiben erhalten.
  Abbruch kann auch waehrend der Kettenpruefung greifen. Fremdmakros und
  bereits bestehende Maschinen-Offsets werden dabei nicht physisch simuliert.
- In der kombinierten Rahmenliste wurden versehentlich als Zeichenkette
  gespeicherte interne Generatorparameter entfernt. Bereits vorhandene alte
  Listen werden beim Rendern ebenfalls bereinigt. Der Abbruch wird an den
  echten Rahmengenerator durchgereicht. Das betrifft die kombinierte Liste;
  die unabhaengigen dauerhaften Einzel-/Mehrplattenjobs bleiben davon getrennt.
  Der alte nonce-basierte Rahmenlisten-Workflow ist damit noch nicht als
  dauerhaft eingefrorener Queuejob nach einem Neustart nachgewiesen.
- 208 gezielte Testausfuehrungen bestanden, einschliesslich echter SVG-/Text-
  Plots, Rahmenlistenerzeugung, einzelner Rahmenplatten und Kettenverzweigung.
  Ein breiter historischer Suite-Lauf hatte zuvor zwei Rahmenlistenfehler und
  eine veraltete Erwartung, Cake BOTH sei gesperrt; die beiden Rahmenfehler
  sind nach der Korrektur erneut bestanden, die alte Sperre bleibt verworfen.

## Fortschritt .81: Rahmenliste als dauerhafter Plattenjob

`FRAME_LIST ACTION=build` verwendet jetzt die bestaetigte persistente Queue.
Die ausgewaehlte Rahmenliste wird bei der Annahme begrenzt und revisionsgeprueft
in den SQLite-Auftrag kopiert, Maschinenbett/Duese werden beim Startdialog
festgehalten. Spaetere Listenaenderungen oder Loeschung des Listenfiles aendern
den gespeicherten Plattenauftrag nicht. Nach Neustart wird er automatisch
fortgesetzt; bereits publizierte Ergebnisse werden anhand des dauerhaften
Belegs wiedergefunden statt erneut erzeugt. Kollisionen erhalten B-Suffix;
Queue-CLEAR kann den wartenden Auftrag entfernen. Die Bearbeitung und Anzeige
von Listenpositionen selbst bleiben die separaten Listenoperationen.

157 gezielte Tests bestanden, danach fuenf zusaetzliche Rahmentests inklusive
Kollision zweier Auftraege, Queue-CLEAR und Beleg-Wiederaufnahme. Der A38-06-
Einzelfall der kombinierten Rahmenplatte ist damit umgesetzt; dies ist keine
vollstaendige Abnahme aller alten Queue- oder Projekteintraege.

## Fortschritt .87: Twist und wiederholbare Werkzeugketten

Twist akzeptiert nun auch 0 Grad und kleine Winkel als eigene, wiederholbare
Modifier- und Toolchain-Schritte. Die Nullgrad-Kopie wird wie bisher auf dem
Bett zentriert; für sie wird das unveränderte Rechteck statt des unnötig großen
Rotationsumkreises auf Bettpassung geprüft. Dezimalwinkel bleiben im Marker
unterscheidbar, etwa `T0p25` oder `Tm0p1`; bestehende Ganzzahlmarker bleiben
unverändert. Gespeicherte Nullgrad-Aufträge wurden nach Queue-Neustart samt
Vorschaubild wiederhergestellt und ausgeführt.

Display-Hilfe, Makrotexte und Handbücher unterscheiden nun zwischen starren
Zügen auf gleicher Höhe und höhenveränderlichen Bahnen mit angepasster
Extrusion. TWIST.pdf erläutert die Überhangformel ausdrücklich als Modell,
nicht als Druckgarantie; TOOLCHAIN.pdf wurde entsprechend abgeglichen.
Der dokumentierte Abgleich ist ein bearbeiteter Einzelblock, keine Abnahme
aller historischen Aufgabenquellen.

## Fortschritt .88: progressive JPEGs in Bildaufträgen

Bild- und Plotgeneratoren akzeptieren zusätzlich 8-Bit-progressive JPEGs mit
einer oder drei Komponenten. Die Dekodierung nutzt Pillow in der Python des
Watchers, wobei dieselben Datei-, Seiten- und Pixelgrenzen vor der Dekodierung
gelten. Der bisherige Baseline-Decoder und sein Pixelverhalten bleiben erhalten.
Das normale Update-Setup versucht die benötigte Systemabhängigkeit python3-pil
bereits zu installieren; bei Fehlschlag wird die fehlende Abhängigkeit konkret
angezeigt. Die Quelldatei wird wie andere Bildjobs eingefroren, inklusive
Neustart ohne Original; der Ergebnisplot erhält sein Vorschau-PNG.

## Fortschritt .90: Statusplot als dauerhafter Auftrag

PLOT_STATUS erfasst die verfügbaren Statuswerte und Plottereinstellungen beim
Aufruf auf dem Klipper-Reactor und speichert jeden Auftrag einzeln in der
Queue. Nach Speicherbestätigung werden Aufträge nach Neustart automatisch
fortgesetzt; Ausgabe und Pfadvorschau verwenden den dauerhaften Ausgabebeleg.
Fehlende Messwerte erscheinen als Fragezeichen statt als erfundene Nullwerte.
Der ältere Nonce-Aufruf bleibt aus Kompatibilitätsgründen synchron; der normale
Makro-/LCD-Aufruf nutzt die Queue. Das Resonanzdiagramm bleibt bislang synchron.

## Fortschritt .91: Plotterkalibrierung und Punktvorschau

PLOT_CAL speichert jede Anforderung mit eigenen Plottereinstellungen in der
Queue und setzt nach Neustart fort. Die bisher ignorierte Auswahl Filament
wird im Kalibrierbogen tatsächlich als Extrusion ausgegeben. Ergebnis und
Vorschau gehören zum dauerhaften Beleg. Erkannte R2-Filamentplots zeigen auch
Punkte mit expliziter punktförmiger Extrusion; bloßes Zurücknehmen und
Wiederherstellen von Filament wird dabei nicht als Punkt dargestellt.
Historische Nonce-Anfragen bleiben aus Kompatibilitätsgründen synchron.

## Fortschritt .92: unabhängige Resonanzachsen

RESONANCE_DIAGRAM legt pro gewünschter Achse einen eigenen dauerhaften Auftrag
an. Die gewählte CSV, Drucker- und Plottereinstellungen werden vor der
Speicherbestätigung eingefroren. Fehlt eine Achse, wird sie einzeln gemeldet;
die andere wird nicht verworfen. Ergebnisse und Vorschauen werden mit Beleg
veröffentlicht. Die gespeicherten Shaper-Empfehlungen sind im Ergebnis
hinterlegt und bei vorübergehend fehlender Klipper-Verbindung automatisch
wiederholbar, auch wenn die Veröffentlichung bereits abgeschlossen war.
Direkte alte Aufrufe überlagern zwei Druckplatten bei kleinem Bett nicht mehr.
Alte Nonce-Aufrufe bleiben synchron.

## Fortschritt .93: dauerhafter Brückentest und Speicherbedarf

BRIDGE_TEST speichert jeden Auftrag mit unabhängigen Maschinen-, Material- und
Testparametern in der Queue; Ergebnis und Pfadvorschau werden gemeinsam
wiederherstellbar veröffentlicht. Lüfterwert 0 bleibt 0 statt auf 255 zu
springen. Bei sehr kleinen Höhen wird die lange Seite so angehoben, dass die
geplanten Höhen mindestens 10 mm auseinanderliegen. Das ist keine Zusage
über tatsächlichen Durchhang. Die G-Code-Erzeugung nutzt nun eine private
Datei statt einer vollständigen Zeilenliste im RAM; die bisherige Begrenzung
kurzer Fahrbewegungen bleibt erhalten. Für ein Referenzmodell war der erzeugte
G-Code gegenüber .92 zeilengleich. PLOT_TEXT kann während eines laufenden
Drucks zur Queue angemeldet werden. Alte Bridge-Nonce-Aufrufe bleiben synchron.


## .94 – Vorschau von Klipper-Bögen

Die Bahn- und Stiftvorschau unterstützt G17/G18/G19 mit I/J/K, auch helikal,
und bildet die Sehnenzahl anhand der eingefrorenen `[gcode_arcs]`-Auflösung
nach. Fehlt diese Information, wird 1 mm angenommen und sichtbar gewarnt.
Ein Offline-Vergleich nutzt das gepinnte Klipper-Original; installierte Firmware,
Makros und Maschinenbewegungen sind damit nicht nachgewiesen. Nicht betroffene
Modifier verwenden weiterhin ihren eigenen konservativen Parser. Quellenabgleich,
weitere Generatoren und die bewusst zurückgestellten Bricks-Aufgaben bleiben offen.


## .95 – Quellenannahme und verlorene Bestätigung

Die bei der Vorprüfung geprüfte Revision wird bis zum Öffnen der privaten
Kopie verbindlich geprüft – für G-Code, Bild, Texture-MAP, Kettenpreset und
Resonanz-CSV. Auch Cake BOTH kopiert beide Hälften aus derselben Revision;
misslungene erste Kopien werden bei nachgewiesen fehlendem Auftrag bereinigt.
Textur-MAP ist wie die übrigen Bildquellen auf 16 MiB begrenzt. Ein exakter
Retry derselben noch nicht umgewandelten Intake-ID verwendet bei gewöhnlichen
Einzeljobs und Cake BOTH den bereits gespeicherten Auftrag statt die originale
Quelle erneut zu öffnen. Nach Intake-Umwandlung ist dies kein allgemeiner
Idempotenznachweis. Dateirevisionen sind keine exklusive Sperre gegen fremde
Schreiber; ein vollständiger Familien-/Crash-Matrixnachweis bleibt offen.
