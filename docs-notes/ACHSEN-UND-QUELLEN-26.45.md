# 26.45 – Achsendiagnose und fortgesetzte Quellensuche

Dies ist ein **Teilabschluss**, nicht die Erledigung aller heutigen/alten
Aufträge. REGISTER-81, A38-01..24, C39-01..13/B39-ALL und MASTER-TODO gelten
weiter gemeinsam. Insbesondere sind weitere Kalibriermuster noch auf echtes
SD-Streaming umzustellen; fehlende Originalteile/-montagen bei Botanicals/RC
sind nicht durch Katalogeinträge erfüllt. Audio/Intro, Toolchain, Settings-
Vererbung und Resultatgültigkeit bleiben nach ihren bisherigen Kriterien offen.

## Neu verifizierte Befunde und Aufgaben

| ID | Quelle/Befund | Umsetzung und Abnahme | Verbleibend |
|---|---|---|---|
| S45-01 | `macros/12_maintenance.cfg`, `CALIBRATE_STEPS`: falsche Sektionen x/y/z, steps_per_mm und M92; Register #61 bisher nur Syntaxbeleg | **Offline repariert:** echte stepper_x/y/z.rotation_distance lesen, Soll/Ist-Abweichung berechnen. Kein automatischer Korrekturwert, kein Anwenden/Speichern. Werte ausserhalb 0.001..10000mm, NaN/Inf/fehlende Werte und Busy/SD/Paused abweisen; altes Ergebnis invalidieren. Echte Jinja-Renders und falsche-Sektion-Negativmutation in `tools/test_release45_audit.py`. | Physische Mechanikprüfung, keine Drucker-/Passungsabnahme. |
| S45-02 | `menus/lcd_menues.cfg`, `__maint __steps`: Sollwert-Editor sendete ungesichertes absolutes G1 bis X/Y400 bzw. Z300, abhängig vom bestehenden G90/G91-Zustand; Messwerteingabe plante _SAVE_AFTER_CAL | **Offline repariert:** Referenzeditor ohne Bewegung, ohne verzögerten Save. LCD-Anleitung, Abweichung und vorhandene RD separat sichtbar; kein ungerechtfertigtes „kalibriert“. Alte Sektion-IDs bleiben kompatibel. | Reale LCD-Navigation abnehmen; keine automatische Achsenjustage geplant. |
| S45-03 | `tools/r2_task_source_index.py`: Kandidatensuche nur oberste analyse-Markdowns, neuere Register/Codekommentare fehlten | **Offline erweitert:** rekursive öffentliche Quellen, Registerzeilen, Python-Kommentare per Tokenizer, Kommentarzeilen in CFG/SH/JS und explizite NotImplementedError-Raises. Quellen-/Zeilen-/Textfingerabdruck, eindeutige Standort-IDs, Wiederholungen gruppierbar; Altbewertungen nicht zu Erledigungen hochgestuft. Determinismus-, Nested-, Doppeltext- und Datenschutztests. | Jede Fundstelle einzeln gegen aktuellen Aufrufpfad/Anforderung prüfen. Automatische Markerlisten ersetzen diese Arbeit nicht. |
| S45-04 | `tools/r2_cake.py::_iter_source_pts` wirft NotImplementedError | **Geprüfter Kandidat, kein bestätigter Produktdefekt:** repositoryweite Namenssuche findet ausschließlich die Definition; der aktive Scanner `_scan_geometry` implementiert seinen Zustand inline. Stub bleibt erhalten, keine Daten-/Alternativenlöschung. | Erst bei tatsächlicher neuer Nutzung implementieren oder Schnittstelle ausdrücklich disponieren; nicht als erledigte universelle Modellrekonstruktion zählen. |
| S45-05 | Alte Berichte `AUFGABEN_ABGLEICH_BERICHT.md`, HANDOVER-TASKS/TASK-TRACKER behaupten Steps-Auto-Save/Erledigung | **Aktuelle Einordnung berichtigt** in diesem Zusatz, MASTER, REGISTER, Handbuch und beiden PDF-Buildern. Alte datierte Belege bleiben unverändert erhalten. | Andere historische E-/ERLEDIGT-Aussagen weiterhin funktional prüfen, nicht pauschal übernehmen. |

## Warum keine berechnete XYZ-Autokorrektur?

Gepinnte Klipper-Primärquelle:
https://github.com/Klipper3d/klipper/blob/e6c3e65fd583f2759f60dbec20a559e45d08fbd3/docs/Rotation_Distance.md

