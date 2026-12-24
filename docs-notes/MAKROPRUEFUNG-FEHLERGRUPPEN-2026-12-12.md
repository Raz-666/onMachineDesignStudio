# Makroprüfung: vorläufige Fehlergruppen

Die Zuordnung erfolgt nach Prüfungsname und ist nur ein Arbeitsindex, keine Feststellung gemeinsamer Ursachen. Grundlage: isolierter Lauf mit 191 Fehlern. Die Gruppen werden einzeln gegen reale Verträge geprüft; eine Einzelprüfung kann mehrere Ursachen haben.

## Aktueller diagnostischer Isolationslauf

**2038/2087 bestanden, 49 fehlgeschlagen** (`.cache/arena-ci/macro-zombie-features-next.log`, Exit 1). Alle 49 Fehlernamen waren bereits im vorherigen Lauf (2033/2089, 56 Fehler) vorhanden. Die Gesamtzahl änderte sich, weil fünf historische Queue-Watcher-Prüfungen durch zwei gezielte Worker-/Watcher-Integrationstests ersetzt und eine weitere Bügelfluss-Gegenprobe ergänzt wurde. Die nachstehende Liste dokumentiert diesen diagnostischen Stand; Gruppierung nach Namen ist vorläufig und keine Einstufung als Produktfehler. Kein eingefrorener 162-Kommandos-Lauf und keine CI-Bestätigung.

### Menue und Anzeige (12) — 8

- R59+R240/R250 LCD: the 16 feature activators live IN the Pre-Print submenus (File info keeps only the __acc info row) - the Live > Features twin is GONE, its job is done by the four quick lists
- R112 LCD: RetFix file gated on the verdict (fix/can), not just style
- R213/R250 LCD: the live PA inputs are the PA quick list now - one row per feature code (the numbered C1..C9 slots stay in Pre-Print where the custom blocks are managed)
- R123 LCD: PA quick lists in Live AND Pre-Print (16 features each)
- R124 LCD: Spd/Flw/Acc quick lists in Live AND Pre-Print (17/16/17 entries)
- R135 menu inventory: NOTHING lost - every vanished path is a documented merge/rename, every new one planned (golden = pre-.104, 1657 paths)
- R175b Live Motion submenu: Velocity -> Extrusion (PA+smooth moved in) -> Retraction (the four loose rows became a submenu)
- R179 validator: a menu with input_initial instead of input is rejected statically (boot halt caught before the printer sees it)

### Generatorauftraege / Queue / Intake (78) — 24

- R79 watcher: generator output follows gen_out (R109: _sel_line everywhere)
- R87/R169 LCD: 15 top-level R2 menus (.43 FLOW SD controls) (+ R169 Rate print? + Optimized + the R236 Gen queue, R238 renamed to __queue = directly above the SD card) + the hidden stock overrides (OctoPrint/Temperature/Setup R135 + the R151 SD Card browser)
- R93 FILE_CHECK: RETAG + CONFIRM -> retag=1 + nonce + disarm
- R93 watcher: file_check_nonce handler + .r2bak backup + print guard
- R109 watcher: selection pushes FILE_PROFILE_AUTO + gen_out gates every generator
- R172 wiring: separator-tolerant lookup used by ALL map consumers + watcher RETAG=2 branch (backup, max 20)
- R172 LCD: Re-fix types arm/NOW (2-press, own armed flag) + FILE_CHECK RETAG=2 renders without a semicolon in strings
- R120 COLORPIC_CREATE: slot 1 -> litho_file saved + nonce bump
- R121b BRICK_CREATE: queue -> nonce bump + confirm + thread note
- R125b GEN_BRICKKIT (R133d): no params -> the SELECTED file wins, nonce bumps (never a guessed newest job)
- R125b GEN_BRICKKIT: path in SRC rejected (no nonce)
- R126 GEN_FIGURES: no params -> saved vars win, nonce bumps
- R130 COLORPIC_CREATE: .png SRC accepted -> litho_file saved + nonce bump
- R175b Pre-Print Tools submenu + Motion split (R259: +Toolchain after Mirror)
- R146 generator folders (source wiring): all 24 watcher call sites route into _gensub subfolders (no flat out_dir=directory left), gen_files lists RELATIVE paths incl. legacy root files, delete joins the subpath (R224: +Mirror; R267: +Stencil; R270: +Mold; R273: +Blank mold)
- R160b range/plot: the range build runs as a QUEUED job (it froze the poller), the plot source keeps its subfolder path
- R160b/R162 worker sounds: a queued job chirps when it ACTUALLY builds, says WHY it waits - printer busy OR too little RAM (a stuck state used to swallow jobs silently), and a crash beeps r2_error
- R174 SD browser: the watcher copies the image (nonce channel + job)
- R175 watcher: zsize/seed/map flow into the job + the answer reports the snapped counts
- R188/R224/R226/R227 watcher: job/fix holds and stale flag reconciliation remain wired; CLEAR no longer races worker flag writes
- R189b queue stall: a parked job SPEAKS within 10s (the .132 cake silence cannot happen again)
- R286/R2.14 OBJ export: macro (idle gate + nonce channel) and the Pre-Print > File menu entry (STL removed)
- R237 watcher: the texture map resolves to an ABSOLUTE path (subfolder pick first, then its root copy)
- R267 stencil macros: STENCIL_INFO + STENCIL_CREATE with the arm/confirm pattern, reusing the litho image slots

### Noch zuzuordnen (26) — 10

- R98 source: deferred files are NOT marked seen (retried next pass)
- R120 GEN_COLORPIC: 8 params saved, paced, chains CREATE
- R125b GEN_BRICKKIT: full params -> all five saved + paced
- R132 GEN_FIGURES: full param set saved + paced
- R126 GEN_FIGURES: params saved + paced
- R174c/R214 preset engine: INFO lists the names (console check; R214 counts user and library separately)
- R175 params: SIZE/ZSIZE/DEPTH/SEED/MAP stored (old names stay aliases)
- R175 sounds: the RANGE job finally confirms with r2_done (the .129 field log: no sound when the excerpt was ready)
- R185 current-only manual: no version-history appendix, no era annotations, nine fonts + current version line documented (changelog = README)
- R238 OBJ_EXPORT: the message names the STL folder + the ending trick (Mainsail shows the file; STL removed R2.14)

### Ausgabedateien, Namen und Generatorinhalt (19) — 3

- R106/R123/R124/R168/R174b+R240 menus: 184 feature items (80 + 32 PA + 96 spd/flw/acc quick entries + R168 Custom/Overhang/IntBridge/PrimeTower on+fs) hide when the file lacks them; the 16 feature ON-toggles stay clickable with a (parked) name (R174b; R240: the 16 former File-info activators joined them) - available-but-off stay visible
- R158/R160 labels E2E: legacy 00_Garage_V05 + 00_V04_Alt in the folder -> the next file is V06_R2-D2.gcode, the one after V07 - the number never repeats across ALL THREE name formats (field log .98 rule, folder-global)
- R214 preset load: an OLDER sparse preset keeps unknown settings as-is and SAYS so (the frame-dimensions mystery answered)

### Drucksteuerung / Heizung / Kalibrierung (24) — 2

- R160 File info: temp rows fall back to the material PRESET when the file carries none (generated files heat via PRINT_START)
- R249 ironing flow: BOTH quick rows (live + pre-print) set the same value in the slicer scale - one flow, two places to reach it

### Textur und Geometrie (32) — 2

