# Offene Aufgaben – Gesamtabgleich (Stand: Branch `arena/12796a75-onmachinedesignstudio` bei `3aa3a28`)

Zweck: eine verdichtete Liste aller offenen Punkte, die im Projekt belegt sind,
mit Quelle. Das Werkzeug `tools/r2_task_source_index.py` liefert 3200 überlappende
Quellstellen und ist **keine** Aufgabenzahl (so im Werkzeug selbst vermerkt).
Diese Datei ersetzt keine Primärquelle; sie verweist auf sie.

Zuletzt abgeglichen gegen die Ergebnisse der Runden 24–31 (Commits `6a4723f` bis `3aa3a28`).

## A. Set-Platten, Display und Katalog (Auftrag Runde 24–31)

Erledigt und im Repo:
- Set 10280-1: 756 von 756 Teilen auf 14 Platten, 0,4 mm und 0,6 mm; keine
  Heizbefehle im G-Code (Nachweis: `docs-notes/SET-GCODE-ANORDNUNG.md`).
- Teile unter z = 0 wurden abgelehnt (6 Arten, 51 Stück). Behoben, Regressionstest
  in `tools/test_r2_set_gcode.py` (`dc46cf0`).
- Display: Menüpunkt „Set-Platten (Katalog)“; erster Druck „NOCHMAL = Start“,
  zweiter Druck startet und verlässt das Menü (`c955fb0`).
- Statuszeilen beim Set: „Set <Nr>: Teile werden geholt“, danach „Set: N Platten bereit“
  oder „Set: N Platten, Teile fehlen“ (`4525abd`, Test `test_set_queue_intake.py`).
- Warteschlange zeigt Ursache und Fortschritt (`3ffcc60`): laufender Auftrag mit Stand
  („Laeuft: Bricks 3/14 Platten“), wartender Kopf mit Grund („Drucker druckt“,
  „Drucker nach Bewegung“, „RAM 10/60 MB“), übrige mit Platz in der Reihe.
  Gilt für alle Kataloge. Test `test_queue_status_view.py` (4 Fälle), in der CI.
- Bricks-Ordnerstruktur verschlankt (`3aa3a28`): Teilepläne liegen jetzt als
  `Platte-NNNNN/OriginalGcode-Vnnnn/` statt `Platte-NNNNN/Bricks/OriginalGcode-Vnnnn/`.
  Alte Ausgaben bleiben lesbar; beide Formen zugleich werden als mehrdeutig abgelehnt.
  Test `test_bricks_flat_layout.py`, in der CI.
- Zeitnahme-Kategorie „Zeitnahme (Uhren-Sets)“ (Thema „Clocks and Watches“, 231 Sets, `9df9d24`).
- Formel 1 (Sets): neue Katalogkategorie „Formel 1 (Sets)“, 44 Sets (Themen Formula 1 Series 1/2
  plus Sets mit „Formula 1“ im Namen). Test `tools/test_formula1_sets.py`.
- Leere Liste nennt den Grund („Liste leer: Quelle laden“, `f436739`).
- Giftbox „Build blank“: wie Set-Platten – erster Druck „AGAIN = start“, zweiter Druck
  startet, Menü wird verlassen, Statuszeile (`daefd1a`). `test_giftbox_integration.py` grün.

Offen:
1. Display-Sichtprüfung am Drucker: Doppelklick, Statuszeilen, Menüaustritt und die
   Warteschlangenzeilen. Bisher nur per Code und Test geprüft. Alle neuen Display-Texte
   sind auf höchstens 20 Zeichen begrenzt (R31, Test prüft das); die Lesbarkeit am
   12864-Display ist trotzdem nicht am Gerät geprüft. Schritt-für-Schritt-Checkliste mit den
   erwarteten Anzeigen: `docs-notes/DISPLAY-ABNAHME-CHECKLISTE.md`.
2. Passung 0,2 mm: Annahme, nicht belegt (`tools/r2_set_plates.py`, `FIT_MM = 0.2`,
   „wie im früheren Export“ ist nicht nachgewiesen).
3. Zeitnahme-Bedeutung: gewählt als Uhren/Armbanduhren. Bitte bestätigen oder korrigieren.
4. Laufzeit auf Raspberry Pi Zero 2 W: nicht gemessen (PC ca. 4–6 min).
5. Zeitnahme-Liste: erst nach „Quelle laden“ gefüllt; online nicht geprüft
   (Sandbox ohne Zugang zur Rebrickable-API).
6. Testlauf `tools/test_release49_bricks_gcode.py`: nur aus dem Repo-Hauptverzeichnis
   korrekt ausführbar.

## B. Master-Liste `docs-notes/MASTER-TODO.md` (24 offene Kästchen, unverändert)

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

