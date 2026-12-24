# .106 – Praxis-G-Code statt erneuter STL-Sperre

[Zentrale Aufgabenliste](AKTUELLE-AUFGABEN.md). Die frühere strikte Quellenregel
ist für diesen **ausdrücklich gewählten Praxisweg** durch die Freigabe des
Benutzers überholt: kleine Details dürfen entfallen. Der strenge Originalweg
bleibt separat bestehen. Keine globale Lockerung seiner Nachweise.

## Jetzt benutzbarer Code

- `tools/r2_practical.py`: echter CuraEngine-Slicer mit ablösbaren PLA-Stützen,
  Brim, dünnen Wänden und mengenrichtigen Farbplatten. Keine Quellskalierung,
  kein absichtliches Füllen von Bohrungen, keine globalen Passungsoffsets.
- **32607 und 93061 verwenden die gelieferten STL**, mit fest geprüften Hashes
  aus `reference-models/thall72`. Nicht als authentifizierte LDraw-Originale
  ausgegeben. Sonstige Teile verwenden LDraw-Flächen samt Autoren/Lizenznachweisen.
- Bedruckte `pr`/`pat`-Nummern können im Praxisweg ausdrücklich auf ihre
  unbedruckte Basis zurückfallen. Requested-ID, Basis-ID und Quelle stehen im
  Manifest. Keine beliebige ähnliche Form als vermeintliches Original.
- Quell-Dekor wird zur angeforderten Körperfarbe. Details unter der
  Düsenauflösung können verschwinden. **0.2 mm empfohlen**, 0.4/0.6 unterstützt.
- Ganze Stückliste vor Veröffentlichung: alle Kopien auf Farbplatten,
  unabhängig abgeglichene Teil-/Farb-/Mengenliste. Tatsächlich geschriebene
  G-Code-Bewegungen auf Druckraum, endliche Zahlen, Geschwindigkeit und reale
  Extrusion in jeder Instanz geprüft. Das ist **kein** vollständiger geometrischer
  Passungsnachweis. Keine automatische Auswahl, Heizung oder Druckausführung.
- Normales `PRINT_START`/`PRINT_END`, Layer-Markierungen und `APPLY_TYPE` für die
  vorhandene Bedienung. Die Slicer-eigenen Heiz-/Endbefehle werden entfernt.
- Bei Fehlern kein ausführbarer Teilsatz: Diagnosen/ggf. bereits erzeugte STL
  unter `BricksPractical/Diagnostics`. Bestehende Aufträge bleiben erhalten.

## Einmalige Einrichtung am Drucker-Host

Node.js muss als `node` verfügbar sein. Keine Blender-/GUI-Abhängigkeit.

```sh
cd ~/printer_data/config/klipper-e3-r2d2  # tatsächlichen Installationspfad nehmen
python3 tools/r2_practical.py setup
python3 tools/r2_practical.py import-minifig /pfad/zur/minifig.zip
```

`setup.sh` bietet die Slicer-Installation nach Rückfrage ebenfalls an.
`--check` installiert nichts. Keine Installation/Netzwerknachladung aus einem
Druck oder einer LCD-Aktion. Die etwa 3.7-MiB-npm-Datei `cura-wasm@1.5.2` wird
vor dem Lesen fest gegen SHA256
`2dfed743cfb809ee5ce35add8898065c469a5f3af0dd8cbacd9600e766b40e12`
geprüft. Nur fünf benannte Dateien werden importiert, kein npm-Installationsskript,
kein allgemeines Tar-Entpacken. Die installierten Dateien werden vor Jobs erneut
gehasht. Engine AGPL-3.0+, Definitionen LGPL-3.0+, Wrapper MIT; keine Umbenennung
als eigener Slicer. Quellverweis/Lizenzdatei bleiben im lokalen Engine-Verzeichnis.
Auf Pi/kleinen Hosts mindestens 500 MiB freie Queue-RAM-Reserve; die tatsächliche
Slicer-Last kann je nach Modell höher sein. Ein Aufruf läuft als abbrechbarer,
zeitbegrenzter Kindprozess. Bewusste Mengen-/Geometrie-/Dateibudgets bleiben.

## Display / Konsole

1. Botanicals-Set über den Katalog in die Teileliste übernehmen.
2. **Bricks → Originalkatalog → Teileliste → Praxis-GCode 2x**.
   Je nach bestehender Menükonfiguration heißt der Katalog-Einstieg abweichend.
