# Originalteile 32607 / 93061: weiterhin BLOCKED

Dies ist **keine fertige Druck-/Setfreigabe und kein neuer Release**.

Die vorhandenen offiziellen Quelldateien wurden gegen die bereits gespeicherten
Original-SHA256 geprüft. Beide echten Buildläufe verwenden AUTO/MODEL/MANUAL,
0,3-mm-Düse, dieselben Maschinenwerte wie der ursprüngliche Prüfbericht.
Beide Teile scheitern weiterhin; alle sechs Orientierungen sind abgelehnt.
Die komprimierten JSON-Dateien sind die tatsächlich erzeugten Fehlerberichte.

Produktionsänderung: freie Quellkonturen im lokalen Zellaufbau und in der
unabhängigen Quellenprüfung liefern jetzt begrenzte, koordinatenbezogene
Fehlerbelege. Höchstens 64 vorhandene Linienkomponenten werden geprüft und
acht mit höchstens vier Originalpunkten protokolliert. Es werden **keine**
Konturen gepuffert, entfernt oder ergänzt; alle bisherigen Ablehnungen bleiben
aktiv. Eine Stichprobe bezeichnet eine nicht vollständig enthaltene
Originalkomponente, nicht notwendigerweise deren ausschließlich äußeren Anteil.
Produzent und unabhängige Prüfung teilen nur den Fehlerformatter, keine
Geometrieentscheidung.

Reproduzierbare Negativfälle liegen als kleine gzip-Fixture mit vollständiger
Quellattribution unter testfixtures/bricks_source_trace_blockers.*. Die Operanden
enthalten die beim ursprünglichen Produktionsfehler vorhandene, bereits durch
die bisherigen Nahtzertifikate rekonstruierte Geometrie; sie sind kein Ersatz
für den vollständigen Import-/Gcode-Nachweis.

Tests: 412 Bricks-Tests, OK, ein bereits bedingter Skip; 63 aktuelle
Bricks-Tests zusätzlich unter Shapely 1.8, OK. Die drei neuen Testmethoden
prüfen beide realen Teile gegen Produzent und unabhängiges Quellenfeld,
Unverändertheit der Geometrie, begrenzte Diagnostik und endliche JSON-Zahlen.
Diese grünen **Negativtests** bedeuten ausdrücklich nicht druckbare Teile.

Isolierte Versuche (nicht in Produktion übernommen): vollständige bestehende
Schnittnahtkorrektur, kombinierte exakte interne Inzidenz und Nahtkorrektur,
sowie ausschließlich intern belegte übrige Endpunkte. Keiner dieser Ansätze
löst beide Teile; daher keine Freigabe und keine Toleranzlockerung.

Offen: quellgetreue Behandlung der überlappenden/offenen Primitive und ihrer
Ereignisschnitte mit unabhängigem Beleg; anschließend tatsächlicher kompletter
Gcode-Nachweis und vollständige versionierte ZIP. MASTER/A38/C39 und die
übrigen Botanicals bleiben unverändert offen. Keine physische Abnahme.
