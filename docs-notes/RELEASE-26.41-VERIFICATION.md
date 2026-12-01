# R2-2026-11-26.41 – dauerhafte Wiederherstellung und FLOW-Geometriepilot

## Umfang und ausdrückliche Grenze

Das ist ein **Sicherungs-/Teilimplementierungsstand**, keine Fertigmeldung für
steuerbare Kalibrierdrucke. `r2_flow_plan.py` ist eine neue reine Offline-
Bibliothek ohne Verbindung zu FLOW_TEST/Engines/Queue. Sie bewahrt die alte
Messkontur, ergänzt einen kontaktierenden 2mm-Brim/50%-Erstschicht im Plan
und validiert eingefrorene Eingaben samt Herkunft und Hardwaregrenzen.
Manifest immer `BLOCKED_INTEGRATION`, Vorschau ausschließlich Kommentare.

Aktive Makros/Menüs unverändert (außer Versionsstempel in _STATE). Beide
aktiven Engines byte-identisch zu .40, wenn nur der neue Release-Stempel
zurücknormalisiert wird. Audio-/Menü-/Makrodateien separat gegen .40 verglichen.
Kein Drucker angesprochen, keine printer.cfg geändert, keine Hardwareabnahme.

Bediengrenzen und konkrete nächste Integrationsschritte:
`FLOW-PILOT-26.41.md`. C39-09..13, PA/Smooth/Towers und sämtliche älteren
Register-/Analyse-/Botanicals-/RC-/Audio-Reste bleiben aktiv, nicht durch
neue Aufgaben ersetzt und nicht pauschal auf Hardwaretests verschoben.

## Tatsächlicher Workspace-Verlust und zusätzliche dauerhafte Sicherung

Beim Einstieg lag wieder der alte .30-Workspace auf HEAD `9cc3896` vor.
Schmutzige Änderungen zuerst als Patch/Status und Stash
`807cef6900db2d8b0825f69cc92cfc82e20bda5f` gesichert, volle Historie nachgeladen,
Session-Branch sicher auf .40 `cc29b6a` und dessen Main-Merge `ee1f999`
fast-forwarded. Kein Reset, Force-Push, Branchwechsel oder blindes Stash-Pop.

Alle 71 gefundenen Datei-Inhalte sind erhalten: 69 im dauerhaft getrackten
`recovery-26.41/workspace-before-sync.tar.gz`, zwei schon byte-identisch
vorhandene alte nummerierte ZIPs bleiben an ihren bisherigen Pfaden.
Archivhash und jede Datei gegen das Inventar unabhängig zurückgelesen/verifiziert.
Nicht-historisch zugeordnete Unterschiede nicht über den aktuellen Code gelegt.

Die Offline-Review brach zuerst ab, weil der gepinnte Klipper-Parser nach dem
Workspace-Verlust fehlte: er war bisher absichtlich gitignoriert. Original über
die dokumentierte Commit-URL wiederbeschafft, erwarteten SHA-256 unabhängig
geprüft, nun als GPLv3-Referenz dauerhaft mitversioniert statt nur lokal zu
belassen. Auch die zwei neueren SD-/Pause-Referenzen sind gepinnt; sie beweisen
nicht die installierte Firmwareversion. Keine dieser Referenzen ist Runtime-Code.
Initialen Review-Fehlschlag bewusst erhalten. Der erste Wiederholungslauf
fand zusätzlich die bisherige Testannahme „Parser muss aus der Quellliste
fehlen“. Diese Annahme an die bewusste Versionierung angepasst und durch
Prüfung des exakten gepinnten SHA-256 ersetzt; Upload-/Archiv-Ausschlusstests
bleiben erhalten. Auch diesen Zwischenfehlschlag erhalten
(`review-checks-parser-policy-initial.txt`), abschließende Review vollständig
wiederholt. Keine parallelen Macro-/r197-/Review-Läufe. Review-Bundletest nun
zusätzlich in CI, damit diese Offline-Referenzpflicht bei frischen Clones gilt.
Ein weiterer Protokollierungsversuch wurde vom Whitespace-Gate abgewiesen,
weil die laufende Review ihre eigenen Rohzeilen in eine bereits getrackte
Textdatei schrieb (`review-checks-log-whitespace-initial.txt`). Der finale Lauf
erfasste die Ausgabe ausserhalb getrackter Dateien und war vollstaendig gruen.
Nur nach Abschluss wurden nachgestellte Leerzeichen in Textprotokollen
normalisiert; keine Ergebniszeilen entfernt. Die Review liest nun eine
stabile Quellliste waehrend ihrer Archiv-Reproduzierbarkeitspruefung.

