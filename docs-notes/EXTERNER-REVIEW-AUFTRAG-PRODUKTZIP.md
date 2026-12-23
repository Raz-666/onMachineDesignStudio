# Reviewauftrag für das kompakte Produktarchiv

Gilt ausdrücklich für `releases/pruef-zips/R2-Review-05a887f.zip`, aus dem
Quellcommit `05a887fb3b064c10947385213ebd8571b1c58583` gebaut. Dies ist ein
historischer Prüfstand, **kein** Abbild späterer Änderungen und kein zum
Installieren freigegebenes Paket. Der SHA-256-Wert der ZIP lautet
`c090bdee6dffa65109399a5414da1a6e2ed27d2f8f8d0f750f93af013d79f950`.

Das Archiv ist absichtlich auf den Endanwender-Produktumfang begrenzt. Der
Projektbaum liegt unter `klipper-e3-r2d2/`. `MANIFEST.json`, `source/`,
`docs-notes/`, `analyse/` sowie historische Sicherungen fehlen. Auch Verweise
in mitgelieferten Dateien wie `AGENTS.md` auf diese Pfade können deshalb nicht
aus diesem Archiv aufgelöst werden. Das Archiv belegt weder vollständige
Quellhistorie noch Aufgabenabgleich, Testbelege oder Hardwarezustand. Es ist
nicht das vollständige Quell-Review-Bundle, für das der ältere Auftrag
`EXTERNER-REVIEW-AUFTRAG.md` gedacht ist.

Bitte unabhängig und ohne Installation die tatsächlich enthaltenen Dateien
auf konkrete Fehler, Sicherheits- und Regressionsrisiken prüfen. Schwerpunkte:
Klipper-Start, Pause und Abbruch; Temperaturen und Bewegungen; Queue- und
Dateizustände; Generatoren einschließlich Herkunft und Dateisicherheit;
Bedienung und Dokumentation. Für jeden Befund Datei, Zeile, Voraussetzungen,
Auswirkungen und einen nachvollziehbaren Nachweis oder Gegenbeweis nennen.
Unbestätigte Vermutungen und nicht geprüfte Bereiche deutlich kennzeichnen;
nicht behaupten, Inhalte nicht vorhandener Dateien geprüft zu haben.

Keine Hardware bedienen. Das experimentelle Range-3D-COIN ist keine
verifizierte Spardose; Hohlraumverbindung, Münzdurchgang, Passung und
Druckbarkeit sind offen. Fehlende Originalbestände nicht erfinden. Die vom
Nutzer entfernte Recovery-Latch-Logik nicht aus Altständen wiederherstellen.
