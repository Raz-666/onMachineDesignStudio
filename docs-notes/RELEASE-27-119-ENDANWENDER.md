# Endanwender-Paket R2-2027-01-02.119

Datei: `releases/freigaben/klipper-e3-r2d2-UPDATE-R2-2027-01-02.119.zip` (+ `.sha256`).
Quelle: origin/main `0ac62729` (Merge PR #97). Neubau aus diesem Stand ist byteidentisch, SHA-256 `da4e7d04e9950d0f5b08b48d8659f11b91bcf929d631f9f1409aaa4fa8a7187c`.
Nicht in diesem Paket: die Stop@Layer-Obergrenze (`c799da5`), sie kommt in die nächste Version.
Baubefehl: `python3 tools/build_release_zip.py 2027-01-02.119 --ref origin/main --endanwender --output-dir releases/freigaben`

## Inhalt dieses Releases

- **Formel 1 (Sets):** neue Katalogkategorie „Formel 1 (Sets)“ unter Bricks > Online. 44 Sets:
  die Themen Formula 1 Series 1 und 2 (19 Sets) und alle Sets mit „Formula 1“ im Namen (25).
  „Fire Formula“ gehört nicht dazu. Test: `tools/test_formula1_sets.py`.
- **Botanicals:** Freigabe durch den Nutzer am 02.01.2027 für alle Original-Botanicals.
  Technischer Stand: 46 Sets konfiguriert, 41 mit gespeicherter Teileliste. Ohne Teileliste
  bleiben 10371-1, 11515-1, 11516-1, 11519-1, 11522-1 (Online-Abruf nötig; bis dahin als fehlend gemeldet).
  Teile ohne geprüfte Geometrie bleiben im Ergebnisbericht als fehlend. Ein Druck eines ganzen
  Originalsatzes ist nicht am Gerät geprüft.
- **Handbücher:** alle 30 PDFs neu gebaut auf dem Stand .119. Handbuch-Makroverzeichnis um
  `SET_GCODE` und `CATALOG_SLOT` ergänzt.
- **Update-Name:** Das Endanwender-Paket trägt den Update-Namen `klipper-e3-r2d2-UPDATE-R2-…zip`.
  Vorher wurde es als `ENDANWENDER` gebaut, und `update.sh` hätte es nicht erkannt.

## Prüfungen

- Gesamttest (197 Befehle aus `.github/workflows/tests.yml`) auf dem Commit: grün.
  Zwei Fehler im Lauf behoben: fehlende Makros im Handbuch-PDF, veraltetes eingebettetes Webmenü.
- GitHub-Prüfung des Pull Requests #96 auf `ccdf4497`: erfolgreich.
- Golden-Referenzen (`tools/r81_golden_check.py`): 13 Prüfsummen (mr01–mr13) neu festgelegt.
  Nachweis: mit dem alten Stempel .118 stimmen alle 23 Fälle Byte für Byte überein, nur der Stempel ändert sich.
- ZIP-Prüfung R199: 12 Prüfungen, 0 Fehler.

## Grenzen (ausdrücklich)

- Paketkonformität ist keine Druckerabnahme. Display-Abnahme, Laufzeit auf dem Pi Zero 2 W und
  die Lesbarkeit auf dem 12864-Display sind nicht am Gerät geprüft (siehe `DISPLAY-ABNAHME-CHECKLISTE.md`).
- Handbuch-Abgleich: Menüwege im Bricks-Teil sind gegen das Menü geprüft. Eine zeilenweise Prüfung
  aller Aussagen in allen Handbüchern ist nicht abgeschlossen (siehe `OFFENE-AUFGABEN-GESAMT-2026-12-31.md`).
- Passung 0,2 mm ist nicht belegt.