## Nachweise

Unter `verification-26.41/`:

- `test-results.json`: **55 Prüfprogramme erfolgreich**, danach vollständige
  `run_review_checks.sh` separat. Die abschließende Review zeigt `rc: 0`.
  `test-results-initial.json` und `review-checks-initial.txt` dokumentieren die
  fehlende lokale Parserreferenz vor der dauerhaften Reparatur.
- `test_release41_flow_plan.py.final.txt`: **16 neue Tests**, einschließlich
  24 Parameterkombinationen mit dem gerenderten Altmakro, gleicher XY/E-/Z-
  Messkontur und unveränderter Folgeschichtgeschwindigkeit. Brimkontakt und
  Feed/Envelope unabhängig numerisch geprüft; Snapshot-/Hash-/Limits-/Preview-
  Schutztests. Erste Testhilfsfehler (Listenrender statt Text, gültigen
  Randwert fälschlich als ungültig erwartet) separat in `flow-plan-initial.txt`
  erhalten; final behoben, nicht als Produktfehler verschwiegen.
- `macro_render_test.py.final.txt`: **2078/2078**; Watcher-Timeout-Diagnosen des
  Tests bleiben im ungekürzten stdout/stderr erhalten, Exitcode 0.
- `r197_gen_sweep.py.final.txt`: **481 Prüfungen, 0 Fehler**.
- `megatest.py.final.txt`: 101 Generatorläufe inklusive Parameterextremen.
- `.40`-Katalogtests: 30 erfolgreich, `.39`-Kalibrierungstests weiter erfolgreich.
- `golden-before-stamp.txt`: alle **23** .40-Referenzen vor Versionswechsel
  byte-identisch. Nur Stempel-Re-Freeze, abschließend 23/23 erfolgreich.
- `active-runtime-and-assets-unchanged.json`: beide Engines stempelbereinigt
  identisch; **30** geschützte Audio-/Makro-/Menüdateien unverändert.
- `pdf-builders.json`: alle **28** PDF-Builder erfolgreich. Tatsächliche PDF-
  Inhalte zusätzlich extrahiert: alle 28 mit aktuellem Stempel, MANUAL und
  KALIBRIERUNG mit sichtbarem `BLOCKED_INTEGRATION`-Hinweis (`pdf-inspection.json`).
- `workspace-recovery.json`: 71 gesicherte Inhalte, Archivhash/Dateiherkunft.
- `old-archives-preserved.json`: alle **40** bisherigen nummerierten ZIPs
  gegen ihren Git-Inhalt unverändert. Neue ZIP überschreibt keine davon.
- `flow-example.json`: vollständiges Beispiel des blockierten Prüfmanifests.
- `upstream-sources.json`: gepinnte Quellen/Hashes für die SD-/Pause-Vorbereitung.

ZIP-Layout-/Versions-/CRC-/Manifest-/Byteprüfung wird im
`verification-26.41-package.json` separat dokumentiert. Alte Test-/Release-
Nachweise bleiben erhalten und werden nicht zu aktueller Vollabnahme umgedeutet.

## Weiter offen – Implementierung, nicht nur Feldtest

Globale Idle-/RAM-FIFO + Bestätigung, kollisionsfreie atomare Veröffentlichung,
echte ausführbare SD-Datei mit sicherem Start/Homing/Mesh/Heizwait, wirksame
Parameter trotz Override-Hooks, LCD-Fortschritt/Z/Fan/Pause/Resume/Cancel,
Start-/Fehler-/Cancel-Cleanup sowie das integrierte Stream-Negativorakel.
Danach die weiteren Muster jeweils mit Altvergleich migrieren. Kein
`mode=printing`-Scheinfix; keine Pauschalbehauptung, andere Kalibrierungen seien
bereits steuerbar. Erst nach Offline-Integration gesonderte physische Prüfung.
