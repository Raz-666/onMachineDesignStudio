# Auslieferungsstrategie ab 26.35 (Register #75)

## Verbindliche Entscheidung

**Eine vollständige, fortlaufend nummerierte Update-ZIP pro Sicherungsstand.**
Es gibt vorerst kein zweites, abweichendes „Lite“-Paket. Das vollständige Paket
ist zugleich Anwenderinstallation und reproduzierbarer Entwicklerstand. So kann
kein nur auf dem Pi vorhandener Fix aus der Sicherung fallen. Dieser Umfang ist
eine bewusste Auslieferungsentscheidung, keine Behauptung kleiner Downloadgrößen.

- Anwender: ZIP entpacken und `INSTALL.md`, `setup.sh` / `update.sh` verwenden.
  Bestehende Drucker- und Benutzerdateien nur über die dort dokumentierten
  Import-/Backup-/Bestätigungswege anfassen. Niemals blind `printer.cfg` ersetzen.
- Entwickler: dieselbe ZIP oder Git-Checkout; Tests unter `tools/`, CI unter
  `.github/workflows/tests.yml`. Testskripte laufen nicht automatisch beim Druck.
  Ihre Anwesenheit ist keine zusätzliche dauerhafte Reaktorlast.
- Auf dem Pi laufen die installierten Runtime-Dienste/Makros. Entwicklungschecks
  sind nur auf ausdrücklichen Aufruf aktiv; PDF-Builder benötigen zusätzliche
  Host-Abhängigkeiten, die keine Voraussetzung für den Print-Watcher sind.
- `docs-notes/` enthält historische Entscheidungen, Nachweise und Hörproben;
  `analyse/`, Caches, lokale Druckdateien, Git-Metadaten und verschachtelte ZIPs
  sind kein Update-Inhalt. Der ZIP-Builder verpackt nur getrackte/gestagte Dateien
  und schließt seine dokumentierten Arbeitsverzeichnisse/Artefakte aus.

## Sicherungs- und Prüfreihenfolge

1. Aktuellen Branch, HEAD, Remote und Arbeitsbaum kontrollieren. Abweichende
   lokale Daten zuerst als Patch/Stash sichern. Kein Reset, kein Force-Push.
2. Bestehende ZIPs unverändert behalten; die nächste freie Nummer verwenden.
3. Produktänderungen, Tests, Doku und alle 28 versionsgestempelten PDFs bauen.
4. Neue Dateien stagen; neue ZIP bauen und mit `r199_zip_check.py` prüfen.
   Inhalt gegen Arbeitsbaum vergleichen und alte ZIPs auf Unverändertheit prüfen.
5. ZIP, Quellstand und Nachweise gemeinsam committen und auf den aktuellen
   Arbeitsbranch pushen. Downloadlink auf die feste Commit-ID richten.
6. PR dieses Branches prüfen und nach erfüllten verpflichtenden Checks mergen.
   Fehlgeschlagene oder nicht ausgeführte Gesamttests offen benennen; ein Merge
   ist keine Drucker-/Passungsabnahme und keine Erklärung aller Aufgaben als fertig.

## Bewusst nicht Teil dieser Entscheidung

Kein automatisches Entfernen historischer Dateien/Alternativen; keine neue
Drucker-Konfigurationsmigration, keine zusätzliche Updatequelle und kein
physisch verifiziertes Deployment auf dem Benutzer-Pi. Ein späteres Lite-Paket
muss aus demselben Manifest erzeugt und separat gegen die vollständige ZIP
geprüft werden, nicht durch manuelles Weglassen von Runtime-Modulen.
