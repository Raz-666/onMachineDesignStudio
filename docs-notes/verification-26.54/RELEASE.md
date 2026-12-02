# 26.54 – überprüfter Zwischenstand, Gesamtauftrag ausdrücklich offen

Änderungen/Grenzen: [Originalprüfung](../BRICKS-ORIGINALPRUEFUNG-26.54.md).
Kein Hardwaretest, keine Installation, kein Druckstart. Kein externer Slicer
als Ersatz für die verlangte direkte G-Code-Erzeugung.

## Echte Daten und echte Ausgabe

`current-original-proof.json`: aktuelle gepinnte 3039/3068bp04/3068bp05 je
zweimal durch echten `build`-Auftragsbauer, ein Druckbett, sechs EXCLUDE_OBJECT-
Instanzen. Unabhängiger G-Code-Parser: 19234 extrudierte Segmente, davon 244
RGB_FAC80A und 116 RGB_1E5AA8; inverse starre Transformation der farbigen
Mittelpunkte in Quellkoordinaten, keiner außerhalb seiner tatsächlichen
festen Farbflächen. Das ist weder ein Originalsatz noch offizielle Grundfarben-
Verfügbarkeits-/Montageprüfung. Physische Pixelgenauigkeit ausdrücklich false.
Aktuelle Reproduktionsdatei als `original-proof.py.txt`, zum Ausführen aus
Repositorywurzel kopieren; Originalbibliothek siehe unten.

Drei `*-proof.json`: **vollständige** reale Inventarlisten, nicht nur passende
Teile ausgewählt. 40646-1: 16 Positionen/216 Stück, davon 12 Positionen gesperrt;
40461-1: 19/111, alle gesperrt; 40460-1: 21/120, alle gesperrt. Alle 56 Positionen
geprüft, **keine** Teilsatz-G-Code-Veröffentlichung. Mengen, Quelle, genaue
Ursache je getesteter Lage und Hashes in den Berichten. BLOCKED ist ein
nachgewiesener Implementierungs-/Zuordnungsfehler bzw. eine Profilgrenze,
**keine** bestandene Komplettsatzabnahme.

`catalogue-inventory-audit.json`: höchste Inventarversion je Referenz-ID,
Nicht-Spares, 37/46 IDs vorhanden, 2470 Positionen/19448 Stück. Alle acht lokalen
CSV-Dateien gegen GitHub-Gitblob-SHA der angegebenen Revision geprüft; zusätzlich
SHA256. Fehlende neun IDs sind nur im Spiegel unbelegt, nicht offiziell fehlend.
Keine Live-Rebrickable-Abnahme, keine geratenen Teile-Aliase. Quellen werden
nicht mit dem Update ausgeliefert.

## Reproduktion ohne Drucker

Python 3.10+, Jinja2, Pillow, Shapely 1.8–2.x für Tests/Generator; für PDF-Bau
zusätzlich ReportLab und pypdf. Kein Laufzeit-Installer.

1. CSVs aus `Zeka3535/LEGO-Part-Catalog` Revision
   `5a2a3610276326d8e140764b339048a2f3ed5f59`, Verzeichnis `Data` laden:
   `inventories.csv`, `colors.csv`, die sechs
   `inventory_parts_split/inventory_parts_part_001.csv` bis `_006.csv`.
   Im folgenden Beispiel umbenennen nach `parts001.csv` bis `parts006.csv` in
   `.cache/inventory54/`. Hashes mit `catalogue-inventory-audit.json` vergleichen.
2. `https://codeload.github.com/kulits/ldraw-parts/tar.gz/7445329b39b9f28d23e0b4ee8121e9faddddc8fb`
   laden, SHA256 im Audit vergleichen. Nur sichere reguläre Dateien unter dem
   enthaltenen `ldraw/` extrahieren, keine Links/Pfadüberschreitungen zulassen.
   Bibliothekswurzel `.cache/ldraw-current54/` enthält `parts/`, `p/`,
   `LDConfig.ldr`. Keine Änderungen an Originaldateien.
3. Aus der Repositorywurzel, neues Zielverzeichnis verwenden:

```sh
python3 tools/verify_bricks_sets.py \
  --inventories .cache/inventory54/inventories.csv \
  --colors .cache/inventory54/colors.csv \
  --inventory-parts .cache/inventory54/parts00{1,2,3,4,5,6}.csv \
  --library .cache/ldraw-current54 \
  --library-revision 7445329b39b9f28d23e0b4ee8121e9faddddc8fb \
  --sets 40646-1 40461-1 40460-1 --output .cache/bricks-proof-new
```

Erwartet **Exit 2**, drei BLOCKED-Berichte. Bei anderer Bibliothek können sich
Ursachen ändern; Quellen-/Inputhashes und Revision nie weglassen. Das angegebene
Revisionslabel wird dokumentiert, nicht als alleiniger Echtheitsnachweis
behandelt; konkrete geladene Dateihashes stehen im Nachweis.

## Regression

**61/61 aktive CI-Python-Kommandos lokal Exit 0**, zusätzliche Review-Batterie
PASS. Die sechs direkten Bricks-Suiten nach abschließender strikter Quellprüfung
erneut erfolgreich: 21/14/13/21/25/22 Tests (.49 bis .54). Neue 22 Tests auch mit
Shapely 1.8.5.post1 PASS. Makros 2078/2078, Integrationssweep 481/481,
Megatest 224 Durchläufe / 237 Dateien / 0 FAIL. 28/28 PDF-Builder und alle
Versions-/Lesbarkeitsprüfungen erfolgreich. Configvalidator und ZIP-Vorgates
PASS; `bash -n setup.sh` und `update.sh` erfolgreich. 53 ältere ZIPs und 11 WAVs
bytegleich erhalten. Die abschließende Quellprüfung sperrt auch reine
Nullflächen ohne Material und gegenläufige Nullkanten in leeren Hohlräumen;
nur tatsächlich im belegten Material liegende Nullkanten dürfen entfallen.


`test-results.json`: alle lokal ausgeführten aktiven CI-Python-Kommandos, jeweils
mit Returncode und getrenntem Log. `review-final.txt`: zusätzliche volle
Review-Batterie. `pdf-builders.json` und `pdf-inspection.json`: aktuelle
PDF-Handbücher und Versions-/Lesbarkeitsprüfung. `golden-before.txt` und
`golden-after.txt`: 23/23 vor und nach absichtlichem Release-Stempel-Re-Freeze;
Legacy-Engine ansonsten unverändert. Shapely-1.8-Log separat. Testkörper sind
als synthetische Testreferenzen gekennzeichnet, keine Botanicals-Ersatzteile.

Die noch fehlenden allgemeinen Supports/Startauflagen, Quellgeometrie-/Detail-
fälle und kompletten originalgetreuen Botanicals bleiben im Backlog. Die Zahl
bestandener Regressionstests ändert daran nichts.

Protokolle nur von nachgestellten Leerzeichen und überzähligen Leerzeilen am
Dateiende bereinigt; Testergebnisse und Fehlermeldungen unverändert.
