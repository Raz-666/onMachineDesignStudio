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
- [PR #66](https://github.com/Raz-666/onMachineDesignStudio/pull/66) vergleicht
  aktuell **Arbeitsbranch → Vorgängerbranch**, nicht gegen `main`. Er wurde so
  angelegt, weil dies die unmittelbare Abzweigbasis war. Das ist keine
  Synchronisierung nach `main` und war für das Ziel eines zentralen Hauptstands
  missverständlich; die Zielwahl muss vor dem Merge bewusst überprüft und mit
  dem Nutzer geklärt werden. Ein Merge in den Vorgänger würde alleine `main`
  nicht aktualisieren. Es wurde hier kein Branch umgestellt oder gemergt.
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
meldete GitHub keinen gemeinsamen Vorfahren. Das ist keine Löschfreigabe;
Inhalt, offene PRs und Sicherungsbedarf erst einzeln prüfen. Weitere Branches
können inzwischen hinzugekommen oder geändert worden sein.

## Wo finde ich was?

| Zweck | Ort | Hinweis |
|---|---|---|
| Einstieg und Installations-/Nutzerinfos | [`README.md`](../README.md), [`TESTKANDIDAT.md`](../TESTKANDIDAT.md) | Dateien liegen aus Kompatibilitätsgründen noch im Hauptverzeichnis. |
| Handbücher | [`MANUAL.md`](../MANUAL.md), `MANUAL.pdf` und weitere PDFs im Hauptverzeichnis | PDF-Generatoren, Releasepaket und bestehende Links verwenden diese Pfade. |
| Aktuelle Agentenübergabe | [`AGENTEN-START-AKTUELL.md`](AGENTEN-START-AKTUELL.md) | Vorherige Übergaben sind historische Momentaufnahmen. |
| Arbeitsregeln und Aufgaben | [`AGENTS.md`](../AGENTS.md), [`AKTUELLE-AUFGABEN.md`](AKTUELLE-AUFGABEN.md), [`GENERATOR-GRUNDREGELN.md`](GENERATOR-GRUNDREGELN.md) | Regeln und Aufgabenstand vor Änderungen lesen. |
| Technische Berichte/Entwicklung | [`docs-notes/`](./), [`docs/`](../docs/) | WIP-Dokumente sind keine Hardware- oder Releasefreigabe. |
| Kandidaten, Freigaben, Review-ZIPs, Sicherungen | [`releases/`](../releases/) | Getrennte Unterordner; [Paketregeln](RELEASE-PAKETREGELN.md) beachten. |
| Bestehende historische ZIPs | Hauptverzeichnis und vorhandene Archivordner | Nicht ohne Abhängigkeitsanalyse verschieben; alte Referenzen erhalten. |
| Programm und Prüfungen | [`tools/`](../tools/), [`Makefile`](../Makefile), [Teststrategie](TESTSTRATEGIE-WIP.md) | Schnelltests ersetzen nicht die volle CI. |
| Drucker-/Menü-/Web-Konfiguration | [`macros/`](../macros/), [`menus/`](../menus/), [`web/`](../web/) | Änderungen sind sicherheitsrelevant und kein Ersatz für Hardwaretests. |
| Analyse und Nachweise | [`analyse/`](../analyse/), [`backups/`](../backups/) | Historische Quellen und Sicherungen unverändert behandeln. |

## Ordnung schrittweise verbessern

Im Git-Bestand liegen derzeit 30 PDFs, 137 ZIPs und 13 Markdown-Dateien direkt
im Hauptverzeichnis. Der Arbeitsordner kann zusätzlich ignorierte lokale
Testausgaben enthalten; diese sind nicht automatisch Teil des Git-Repositories.
Die Zahlen ändern sich mit dem Bestand. Der Wegweiser schafft zunächst einen
verlässlichen Einstieg, **ohne Dateien zu verschieben**. Eine physische
Umorganisation braucht einen eigenen Plan: erst Verweise und Installations-,
Generator-, PDF-, Release- und Archivverträge erfassen; dann Zielstruktur und
Migrations-/Kompatibilitätsstrategie mit dem Nutzer abstimmen; schließlich
kleine Gruppen verschieben, alte Verweise soweit nötig erhalten und gezielt
inklusive Paketinhalt und CI testen. Keine historischen ZIP-Inhalte verändern,
keine bereits publizierten Downloadpfade stillschweigend brechen und keine
lokalen Ausgaben ohne Prüfung löschen. `AGENTS.md` bleibt als etablierter
Agenten-Einstieg im Root.
