# LEGO-Teile-Export (Botanicals) – `tools/lego.py`

Ein Skript für alles: Sets suchen, Teile als STL exportieren, ZIP für den Mainsail-Download.
Ersetzt `lego_teile.py` (Python 3.8+) und `lego_teile_py31.py`.

## Einrichtung auf dem Raspberry

1. `lego.py` in den Config-Ordner legen:
   - aktuelle Installation: `~/printer_data/config/lego.py`
   - ältere Installation: `~/klipper_config/lego.py`
2. Der Ordner `lego/` (Daten und Ausgabe) entsteht automatisch neben dem Skript.
3. `lego/` aus der automatischen Config-Sicherung ausnehmen (Daten ca. 150 MB+, nicht nötig).

## Befehle (per SSH)

```
cd ~/printer_data/config        # bzw. ~/klipper_config
nice python3 lego.py laden            # Daten prüfen/laden (höchstens einmal am Tag)
nice python3 lego.py suche bouquet    # Sets suchen
nice python3 lego.py set 10280        # Set exportieren
```

Ergebnis pro Set:

- `lego/stl/<set>/` mit STLs `<teil>_x<anzahl>.stl` und `teileliste.csv` (Semikolon, UTF-8 mit BOM)
- `lego/stl/<set>.zip` – Download in Mainsail unter Konfiguration (Config-Ordner) → `lego/stl/<set>.zip`

Beispiel `set 10280`: Ergebnis `lego/stl/10280-1.zip`.

## Wichtig

- **Nicht während eines Drucks ausführen.** Das Skript prüft Moonraker (`localhost:7125`) und bricht
  bei Druck oder Pause ab. Ist Moonraker nicht erreichbar, weist es darauf hin.
- **Datenquellen**
  - Rebrickable (täglich aktualisiert): automatische Prüfung höchstens einmal am Tag. Eine Datei wird
    nur neu geladen, wenn Rebrickable sie geändert hat (`If-Modified-Since`).
  - LDraw `complete.zip` (CC BY 4.0, ca. 150 MB): einmal laden, danach nie automatisch erneuert.
- **Passung:** LDraw-Maße sind Nennmaße. Echte Steine sind etwa 0,2 mm kleiner, deshalb wird jede
  Achse jedes STL um 0,2 mm verkleinert (Mitte bleibt). Anpassbar in `PASSUNG_MM`.
- **Ersatzteile** (`is_spare`) zählen nicht. Minifiguren und Unter-Sets werden mitgezählt.
- **Druckvarianten** (z. B. `3024pb01`, bedruckt) nutzen die Geometrie der Grundform (`3024`).
- Teile ohne LDraw-Geometrie stehen als `FEHLT` in der `teileliste.csv`.

## Liste exportieren (mehrere Sets)

```
python3 lego.py liste setliste.csv
```

Die Eingabe ist eine Semikolon-CSV mit `Setnummer;Name;Gruppe;Jahr;Status`. Ausgabe:
`lego/stl/uebersicht.csv` mit Titel aus der Liste **und** aus Rebrickable, Teilezahl, Teile-Arten,
Teilen ohne Geometrie, Ergebnis (ZIP oder Fehler) und einem sachlichen Druck-Hinweis.
Sets ohne Teilliste bei Rebrickable (z. B. Erscheinungsjahr 2027, 0 Teile) melden einen Fehler,
der Rest läuft weiter.

Speicherort: Mit `LEGO_DATEN` und `LEGO_ORDNER` lassen sich die großen Rohdaten und die
aufgeklappten Set-Ordner außerhalb des Projekts ablegen. Die ZIP-Dateien bleiben in `lego/stl/`.

## Daten aus dem Repo (reference-models/thall72)

Die Rebrickable-Tabellen liegen auf `main` unter `reference-models/thall72/`. Zu große Dateien sind
gepackt (`inventory_parts.csv.zip`); das Skript entpackt sie selbst. Live-Inventar ist damit vollständig
(`inventories`, `inventory_parts`, `inventory_minifigs`). Set 10280-1 ergibt live 756 Teile; gegenüber dem
Snapshot unterscheidet sich 1 Teil (89680 statt 45301, je 3 Stück).

## Rückfall ohne Netz zu Rebrickable

Wenn `cdn.rebrickable.com` nicht erreichbar ist, nutzt das Skript:
- Tabellen (Sets, Teile, Mappings, Relationen) aus `reference-models/thall72` auf `main`
  (Klartext-CSV; werden nach `lego/daten/` kopiert)
- das Offline-Inventar `tools/r2_botanical_inventory_107.json.xz` (Rebrickable-Stand, historisch,
  61 Botanicals-Sets; Hinweis erscheint bei jedem Lauf)

Das Live-Inventar wird bevorzugt, sobald die Rebrickable-Dateien laden können.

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
