# Prüfdaten 26.62 – Stützanker und erfolglose Originaldiagnosen

Entwicklungsstand, kein installierbares Update, keine Druckfreigabe. Codecommit
`bf52b89d3d2a251c2ffd54d1a923c6e61ba92324`. Keine Drucker-Verbindung.

## Produktiv übernommener Umfang

`r2_bricks_support_hatch.py` prüft bei genau drei bekannten Anker-/Brückenfehlern
zuerst Stützwände unabhängig auf der vorherigen realen Stützschicht und/oder
zulässigen realen Modellbasis. Nur danach darf deren tatsächlich zuerst
extrudierter Beadsweep die Stützfüllung tragen; keine Höhenaufweitung des
Gleichschichtankers. Unverändert Wände vor Füllung emittiert. Wenn erforderlich,
begrenzte bestehende Winkel-/Endverlängerungssuche innerhalb derselben
Stützmaske. Reale Bahnen erneut geprüft, Änderungsbelege im Manifest. Nach einer
Quellfüllungsänderung werden alle Stützstarts gegen endgültige Modellbeads
erneut belegt. Keine Quelle, Abstände, Entnahmeanforderung, Budget- oder
Kleindetailschwelle verändert.

## Nachweise

- `run-tests.py.txt`, `test-results.json`, `test_release*.txt`: 17 Suiten,
  279 Tests, darunter 14 neue; echte Exitcodes, keine bloße Quelltextkompilierung.
- `shapely18-test*.txt`: Suiten 53/58/59/60/61/62 zusätzlich mit 1.8.5.post1.
- `original-regression-proof.py.txt`, `original-regression-proof.json`,
  `original-regression-run.txt`: zehn bereits in 26.61 zugelassene Exemplare
  1941/4733 erneut als G-Code erzeugt, gegen rohe Originaldreiecke geprüft.
  **Keine neuen Originalfreigaben**. Mittelpunkte sind weder lückenloser
  Beadsweep-/Volumennachweis noch physische Passungs-/Entnahmeabnahme.
- `original-source-comparison.json`: Quellen/Mengen/Segmentzahlen zum früheren
  Nachweis unverändert. Entwicklungs-G-Codes nur unter ignoriertem
  `releases/actual62/`, nicht als vermeintlich vollständiger Satz veröffentlicht.
- `complete-set-replay.py.txt`, `*-proof.json`, `set-summary.json`,
  `source-comparison.json`: vollständige Originalanforderungen und exakte
  Quellenbindung zum unveränderten 26.61-Stand. CSV-Snapshot, keine aktuelle
  Live-Inventarabnahme. Alle Positionen/Mengen angefordert, keine Teilsatzausgabe.
- `environment.json`, `ci62-code.json`, `SHA256.json`: Umgebung, Zeitpunktstatus
  der externen CI und Hashbindung der Belege. Ein laufender CI-Lauf ist nicht
  als bestanden gewertet.

## Verworfene/unübernommene Experimente

Alle diese Kandidaten blieben gesperrt; keine neue Originalzulassung:

- `probe62-support.txt`: 27262 in sechs orthogonalen Lagen mit Stützwandankern.
- `probe62-margin.txt`: versuchsweise 3-mm-Stützrand; **zurückgenommen**, regulär
  weiterhin höchstens eine Bahnbreite Rand und vollständige Platzprüfung.
- `probe62-fillfirst.txt`: unabhängig tragfähige Füllung vor Stützwand;
  **zurückgenommen**, keine geänderte Emissionsreihenfolge im Produktivcode.
- `probe62-lattice.txt`: Stützraster mit protokolliert gekürzten/ausgelassenen
  optionalen Stützbahnen; **zurückgenommen**, kein Raster-Trimmer integriert.
  Diese drei historischen Experimentlogs sind Ergebnisbelege, keine Behauptung,
  mit dem finalen Produktivcode dieselben alternativen Verfahren auszuführen.
- `tilt62-diagnostic.py.txt` / `.txt`: 18 starre zusätzliche Lagen von 27262,
  keine Skalierung/Verformung; weiterhin gesperrt.
- `junction62-diagnostic.py.txt` / `.txt`: isolierte Untersuchung kurzer/langer
  Quellrand-Anschlüsse <=0,01 mm mit Bewegungsliste und Normalenprüfung. Kein
  vollständiger neuer Reparaturnachweis, keine Originalzulassung und **nicht in
  den Planer integriert**. Die tatsächlichen gepinnten DAT-Dateien unverändert.
- `offset62-diagnostic.py.txt` / `.txt`: 32123b/42195; Offset lässt jeweils die
  ursprüngliche Lochkomponente verloren gehen. Mittelpunkte allein wären hier
  kein Nachweis erhaltener Loch-/Konturgeometrie; Schutzprüfung bleibt aktiv.

Explorative Skripte importieren Werkzeuge des Repositorys und erwarten die in
26.61 gepinnten lokalen Quellen; Ausführung vom Repositorywurzelverzeichnis.
`.py.txt` verhindert versehentliche Verwechslung mit aktiven Produktivmodulen.
