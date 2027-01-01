# Offene Aufgaben – Gesamtabgleich (Stand 2026-12-31)

Zweck: eine verdichtete Liste aller offenen Punkte, die im Projekt belegt sind,
mit Quelle. Das Werkzeug `tools/r2_task_source_index.py` liefert 3200 überlappende
Quellstellen und ist **keine** Aufgabenzahl (so im Werkzeug selbst vermerkt).
Diese Datei ersetzt keine Primärquelle; sie verweist auf sie.

## A. Set-Platten, Display und Katalog (Auftrag Runde 24–28)

Erledigt und im Repo (Commits bis f436739):
- Set 10280-1: 756 von 756 Teilen auf 14 Platten, 0,4 mm und 0,6 mm; keine
  Heizbefehle im G-Code (Nachweis: `docs-notes/SET-GCODE-ANORDNUNG.md`).
- Ursache der früheren Verluste behoben: Teile unter z = 0 wurden abgelehnt
  (6 Arten, 51 Stück). Regressionstest in `tools/test_r2_set_gcode.py`.
- Display: Menüpunkt „Set-Platten (Katalog)“; erster Druck „NOCHMAL = Start“,
  zweiter Druck startet und verlässt das Menü; Statuszeilen per M117.
- Zeitnahme-Kategorie „Zeitnahme (Uhren-Sets)“ (Thema „Clocks and Watches“, 231 Sets).
- Leere Liste nennt den Grund („Liste leer: Quelle laden“).
- Giftbox „Build blank“: wie Set-Platten – erster Druck „AGAIN = start“, zweiter Druck
  startet, Menü wird verlassen, Statuszeile. Test `test_giftbox_integration.py` (73) grün.

Offen:
1. Fortschritt der laufenden Erstellung in der Statuszeile (Warteschlangenstatus
   mit Ursache). Nicht umgesetzt.
2. Bricks-Ordnerstruktur verschlanken. Nicht umgesetzt.
3. Passung 0,2 mm: nicht belegt, bleibt Annahme (`tools/r2_set_plates.py`).
4. Zeitnahme-Bedeutung: gewählt als Uhren/Armbanduhren. Bitte bestätigen oder korrigieren.
5. Display-Sichtprüfung am Drucker (Doppelklick, Statuszeilen, Menüaustritt): nur per Code
   und Attrappe geprüft, nicht am Gerät.
6. Laufzeit auf Raspberry Pi Zero 2 W: nicht gemessen (PC ca. 4–6 min).
7. Zeitnahme-Liste: erst nach „Quelle laden“ gefüllt; online nicht geprüft
   (Sandbox ohne Zugang zur Rebrickable-API).

## B. Master-Liste `docs-notes/MASTER-TODO.md` (24 offene Kästchen)

B5 Feature pro Wert 0 abschalten (abgelehnt, Kästchen nicht geschlossen) · E1 Shutdown
neue Beweise (.142g-Feldlog) · E4 Sonde löst nicht aus · I1 STL-Export (mehrere
Teilpunkte: Integration, Feldintegration, nichtplanare Pfade, Naht-/Spiralrekonstruktion,
physische Integration) · Release-Feldabnahme Layer-Anzeige · 3× Z-Homing + Mesh 5×5 +
SCREWS_TILT_CALCULATE · E1/E4 printer.cfg-Vorschläge · E3 Stummschaltung am realen Druck ·
Textur-Streifen drucken · erster echter Cake-Schnitt · Live-Watcher auf echter Datei ·
Shutdown-Feldlog prüfen · G/H/C-Sektionen Drucker-Nachprüfung · J1 STL-§24 zurückgestellt
(Nutzerentscheidung) · J3 UI-/Display-Gesamtkonzept · J4 Audio-Feedback-Konzept ·
J5 verstreute Ideen einsammeln · J6 KI-3D/Sprachsteuerung (spät).

Quelle: `docs-notes/MASTER-TODO.md` (Zeilen mit `- [ ]`).

## C. A38-Register (`docs-notes/AKTUELLE-AUFGABEN.md`, Abschnitt 3)

Mit offenem Anteil (O oder F): A38-01, 02, 03, 04, 05, 06, 07, 08, 09, 10, 11, 12,
13, 14, 15, 16, 17, 18, 19, 20, 21, 23. Nicht offen: A38-22 (geparkt), A38-24 (spät).
Volltext der Abschlusskriterien steht im Register selbst.

Hinweis A38-11: Der Stand aus dem lokalen Zwischenspeicher (Release .111,
Konfidenz-Prüfung) ist im Server-Stand bereits enthalten, in neuerer Fassung.
Nur die Versionsstempel und eingefrorenen Prüfwerte des älteren Stands sind überholt
und wurden nicht übernommen.

## D. Botanicals und Originalsets

Nicht alle Original-Botanicals sind freigegeben (A38-02). Montagefreigabe nicht gegeben.
Quelle: `docs-notes/AKTUELLE-AUFGABEN.md` (Stand 26.12.).

## E. Bricks

- Unvollständigen G-Code bei gesperrten Aufträgen erlauben: laut Register noch nicht
  umgesetzt (Stand 26.12.).

## Methode dieses Abgleichs

- Gelesen: `AKTUELLE-AUFGABEN.md` (Abschnitte 1–3), `MASTER-TODO.md` (offene Kästchen),
  A38-Register, Code-Marker (`TODO`/`FIXME`): die Treffer im Code sind Verweise auf
  Dokumente, keine offenen Arbeiten.
- Nicht vollständig durchgesehen: die übrigen ca. 1500 Zeilen historischer Statusblöcke
  in `AKTUELLE-AUFGABEN.md` und `TESTANLEITUNG.md` (188 Prüfkästchen, Prüfschritte am Gerät).
