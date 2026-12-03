# Verifikation 26.61 – zehn zusätzliche Originale, kein vollständiger Satz

## Tatsächlich erzeugte Original-G-Codes

`original-new-proof.py.txt` liest die bereits eingefrorenen Originalinventare
26.60 und erzeugt genau die zwei neu zugelassenen Positionen:

- 40646-1: **1941 × 8**, Farbe 71, Hellgrau;
- 40460-1: **4733 × 2**, Farbe 27, Lime.

Kein Katalogersatzkörper, keine Live-Inventarabfrage, keine automatische
Druckauswahl oder Druckerkommunikation. Die gepinnten offiziellen und drei
Unofficial-Dateien für 1941 bleiben unverändert; alle geladenen Quellhashes
werden gegen die bisherigen Belege verglichen.

Rückprüfung der echten G-Code-Extrusionen mit inverser Manifest-Transformation
gegen **rohe Originaldreieckschnitte** (ohne Produktions-Section-/Nahtreparatur):
10 Objekte, **47.568 Quellsegmente**, **39.270 Stützsegmente**, null getestete
Quellmittelpunkte außerhalb positiven Windings / 0,002 mm Rohkantenabstands.
G-Code-Hashes, Original-IDs, Mengen, Farben und tatsächlich verwendete Pfade
sind im Beleg gebunden. Stützsegmente werden gezählt, nicht als Quellmaterial
geprüft. Das ist **kein durchgehender Volumen-/Festigkeits- oder Hardwarebeweis**.
Die Druckdateien bleiben im ignorierten `releases/actual61/`, nicht im ZIP
und nicht als vollständiger Setauftrag freigegeben.

## Reale Reihenfolge statt gegenseitiger Scheinunterstützung

Quellwände müssen zuerst ohne Füllung auf vorheriger Quelle/echtem Stützkopf
bestehen. Erst deren reale, bereits gedruckte Beadfläche darf Füllungen ankern.
Diese aktuelle Wandfläche bekommt **keinen** 45°-/Schichthöhen-Puffer.
Gerade Zwei-Anker-Spannen und 15-mm-Limit gelten weiterhin. Der Emitter druckt
Wände vor Füllung, auch bei manueller Farbseparation.

Nur Enden ohne bisherigen Anker werden innerhalb ihrer **eigenen** eindeutigen
inset-Quellkomponente zur Wand verlängert (höchstens zwei Bahnbreiten). Kein
Loch überbrückt, kein alter Pfadanteil gelöscht, keine Richtung umgedreht,
kein Bogen vereinfacht. Selbst die vollständige Rundkappen-Beadfläche muss in
der Quellkontur innerhalb der bestehenden numerischen Toleranz bleiben.

Nach übernommenen Fülländerungen werden wie in 26.60 alle Stützbasen und ggf.
der ganze Entnahmekorridor gegen die endgültigen Quell-Beads neu geprüft.
Ein leerer Kopf kann nach erfolgreicher Endprüfung nicht zugleich als
notwendiger Kopf behauptet werden: `on_support=false`, wenn kein echter Kopf
vorliegt; `support.used` richtet sich nach tatsächlichen Stützbewegungen.
Leere/freie Wände werden dadurch nicht tragfähig.

## Belege

- `test-results.json`, `test_release*.txt`, `run-tests.py.txt`: 16 Suiten,
  265 bestandene Tests, darunter 14 neue Gegenproben.
- `shapely18-test*.txt`: Suiten 53/58/59/60/61 zusätzlich unter Shapely 1.8.5.post1.
- `complete-set-replay.py.txt`, `*-proof.json`, `set-summary.json`: endgültiger
  atomarer Auftrag aller eingefrorenen Setpositionen/Mengen/Farben.
- `original-source-comparison.json`, `source-comparison.json`: Quell- und
  G-Code-Hashbindung; keine Original-DATs oder Caches paketiert.
- `environment.json`, `SHA256.json`: Testumgebung und sämtliche Beleghashes.
- `build-checkpoint.py.txt`: kumulatives NICHT installierbares Quell-ZIP,
  CRC und jeden enthaltenen Quellhash separat prüfen.

Weitere Ansatzpunkte bleiben offen: insbesondere die 27262-Fehler innerhalb
der Stützbahnen selbst; diese sind nicht durch eine Quellfüllungs-Korrektur
freigegeben. Ebenso keine Behauptung, offene Originalflächen oder zu dünne
Originaldetails mit Wandankern gelöst zu haben.
