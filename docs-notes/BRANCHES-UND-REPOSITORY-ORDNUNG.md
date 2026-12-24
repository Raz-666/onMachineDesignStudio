# Wegweiser: Branches und Repository-Ordnung

Diese Bestandsaufnahme ist ein Momentbild. Vor Entscheidungen über Zusammenführen,
Umbenennen oder Löschen immer GitHub erneut prüfen. Ein Branch ist ein beweglicher
Zeiger auf einen Commit; ein Commit-Hash bezeichnet einen konkreten Stand.

## Wo liegt welcher Stand?

- **`main` ist der GitHub-Standardbranch und damit der Hauptbranch.** Bei dieser
  Bestandsaufnahme: `004351b9bf6995819eb096efeb758b8cfc514772`.
- **Aktueller Arbeitsstand:** `arena/2a924644-onmachinedesignstudio`. Für einen
  neuen Agenten diesen Branch ausdrücklich als Ausgangspunkt wählen, solange
  der Stand nicht nach `main` übernommen wurde. Der Stand vor Erstellung dieses
  Wegweisers war `3d3deec98c71be313f248dc409476e7495383f36`; neuere Commits
  auf diesem Branch beachten. [Branch auf GitHub](https://github.com/Raz-666/onMachineDesignStudio/tree/arena/2a924644-onmachinedesignstudio).
- **Vorgänger:** `arena/c9270225-onmachinedesignstudio`, beim Abzweigen des
  aktuellen Arbeitsbranches auf `d9d1c7b5daf8610d3507e64feda1ee1001b0c9fe`.
  Der GitHub-Vergleich zeigt diesen Vorgänger aktuell 111 Commits vor `main`,
  nicht gleich `main`. Zwar wurde [PR #63](https://github.com/Raz-666/onMachineDesignStudio/pull/63)
  aus diesem Branch in `main` gemergt; danach enthält der noch existierende
  Branch aber weitere Commits. Sein Name beweist also nicht, dass sein heutiger
  Inhalt bereits auf `main` ist.
- [PR #66](https://github.com/Raz-666/onMachineDesignStudio/pull/66) wurde
  zunächst gegen den Vorgängerbranch angelegt und auf ausdrücklichen Wunsch
  des Nutzers auf **Arbeitsbranch → `main`** umgestellt. Ein PR ist zunächst
  nur eine vorgeschlagene Änderung: Solange er nicht gemergt ist, bleibt
  `main` unverändert. Die Zielwahl und den tatsächlichen Merge-Status jederzeit
  auf GitHub prüfen; die Umstellung selbst ist keine Releasefreigabe.
- GitHubs Vergleich `main...arena/2a924644-onmachinedesignstudio` meldete
  vor dieser Dokumentationsänderung 458 Commits voraus, 0 zurück. Damit enthält
  der Arbeitsbranch nach diesem serverseitigen Vergleich den damaligen
  `main`-Stand und zusätzlich viele Änderungen. Diese Zahl ist **keine** Aussage
  zur Qualität oder zur Anzahl noch nicht ausgelieferter Funktionen. Ein lokaler
  flacher Checkout kann andere, unvollständige Historienvergleiche liefern;
  für vollständige Abstammung die Serverdaten oder einen vollständigen Clone nutzen.

### Weitere GitHub-Branches bei der Bestandsaufnahme

Verglichen mit dem damaligen `main` meldete GitHub: `arena/bda2f726`,
`arena/dcd22e1e`, `arena/dd5058ac`, `arena/fa800e48`, `arena/4ea70100`,
`arena/6ce4402e`, `arena/82ead60b` und `docs/bilingual-system-overview`
liegen nur zurück (0 Commits voraus). `arena/21794c12` ist divergiert
(2 voraus, 323 zurück). Für `codespace-supreme-space-couscous-x6g7v9q9ww9fvwvg`
meldete GitHub keinen gemeinsamen Vorfahren. Bei dieser Prüfung gab es nur den
offenen PR #66. Die acht nur zurückliegenden Branches sind grundsätzlich erste
Aufräumkandidaten: ihre Commits waren laut GitHub über `main` erreichbar. Das
beweist aber weder, dass externe Links oder Nutzungs-/Installationsanweisungen
keinen Branch-Namen verwenden, noch dass auf fremden Rechnern keine Arbeit
existiert. Namen und Spitzen-Hashes sichern, geschlossene PRs und eventuelle
Referenzen prüfen und Benutzerzustimmung einholen. Der Vorgänger `arena/c927…`
und der aktive Branch bleiben vor der Übernahme nach `main` bestehen; der
abweichende `arena/21794c12` und der Codespace-Branch sind gesondert zu
untersuchen. Keine Löschung erfolgte. Weitere Branches können inzwischen
hinzugekommen oder geändert worden sein.

## Welche Quelle nutzt eine Installation?

- Ein neuer `git clone <repo-url>` ohne Branch-Angabe checkt normalerweise den
  vom Server vorgegebenen Standardbranch aus – bei diesem Repository `main`.
  `git clone --branch <name> ...` wählt ausdrücklich diesen anderen Branch.
  Eine andere Repository-URL kann natürlich einen anderen Standard haben.
- Bei einem bestehenden Checkout ist entscheidend, was dort eingestellt ist:
  `git -C <paketordner> remote -v`, `git -C <paketordner> branch --show-current`
  und `git -C <paketordner> rev-parse HEAD` zeigen remote, Branch und Commit,
  ohne Dateien zu ändern. Leerer Branch bedeutet z. B. Detached HEAD.
- Das auf dem aktuellen Arbeitsstand geprüfte `update.sh --git` ermittelt den
  lokal ausgecheckten Branch, verwendet bei Detached HEAD ersatzweise `main`,
  lädt diesen von `origin` und setzt den Checkout darauf zurück; lokale
  Änderungen werden normalerweise abgewiesen, `--force` kann sie überschreiben.
  Andere bereits installierte Versionen des Skripts können abweichen. Das ist
  ein Eingriff mit Neustarts und keine harmlose Abfrage; nicht ungefragt am
  Drucker ausführen. Vor Updates Quelle, Version und Sicherung prüfen.
- Ein ZIP enthält einen festgelegten Paketstand und folgt beim Installieren
  keinem Branch. Das explizite `--safe`-Verfahren erwartet ein ausgewähltes,
  überprüftes ZIP und akzeptiert keinen Git-Checkout als Ziel; Hashgleichheit
  alleine beweist nicht die Herkunft. Testkandidat `.110` ist kein automatisch
  freigegebenes Release. Siehe [TESTKANDIDAT.md](../TESTKANDIDAT.md).
- `setup.sh` ist kein automatischer Projekt-Branchwähler; der dort vorhandene
  Clone betrifft die optionale externe KAMP-Komponente. Für andere Linux-
  Installationsbefehle muss deren konkrete URL und Skript geprüft werden –
  nicht pauschal annehmen, dass alle `main` verwenden.

## Wo finde ich was?

| Zweck | Ort | Hinweis |
|---|---|---|
| Einstieg und Installations-/Nutzerinfos | [`README.md`](../README.md), [`TESTKANDIDAT.md`](../TESTKANDIDAT.md) | Dateien liegen aus Kompatibilitätsgründen noch im Hauptverzeichnis. |
| Handbücher | [Handbuch-Übersicht](../docs/handbuecher/), [`MANUAL.md`](../MANUAL.md) | Die Übersicht verlinkt alle PDFs; die Dateien selbst liegen vorerst im Root, da Generatoren und Releasepakete diese Pfade verwenden. |
| Aktuelle Agentenübergabe | [`AGENTEN-START-AKTUELL.md`](AGENTEN-START-AKTUELL.md) | Vorherige Übergaben sind historische Momentaufnahmen. |
| Arbeitsregeln und Aufgaben | [`AGENTS.md`](../AGENTS.md), [`AKTUELLE-AUFGABEN.md`](AKTUELLE-AUFGABEN.md), [`GENERATOR-GRUNDREGELN.md`](GENERATOR-GRUNDREGELN.md) | Regeln und Aufgabenstand vor Änderungen lesen. |
| Technische Berichte/Entwicklung | [`docs-notes/`](./), [`docs/`](../docs/) | WIP-Dokumente sind keine Hardware- oder Releasefreigabe. |
| Kandidaten, Freigaben, Review-ZIPs, Sicherungen | [`releases/`](../releases/) | Getrennte Unterordner; [Paketregeln](RELEASE-PAKETREGELN.md) beachten. |
| Bestehende historische ZIPs | [`releases/archiv/`](../releases/archiv/) und vorhandene Release-Ordner | Historische Root-ZIPs wurden unverändert einsortiert; frühere commitfeste Pfade und eine Zuordnung sind im Archiv dokumentiert. |
| Programm und Prüfungen | [`tools/`](../tools/), [`Makefile`](../Makefile), [Teststrategie](TESTSTRATEGIE-WIP.md) | Schnelltests ersetzen nicht die volle CI. |
| Drucker-/Menü-/Web-Konfiguration | [`macros/`](../macros/), [`menus/`](../menus/), [`web/`](../web/) | Änderungen sind sicherheitsrelevant und kein Ersatz für Hardwaretests. |
| Analyse und Nachweise | [`analyse/`](../analyse/), [`backups/`](../backups/) | Historische Quellen und Sicherungen unverändert behandeln. |

## Ordnung schrittweise verbessern

137 historische ZIPs und 74 zugehörige Prüfsummendateien wurden unverändert aus
dem Root nach `releases/archiv/` verschoben. Der Arbeitsordner kann zusätzlich
ignorierte lokale Testausgaben enthalten; diese sind nicht automatisch Teil des
Git-Repositories. Die 30 PDFs liegen vorerst weiterhin im Root; die Übersicht
unter `docs/handbuecher/` macht sie zentral auffindbar. Ihre physische
Umorganisation braucht einen eigenen Plan: erst Verweise und Installations-,
Generator-, PDF-, Release- und Archivverträge erfassen; dann Zielstruktur und
Migrations-/Kompatibilitätsstrategie mit dem Nutzer abstimmen; schließlich
kleine Gruppen verschieben, alte Verweise soweit nötig erhalten und gezielt
inklusive Paketinhalt und CI testen. Keine historischen ZIP-Inhalte verändern,
keine bereits publizierten Downloadpfade stillschweigend brechen und keine
lokalen Ausgaben ohne Prüfung löschen. `AGENTS.md` bleibt als etablierter
Agenten-Einstieg im Root.