Der Abschnitt zur Messmethode sagt ausdrücklich: „Do *not* use a
\"measure and trim\" type of method to calibrate x, y, or z type axes.“
Stattdessen Riemen/Pulley/Spindel-Hardware bestimmen. Die dortige Extruderformel
ist **keine** Freigabe für XY/Z-Messdruckkorrektur. Bei Riemen ist der nominale
Weg Zähnezahl × Riementeilung; bei Spindeln der Weg pro Umdrehung (nicht einfach
Gewindegangabstand). Vorhandenes gear_ratio bleibt unangetastet. Schritte,
Mikroschritte, Parallel-/Mehrmotorachsen und Mechanik nicht automatisch ändern.
Quellenreceipt mit SHA256: `verification-26.45/upstream-sources.json`.

`CALIBRATE_STEPS AXIS=X DIST=100 MEASURED=100.5` meldet lediglich +0.5 Prozent
und die vorhandene RD. Das ist kein Material-/Flow-/Riemenspannungsbeweis und
kein vorgeschlagener neuer Konfigurationswert. Vor Vergleich muss dieselbe
reale Referenz sicher und unabhängig erfasst worden sein. Der Editor bewegt
absichtlich nichts; er behauptet keine ausgeführte 100-mm-Fahrt.

## Indexvertrag und Grenzen

Neue Ausgabe: `verification-26.45/task-source-index.json`, Schema /2.
Die .38-Ausgabe bleibt eingefroren. Der Index führt Quellenstellen, **keine
Anzahl eindeutiger Aufgaben**. Standort-ID unterscheidet doppelte Texte;
text_sha256 erlaubt Gruppierung. Registerbewertungen werden als Text bewahrt,
jede neue Quellenstelle bleibt INDIVIDUAL_REVIEW_REQUIRED. Wörter wie
„pending“ oder „fehlt“ können normalen Queue-Zustand/Fehlerbehandlung meinen.
Sie sind bewusst nur Prüfkandidaten. Ein fehlender Marker beweist keine
Vollständigkeit; die inhaltliche Nachprüfung aller Briefingabsätze bleibt offen.

Erfasst: Root-MD/SH und Text-/Codequellen in analyse, docs-notes, tools, macros,
menus, docs, slicer, web. Python-Strings werden nicht als Kommentare gewertet;
HTML-Inlinekommentare und ungekennzeichnete Stubs sind nicht allgemein geparst.
Private Original-/Machine-Verzeichnisse, Testprotokolle, Verification-/Recovery-
Ausgaben, Fixtures, Referenzklipper und Binärinhalte werden nicht neu eingelesen.
Die schon .38 ausdrücklich freigegebenen Briefingabsätze bleiben unverändert
als getrennte Primärquelle. Keine private Druckerkonfiguration ins Paket kopiert.

## Nächste aktive Umsetzung, nicht zu Feldtests umdeklariert

1. C39-09..13: weitere Kalibriermuster mit eigenem Geometrieorakel in den
   vorhandenen FLOW-SD-Lifecycle/FIFO aufnehmen; LCD-Pause/Z/Fan/Cancel,
   Mesh, objektbezogener Kontaktbrim und reduzierte Erstschicht beibehalten.
2. C39-/Analyse-Settings- und Resultatgültigkeit getrennt implementieren.
3. A38-01..24/REGISTER: übrige Quellenkandidaten aktuell zuordnen, besonders
   Originalmontagen/Teilekonten aller Botanicals und RC-Kits, Naming-Writer,
   Toolchain-Kombinationen und nicht pauschal abgenommene Geometrieorakel.
4. Bestehende Audio-Ausgangstrennung/.33-Klangfreigabe erhalten; Feldabnahme
   ohne Hardwarezugriff nicht behaupten. Explizite Deferrals bleiben Deferrals.

## Gefundene Prüfgrenzen ebenfalls behandelt

Die erste Gesamtsimulation fand zwei Fehler im Testdruckermodell: die neuen
Makrovariablen waren dort noch nicht vorhanden. Modell anhand der echten
Deklarationen ergänzt, keine Testbedingungen entfernt. 2076/2078-Fehlerlauf
bleibt erhalten. Beim zusätzlichen Web-Audit fiel auf, dass der Web-Evaluator
kein Python-%g unterstützt; neue Anzeigen verwenden deshalb ausschließlich
vorhandene %f/%s-Formate. Eigenes Node-/echtes-Jinja-Paritätsorakel prüft beide
Ergebnisfelder mit ungültigem Ergebnis und numerischen Grenzwerten. Sehr große
Abweichungen zeigen auf dem LCD >=100 Prozent, exakte Zahl in RESPOND; keine
abgeschnittene Zahl als volle Genauigkeit behaupten. Unter 0.001mm eingegebene
Referenzen werden abgewiesen, damit Division nicht in Inf überläuft.

Die zwischenzeitlichen Prüfungen wurden vor dieser finalen Korrektur bewusst
angehalten und als interrupted archiviert; sie sind kein Freigabebeleg. Danach
alle betroffenen Prüfungen erneut auf eingefrorenen Quellen ausführen.
Prüfprotokolle und veröffentlichte Sicherung separat unter verification-26.45.
