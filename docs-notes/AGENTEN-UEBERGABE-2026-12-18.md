> **Historisch (18.12.2026).** Diese Übergabe beschreibt einen älteren Stand. Den aktuellen Abgleich
> offener Punkte findest du in `docs-notes/OFFENE-AUFGABEN-GESAMT-2026-12-31.md`.

# Technische und organisatorische Agentenübergabe – 18.12.2026, 03:23 UTC

Diese Übergabe ist ein datierter Ausgangspunkt, keine Gewähr, dass danach nichts
verändert wurde. **Aktuelle Aufgaben stehen ausschließlich in
[AKTUELLE-AUFGABEN.md](AKTUELLE-AUFGABEN.md)**; dieses Dokument erklärt den
Zugang, Quellen und Arbeitsweise. Den aktuellen Git-Stand immer selbst prüfen.
Nicht behaupten, jede historische Anforderung oder jede Datei fachlich einzeln
geprüft zu haben: Das ist ausdrücklich offen. Alle Angaben zu früheren Tests
bezeichnen den damaligen Zustand, keine Bestätigung der Gegenwart.

## 1. Start in den ersten Minuten

1. System-/Plattformanweisungen und `AGENTS.md` lesen; insbesondere Nutzerregel
   in `docs-notes/GENERATOR-GRUNDREGELN.md`: Entwicklungen zugänglich machen,
   nicht wegen fehlender Testdrucke sperren, Risiken sachlich benennen; Nutzer
   entscheidet über Test/Druck. Keine unaufgeforderte Hardwarebewegung.
2. `git status -sb`, `git branch --show-current`, `git log -12 --oneline`,
   `git stash list`, `git remote -v`; neuen Plattform-Branch beachten, nicht
   auf einen hier historisch genannten Branch wechseln. Benutzeränderungen,
   Stashes und unversionierte Quellen erhalten. Vor destruktiven Schritten
   sichern; keine Resets oder Löschaktionen zum bloßen Aufräumen.
3. `docs-notes/AKTUELLE-AUFGABEN.md` zuerst lesen. Dieser Kopf hat Vorrang vor
   älteren darin eingebetteten Stichtagen und anderen alten Aufgabenlisten.
   Anschließend passende Detailquelle und tatsächlichen Code/Test betrachten.
4. Änderungsstand und Paket unterscheiden: Der letzte als installierbar geprüfte
   Stand bei Übergabe ist `.107`, Quellcommit `14ad5dd`,
   `releases/klipper-e3-r2d2-UPDATE-R2-2026-12-12.107.zip`, SHA256
   `15047914706a65867835705aa49016c29f154a7157898807280b0abda3cbe991`.
   Er enthält die Produktänderungen nach .98, aber keine Entwicklernotizen und
   Forschungsbestände. Lokale Zeit-/Versionsnamen in älteren Dateien sind keine
   sichere Sortierung des Inhalts. Keine ältere .107-Datei als automatisch neuer
   betrachten. Für spätere Änderungen stets Paket und Branch vergleichen.
5. Erst nach eigener Prüfung an vorhandener Arbeit ansetzen. Nutzer möchte
   selbstständiges, konzentriertes Vorgehen ohne ständige Rückfragen und keine
   pauschalen Fertigmeldungen. Offenheiten, reale Tests und Grenzen festhalten.

## 2. Projekt und Datenfluss

Klipper-/Moonraker-Erweiterung für einen konkreten 3D-Drucker mit LCD-Menüs,
Makros, Weboberfläche und Python-Watcher/Postprozessor. `macros/01_state.cfg`
hält Zustände; `macros/07_start_confirm.cfg`, `08_print_start_stop.cfg`,
`05_materials.cfg`, `10_live_tuning.cfg` berühren Auswahl, Start, Material und
Livewerte. `menus/lcd_menues.cfg` bildet LCD-Bedienung ab; `web/menu_structure.json`
ist exportierte Struktur, Webcode liegt unter `web/`. `tools/r2_postproc.py`
ist der zentrale Watcher/Generator; dazu kommen zahlreiche spezialisierte
`r2_*.py`, Warteschlangen-, Publikations-, G-Code- und Geometriehilfen. Der
Watcher verwendet System-Python; erforderliche optionale Bibliotheken wie
Pillow und Shapely müssen in genau diesem Interpreter verfügbar sein, nicht nur
in der Klipper-venv. `setup.sh`, `update.sh`, `tools/r2-postproc.service`,
`INSTALL.md` beschreiben Setup/Betrieb. Keine Änderung allein nach Dateiname als
aktiv ansehen: Aufrufer, Makro, Queue, Menü, Fehlerpfad und Tests verfolgen.