3. **Bricks → Minifig aus ZIP → Minifig-GCode 2x** für den importierten Upload.
4. Datei anschließend bewusst auswählen/starten und angegebene Farbe laden.

Konsole: `CATALOG_GCODE ENGINE=PRACTICAL CONFIRM=1` zweimal bzw.
`CATALOG_GCODE SOURCE=MINIFIG CONFIRM=1` zweimal.
Bestätigung bindet Druckraum, Düse, Filament, Schicht, Limits sowie Auswahl bzw.
Figurenanzahl. Strict/Praxis/Minifig bestätigen sich nicht gegenseitig.
Der gemeinsame globale FIFO und die normale Pending-/Abbruchbedienung bleiben.
Praxis ist derzeit **PLA**, unabhängig von optionalen strengen Stützmodi immer
mit Bett-/Modellstützen. Keine lautlose Umdeutung von PETG/ABS zu PLA.

## Die Minifigur wird wirklich verwendet

Importiert wird eine bewusste LP-Familie aus dem gelieferten ZIP:
3626a Kopf, 973 Torso, 970 Hüfte, 971/972 LP Beine, 981/982 LP Arme und
**2 × 983 LP Hand: neun Einzelteile**, nicht 15 vermeintlich verschiedene Teile.
HP/v2 werden nicht zusätzlich als weitere Körperteile gezählt. Keine allgemeine
Montagefreigabe durch die Variantenauswahl. Die ursprünglichen STL werden lokal
bytegleich behalten. Für die Verbindungsteile gilt insbesondere: Stützen in
Bohrungen/Gelenken entfernen und erste Passprobe vor einer größeren Serie.

Quelle: thall72, Printables-Modell 457913,
https://www.printables.com/model/457913-lego-compatible-classic-minifig-complete
**CC-BY-NC-SA 4.0**, nichtkommerziell, Namensnennung und gleiche Lizenz für
abgeleitete Modelle. Das Import-ZIP ist keine GPL-Softwaredatei und wird nicht
heimlich ins Softwarepaket umgelabelt. Abgeleitete Druckmodelle haben eigene
`ATTRIBUTION.md`/README und Lizenzhinweise.

## Reproduzierbare direkte Nutzung

Ohne `--minifig` erzeugt das folgende Kommando beide gelieferten Einzelteile.
Das Bett ist hier **nur ein explizites Beispiel**, nicht aus einem Drucker gelesen:

```sh
python3 tools/r2_practical.py build --output /tmp/r2-practical \
  --nozzle .2 --bed 0 0 220 220 --max-z 250
python3 tools/r2_practical.py build --minifig --output /tmp/r2-practical \
  --nozzle .2 --bed 0 0 220 220 --max-z 250
```

`tools/r2_practical_batch.py` produziert fortsetzbar alle Stücklisten eines
expliziten Snapshots mit lokaler offizieller/inoffizieller LDraw-Bibliothek.
Ein Erfolg ist nur ein vollständiger erzeugter Job für dieses Inventar. Fehlende
Inventare werden nicht erfunden. `progress.json` unterscheidet GENERATED,
INCOMPLETE und MISSING_INVENTORY und meldet nicht voreilig alle Sets fertig.

## Tatsächliche Ausgabe und verbleibende Grenzen

Die unmittelbaren Produktionsläufe erzeugten beide gelieferten Teile für
0.2/0.4/0.6 mm, eine Minifigur mit neun Teilen auf drei Farbplatten und die
**vollständige Micro-Orchid-Stückliste 6569161-1 mit 39 Teilen / 15 Positionen
auf sieben Farbplatten**. Reproduktionsskript und kompakte Belege in
`verification-26.106`. Das ist ein **Praxis-Druckpaket**, keine unveränderte,
physisch zertifizierte Original-Replik. Historische 0.3-mm-Lily bleibt unverändert.

Die übrigen 48 vorhandenen Inventare laufen ebenfalls in echter Produktion;
61 Katalogeinträge sind dadurch nicht automatisch 61 fertige Sets. 13 Inventare
fehlen im vorhandenen Snapshot. Fortschritt und Quelllücken werden separat
festgehalten. Offene globale Profil-/Blocks-/Systemarbeiten werden nicht durch
diesen Slicer als erledigt erklärt. Keine physische Druck-/Passungs-/Montageprobe
hier durchgeführt. Der vollständige .105-GitHub-Lauf 48994227825 war **nicht grün**
(Host-Verträge); aus selektiven lokalen Prüfungen folgt keine volle CI-Freigabe.