Mit offenem Anteil (O oder F): **22 Punkte**, nämlich A38-01 bis A38-21 und A38-23.
Nicht offen: A38-22 (geparkt), A38-24 (spät). Volltext der Abschlusskriterien steht im Register selbst.
(Eine frühere Notiz nannte 17; das war falsch.)

Hinweis A38-11: Der Stand aus dem lokalen Zwischenspeicher (Release .111, Konfidenz-Prüfung)
ist im Server-Stand bereits enthalten, in neuerer Fassung (`.118`). Nur die Versionsstempel
und eingefrorenen Prüfwerte des älteren Stands sind überholt und wurden nicht übernommen.

## D. Botanicals und Originalsets

Freigabe durch den Nutzer am 02.01.2027: alle Original-Botanicals. Katalog: 46 Sets konfiguriert,
41 mit gespeicherter Teileliste. Ohne Teileliste (10371-1, 11515-1, 11516-1, 11519-1, 11522-1):
Online-Abruf nötig, bis dahin als fehlend gemeldet.
Die Botanicals-Warteschlange (`tools/test_botanicals_queue.py`) ist grün. Ob ein ganzer Originalsatz
am Gerät vollständig druckt, ist nicht geprüft. Teile ohne geprüfte Geometrie bleiben im Bericht als fehlend.
Quelle: `docs-notes/AKTUELLE-AUFGABEN.md` (A38-02).

## E. Bricks

- Unvollständigen G-Code bei gesperrten Aufträgen erlauben: laut Register noch nicht
  umgesetzt (Stand 26.12.). Nicht erneut geprüft.
- Wiederherstellung unterbrochener Teilepläne: die neue Ordnerform ist im Test abgedeckt,
  ein echter Neustart während eines Laufs ist nicht geprüft.

## F. Test- und Projektzustand

- `tools/test_publication_fifo.py`: die 17 Fehler waren kein Produktfehler. Der Test startet
  einen Unterprozess, der `tools/` im Suchpfad braucht; die CI setzt das, der direkte Aufruf
  nicht. Der Test setzt den Pfad jetzt selbst (R31). Läuft grün.
- Gesamttest (alle 197 Befehle aus `.github/workflows/tests.yml`, Stand `a45f49f`): einziger
  Fehler war `test_release31_regressions`: Handbuch-Makroverzeichnis fehlten `SET_GCODE` und
  `CATALOG_SLOT`. Ergänzt in `MANUAL.md` §25, `docs/handbuecher/MANUAL.pdf` neu gebaut
  (Stempel `.118`). Danach grün. `build_review_bundle.py check` grün (5260 Dateien, 105 MB von 128 MB).
- `tools/test_queue_next.py`: Erwartung „5 Leerungspfade“ auf 6 angepasst (R30); der
  sechste Pfad ist der R238-Stopp im Worker und nutzt den gemeinsamen Helfer.
- Alte lokale Änderungen (Stand `.111`) sind im Projekt enthalten bzw. durch die neueren
  Fassungen ersetzt (Zusammenführung ohne Netto-Unterschied, Stand Runde 31).
- Versionsstempel im Projekt: `R2-2026-12-27.118`. Das Testpaket-Kennzeichen `.111` ist
  historisch.

## G. Entscheidungen

1. Passung 0,2 mm: bestätigen oder durch einen belegten Wert ersetzen (Abschnitt A, Punkt 2). Offen.
2. Zeitnahme (Uhren-Sets): Der Nutzer hat das Thema nicht als Kernanforderung bestätigt. Die Kategorie bleibt
   unverändert im Katalog; sie wird nicht weiter ausgebaut, bis der Nutzer etwas dazu sagt.
3. Botanicals: Freigabe aller Original-Botanicals durch den Nutzer am 02.01.2027 (erledigt, siehe Abschnitt D).
4. Formel 1: neue Katalogkategorie „Formel 1 (Sets)“, 44 Sets (siehe Abschnitt A).
5. Handbücher: werden mit dem nächsten Release neu gebaut, Stempel folgt dem Release.

## Methode dieses Abgleichs

- Gelesen: `AKTUELLE-AUFGABEN.md` (Abschnitt 3, A38-Register), `MASTER-TODO.md` (offene
  Kästchen), Code-Marker (`TODO`/`FIXME`: Treffer sind Verweise auf Dokumente, keine
  offenen Arbeiten), `OFFENE-FRAGEN.md`, `AGENTEN-START-AKTUELL.md`,
  `SYSTEM-LIMITS-AND-AGENDA.md`, `AGENTEN-UEBERGABE-2026-12-18.md`.
- Nicht vollständig durchgesehen: die übrigen historischen Statusblöcke in
  `AKTUELLE-AUFGABEN.md` und `TESTANLEITUNG.md` (188 Prüfkästchen, Prüfschritte am Gerät).