Wichtige Querpfade: SD-Auswahl → Dateiinformation/Vorschau → bestätigter Start;
Generator → Intake/dauerhafte Queue → Ausgabegruppe → explizite Auswahl; Katalog
→ eingefrorener Snapshot → Teileliste/Generator. Dateiinformation muss originale
Dateiwerte und Features zeigen; Materialpreset darf sie nicht still ersetzen.

## 3. Verzeichnis- und Dateilandkarte

- Wurzel: `README.md`, `MANUAL.md`, `INSTALL.md`, `DEVELOPMENT.md`,
  `COMPATIBILITY.md`, `TESTANLEITUNG.md`, `AGENTS.md` sind Einstieg, Bedienung,
  Installation, Entwicklung und Rahmen. Historische Versionsangaben prüfen.
- `*.pdf`: überwiegend erzeugte Endnutzerhandbücher, nicht Code-Wahrheit.
  `tools/make_*pdf.py` und ggf. zugehörige Markdown-/Datenquellen erklären den
  Bau; nicht jedes PDF besitzt ein gleichnamiges Markdown. Beispiele:
  `MANUAL.md`/`tools/make_manual_pdf.py`, `tools/make_range_pdf.py`,
  `tools/make_preprint_pdf.py`, `tools/make_texture_pdf.py`. Nach Funktionen
  und Release-Stempeln Dokumentation/PDF-Parität gesondert prüfen.
- `macros/`: tatsächliche Klipper-Konfiguration, inkl. Zustände und Generatoren.
  `menus/`: LCD-Struktur. `web/`: Weboberfläche, Installer, generierter Export.
  `slicer/`: Cura-/Orca-Ergänzungen und ihre Anleitungen.
- `tools/`: sowohl Laufzeitmodule als auch Entwicklungswerkzeuge, Tests,
  Beispielskripte, Fonts und Fixtures – Kategorie allein beweist keine Laufzeit.
  `test_*.py`/`*_test.py` sind Tests, `make_*pdf.py` meist Dokumentgeneratoren,
  `rNNN_*` oft versionsgebundene historische Tests/Helfer, `r2_*.py` sowohl
  Produkt- als auch Entwicklercode. Im Zweifel Imports, Aufrufe und Service-
  Dateivertrag untersuchen. `tools/fixtures`, `tools/samples`, `tools/fonts_src`
  sind Daten/Quellen, nicht automatisch installierte Nutzerdateien.
- `testfixtures/`: komprimierte G-Code-/Geometrie-/Konfigurationsfixtures und
  Lizenzangaben, keine Nutzerdruckaufträge. `reference-models/`: Referenzmodelle
  und README/Lizenzen. `backups/`: historische Postprozessorstände mit SHA,
  niemals blind über aktuellen Watcher kopieren.
- `docs/`: Entwickler-/Bedienungsdokumente und alte Releaseberichte;
  `docs-notes/`: Anforderungen, Entscheidungen, Arbeitsschritte, importierte
  Originale und Belege. `verification-*/` sind Ergebnisse zu jeweiligen Ständen,
  `recovery-*/` gesicherte historische Quellen, `imported-26.34/` und
  `imported-26.40/` konservieren importierte Generator-/Katalogentwürfe. `audio-*`
  und `examples-*` sind ergänzende Materialien. Nicht als neueste Produktversion
  behandeln oder ohne Prüfung löschen.
