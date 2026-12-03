# Vollständiges Software-UPDATE R2-2026-11-26.70

Quellbasis fe13c66 plus Versionsstempel, stempelbedingte Golden-Referenzen,
aktuelle Handbuchhinweise und 28 neu gebaute PDFs. Beide Legacy-Engines ändern
gegenüber fe13c66 ausschließlich den Release-Stempel (engine70-stamp-only.json).
Kein neues vollständiges Orchid-/Botanicals- oder physisches Druckergebnis.

## Prüfungen

- 48 Prüfprogramme im vollständigen Runner. Erstlauf 46 PASS, 2 FAIL;
  `gates/results-initial.json` und vollständige Erstausgaben inhaltlich erhalten (in archivierten Textlogs nur
  Zeilenend-Leerzeichen normalisiert; Rohlogs bleiben unter releases/).
- Review-Bundle-Erstlauf: zwei verschiedene ZIP-SHAs während paralleler
  PDF-/Quelldateiänderungen. Wiederholung erst nach Stabilisierung der Quellen;
  nicht durch Ändern des Tests oder Weglassen von Produktquellen behoben.
- Makro-Erstlauf: 2077/2078, neue Handbuchnotiz enthielt die verbotene
  historische Epochenklammer `(.69)`. Notiz in aktuelle Bedieninformation
  umformuliert, PDF erneut gebaut; keine Änderung an Test oder Makrologik.
- Finale Wiederholungen der beiden Prüfprogramme liegen separat mit vollständigen
  Ausgaben vor. Finale Gesamtübersicht `gates/results-final.json` unterscheidet
  erfolgreiche Erstläufe und Wiederholungen. Final 48/48 PASS, Review 3/3 und
  Makros 2078/2078; kein behaupteter fehlerfreier Erstlauf.
- Insgesamt 600 unittest-Testfälle über die entsprechenden Programme; zusätzlich
  2078 Makrochecks, 481 Generatorchecks, 58 Presetchecks, 82 Auditdateien,
  Konfiguration, Dokumente/Templates/Rechtschreibung und Simulationen.
- 23 Goldens vor dem Versionswechsel PASS; stempelbedingt neu eingefroren und
  23/23 danach PASS. Originale und Neuprüfung erhalten.
- Alle 28 PDF-Bauer Exit 0. MANUAL.pdf nach Korrektur noch einmal gebaut.
  `pdf70-stamps.json`: alle 28 ersten PDF-Seiten mit neuem Release-Stempel,
  Seitenzahlen aus den tatsächlichen PDFs.

## Unveränderte Sperren und Grenzen

`remaining70-source-guards.py/json/txt`: Replay an Original32607 z=-1.199999
und Original93061 z=-12.040000999999998. Die Produktions-Reparatur erstellt
zunächst einen Kandidatenbeleg; der separate Audit authentifiziert diesen gegen
Originalinzidenzen. Das Referenzfeld benutzt die unabhängig authentifizierten
Koordinaten, nicht ungeprüft den Produktionsmesh. Beide Felder verweigern freie
Quellkanten außerhalb bewiesenen Materials. Kein produktiver Code geändert.

Erste Replay-Assertion verglich Meshlisten exakt und scheiterte an Repräsentation
und ULP-Rundung. Erstlog erhalten. Ersetzt durch getrennten Rundungsnachweis
(höchstens 1e-12 mm); die Geometrieprüfung arbeitet weiterhin auf dem unabhängig
authentifizierten Mesh. Das ist KEINE neue Quell-/Containmenttoleranz.
Keine Behauptung einer physisch fehlenden Fläche, kein Löschen von Spuren oder
Erfinden von Dreiecken. Vollständiger Orchid-Versuch und aktueller vollständiger
Lily-Neubau bleiben in verification-26.69-cells belegt.

Die vollständige Lily verlangt physisch montierte 0,3-mm-Düse und bleibt als
separates unverändertes .69-Druckpaket erhalten. Keine physische Freigabe.

## Freeze und Archiv

Quellen, Belege und PDFs zuerst committen, dann vollständigen Produktbaum aus
exakt diesem Commit packen. ZIP/Sidecar anschließend getrennt committen.
Kein Überschreiben der .69-Archive, kein nested ZIP oder ungetrackter Cache.
Endgültiger Quell-/Archivcommit, SHA256, Bytezahl und Blob-/Modus-/CRC-/r199-
Prüfung werden außerhalb des unveränderlichen Quell-Freeze im PR und in der
Archivprüfung dokumentiert. Branch-Archiv ist kein bereits gemergtes main-Archiv;
laufende CI wird nicht als bestanden bezeichnet.

`SHA256SUMS` umfasst die hier archivierten Belege außer sich selbst.
