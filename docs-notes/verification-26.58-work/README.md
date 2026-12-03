# Bricks-Prüfnachweise 26.58 – 74 neue Originalexemplare, kein kompletter Satz

Details und Grenzen: `../BRICKS-ARBEITSSTAND-26.58.md`.

- `test-results.json` / Einzellogs: 13 gezielte Suiten (40 und 47–58), Exit 0.
- `shapely18-test58.txt`, `shapely18-test53.txt`: neue Tests und Modellstütz-/
  Farbtests zusätzlich mit Shapely 1.8.
- Drei `*-1-proof.json`: alle Originalpositionen, alle Sätze weiterhin BLOCKED,
  keine Teilsatzveröffentlichung. `set-summary.json`: Vergleich 26.57/26.58.
- `complete-set-replay.py.txt`: ausgeführter Offline-Prüftreiber. Er verwendet
  exakt die angeforderten Positionen der bereits versionierten 26.57-Belege,
  nicht einen neuen ungeprüften CSV-Download. Alle erneut geladenen Quellen
  müssen dieselben Einzelhashes wie vorher besitzen. Der Treiber sammelt die
  Ergebnisse; sein Prozess-Exit 0 ist KEINE Freigabe der weiterhin BLOCKED
  protokollierten Sätze.
- `original-shaft-proof.json`: tatsächlicher G-Code für 59443 × 60, Farbe 2,
  aus 40646-1, einschließlich Normal-Manifest und Original-Dreiecksrückprüfung.
- `original-other-selected-proof.json`: tatsächlicher G-Code für 59443 × 9,
  Farbe 27 sowie 87580 × 3/2 in Farben 191/0 aus 40461-1 bzw. 40460-1.
- Entsprechende `*.py.txt`: ausgeführte Rückleseskripte. Quellsegment-Mittelpunkte
  aus G-Code gegen unveränderte rohe Dreiecksschnitte mit eigener gerichteter
  Winding-Auswertung oder Originalkantenabstand höchstens 0,002 mm. Keine
  Mesh-/Nahtreparatur im Zusatzprüfer, aber auch keine unabhängige vollständige
  Slicerimplementierung oder lückenlose Volumen-/Bead-Abnahme.
- `SHA256.json`: Dateihashes der hiesigen Belege, außer der Hashliste selbst.

Die Originalquellen sind als ausgeschlossene lokale Caches erforderlich:
`.cache/ldraw-current54` (Official-Revision wie im übergeordneten Dokument) und
`.cache/ldraw-unofficial55` (die drei bisher dokumentierten 1941-Dateien).
Python benötigt Shapely und Pillow. Skripte aus der Repositorywurzel ausführen,
für eine erneute Satzprüfung ein neues Ausgabeverzeichnis im Replay wählen.
Die Rückleseskripte legen neue versionierte Entwicklungsausgaben unter
`releases/actual58/` an. Diese großen G-Codes sind nicht als vollständige Sets
oder physisch freigegebene Druckdateien ausgeliefert.

Ein früher negativer 60-Teile-Lauf vor stabiler Ereignisebene ist nicht als
Erfolg gewertet und lokal ausdrücklich NICHT DRUCKEN markiert; nur die späteren
bestandenen Läufe stehen hier. Die neue Entnahmeprüfung ist nominalgeometrisch,
setzt gelösten Bettkontakt und getrennten Brim voraus und bestätigt keine
physische Ablösbarkeit, Festigkeit oder Passung. Keine Hardwaretests, kein
Druckstart, keine Zugangsdaten, Quell-DATs oder Rohinventare im Paket.