- `analyse/`: historische fachliche Analysen, Crosswalks, TSV-Register,
  Prüfskripte und Ergebnisse; `testprotokolle/` sind alte Testläufe,
  `stl-exports/` und MANIFEST sind Analyseartefakte, `klipper-referenz/` gepinnte
  Firmwaredateien und Quellenangabe. `uebergabe-quellen/` enthält erhaltene
  Briefing-/Recherchematerialien und `SHA256SUMS`, darunter auch eine konkrete
  Maschinenkonfiguration: als potenziell sensibel behandeln, nicht ungefragt
  veröffentlichen, ausführen oder als allgemeine Druckerkonfiguration anwenden.
  Nicht alle Primärquellen sind vorhanden bzw. unverändert – siehe Abschnitt 5.
- `releases/` und viele ZIPs im Wurzelverzeichnis: historische Voll- und
  Zwischenstände, manche sind WIP, nicht automatisch installierbar. Nicht löschen
  oder aus Versionsnummern auf Aktualität schließen. Sidecar-SHA und enthaltene
  Quellrevision prüfen. Verzeichnis `releases/` ist für neue Dateien ignoriert,
  bereits getrackte Dateien bleiben versioniert; neues Paket gezielt mit `git add -f`.
- `.github/workflows/`: CI, teilweise historisch; `git ls-files` unterscheidet
  getrackte Inhalte von Workspace-Resten. `.cache/`, `.venv/`, Python-Caches,
  `SESSION_STATE.md`, ungetrackte G-Codes und lokale Geheimnisse können fehlen,
  sind keine portable oder vollständige Übergabe. Keine Credentials kopieren.

## 4. Dateien einzeln finden statt eine unwartbare 5400-Zeilen-Tabelle

`python3 tools/handover_inventory.py` gibt für **jede aktuell Git-getrackte**
Datei eine JSON-Zeile aus: Pfad, heuristische Kategorie, ersten Titel bzw.
Python-Moduldocstring, Git-Blob-ID des Index, Dateigröße im Arbeitsbaum und
Provenienzhinweis. `--match coin`, `--match test_`, `--match pdf` filtern;
Ausgabe kann lokal z.B. nach `/tmp/r2-files.jsonl` umgeleitet werden. Die
Blob-ID beschreibt den Index, Größe/Kommentar den Arbeitsbaum; bei Dirty-Stand
können sie abweichen. Symlinks werden nicht geöffnet. Nicht getrackte Dateien,
Archivinnenleben und gelöschte oder nicht ausgecheckte Quellen sind nicht
erfasst. Automatische Kategorien und Titel sind **keine** Aussage, wer eine
Datei ursprünglich hochgeladen hat, ob sie noch verwendet wird, vollständig
oder korrekt ist. Für Herkunft z.B. `git log --follow -- PATH`,
`git show COMMIT:PATH`, Ordner-README, Lizenz und Importmanifest heranziehen.
Auf nicht vertraute Dateien/Archive und vertrauliche Inhalte achten.

Schnellsuche: `rg -n 'BEGRIFF' tools macros menus docs-notes analyse`;
`python3 tools/r2_task_source_index.py > /tmp/r2-source-index.json` ist ein
read-only Quellenindex mit überlappenden Treffern, **keine Aufgabenzählung und
keine Einzelabnahme**. `tools/r2_availability_audit.py` findet nur bestimmte
statische Sperrmuster, keine vollständige Erreichbarkeitsprüfung.

## 5. Primärquellen, Provenienz und Widersprüche

Die historische `analyse/README.md` behauptete, Originaluploads und Klipper-
Referenz seien nie in Git. Das ist für diesen Stand teilweise überholt:
`git ls-files analyse/uebergabe-quellen analyse/klipper-referenz` zeigt
versionierte Dateien. `SHA256SUMS` dokumentiert einen älteren Quellbestand,
nicht zwingend heutigen Inhalt. Ein lokales `sha256sum -c` am 18.12.2026 meldete
8 fehlende und 4 abweichende Einträge (Startbriefing, Gesamtbriefing,
Performance-Dokument, Maschinenkonfiguration); übrige Einträge des Manifests
waren OK. Ursachen, ursprüngliche Bytes und absichtliche Änderungen sind nicht
festgestellt. Keine dieser Dateien als authentisches unverändertes Original
behaupten; ggf. sichere lokal vorhandene Versionen/Git-Historie und SHA
vergleichen. Nicht ungefragt um Upload bitten, solange andere Belege reichen.