- R160b texture source: keeps the SUBFOLDER path (the old basename strip made every follow-up texture die with one error beep - the TX output auto-selects itself as Texture/Vnn_...
- R160b/26.36 texture tool: shared letter-aware legacy reader and atomic publisher

## Fortsetzung und belegte Ursachen

- **Historischer Stand der isolierten Makroprüfung:** 1915/2085 bestanden, 170 fehlgeschlagen (`.cache/arena-ci/macro-grouped-next.log`). Der vorherige Lauf hatte 1894/2085. Von 191 alten Fehlernamen sind 22 im Nachlauf ersetzt/bestanden; ein neuer Anzeige-Test war nach der Menüänderung veraltet und wurde inzwischen gezielt korrigiert, ein Gesamt-Nachlauf steht noch aus. Die übrigen Einträge sind nicht automatisch als Produktfehler oder als bloß veraltete Tests eingestuft.
- **Textur / Extrusion:** Historisch verlangten vier Prüfungen unveränderte Summen bzw. M82-Endwerte. Heute folgt das Material der geschriebenen XY-Weglänge; Retract/Prime und G92 bleiben gesondert erhalten. Ersatzprüfungen kontrollieren die tatsächlichen Sehnen, den Steigungs-Flow-Guard, M82/M83-Übereinstimmung und unveränderte Quelle. Gezielt: bekannter 40-mm-Pfad PASS, 1080 Bogensehnen/0 Grenzverletzungen, sechs Reliefprüfungen PASS, unabhängige `test_texture_flow_modes` 7/7. Die echten BUMPS-Grenzen 0,05 und 4,0 mm sowie Ablehnung bei 4,5 mm sind separat grün; Toolchain-Schema verglichen.
- **Ausgabennamen / Rahmen:** Mehrere Fälle prüften frühere globale V-Nummern statt der aktuellen beschreibenden Namen. Namen angepasst, Geometrie-, Start-/End- und Nicht-Autostart-Prüfungen beibehalten. Isolierter Rahmenabschnitt 10/10; weitere Namensfälle einzeln nachprüfen.
- **Echter Anzeige-Befund:** Die aktuellen Rahmenplatten `...FrameP10x151` und `...FrameP10x152` konnten in den aktiven Listen identisch gekürzt erscheinen. Anzeige zeigt bei langen Namen nun Anfang **und Ende**, die Auswahl nutzt weiterhin den vollständigen Pfad; Datei-/Auftragsnamen wurden nicht umgeschrieben. `test_output_browser` 11/11, Menü-Sync 10/10 und `r197_gen_sweep` 475/475; sämtliche 28 betreffenden Vorlagen kompiliert und mit langen Plattennamen geprüft. Das Web-Menüexport wurde erneuert, Inhalt außerhalb der eingebetteten Daten inklusive lokaler .109-/Evaluatoränderungen blieb bytegleich.
- **Queue / Alt-Setter / Menüwert:** Dauerhafte CLEAR-Barriere statt sofortigem Nonce (5 gezielte Tests grün); frühere Stub-Erwartungen durch Delegations- und aktive-Kalibrierungsschutzprüfung ersetzt (`test_override_flow_regressions` 18/18); Menübreite nutzt den tatsächlichen Maximalwert des jeweiligen Abschnitts.
- **Weiter offen:** 170 Fehlernamen aus dem letzten vollständigen Makrolauf (einer davon inzwischen gezielt korrigiert) sowie gegebenenfalls neue Befunde nach erneutem vollständigem Makrolauf. `r81`, `r91`, `megatest` und der abschließende unveränderte 162-Kommandos-Lauf bleiben offen; kein Push, `.109` nicht bestätigt.

## Weitere gezielte Bearbeitung (Gesamtnachlauf noch offen)

- **Echter Produktfehler, Textur-Preset-Bereinigung:** Zwei falsch maskierte Anführungszeichen ließen Klippers POSIX-Parser das bereinigte Wörterbuch als Zeichenkette speichern; die ebenfalls falsch maskierte Rückmeldung erzeugte danach einen fehlerhaften Befehl. Beide Zeilen korrigiert. Zwei Namens-Zuweisungen verwenden nun dieselbe bewährte Schreibweise wie benachbarte String-Zuweisungen. Regression führt über den Klipper-Referenzparser Bereinigung, Typ-/Inhaltsprüfung und erneutes Speichern aus; Bibliotheks- und Nahtladen prüft die Namen. `test_release35_geometry` 10/10 bestanden, Sicherheits-/Menü-Sync 10/10, R69-Static-Gate gezielt bestanden. Keine Drucker-Hardwarevalidierung.
- **Veraltete Texturbibliotheks- und Quelltextvergleiche:** Der eingefrorene kuratierte Vertrag enthält 102 reguläre Looks plus 10 Naht-Looks, nicht 226; einige Engine-Muster haben absichtlich keinen eigenen regulären Look. Die Tests vergleichen beide vollständigen Regale mit der bestehenden kuratierten Referenz, prüfen alle neun Felder, Wertebereiche und Engine-Mitgliedschaft; der Picker/Toolchain bleiben separat über alle 113 Engine-Muster geprüft. Toolchain und sechs Dekormuster werden anhand tatsächlicher Registry- und Pickerwerte statt Literal-Quelltext geprüft. Vier gezielte Tests grün; vorhandener unabhängiger kuratierter Vertragstest grün.
- **R67 Mock-Kontext:** Das Mock kannte neue echte `_STATE`-Variablen und `_GEN_QUEUE_VIEW` nicht und versuchte sogar deaktivierte Einträge ohne Daten zu rendern. Der isolierte Test bezieht fehlende Zustands-Defaults aus der echten Konfiguration und nutzt drei fiktive Ausgabepfade sowie eine leere Queue; er kompiliert weiterhin alle 6868 Vorlagen und rendert alle 6371 Menüt​​emplates bei zwei Eingaben. Beides gezielt grün. Der vollständige Makrolauf muss die Integration erneut prüfen.
- **Stand:** Die 170 Fehler beziehen sich weiterhin auf den letzten vollständigen Lauf, nicht auf eine aktuelle Nachzählung. Viele Gruppen einschließlich Queue, Start/Stop, Generator-Namens- und Verhaltensprüfungen sind weiterhin offen. Kein Push, kein eingefrorener 162-Kommandos-Lauf und keine Bestätigung für `.109`.

## Weitere gezielte Prüfung: Scale, Schnitte und Ausgabe-Namen

- **Scale:** Alte Diagonal-E-Erwartung widersprach dem dokumentierten affinen Flächenmodell (`sx*sy`; kein Nachweis realer Druckbarkeit). Test prüft Achsen und Diagonale zahlenmäßig; die 100%-Stufe ist laut aktuellem Kettenvertrag zulässig und wird jetzt auf unveränderte Größe und E geprüft. Bei der Bettgrenze wurde das M82-Fixture um `G92 E0` ergänzt: Es erreicht dadurch tatsächlich den bestehenden Bettgrößen-Guard statt vorher an der Extrusionssicherheit zu scheitern. Ausgabenamen und B-Kollisionen mit bytegleicher Quelle/erster Ausgabe geprüft. Sechs isolierte Scale-Tests grün.
- **Scale-/Queue-Sicherheit unabhängig:** `python3 -m unittest tools.test_scale_profile_integration tools.test_scale_multi_profile tools.test_scale_height_profile -v` bestanden (86 Tests, einschließlich importierter Intake-/Queue-Lifecycle-Suiten). Prüft u. a. Bettgrenzen für Zusatzpunkte, Retract/G92, Abbruch ohne Ausgabe und persistierte Queue-Snapshots. Das ist keine vollständige Workflow-CI.
- **Range und Statusplot:** Statt historischer V-Präfixe reale aktuelle Namen mit zwei Ausführungen geprüft; vorhandene Quelldatei bzw. erste Ausgabe bleibt bytegleich. Beide isolierten Prüfungen grün. Range-Prüfung ist Namens-/Kollisionsprüfung, keine pauschale Freigabe der offenen Spardosen-Geometrie.
- **Mirror / Cake:** Die Geometry-/Extrusions- und EXCLUDE_OBJECT-Kontrollen von Mirror bleiben bestehen; lediglich die veralteten Namen auf `-Mx`/`-My` korrigiert (4 isolierte Prüfungen grün). Cake-Schnitt behält Höhen-, Bogen-, Volumen- und Winkelprüfungen; die aktuelle paarweise B-Kollision schützt beide vorherigen Platten bytegleich (4 isolierte Prüfungen grün).
- **Weiterer Stand:** Noch zahlreiche Makrogruppen offen; der letzte vollständige Lauf ist weiterhin der historische Stand mit 170 Fehlern und nicht die aktuelle Anzahl. Neue Gesamtprüfung erst nach weiterer Gruppenarbeit; kein Push, `.109` unbestätigt.

## Range- und Resonanzaufträge: weitere gezielte Prüfung

- **Range / Queue-Vertrag:** Neun historische Makroprüfungen erwarteten unmittelbare Nonce-/SAVE_VARIABLE-Schreibserien, ein Beschneiden anhand möglicherweise veralteter Vorschau-Layer und pauschale Abweisung während eines Drucks. Die aktuellen Prüfungen kontrollieren stattdessen je einen parsebaren Snapshot mit Quelle, Bereich, Floor/Top/Brim, Form/Füllung und Öffnungswerten, lehnen umgekehrte Bereiche ohne Auftrag ab und prüfen die tatsächliche Meldung. Neun isolierte Tests bestanden. Das Akzeptieren eines Auftrags während des Drucks ist kein sofortiger Generatorlauf: ein zusätzlicher Test mit dem echten Worker erzwingt den Busy-Zustand, prüft weiterhin wartenden Auftrag und fehlende Ausgabe und erst danach Ausführung bei Idle. Persistenz-/Restart-Test zweier unabhängiger Range-Snapshots besteht. Keine Hardwareprüfung.
- **Range-Ausgabe:** Zwei weitere historische V-Namen auf aktuelle Namen angepasst; Starttemperatur, erste Schicht, Clamp und die bisherigen Tests bleiben bestehen. Wiederholungen prüfen zusätzlich erste/zweite Ausgabedatei sowie Quelle bytegleich. Beide gezielten Prüfungen bestanden.
- **Korrektur Resonanz BOTH:** Die zuvor gemeldete Produktfehler-Diagnose war falsch. Der isolierte Makrotest hatte `trim_blocks=True`, Klipper verwendet Jinja-Defaults (`trim_blocks=False`). Der reale Klipper-Referenzparser verarbeitet auch die frühere einzeilige Schreibweise getrennt. Die umformatierte, funktionsgleiche Fassung und der echte End-to-End-Test für zwei Aufträge bleiben bestehen; aus diesem Befund wird kein tatsächlicher Druckerfehler abgeleitet. Die korrigierte Testumgebung wird separat vollständig nachgeprüft.
- **Weiter offen:** Zahlreiche weitere historische Prüfungen, insbesondere übrige Queue-/Start-/Stop- und Namensgruppen. Die 170 Fehler sind weiterhin keine aktuelle Nachzählung; vollständiger Makro-Nachlauf nach weiterer Bearbeitung erforderlich. Kein Push, keine abschließende 162er-CI, `.109` unbestätigt.

## Labels, Plot und Datei-Info: weitere gezielte Prüfungen

- **Label-Golden nachvollzogen statt blind ersetzt:** Die Standardausgabe des historischen Commits `d9d1c7b` wurde mit dessen eigenem `tools`-Stand erzeugt und mit der aktuellen Ausgabe verglichen (`.cache/arena-ci/label-comparison/`). Der alte vollständige MD5 ist verifiziert; außer Release-Stempel und `_FILE_INFO` sind die Dateien bytegleich. Das aktualisierte Gate pinnt weiterhin sämtliche restlichen Bytes per SHA256 und prüft die Datei-Info separat, darunter tatsächliche Erstschichtwerte `FS_BRIM=30` und `FS_SURFACE_BOTTOM=30`, Beschleunigung und vollständiges Feature-Inventar. Explizite und implizite Defaults werden direkt byteweise verglichen. Beide gezielten Tests bestanden; das ist keine Druckerfreigabe.
- **Labels / Inventar:** Zwei veraltete Dateinamen aktualisiert, wobei Textgröße und Wachstum weiterhin geprüft werden. Tall-/Flat-Prüfung verwendet `INFILL-SPARSE` und prüft zusätzlich echte Sparse-Marker sowie 52 Schichten und alternierende Winkel. Sechs isolierte Golden-/Höhenprüfungen und zwei Namens-/Wachstumsprüfungen bestanden. `test_label_atomic_output` plus `test_labels_queue`: 70/70 einschließlich importierter Queue-Tests.
- **SVG und Lithophanie:** SVG-Farbausgabe ersetzt das in G-Code-Kommandos gefährliche `#` durch Leerzeichen; Farbwerte, zwei Stifte, eine Pause, Dropped-Hinweis, Bewegungszahl und unveränderte Quelle bleiben geprüft (3 Plotprüfungen bestanden). Lithophanie-Inventar wird als Menge statt nach Reihenfolge geprüft; Marker-/Layerprüfungen bleiben aktiv (5/5 isoliert).
- **Datei-Info / Vorschau:** `TYPES` ist eine sortierte Menge statt Prioritätsliste; Metadatenwerte bleiben einzeln geprüft. Die Vorschau enthält inzwischen 36 statt 30 Felder, darunter L1/L2-Temperaturen und begrenzte Zielwertlisten. Neuer Test prüft, dass jedes deklarierte Feld bei einer Aktualisierung genau einmal gesetzt wird. Isoliert 4/4 und `test_preview_lifecycle` 15/15 bestanden.
- **Noch offen:** Viele Fehlergruppen sowie vollständiger isolierter Makro-Nachlauf; die historischen 170 sind keine aktuelle Zahl. Kein Push, kein finaler Workflow-Lauf, `.109` unbestätigt.

## Korrektur: Jinja-Umgebung der isolierten Makroprüfung

- Die bisherige Testumgebung setzte `trim_blocks=True`. Klippers `PrinterGCodeMacro` initialisiert dagegen `jinja2.Environment('{%', '%}', '{', '}')` ohne dieses Flag, also mit `trim_blocks=False`. Verifiziert anhand des Klipper-Quelltexts (`klippy/extras/gcode_macro.py`) und des vorhandenen Klipper-Referenzparser-Testgerüsts. Die Abweichung konnte Befehlszeilen im Test künstlich zusammenziehen und Tests verfälschen; sie belegt keinen Fehler in den Druckermakros.
- Die isolierte Makroprüfung verwendet jetzt die echten Defaults. Die zuvor beschriebene Resonanz-Bugdiagnose ist ausdrücklich zurückgenommen; die mehrzeilige Formatierung und der End-to-End-Regressionstest sind funktionserhaltend. Für `_RUN_PRINT_START`, `_APPLY_OVERRIDES_CORE` und `_SET_PA` ergeben die echten Defaults separate PA-/Flow-Befehlszeilen.
- Der vollständige isolierte Diagnose-Makrolauf `.cache/arena-ci/macro-klipper-parity.log` ist mit 1953/2085 und 132 Fehlern abgeschlossen. Anschließend wurde eine darin sichtbare Test-Fixture-Störung gezielt behoben; Gesamtnachlauf steht aus. Er ist **nicht** der eingefrorene 162-Kommandos-Lauf. Alle Befunde nach der geänderten Testumgebung erneut gegen den Produktvertrag beurteilen; eine nachfolgende Änderung erfordert einen weiteren vollständigen Makrotest.

## Start und Abbruch: gezielte Fortsetzung nach dem Paritätslauf

- Die historischen Erwartungen verlangten direkte `SET_PRESSURE_ADVANCE`-Befehle, obwohl der Start an `_SET_PA` delegiert. Die korrigierten Tests prüfen die Delegation, die Kalibrierung und optionales Smooth-Time-Verhalten. Isolierte Prüfungen grün; unabhängige echte Referenzparser-/Retraction-Starts `test_release93_retraction_start` 21/21.
- Bestätigter Abbruch ist absichtlich zweistufig: Heizungen aus **vor** `CANCEL_PRINT_BASE`, anschließend prüft `_CANCEL_ACTIVE_FINISH`, ob Reader geschlossen und Druckzustand inaktiv ist, erst danach `_PRINT_CLEANUP` und Encoder-Reaktivierung. Prüfung kontrolliert sowohl den erfolgreichen Abschluss als auch die Verweigerung bei noch geöffnetem Reader; keine Schutzbedingung entfernt. Isolierte Tests grün; `test_held_workflow` 28/28 mit Fehlersimulation und Reader-Wechseln.
- Bei geöffnetem Dialog wird eine unbestätigte/nicht bei Position null gehaltene Datei weiterhin nicht gewechselt; Test prüft jetzt tatsächliche Verweigerung und dass weder Reset noch Umschaltbefehl erzeugt wird. Zulässiger expliziter Wechsel bleibt separat in `test_held_workflow` getestet.
- Der Makrolauf 1953/2085 ist vor diesen jüngsten Änderungen entstanden. Ein erneuter Gesamtlauf bleibt nötig; seine Fehlerzahl ist nicht mit 132 gleichzusetzen. `.109` bleibt unbestätigt; kein Push.

## Textur und minimale Druckerkonfiguration: weitere Gruppen

- **Textur-Queue/Presets:** Die alten Tests erwarteten diskbasierte `SAVE_VARIABLE`-/Nonce-Übergaben und alte Meldungen. Die Ersatzprüfungen parsen genau einen tatsächlichen Intake-Befehl und vergleichen Quelle, Modus, Muster, Tiefe, Skalen, Dichte und Preset; ungültige Modi, unbekannte Presets und fehlende Quelle bleiben vor der Queue abgewiesen. Zwölf Textur-/Presetprüfungen gezielt bestanden. Zusätzlich `test_range_texture_handoff` 9/9: echte Parser-/Intake-Weitergabe einschließlich unveränderter Null-Seed, Unterordner und MAP-Grenzen.
- **Geometrie:** BASKETs schmale Täler liegen im zweidimensionalen Feld zwischen den Streifen, nicht auf der Mitte eines erhabenen Streifens. Ersetzt wurde nur die unzutreffende eindimensionale Ortsannahme: durchgehende Spindel (max. Schritt 0,040), Scheitel 0,900 und Feldminimum −0,550 werden weiterhin numerisch geprüft. Für beide Wicklungsrichtungen bleibt die strenge Wandabstandsprüfung 0,35–0,49 mm und die Prüfung der Täler erhalten; alter Header wurde auf den aktuellen E-Pfadlängenhinweis geändert und Quell-Dateischutz ergänzt. Sechs gezielte Muster-/Wandprüfungen grün; 13/13 unabhängige periodische und Geometrie-/Publikationssicherheitstests. Keine Behauptung allgemeiner Kollisionsfreiheit oder physischer Druckbarkeit.
- **R106 Kompatibilität:** Beide Mocks enthalten nun die tatsächlich installierten internen Zustands-/Queue-Objekte und drei gültige, fiktive Dateiplätze; beim Minimaldrucker bleiben Hardwareoptionen weiterhin entfernt. Der gezielte Durchlauf rendert 2452 Menüausdrücke und 466 Makrokörper auf beiden Konfigurationen, 0 Fehler. Fehlerdiagnostik gibt nun auch die Ausnahme aus. Ein erneuter Gesamtlauf muss die Integration bestätigen.
- **Offen:** Der letzte Gesamt-Makrolauf ist weiterhin 1953/2085; Änderungen seither nicht insgesamt nachgezählt. Weitere Gruppen einschließlich Start/Stop, Queue und Menüs sind offen, `.109` unbestätigt, kein Push.

## Dateiauswahl und Plot: weitere gezielte Prüfung

- `_SELECT_FILE` meldet asynchron eine fertige Ausgabe, ersetzt aber bewusst keinen Reader. Drei Tests prüfen `waiting`, `idle` und `printing`: Liste per POSIX-Parsing und `literal_eval` lesen, Zielpfad prüfen und Cancel, SD-Reset, Start sowie Heizerausschalten ausschließen. Der Wartedialog behält ausdrücklich Vorheizung und Reader. Keine Änderung am Produktcode.
- Bild- und Textauswahl reichen einen `KIND=plot`-Snapshot ein; ein bereits konvertierter `.gcode` geht durch den normalen Halte-/Dialogpfad. Bei wartendem oder druckendem Gerät keine Queue und kein Start, bei wartendem Gerät auch kein SD-Reset. Textur mit ausgewähltem Unterordner übergibt den vollen Pfad; fehlende Auswahl wird vor Queue abgewiesen. Elf entsprechende Einzelprüfungen bestanden.
- Unabhängige Referenzparser-/Reader-Tests: `test_generator_selection_safety` 31/31 und `test_held_workflow` 28/28; letzteres gibt für simulierte fehlende Datei erwartungsgemäß eine Traceback-Meldung aus. Keine Hardwareabnahme.
- Historische Kommentare zu früheren Direkt-Nonce-/Autoswitch-Verträgen sind keine Beschreibung des aktuellen Verhaltens. Gesamtnachlauf und verbleibende Fehlergruppen stehen weiterhin aus; kein Push, `.109` unbestätigt.

## Force-End und Konfigurationsspeicherung

- Force-End räumt nicht mehr blind im ersten Makro auf: Der Test prüft bestätigten Stop, Heizeraus vor BASE-Cancel, Reader-Reset und den nachgelagerten Finish-Helfer. Bei weiterhin offenem Reader darf kein Cleanup erfolgen; ohne Bestätigung darf ein aktiver Druck nicht abgebrochen werden. Die bestehende `test_held_workflow`-Suite prüft zusätzlich injizierte Fehler, 28/28.
- `SYS_SAVE_CONFIG` verwendet in Klipper den Ruhezustand `standby`, nicht den veralteten Mockwert `idle`. Tests prüfen unveränderten Neustart bei fehlenden Änderungen sowie bei ausstehender Konfiguration die Reihenfolge Warnung → `M400` → neuer Zustandscheck → `SAVE_CONFIG`. Druck und aktiver Reader sperren den Einstieg, ein während des Wartens aktiver Reader auch den Commit. Sechs gezielte Prüfungen grün, unabhängig `test_calibration_save_safety` 4/4. Kein Produktcode und keine Sicherheitsbedingung geändert.
- Weiterhin keine Hardwareprüfung, kein eingefrorener 162-Kommandos-Lauf und kein Push. Der aktuelle Makrodiagnoselauf muss nach jüngsten Änderungen neu erfolgen.

## Labels, Brücke und Plot: Queue-Verträge

- Labelgenerierung übergibt bei nichtleerer Liste einen persistenten Auftrag, leere Liste wird weiterhin vor Einreichung abgewiesen. Brückentest darf während eines Drucks nur als wartender Auftrag angenommen werden, nicht inline erzeugen oder starten. Plot-Text übergibt ein parsebares Snapshot mit Quelle und Textmodus; Leerzeichen bleiben erhalten, Pfadtraversierung und Anführungszeichen werden vor der Einreichung abgewiesen. Statusplot reicht einen Snapshot-Auftrag ein. Neun zugehörige isolierte Prüfungen bestanden.
- Unabhängig: `test_queue_intake` 40/40 einschließlich realem Plot-Worker nach Persistenz/Neustart und gefährlichen Dateien; `test_queue_lifecycle_block` 21/21 einschließlich Worker Busy→Idle. Tests verwenden Parser-/Gerätedoubles, keine Hardware. Diagnostischer Gesamtstand 1987/2087 ist vor diesen Änderungen; erneuter Gesamtlauf erforderlich.

## Weitere Queue- und Textur-MAP-Prüfungen

- Kabelbinder, Winkel, Rahmen und Kalibrierplot geben gültige Anfragen als Queue-Aufträge weiter statt über historische Nonces. Ungültige Länge, Winkel und Rahmengröße werden weiterhin vor Einreichung abgewiesen. Der Kalibrierplot darf bei laufendem Druck eingereiht, aber nicht inline gestartet werden; separater Busy→Idle-Worker-Test bleibt maßgeblich. `_GEN_GO` entwaffnet die Bestätigung und erhält den wartenden Druckdialog und Reader; beide Bestätigungsschritte werden geprüft. 11 diesbezügliche gezielte Einzelprüfungen grün.
- MAP-Textur: leere Bildauswahl wird ohne Queue-Auftrag abgelehnt; Browserauswahl, gespeichertes Bild (hat Vorrang), Position/ONCE sowie TILT ON/OFF werden im geparsten unveränderlichen Auftrag geprüft. Sechs gezielte Tests grün; `test_texture_map_background` und `test_range_texture_handoff` zusammen 13/13.
- Unabhängig: `test_frame_queue` und `test_frame_list_durable` zusammen 129/129 (einschließlich importierter Tests); Held-/Queue-Lifecycle 49/49 und Labelqueue 65/65 (jeweils einschließlich importierter Tests). Diese Testläufe belegen keine Hardwarevalidierung. Der letzte vollständige Makrodiagnoselauf 1994/2087 liegt vor den beschriebenen Änderungen; Nachlauf notwendig, kein Push.

## Queue-Skip und -Stop

- Ein veralteter `gen_busy`-Spiegel darf SKIP nicht blockieren: Tests prüfen für beide Spiegelzustände mit POSIX-Parsing und Literal-Auswertung jeweils den korrekten SKIP-Modus und die steigende Nonce; die Rückmeldung verweist auf die Entscheidung des Watchers. Bestätigtes STOP muss die geordnete STOP-Barriere absetzen, statt wie früher unmittelbar eine Kill-Nonce zu schreiben. Drei isolierte Tests bestanden. Die unabhängigen Queue-Intake-/Lifecycle-Suiten (40/40 und 21/21 im vorherigen Nachweis) decken Barrieren, laufende und wartende Jobs sowie Neustart ab. Kein Produktcode geändert; keine Hardwareabnahme.
- Der vollständige diagnostische Makrolauf mit 2006/2087 liegt vor dieser Teständerung, Nachlauf erforderlich. Kein Push und keine Bestätigung von `.109`.

## Datei-Fix: alte In-place- und neue Queue-Pfade unterscheiden

- `FIX_FILE` übergibt heute einen separaten Queue-Auftrag (`KIND=filefix`) mit Quellpfad und Fixart; die acht Fixarten arbeiten auf privater Kopie statt die ausgewählte Quelldatei direkt zu überschreiben. Tests prüfen RETRACT/VOL/QUALITY/SPEED, ausgewählten und komplexen Dateinamen, Ablehnung von Traversierung und unbekannter Art. Die Übergabe bei wartendem Dialog oder Druck ändert Reader/Druck nicht; daraus folgt **nicht**, dass der Worker bei Busy sofort laufen darf. Die bestehenden Worker-/Busy-Tests bleiben separat.
- FLOWCAP und TRAVEL/TRAVELACC speichern validierte Werte vor der Intake-Ausführung; Tests prüfen Reihenfolge, 0-Werte und Ablehnung unzulässiger Grenzen ohne Auftrag. Der reale Parser-/Intake-Test prüft alle acht Fixarten, Persistenz, Wiederanlauf und Quelldatei-Erhaltung: `test_filefix_queue` 63/63 einschließlich importierter Suiten. `test_file_fix_paths` und `test_generator_selection_safety` zusammen 41/41 (u. a. alter In-place-Callback und wartender Dialog). 18 isolierte Makroprüfungen grün.
- Die bisherige statische Makroprüfung vermengte die Idle-/Motion-Zulassung des **alten In-place-Callbacks** mit der neuen Queue-Kopie. Jetzt werden beide Verkabelungen getrennt benannt; der Snapshot ist keine exklusive Sperre, fremde Writer-/Zustandsrennen und Hardware bleiben offen. Kein Produktcode geändert; Makro-Gesamtnachlauf erforderlich, `.109` unbestätigt, kein Push.

## Skalierung, Cake, Mirror und Range-Bestätigung

- Makroprüfungen lesen die tatsächlichen Queue-Argumente statt historische Nonces: Scale prüft Quelle und X/Y; Cake Quelle, Schnittebene sowie vor Intake gespeichertes Yaw; Mirror prüft Arm-/Bestätigung, Quelle, Achse und Objekt; Range prüft bei zweitem Druck Entwaffnung und tatsächliche Start-/Endwerte. Falsche Mirror-Achse bleibt ohne Auftrag. Gezielte Prüfungen grün, keine Produktänderung.
- Unabhängig Scale-Suiten 87/87, Cake-Queue/-Layer 12/12 und Spiral-Range 4/4 (jeweils einschließlich importierter Tests). Ein zunächst versuchter Aufruf nicht existierender `test_mirror_queue`/`test_cake_queue` schlug mit Importfehler fehl; durch tatsächlich vorhandene Cake-Suiten ersetzt, kein eigenständiger Mirror-Queue-Nachweis aus diesem Aufruf. Frühere `test_queue_intake`-Suite prüfte Mirror-Verzweigung. Keine allgemeine Kollisions- oder Hardwarefreigabe und keine Aussage zur offenen Spardosengeometrie.
- Letzter Makrogesamtlauf 2021/2088 entstand vor diesen Änderungen; Nachlauf notwendig. Kein Push, `.109` unbestätigt.

## Toolchain und Optimized-Auftrag

- **Toolchain:** Die historische Nonce-Prüfung durch parsebare Queue-Snapshots ersetzt. Beide Bestätigungsschritte, Quelldatei und Preset, vollständiger Unterordnerpfad, explizite Listenvariante ohne Preset sowie Abweisung von Traversierung, leerer Liste und fehlender Quelle werden geprüft. Acht gezielte Prüfungen bestanden. `test_toolchain` 61/61; Branch-/Textur-Queue-Suiten 136/136 (einschließlich importierter Tests); zwei echte Intake-/Workerprüfungen zu Neustart und Preset-Snapshot 2/2. Ein falsch benannter Aufruf `tools.test_toolchain_queue` schlug mit Importfehler fehl und wurde durch die existierenden Suiten ersetzt.
- **Echter Meldungsfehler `_OPT_QUEUE_JOB`:** Bei ungültigem/leerem Quellnamen wurde zwar kein Job eingereicht, nach der Fehlermeldung aber trotzdem „request submitted“ ausgegeben und der Startton ausgelöst. Diese beiden Aktionen stehen nun ausschließlich im gültigen Zweig. Regression dispatcht das echte Makro mit Klipper-Parser und prüft vier ungültige Namen, keine Queue, keinen Ton und ausschließlich die Fehlermeldung; außerdem weiterhin gültiger persistenter Optimized-Worker-Test. `test_optimized_queue` 63/63 einschließlich importierter Suiten, `test_release106_profile_writers` 16/16, gezielte Makroprüfungen grün. Im Worker-Test meldet der simulierte Preview-/Profil-Kontext bestehende `pre-profile registration failed`-Diagnosen; erfolgreiche echte Profilregistrierung ist durch diese Suite nicht belegt. Keine Hardwareprüfung.
- Letzter Gesamt-Makrodiagnoselauf 2026/2088 vor diesen Änderungen; Nachlauf nötig. Kein Push, `.109` unbestätigt.

## StringArt: Snapshot und Bildschutz

- SPIRAL speichert Parameter vor dem Intake und übergibt einen Auftrag ohne Bildquelle/-revision; ersetzt wurde die überholte Nonce-Erwartung durch tatsächliches Parsing. PHOTO ohne Bild, ungültiger Musterwert und unzulässiger Durchmesser lehnen jetzt nachweisbar **ohne Queue-Auftrag** ab (zuvor prüften zwei Tests nur das Ausbleiben einer nicht mehr verwendeten Nonce). Vier gezielte Prüfungen grün.
- Unabhängig `test_image_selection_block` 14/14 und `test_status_stringart_resonance` 7/7, darunter Erkennung eines Bildwechsels vor Veröffentlichung und SPIRAL ohne fremde Quelle. Keine Garantie für sämtliche fremden Writer oder Hardware; kompletter Makronachlauf nach Änderungen notwendig.

## Queue-Zeitüberschreitung und Feature-Inventar

- **Timeout-/Clear-Sicherheit:** Der historische Live-Watcher-Test benutzte den alten Nonce-Pfad ohne vollständige Moonraker-Statussimulation und erreichte deshalb den behaupteten Hänger nicht. Der Ersatz führt den **echten** isolierten Queue-Worker mit einem tatsächlich blockierten Thread und absichtlich kurzer Timeoutgrenze aus: Busy und Schlüssel bleiben gesetzt, Folgeauftrag bleibt wartend, CLEAR bricht ausschließlich Wartende ab, Busy fällt nicht; erst nach Threadende werden Zombie/Busy freigegeben und ein neuer Auftrag ausgeführt. Ein zweiter Test dispatcht den echten Clear-Watcherblock im Idle und prüft Bestätigung ohne konkurrierenden Busy-Write. Die ursprüngliche getrennte Upload-Scan-Prüfung bleibt erhalten. `test_queue_lifecycle_block` 23/23 inklusive beider neuen Tests. Fehlerausgabe/Stackdump werden nur im absichtlichen Timeouttest unterdrückt; keine Produkt-Schutzbedingung gelockert.
- **Feature-Inventar:** Tatsächliche Featuremarker gelten trotz fehlender Inventar-Aufzählung; diese ist nur ein Hinweis. Die alte Prüfung verlangte dagegen Blockieren. Ersatz prüft Hinweis, tatsächliche Anwendung des synchronisierten Feature-Wertes sowie Bügelfluss mit unbekanntem und bekanntem Slicer-Anteil (99 % bzw. 120 %). `_SYNC_OV_FEAT`-Spiegel und Live-/Sliced-Vertrag bleiben durch `test_live_feature_sliced` plus `test_override_flow_regressions` unabhängig geprüft: 29/29. Keine Hardwarefreigabe.
- Der letzte vollständige Makrodiagnoselauf 2033/2089 ist vor diesen Änderungen; Nachlauf erforderlich. Kein Push, `.109` unbestätigt.

## Generatorauftraege / Queue / Intake (78)

- [im Nachlauf ersetzt/bestanden] R223 _GEN_QUEUE_CLEAR CONFIRM: bumps the nonce (the watcher clears queue + keys + gen_busy)
- R62 SET_LAYER_RANGE: start/end/floor/top/brim + nonce + beep
- R61 SET_LAYER_RANGE: invalid refused
- R143 SET_LAYER_RANGE: refuses while printing (audit F6) - no nonce bump, a clear notice instead
- R63 LABEL_GENERATE: bumps the nonce + announces
- R64 RESONANCE_DIAGRAM: saves axis/mode + bumps the nonce
- R64 BRIDGE_TEST: bumps the nonce + announces
- R64 BRIDGE_TEST: only when idle
- R64 PLOT_TEXT: stores the file + bumps the nonce
- R64 PLOT_TEXT: paths rejected (basename only)
- R64 PLOT_STATUS: bumps the nonce
- R69 PLOT_TEXT with a space in FILE saves clean
- R74 SET_LAYER_RANGE: END capped to the file layer count + says so
- R74 SET_LAYER_RANGE: shape + fill parameters persist
- R79 watcher: generator output follows gen_out (R109: _sel_line everywhere)
- R85 FIX_FILE RETRACT: queues the selected file + nonce + start beep
- R85 FIX_FILE VOL: queues the volumetric conversion
- R216 FIX_FILE QUALITY: queues the golden-rule travel fix
- R216 FIX_FILE SPEED: queues direct ways + ironing skip
- R85 FIX_FILE: held dialog must be resolved before a fix is queued
- R85 FIX_FILE: blocked during a print
- R85 SET_LAYER_RANGE: 11 writes paced (~no disk burst)
- R86/R160 CABLE_TIE_GENERATE: valid -> nonce bump + creating (console = single shot, no arm needed)
- R86.2 SET_LAYER_RANGE: 13 writes incl. holes, paced, no adjacency
- R86.2 SET_LAYER_RANGE: hole announce lines (E14/E27 hint, bridge-first)
- R86.2 SET_LAYER_RANGE: hole defaults 0 (no holes, unchanged path)
- R87/R169 LCD: 15 top-level R2 menus (.43 FLOW SD controls) (+ R169 Rate print? + Optimized + the R236 Gen queue, R238 renamed to __queue = directly above the SD card) + the hidden stock overrides (OctoPrint/Temperature/Setup R135 + the R151 SD Card browser)
- R91 TEXTURE_APPLY: queued - the SELECTED file becomes the target + nonce bump (R189: preview_file wins over _PREVIEW.name - it is set synchronously WITH the subfolder path)
- R91 TEXTURE_APPLY: nothing selected -> error, nonce untouched
- R93 FILE_CHECK: RETAG + CONFIRM -> retag=1 + nonce + disarm
- R93 watcher: file_check_nonce handler + .r2bak backup + print guard
- R109 watcher: selection pushes FILE_PROFILE_AUTO + gen_out gates every generator
- R169 _OPT_QUEUE_JOB: nonce bump + honest message
- R172 wiring: separator-tolerant lookup used by ALL map consumers + watcher RETAG=2 branch (backup, max 20)
- R172 LCD: Re-fix types arm/NOW (2-press, own armed flag) + FILE_CHECK RETAG=2 renders without a semicolon in strings
- R111 FIX_FILE WHAT=FLOWCAP: arms the watcher nonce (cap 5.5)
- R111 FIX_FILE WHAT=TRAVELACC: arms the watcher nonce (6000 mm/s2)
- R115 _SELECT_FILE: generator takeover does NOT kill the preheat
- R120 COLORPIC_CREATE: slot 1 -> litho_file saved + nonce bump
- R121 FIX_FILE TRAVEL: saves speed+accel+nonce, explains live markers
- R121 FIX_FILE TRAVEL: 0/0 = pure live markers, no rewrite
- R121b BRICK_CREATE: queue -> nonce bump + confirm + thread note
- R122 PLOT_CAL: idle -> nonce bump + explains the three tests
- R125b GEN_BRICKKIT (R133d): no params -> the SELECTED file wins, nonce bumps (never a guessed newest job)
- R125b GEN_BRICKKIT: path in SRC rejected (no nonce)
- R126 GEN_FIGURES: no params -> saved vars win, nonce bumps
- R130 COLORPIC_CREATE: .png SRC accepted -> litho_file saved + nonce bump
- R175b Pre-Print Tools submenu + Motion split (R259: +Toolchain after Mirror)
- R146 generator folders (source wiring): all 24 watcher call sites route into _gensub subfolders (no flat out_dir=directory left), gen_files lists RELATIVE paths incl. legacy root files, delete joins the subpath (R224: +Mirror; R267: +Stencil; R270: +Mold; R273: +Blank mold)
- R160 CABLE_TIE_GENERATE CONFIRM=1 armed: second press = _GEN_GO + the nonce bump
- R160b range/plot: the range build runs as a QUEUED job (it froze the poller), the plot source keeps its subfolder path
- R160b/R162 worker sounds: a queued job chirps when it ACTUALLY builds, says WHY it waits - printer busy OR too little RAM (a stuck state used to swallow jobs silently), and a crash beeps r2_error
- R174 SD browser: the watcher copies the image (nonce channel + job)
- R175 watcher: zsize/seed/map flow into the job + the answer reports the snapped counts
- R176 SCALE_APPLY: queued with the selected file + nonce bump
- R177 CAKE_APPLY: queues with all plane values + nonce bump
- R178 STRINGART_APPLY: queues SPIRAL with all values + nonce bump
- R188/R224/R226/R227 watcher: job/fix holds and stale flag reconciliation remain wired; CLEAR no longer races worker flag writes
- R189 texture: nothing selected anywhere -> honest error (nonce untouched)
- R189b queue stall: a parked job SPEAKS within 10s (the .132 cake silence cannot happen again)
- R286/R2.14 OBJ export: macro (idle gate + nonce channel) and the Pre-Print > File menu entry (STL removed)
- R224 MIRROR_APPLY macro: arms on CONFIRM, queues nonce + file + axis (the R160 double-press pattern)
- R224 MIRROR_APPLY renders: axis Y saved, file adopted, nonce bumped, honest queue message
- R259 TOOLCHAIN_APPLY macro: arms on CONFIRM, saves preset + file, bumps the nonce (the R160 double-press pattern)
- R259 TOOLCHAIN_APPLY renders: preset + file saved, nonce bumped, honest one-job message
- R285 TOOLCHAIN_APPLY: job list + file -> nonce bumped, no preset file involved
- R224 queue: a STUCK build HOLDS gen_busy + the queue while its thread lives (the .136u clear/timeout freed them - a print could start into the overload)
- R224 queue clear: drops the QUEUED jobs but keeps gen_busy while the build thread lives (honest message, no silent flag drop)
- R224 queue: the stuck build's end releases everything (queue free + gen_busy down) - and jobs queued AFTER that run again
- R224 queue clear (idle): acknowledged without a competing busy write
- R237 watcher: the texture map resolves to an ABSOLUTE path (subfolder pick first, then its root copy)
- R238 _GEN_QUEUE_SKIP: running -> kill nonce + mode SKIP
- R238 _GEN_QUEUE_SKIP: idle -> honest answer, no nonce
- R238 _GEN_QUEUE_STOP: CONFIRM -> kill mode STOP + nonce
- R266.2 toolchain: TEXTURE_PATTERNS congruent with the engine (the R265/R265.3 twelve had never been added there - latent inconsistency, fixed with the organics)
- R266.3 registration: the six decor patterns are in the engine, _TX_PATTERN and the toolchain (no silent half-registration)
- R267 stencil macros: STENCIL_INFO + STENCIL_CREATE with the arm/confirm pattern, reusing the litho image slots
- R287/26.29 SET_LAYER_RANGE CONFIRM=1: 2nd press creates excerpt + disarms

## Textur und Geometrie (32)

- R83 make_range (R133f): 00_+V name, NEVER overwrites - every run bumps, version param retired, source never touched
- R86/R160 ANGLE_GENERATE: valid -> angle_nonce bump + creating
- R90/R160 FRAME_GENERATE: valid settings bump frame_nonce 3 -> 4
- [im Nachlauf ersetzt/bestanden] R91 fuzzy: ALL outer vertices scattered, original untouched
- [im Nachlauf ersetzt/bestanden] G4 bumps: relative E sum is conserved across added samples
- [im Nachlauf ersetzt/bestanden] R91/R175: file without outer walls -> clear ValueError (v3 refuses to silently fake a texture)
- R91 TEXTURE_APPLY: bad mode rejected
- R224 TEXTURE_APPLY: PRESET=ROPE -> BUMPS ROPE size 14.0 zsize 10.0 depth 0.5
- R224 TEXTURE_APPLY: PRESET=BASKET -> BUMPS BASKET size 10.0 zsize 10.0 depth 0.35
- R224 TEXTURE_APPLY: PRESET=CHESS -> BUMPS CHECKER size 12.0 zsize 12.0 depth 0.4
- R224 TEXTURE_APPLY: fuzzy presets untouched (GRIP)
- R224 BASKET: weave - continuous spines (max step 0.04), backs above 0.8 (max 0.90) with deep grooves below 0.1 (min 0.17)
- R224 task15 BUMPS (same inner winding): inner walls FOLLOW the embossing - angularly matched distance stays near one line width (0.42: min 0.418 max 0.426), valleys carve into both walls (outer r 19.49 carved from 20.0, inner r 19.07 carved from 19.58); inner_shifted=868
- R224 task15 BUMPS (reversed inner winding): inner walls FOLLOW the embossing - angularly matched distance stays near one line width (0.42: min 0.418 max 0.426), valleys carve into both walls (outer r 19.49 carved from 20.0, inner r 19.07 carved from 19.58); inner_shifted=868
- [im Nachlauf ersetzt/bestanden] R95 texture: arc E preserved (chords sum to the arc total)
- R95 TEXTURE_APPLY: PRESET=ORCA sets FUZZY 0.3 / 100%
- R95 TEXTURE_APPLY: PRESET=LAYERS sets FUZZY 0.25 (hide layer lines)
- R134 PLOT SELECTION: image in the file list -> plot mode (plot_src + plot_nonce bump), NO print start, NO preheat
- R160b texture source: keeps the SUBFOLDER path (the old basename strip made every follow-up texture die with one error beep - the TX output auto-selects itself as Texture/Vnn_...
- R160b/26.36 texture tool: shared letter-aware legacy reader and atomic publisher
- R177 parts and naming: LOWER/UPPER alone, 0.5 deg grid is enforced (10.3 -> 10.5), never overwrites (_2 suffix)
- R189 texture: empty _PREVIEW.name falls through to preview_file WITH its subfolder path (the push only carries the basename)
- R214/R253/R265/R266.2/R266.3/R286 texture library: 226 looks / 113 patterns live in the macro config (appearance names, full 9-key sets, ranges valid)
- R286 texture library parity: one look per engine pattern (r2_texture.PATTERN_NAMES), the Vorlagen title counts itself
- R237 TEXTURE_APPLY: MAP falls back to the picked browser image
- R237 TEXTURE_APPLY: a stored texture_map wins, the job queues
- R238 TEXTURE_APPLY: MAPMODE/MAPPOS pass through quoted
- G2 TEXTURE_APPLY TILT=ON stores the opt-in setting
- G2 TEXTURE_APPLY TILT=OFF stores the explicit off setting
- [im Nachlauf ersetzt/bestanden] R266 absolute-E honesty: deep mode stays slicer-true (every input E value survives as a chord-group end, the file max E is unchanged) and the header SAYS so
- [im Nachlauf ersetzt/bestanden] R266 regression guard: amp <= 1.0 stays the legacy contract - NOT deep, no E touched, file E total EXACT
- [gezielt geprüft; Gesamtwiederholung ausstehend] R266 range: 0.05..4.0 with an honest refusal beyond (the LCD depth entry inherits the new ceiling)

## Ausgabedateien, Namen und Generatorinhalt (19)

- R62 make_range: PRINT_START head + Z0.2 on the bed (no mid-air!)
- R80 labels: long text GROWS the label (was: error) + stays readable
- [im Nachlauf ersetzt/bestanden] R64 bridge: file name + layer math (30mm top -> 152 layers)
- R75/R84/R89 _PREVIEW card: 30 in-memory variables (name..pens + slicer/fw/vol/retract+status+moverate R235)
- R80 labels: Garage! @6.0mm caps on 60x15 builds (was: ERROR x4)
- [im Nachlauf ersetzt/bestanden] R89 ties: file name 00_+_V01, TAG, PRINT_START, 6 exclude objects
- [im Nachlauf ersetzt/bestanden] R86 angles: name + L-outline polygon (6 pts) + 2 plates + rib layers
- [im Nachlauf ersetzt/bestanden] R86 flat: own file name + both halves share the SAME hole pattern
- [im Nachlauf ersetzt/bestanden] R90.1a multi: 10x15 -> Part A (frame alone), TAG + PRINT_START
- [im Nachlauf ersetzt/bestanden] R90.1a single: 9x13 border 6 = ONE file frame+plate + PRINT_END
- [im Nachlauf ersetzt/bestanden] R90.1a kit: frame alone too tall -> 4 strips on A + plate on B
- R92 litho: TYPES list = bottom/solid/top + brim + ironing + the R214 stand features (WALL-OUTER fins, BRIDGE ribs)
- R106/R123/R124/R168/R174b+R240 menus: 184 feature items (80 + 32 PA + 96 spd/flw/acc quick entries + R168 Custom/Overhang/IntBridge/PrimeTower on+fs) hide when the file lacks them; the 16 feature ON-toggles stay clickable with a (parked) name (R174b; R240: the 16 former File-info activators joined them) - available-but-off stay visible
- [im Nachlauf ersetzt/bestanden] R171 string art PHOTO: greedy planner lays 50 chords from a dark disc, stem without extension in the name
- R158/R160 labels E2E: legacy 00_Garage_V05 + 00_V04_Alt in the folder -> the next file is V06_R2-D2.gcode, the one after V07 - the number never repeats across ALL THREE name formats (field log .98 rule, folder-global)
- R160 status plot: V01_R2_Status.gcode (the .115 residuum - the old 00_R2_Status_V01 name finally migrated)
- R160b/26.36 range: FULL source object, tool-first (version prefixes stripped) - source V05_Vase_klein -> Range-V06a-Vase-klein--L2-3 (the source counts in the sequence), legacy 00_Garage_V05 -> Range-V07a-Garage--L2-3 (was a useless 00V)
- R176 name + never overwrite: _S200-100.gcode, second run numbers (_2)
- R214 preset load: an OLDER sparse preset keeps unknown settings as-is and SAYS so (the frame-dimensions mystery answered)

## Menue und Anzeige (12)

- [im Nachlauf ersetzt/bestanden] LCD labels <=16 chars incl. value
- R59+R240/R250 LCD: the 16 feature activators live IN the Pre-Print submenus (File info keeps only the __acc info row) - the Live > Features twin is GONE, its job is done by the four quick lists
- R67 all 6371 menu templates render with mock printer (names+enable+gcode)
- R74 _peek_file_info: parses every _FILE_INFO key (not just the old 14)
- R106 COMPAT SWEEP: 2452 menu exprs + 466 macro bodies render on reference AND minimal (1 Z, no mesh/shaper/objects/probe/TMC/outputs) printer
- R112 LCD: RetFix file gated on the verdict (fix/can), not just style
- R213/R250 LCD: the live PA inputs are the PA quick list now - one row per feature code (the numbered C1..C9 slots stay in Pre-Print where the custom blocks are managed)
- R123 LCD: PA quick lists in Live AND Pre-Print (16 features each)
- R124 LCD: Spd/Flw/Acc quick lists in Live AND Pre-Print (17/16/17 entries)
- R135 menu inventory: NOTHING lost - every vanished path is a documented merge/rename, every new one planned (golden = pre-.104, 1657 paths)
- R175b Live Motion submenu: Velocity -> Extrusion (PA+smooth moved in) -> Retraction (the four loose rows became a submenu)
- R179 validator: a menu with input_initial instead of input is rejected statically (boot halt caught before the printer sees it)

## Drucksteuerung / Heizung / Kalibrierung (24)

- RUN_PRINT_START full
- CANCEL full cleanup (R46)
- RUN PA smooth OFF -> no smooth
- [im Nachlauf ersetzt/bestanden] R54 SOLID setter = stub hint
- [im Nachlauf ersetzt/bestanden] R54 INNER accel setter = stub hint
- [im Nachlauf ersetzt/bestanden] R54 IRONING accel setter = stub hint
- R51 PRINT BUTTON while waiting: refused
- R52 CANCEL with encoder: encoder back on
- R62 FORCE_END_PRINT: stops everything, heaters off, state clean
- R63 SYS_SAVE_CONFIG: blocked during a print
- R79 _SELECT_FILE: waiting -> latch and verify old reader before selecting (preheat stays)
- R79 _SELECT_FILE: idle -> selects the generated file (dialog asks anew)
- R79 _SELECT_FILE: printing -> never swaps under a running print
- R79/R83 _RUN_PRINT_START: absent feature overrides parked (IRONING)
- R79 APPLY_TYPE: parked feature does NOT apply (plain global branch)
- R92.1 ironing flow: legacy 110% x global 90% = 99%
- R119/R160 default path byte-identical across builds (frozen md5, R159 speed image + R160 file info)
- R122 PLOT_CAL: printing -> blocked
- R134 PLOT SELECTION while waiting: refused like any print
- R160 _GEN_GO: second press = disarm + silent start-dialog cancel (quiet flag, no r2_sad) + the r2_gen start chirp
- R160 File info: temp rows fall back to the material PRESET when the file carries none (generated files heat via PRINT_START)
- R224 mirror X: flips around the OWN center - same bbox, X80 prints as X40, Y untouched, E verbatim
- R224 mirror Y: Y30 prints as Y70, X untouched
- R249 ironing flow: BOTH quick rows (live + pre-print) set the same value in the slicer scale - one flow, two places to reach it

## Noch zuzuordnen (26)

- R62 plotter SVG: vector paths -> moves, colors grouped (c2 default keeps 2 darkest)
- R63/R83 SYS_SAVE_CONFIG: nothing pending + CONFIRM -> restart anyway
- R63 SYS_SAVE_CONFIG: pending + CONFIRM -> SAVE_CONFIG with warning first
- R64 RESONANCE_DIAGRAM: only when idle
- R69 static gate: no bare VALUE=" (the shutdown class) in any cfg line
- [im Nachlauf ersetzt/bestanden] R90.1a multi: end-of-plate hint + beeps in A, NO auto-start
- [im Nachlauf ersetzt/bestanden] R90.1a: 13x18 border 8 = 2 plates (multi-plate BEFORE kit)
- [im Nachlauf ersetzt/bestanden] R91: collision appends B, no version and no overwrite
- R98 source: deferred files are NOT marked seen (retried next pass)
- R119/R160 explicit defaults == implicit (no hidden coupling)
- R119 _FILE_INFO carries SPARSE-INFILL only for tall bases
- R120 GEN_COLORPIC: 8 params saved, paced, chains CREATE
- R125b GEN_BRICKKIT: full params -> all five saved + paced
- R132 GEN_FIGURES: full param set saved + paced
- R126 GEN_FIGURES: params saved + paced
- R134 PLOT SELECTION: text source -> plot mode too
- File-fix admission requires a positive idle snapshot and motion check; this is not an exclusive reservation
- R174c/R214 preset engine: INFO lists the names (console check; R214 counts user and library separately)
- R175 params: SIZE/ZSIZE/DEPTH/SEED/MAP stored (old names stay aliases)
- R175 sounds: the RANGE job finally confirms with r2_done (the .129 field log: no sound when the excerpt was ready)
- R176 non-uniform 200/100: axis moves x 2.0 (sx*sy), the 45deg diagonal x 2.5 ((sx^2+sy^2)/2)
- R176 guard: 300%% of a 100mm part (300mm) refuses with the bed size in the message
- R176 guard: 100/100 is refused (nothing to do)
- R185 current-only manual: no version-history appendix, no era annotations, nine fonts + current version line documented (changelog = README)
- R260 TOOLCHAIN_APPLY: subfolder FILE accepted (Range/Scale outputs are chainable), path saved verbatim
- R238 OBJ_EXPORT: the message names the STL folder + the ending trick (Mainsail shows the file; STL removed R2.14)

## ColorPic / Bricks / Kit / Figures – gezielter Nachlauf

Die historischen Nonce- und teils lückenlosen `_PACE`-Annahmen beschreiben den aktuellen Queue-Eingang nicht. ColorPic liest die Slot-/Revisionspaare aus `_SDM`; Kit akzeptiert sichere relative Unterverzeichnisse, aber keine Traversierung. Die Prüfungen kontrollieren nun Intake-Kind, Bildquelle und Revision, mit dem tatsächlichen Shell-/Literal-Parser lesbare gespeicherte Parameter, Reihenfolge vor der Queue sowie Ablehnung ungültiger Eingaben. Das ersetzt keine vollständige Worker- oder Druckerprüfung. Ein gesonderter gezielter Makroausschnitt bestand einschließlich Negativfällen; zusätzlich bestanden Image-Selection/Filecheck 27/27, Bricks-Partial-Queue einschließlich Lifecycle-Imports 27/27 und Queue-Intake 40/40. Der vollständige isolierte Makronachlauf `macro-hobby-next.log` endete mit 2049/2088 bestanden und 39 Fehlern (Exit 1); die verbleibenden Gruppen sind weiter offen.

## File-Check, Bildauswahl, OBJ und Stencil – gezielter Nachlauf

File-Check archiviert Originalrevisionen in `.r2_originals` statt `.r2bak` und begrenzt umschreibende Batches auf 20; das Idle-/Bewegungs-Snapshot ist keine exklusive Sperre, Teilergebnisse werden nicht zurückgerollt. Tests prüfen nun die tatsächliche Dispatch-/Archiv-Verkabelung und die LCD-Bestätigung. Die Bildauswahl verwendet den gehärteten, atomaren Kopierer statt `copy2`. OBJ arbeitet über Intake mit privater Quelldatei, nicht den alten Nonce-Kanal; Stencil bindet bei Bestätigung Bild und Revision und reiht den Snapshot ein. Zieltests: OBJ/File-Check/Bildauswahl 90/90 einschließlich importierter Lifecycle-Tests, Stencil/Bildauswahl/Queue-Intake 54/54; direkte Stencil- und OBJ-Makroprüfungen einschließlich Revisionsänderung und Traversierung bestanden. Vollständiger isolierter Makronachlauf `macro-filecheck-obj-stencil-next.log`: 2059/2090 bestanden, 31 Fehler, Exit 1; keine neuen Fehlernamen.

## Feature-Menüs und Validator – gezielter Nachlauf

Produktfehler: Die 16 Pre-Print-Feature-Aktivatoren enthielten trotz „not seen in this file yet“-Hinweis und bestehender Anforderung für geparkte Features eine `file_types`-Sichtbarkeitssperre. Ein unvollständiges Slicer-Inventar blendete sie daher aus. Nur diese 16 Sperren entfernt; die konkreten Einstellungen und übrigen Dateifilter bleiben bestehen. LCD und beide Web-Menüexporte synchronisiert; Regression prüft alle 16 Aktionen, fehlende Sperren und Web-Parität. Live-Menüs samt C1–C9 und der Retraction-Prioritätsgruppe sowie getrennte Live-/Pre-Print-Ironing-Regler werden entsprechend ihrem tatsächlichen Verhalten geprüft. Der `input_initial`-Negativtest übergibt dem Validator im temporären Arbeitsverzeichnis nun absolute Python-Importpfade statt dort ungültiger relativer `PYTHONPATH`-Einträge; die Bootprüfung selbst bleibt unverändert.

Gezielt: Live-Menü/Feature/Overrides 36/36, Menü-Sync 10/10, R197 475/475, JavaScript-Syntax und `git diff --check` erfolgreich. Kein Hardwaretest. Der isolierte Makronachlauf `macro-menu-feature-next.log` endete mit 2068/2090 bestanden, 22 Fehlern und Exit 1; ein neuer Fehlername: der alte Custom-Code-Test verlangte widersprüchlich die entfernte Sichtbarkeitssperre. Er wird auf den erreichbaren Schalter und den unveränderten Hinweis geprüft; erneuter isolierter Lauf erforderlich.

Nachlauf `macro-menu-custom-next.log`: 2069/2090 bestanden, 21 Fehler, Exit 1. Der Custom-Code-Test besteht mit der korrigierten Erreichbarkeitsprüfung.

## Textur-Snapshot, Preset-Meldungen und Range-Ton

TEXTURE_APPLY übermittelt Quelle samt Unterordner, Bild, Größe, Höhe, Amplitude und Seed als Intake-Snapshot; aktuelle Shared-Namen sind absichtlich unversioniert. Die Prüfung deckt Snapshot-Parameter, unveränderten Seed 0, revisionsgebundene Map und neuen Namensvertrag statt historischer SAVE_VARIABLE-/Nonce-Schreibweisen ab. Ältere Presets haben heute elf mögliche Texturfelder; bei drei vorhandenen werden acht fehlende unverändert gelassen und gemeldet.

Zwei tatsächliche Produktfehler behoben: Preset-INFO und Hinweis für unbekannte Aktionen erzeugten durch überzählige Backslashes keine korrekt gequoteten Klipper-Meldungen; echter Dispatcher-/Parser-Test prüft beide vollständigen Nachrichten. Der dauerhafte Range-Worker lieferte nach erfolgreichem Auftrag keinen Abschlussklang; er meldet jetzt `Range ready` und `r2_done` über den bestehenden gepufferten Report. Ein echter Intake-/Worker-Test prüft sowohl validierten Erfolg als auch erzwungenen Validierungsfehler: beim Fehler kein Erfolgston, stattdessen Fehlerton. Queue/Lifecycle 64/64, Texture-Handoff/Quellschutz/Flow 26/26 und Presettests 2/2 bestanden. Keine Aussage zur physischen Wiedergabe. Der isolierte Gesamtnachlauf `macro-texture-range-next.log` ergab 2076/2090 bestanden, 14 Fehler, Exit 1.

## Wartemeldung, Dateiauswahl und ältere Watcher-Prüfungen

Produktfehler: Die erste Queue-Wartemeldung war zusätzlich an mindestens 120 Sekunden Systemlaufzeit gebunden, da `t_notice=0` wie eine frühere Meldung behandelt wurde. Die erste Meldung wird nun nach mehr als zehn Sekunden Wartedauer beim nächsten Fünfsekunden-Poll gesendet; Wiederholungen bleiben auf 120 Sekunden begrenzt. Der echte isolierte Worker wurde mit simulierter früher Systemlaufzeit für Drucker-Busy und RAM-Mangel geprüft: Meldung nach 15 Sekunden, Auftrag bleibt in der Queue.

Historische Tests prüfen nun die Benachrichtigung ohne automatischen Leserwechsel, begrenzte Scanner-Nachholung, gesicherte Profilauswahl, Queue-Subpfade und aktuelle kollisionsfreie Labelnamen. Dateiinformationen zeigen fehlende Dateitemperaturen bewusst als unbekannt statt sie als Dateiwert durch Presets zu ersetzen; gemeldete Werte werden separat geprüft. Zieltests Queue/Selection/Preview 70/70, Label-Queue/Atomic 74/74 (einschließlich importierter Tests), Range/Textur/Dateiinformation 30/30. Der vollständige isolierte Nachlauf `macro-wait-selection-next.log` ergab 2086/2090 bestanden, vier Fehler und Exit 1.

## Drei der letzten vier historischen Prüfungen

RetFix ist inzwischen ein ausdrücklich aufrufbarer Copy-Job; eine möglicherweise veraltete Datei-Verdiktschätzung sperrt den Menüpunkt nicht mehr. Sicherheitsprüfung der Quelle, nicht destruktive Ausgabe und Dateibrowser bleiben getrennt geprüft. Generatorordner werden über private Staging-Pfade und `_gensub` bedient; Browser und Löschpfad prüfen relative echte Dateien statt einer alten Anzahl fester Aufrufstellen. Filefix-/Pfad-/Browser-Suiten 88/88, Menü-Sync 10/10.

Der alte R135-Inventarvergleich meldete 420 Einträge, die bereits im unveränderten Branch-HEAD angelegt waren; alle alten dokumentierten Entfernungen stimmen weiterhin exakt. Die 420 zusätzlichen HEAD-Pfade sind nun einzeln in `testfixtures/menu_additions_2026_12_12.txt` eingefroren und bleiben auf unerwartete Änderungen geprüft. Fünf früher vorgemerkte Recovery-Menüpfade wurden gemäß dokumentierter Nutzerkorrektur und Commit `7657609` bewusst entfernt; nicht wiederherstellen. Der verbleibende historische Manual-Test verlangt eine feste Altversion und das Entfernen vorhandener Epochenhinweise; Umfang und aktueller Dokumentvertrag werden noch geprüft. Vollständiger isolierter Nachlauf `macro-inventory-fix-next.log`: 2089/2090 bestanden, ein Fehler (Manual), Exit 1.

## Handbuch – letzter historischer Makrofehler

Der bestehende Vertrag verlangt ein aktuelles Handbuch ohne Versionsverlaufsanhang und Epochenetiketten. In `MANUAL.md` wurden 36 reine historische Versionsetiketten entfernt; erklärende Klammerinhalte und sämtliche Kapitel blieben erhalten. Die Makroprüfung liest die Version nun aus `macros/01_state.cfg` über `r2_version` statt eine alte feste Releaseversion zu fordern; sie prüft weiterhin fehlenden Verlaufsanhang, neun Schriftarten und vollständige Versionsübereinstimmung. Der lokal vorbereitete `.109`-Versionskopf ist kein Release- oder CI-Nachweis. Dokument-/Versionstests 34/34; `r265_manual_check.py` Exit 0, aber vier bestehende Hinweise (drei nicht aufgelöste Menüpfade und `opt_baked`) bleiben zur Prüfung offen. Das vorliegende PDF wurde nicht als vollständige inhaltliche Abnahme behandelt. Vollständiger isolierter Makronachlauf folgt.

Der vollständige isolierte Makronachlauf `macro-manual-final-candidate.log` bestand **2090/2090** (Exit 0). Das ist keine Bestätigung der 162 Workflow-Kommandos, von GitHub-CI, Hardware oder `.109`. Als nächster Schritt folgt ein vollständiger Lauf aller 162 extrahierten Workflow-Kommandos auf einem danach eingefrorenen Arbeitsstand; sämtliche Fehlschläge werden gesammelt.
