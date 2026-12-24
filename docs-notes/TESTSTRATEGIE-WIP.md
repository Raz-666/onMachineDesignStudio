# Teststrategie: schnelle Rückmeldung ohne schwächere Release-Aussagen

Der externe Vorschlag ist als Staffelung nützlich, seine Bestandsaufnahme passt
aber nicht zum Archiv bzw. dem aktuellen Arbeitsstand: Es gibt keinen dort
behaupteten .70/.73-Konstantenfehler in `r2_release_preflight.py`; das Werkzeug
prüft ein explizit benanntes Archiv gegen expliziten erwarteten Hash und Version.
Die aktuelle GitHub-CI hat einen Suite-Job auf Python 3.11 und keine vierfache
Matrix. Concurrency ist bereits vorhanden. `run_review_checks.sh` ruft die
Preflight-**Tests** auf, nicht doppelt einen automatischen Archiv-Preflight.
Die behaupteten ERR-Codes, 30-Sekunden-Pauschalgrenze und 500-Segmente-Grenze
sind nicht anhand der angegebenen Dokumente belegt. Aus ihnen wurden deshalb
keine künstlichen Sicherheitsgrenzen oder Erfolgsbehauptungen konstruiert.

## Nutzung

- `make check-fast PYTHON=<python>`: `git diff --check`, Syntaxprüfung geänderter
  Python-Dateien, Konfigurations-/Menüprüfung je nach Pfad, Bash-Syntax und
  unmittelbar geänderte Testmodule. Standard ist Unterschied des Arbeitsbaums
  zu HEAD plus untracked, nicht ignorierte Dateien. Ungültige Commits oder
  fehlende Abhängigkeiten schlagen sichtbar fehl.
- `make check-changed PYTHON=<python>`: zusätzlich explizit zugeordnete
  Bereichstests sowie bei `.cfg`-Änderungen Klipper-/Jinja-Templateprüfung.
  Nicht zugeordnete Python-Dateien werden gemeldet; benötigte Zusatztests
  müssen bewusst gewählt werden. Da ein Dateiname indirekte Abhängigkeiten
  nicht beweist, ist diese Stufe nicht vollständig.
- Bereits committete Änderungen mit `BASE=<alter-commit>` einbeziehen. Der
  Abgleich umfasst dann auch aktuelle Arbeitsbaum-/Staging- und untracked
  Änderungen. Renames werden als alter und neuer Pfad behandelt. `--dry-run`
  ist direkt über `tools/check_changed.py` verfügbar. Gelöschte Dateien und
  Symlinks werden nicht kompiliert; `git diff --check` erfasst keine untracked
  Dateien.
- `make check-release RELEASE_ZIP=<datei> EXPECTED_SHA256=<unabhängig-erhaltener-wert> VERSION=<R2-version>`
  ist bewusst explizit und teuer: Archivvorprüfung, bestehender breiter
  Review-Check und zusätzliche lokale Makro-/Generator-/Streaming-/System-
  und Megatests. Fehlende Argumente oder Tests brechen ab. Der vorhandene
  R165-Dokumentencheck meldet derzeit 18 offene Befunde und kann den lokalen
  Lauf stoppen; nicht ignorieren oder als erfolgreich berichten. Den
  ausgewählten Hash unabhängig beziehen: Hashgleichheit allein authentifiziert
  keine Quelle. Vollständige GitHub-CI sowie Hardware-/Installationsprüfungen
  sind separat erforderlich.

Die vollständige bestehende GitHub-CI bleibt auf Push/PR erhalten; wegen der
Komplexität und indirekten Abhängigkeiten wurde sie nicht auf Pfadheuristiken
oder Nachtläufe herabgestuft. Die tatsächlich doppelte Ausführung der
`r91_simulate.py` innerhalb desselben Jobs wurde auf einen Aufruf reduziert.
Kein externes Action- oder Testframework wurde allein aufgrund erfundener
Workflow-Annahmen eingeführt. Vor späterer CI-Aufteilung sind tatsächliche
Laufzeiten, Required-Check-Verhalten und Abhängigkeiten gezielt zu messen.

Tests der Auswahlregel decken u. a. untracked, Staging, Änderungen nach einem
Commit, Löschen, Umbenennen, Deduplizierung und nicht zugeordnetes zentrales
Postprocessing ab. Sie belegen nicht, dass die Zuordnung jede mögliche
Regression entdeckt. Keine Tests greifen auf echte Hardware zu.