Aktueller Abgleich: `docs-notes/PROJEKTSTAND-UND-RESTAUFTRAEGE-2026-12-12.md`
nennt das 81er-Register thematisch und 24 A38-Pakete; Quellenindex meldete 2.934
überlappende Datensätze und 777 Dateien in seinem damaligen Suchbereich. Das
ist weder die Gesamtdateizahl noch ein vollständiger Einzelabgleich. Abgleich
von Briefingblöcken, Checkboxen, Analystenfunden und Nutzerentscheidungen gegen
Code/Tests/Bedienung bleibt Aufgabe. Alte Listen nie einfach als aktuell oder
als erledigt übernehmen. Stichtag, Quelle, Priorität und Grund einer Ersetzung
festhalten. Klassifikation: umgesetzt+belegt, teilweise, offen, ersetzt mit
konkreter Referenz, ausdrücklich verworfen/geparkt mit Entscheidung, oder
ungeklärt. Nicht aus fehlendem Test oder einem geerbten Häkchen entscheiden.

Im Verlauf gab es mehrfach Agentenwechsel, unterschiedliche Branch- und
Arbeitsbereichs-Snapshots, wieder aufgetauchte alte Stände und erneute
Rekonstruktion. Dadurch können doppelte Tests, ZIPs und widersprüchliche Listen
entstanden sein; für jeden Einzelfall ist das keine bewiesene Ursache. Vor
Schlussfolgerungen aktuelle Branch-Notiz, `git status`, `git log`, `git diff`,
`git stash list`, Remote und konkrete Blob-IDs prüfen. Ein Stash `Preserve
reappeared 107b before restoring 78` war vorhanden: erhalten, nicht blind
anwenden oder löschen. Frühere historische Branch-/Merge-Anweisungen nie über
aktuelle Plattformregeln stellen. Kein gleichzeitiger unkoordinierter Zugriff;
nur klar abgegrenzte parallele Arbeiten, gemeinsame Dateien abstimmen.

## 6. Verifizierte Punkte und offene Anschlussarbeiten

- Dateiinformation/SD-Auswahl wurde mit Rig, Watcher, Markern und Temperatur-
  inventar geprüft; Grenzen siehe `DATEIINFO-VOR-START-2026-12-12.md`. Vier
  zugehörige Commits `acf15fc`, `9a85cdb`, `4df5d2b`, `fc08b5c`.
- Range/Spardose: `tools/r2_range_openings.py`, `r2_coin_geometry.py`,
  `r2_coin_path.py`, `r2_coin_rewrite.py`, `r2_coin_clearance.py`,
  `r2_postproc.py`; detaillierter Status `RANGE-SPARDOSE-ANFORDERUNG-2026-12-12.md`.
  Nicht-sperrender Korridortest ist keine physische Passungsprüfung. Beispiel
  80×80×35 meldet eine mögliche Solid-Infill-Kollision nur im Z-Hop-Unsicherheitsbereich; eine verbundene Innenhöhlung,
  geeignete Oberflächenwahl und 3D-Schlitz sind weiter offen.
- Blocks: `gcode_to_blocks.py`-API delegiert seit `c916519` an
  `r2_blocks_print.py`; Überhänge brauchen bislang STL/Slicer. Setup prüft
  Shapely. RC-Farbansicht ist sichtbar, aber RC-Quellen liefern derzeit keine
  Farbdaten; keine Farben erfinden. Verbleibende statische Sperren einzeln
  fachlich auf aktive Alternativen und fehlende Testzugänge untersuchen.
