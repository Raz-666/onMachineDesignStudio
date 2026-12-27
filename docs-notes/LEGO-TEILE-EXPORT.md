# LEGO-Teile-Export (Botanicals) – `tools/lego.py`

Ein Skript für alles: Sets suchen, Teile als STL exportieren, ZIP für den Mainsail-Download.
Ersetzt `lego_teile.py` (Python 3.8+) und `lego_teile_py31.py`.

## Einrichtung

Das Skript gehört zum Paket und wird mit dem Update mitinstalliert:
`~/printer_data/config/klipper-e3-r2d2/tools/lego.py` (ältere Installation: `~/klipper_config/klipper-e3-r2d2/tools/lego.py`).

Die Daten liegen **nicht im Paketordner**, sondern eine Ebene höher:

- `~/printer_data/config/lego/` (bzw. `~/klipper_config/lego/`) mit `daten/` und `stl/`
- Ein Paket-Update ersetzt nur den Paketordner `klipper-e3-r2d2/`. `lego/` bleibt erhalten.
- `lego/` ist **nicht** Teil der automatischen Config-Sicherung. Die Sicherung (`r2_setup_lib.sh`,
  `r2_backup_candidates`) kopiert nur einzelne Dateien (printer.cfg, moonraker.conf, KAMP_Settings.cfg,
  r2_hardware.cfg, 01_state.cfg, Service-Datei). Ein Ausnehmen ist deshalb nicht nötig. Falls du eine
  eigene Gesamtsicherung des Config-Ordners machst: `lego/` dort ausschließen (ca. 150 MB+).

## Ablauf

Ein Befehl startet alles. Daten, Druckschutz und Ablage erledigt das Skript selbst:

```
cd ~/printer_data/config/klipper-e3-r2d2/tools
python3 lego.py liste setliste.csv
```

Die Setliste (Semikolon-CSV `Setnummer;Name;Gruppe;Jahr;Status`) liegt bei Bedarf in `lego/`.

Automatisch passiert:

- **Daten:** Rebrickable-Tabellen werden höchstens einmal am Tag geprüft (`If-Modified-Since`), jede Datei
  nur bei Änderung neu geladen. Ist Rebrickable nicht erreichbar, nutzt das Skript die Tabellen aus dem
  Repo (`reference-models/thall72`, Klartext-CSV, entpackt sich selbst) und das Offline-Inventar.
- **Druckschutz:** Vor jedem Lauf fragt das Skript Moonraker (`127.0.0.1:7125`) ab. Druckt der Drucker
  oder ist er pausiert, bricht das Skript ab. Ist Moonraker nicht erreichbar, weist es darauf hin.
- **Ablage:** Pro Set `lego/stl/<set>/` mit STLs `<teil>_x<anzahl>.stl` und `teileliste.csv`
  (Semikolon, UTF-8 mit BOM) sowie `lego/stl/<set>.zip`.

## Ergebnis

- `lego/stl/uebersicht.csv`: Titel aus der Liste **und** aus Rebrickable, Teile, Teile-Arten,
  Teile ohne Geometrie, Ergebnis, Hinweis und die Spalte **Botanicals-Katalog** (ja/nein).
- Ergebnis je Set:
  - `OK: …` – ZIP fertig
  - `NICHT VERFUEGBAR: <Grund>` – Rebrickable hat für das Set keine Teileliste oder die Nummer fehlt
    in der Rebrickable-Set-Liste (z. B. Erscheinungsjahr 2027)
  - `FEHLER: …` – unerwartete Störung, die nicht an den Daten liegt
- Download in Mainsail: Dateimanager, Ordner `lego/stl/`, Datei `<set>.zip`.

## Passung und Ersatzteile

- **Passung:** LDraw-Maße sind Nennmaße. Echte Steine sind etwa 0,2 mm kleiner, deshalb wird jede
  Achse jedes STL um 0,2 mm verkleinert (Mitte bleibt). Anpassbar in `PASSUNG_MM`.
- **Ersatzteile** (`is_spare`) zählen nicht. Minifiguren und Unter-Sets werden mitgezählt.
- **Druckvarianten** (z. B. `3024pb01`, bedruckt) nutzen die Geometrie der Grundform (`3024`).
- Teile ohne LDraw-Geometrie stehen als `FEHLT` in der `teileliste.csv`.

## Wichtig

- **Nicht während eines Drucks ausführen.** Das Skript prüft den Druckstatus vor jedem Lauf.
- **Datenquellen**
  - Rebrickable (täglich aktualisiert), siehe oben.
  - LDraw `complete.zip` (CC BY 4.0, ca. 150 MB): einmal laden, danach nie automatisch erneuert.
    Quelle: offizielle Seite, sonst GitHub-Spiegel `gkjohnson/ldraw-parts-library`.

## Python-Version

Mindestversion laut `vermin`: Python 3.3. Syntax-Prüfung mit Zielversion 3.8 ohne Fehler. Laufzeit
getestet mit Python 3.11. Die Python-3.8-Prüfung läuft im Selbsttest `tools/test_lego.py` nicht
automatisch, sie ist ein einmaliger Check mit `vermin --target=3.8-`.

## Selbsttest

`python3 tools/test_lego.py` (läuft in der CI, ohne Netz und ohne Daten). Abgedeckt:
Passung, Ersatzteil-Filter, Druckfilter-Grundform, Ablagepfad im Paket, Kennzeichnung
NICHT VERFUEGBAR, Druckerkennung gegen Mock-Moonraker.

## Prüfstand (ehrlich)

- Die Umwandlung wurde mit der echten LDraw-Bibliothek getestet (GitHub-Spiegel
  `gkjohnson/ldraw-parts-library`, 19 372 Teile). Ergebnis 2×4 `3001`: 31,8 × 15,8 × 11,0 mm
  nach Passung (ohne Passung 32,0 × 16,0 × 11,2); positives Volumen, Unterkante bei z=0.
- Die LDraw-Bibliothek wird über den GitHub-Spiegel automatisch geladen (in der Entwicklungsumgebung geprüft: 29 195 Teile-Einträge).
- Die Rebrickable-CDN (`cdn.rebrickable.com`) ist aus der Entwicklungsumgebung gesperrt; deshalb liegen die Set-Inventare dort nicht vor.
  Der Export wurde mit Testdaten im Rebrickable-Format geprüft (Stückzahlen, Ersatzteile,
  Minifiguren, Druckvarianten, FEHLT). Ein echter Lauf auf dem Raspberry ist der letzte Schritt.
- Syntax: Mindestversion laut `vermin` Python 3.0. Laufzeit getestet mit Python 3.11.
- Selbsttest: `python3 tools/test_lego.py` (läuft in der CI).
- Set 10280-1 (Blumenstrauß) über den Rückfall erzeugt: 68 Teile-Arten, 756 Teile (offizielle Teilezahl 756), 0 ohne Geometrie. ZIP: `tools/lego/stl/10280-1.zip`.
- Druckschutz und tägliche Aktualisierung mit Mock-Moonraker und Mock-Rebrickable geprüft.
- Liste 126 Sets: 94 OK, 32 als NICHT VERFUEGBAR gekennzeichnet (30 Sets Erscheinungsjahr 2027 ohne Teileliste, 11521 und 11529 nicht in der Rebrickable-Set-Liste).