- Bekannte frühere Abweichungen: 23 Failures/5 Errors der älteren Generator-
  Selection-Suite auf unveränderter Baseline `b532d9c`; vier ältere Blocks-/
  Release-Erwartungen und drei LIVE-Menü-Erwartungen. Nicht ungeprüft beseitigen
  oder als immer reproduziert ausgeben. Neue Funktion mit aktuellen Tests und
  Baseline vergleichen. 65 gezielte Coin/Range-Tests liefen bei `b606356`,
  Kataloginventar 34 Tests bei `5a4dcbb`, Konsolidierung 6 bei `18adf75`.
- Weitere offene Klassen: Original-Botanicals und Lizenz/Geometriequellen;
  Namensmigration weiterer Generatoren; Parser-, Objekt-, Queue- und Recovery-
  Kombinationen; Speicher/Zeit auf Pi; fachliche PDF-Parität; echte Hardware-
  wirkung; später geparkte Ideen. Einzelprioritäten und Herkunft in zentraler
  Liste, A38-Tabelle und Originalquellen. Keine vollständige Erledigung behaupten.

## 7. Werkzeugkoffer und Prüfabläufe

In dieser Sandbox lagen Testabhängigkeiten unter `.cache/arena-tests`, das ist
**nicht versioniert oder garantiert vorhanden**. Frische Umgebung separat
vorbereiten; CI `.github/workflows/tests.yml` nennt Jinja2, Pillow, pypdf,
Shapely; kein automatisches Installieren auf dem Drucker erzwingen. Beispiel:

```
PYTHONPATH=tools:.cache/arena-tests python3 -m unittest tools.test_handover_inventory
PYTHONPATH=tools:.cache/arena-tests python3 tools/test_task_consolidation.py
PYTHONPATH=tools:.cache/arena-tests python3 tools/config_validator.py
PYTHONPATH=tools:.cache/arena-tests python3 tools/menu_sync_check.py
PYTHONPATH=tools:.cache/arena-tests python3 -m unittest tools.test_coin_passage tools.test_range_openings_integration tools.test_coin_rewrite
```

`tools/menu_json_export.py` schreibt `web/menu_structure.json`; erst nach
bewussten Menüänderungen ausführen. `tools/macro_render_test.py`, `megatest.py`,
`test_release*.py`, `test_*queue*`, `test_*preview*` und `analyse/*probe.py`
haben unterschiedliche, versionsgebundene Verträge; zuerst Modul-/CLI-Hilfe
und benötigte Daten lesen. `tools/build_review_bundle.py check` und
`tools/build_release_zip.py` sind gesonderte Qualitäts-/Paketwerkzeuge.

Release: `tools/build_release_zip.py VERSION --prepare` verändert Stempel;
Anleitungen und PDFs passend regenerieren, prüfen, **committen**, danach mit
`--ref HEAD --output-dir releases` aus dem unveränderlichen Commit bauen.
Builder führt eigene Gates aus, ZIP-Prüfung zusätzlich explizit ausführen;
Paketinhalt/Abhängigkeiten prüfen, SHA und Quelle dokumentieren, kein WIP als
installierbar ausgeben. Aktuelle Plattformregeln zum Branch/Push gelten. Alte
Anweisungen zum Merge auf main sind nicht automatisch autorisiert.

## 8. Übergabedisziplin

Nach jedem abgeschlossenen Arbeitsblock zentrale Aufgabenliste aktualisieren:
Nachweis (Datei/Test/Commit), tatsächliche Änderung, Rest und bekannte Grenzen;
historische Texte mit Datum als Quellen belassen, nicht widersprüchliche Kopien
als zweite aktuelle Liste weiterpflegen. Regelmäßig auf erlaubten aktuellen
Branch committen/pushen, ohne Secrets/ignorierte Nutzerdaten. Bei Abbruch
sauberen Status, nächste konkrete Schritte, fehlgeschlagene Tests und letztes
installierbares Paket dokumentieren. Eine lückenlose Provenienz aller 5400+
Dateien oder garantierte problemlose Fortsetzung ist ohne zusätzliche
Einzelprüfung nicht seriös zusicherbar; das Inventar macht Prüfung auffindbar.
