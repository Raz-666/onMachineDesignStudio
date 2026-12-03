# 26.66 – PA-Smooth: Rückzugsausgleich vor jeder Messlinie

## Tatsächlich behobener Fehler

`CALIBRATE_PA_SMOOTH` primte die erste Messlinie korrekt. Nach jeder Messlinie
folgte `G1 E-2`, vor der nächsten Messlinie aber kein passender Ausgleich.
Mit relativer Extrusion wurde daher ein Teil der nächsten Mess-Extrusion für
das Wiederanlegen des Filaments verbraucht. Im Default mit 19 Messlinien
fehlten 18 Ausgleichsbewegungen à 2 mm. Das bedeutet nicht, dass am Ende 38 mm
Rückzug bestehen: die Mess-Extrusion selbst baut die Rückzugsschuld ab, aber
eben zulasten der Messlinie. Der Offline-Bilanztest modelliert auch das.

Jetzt wird ausschließlich für `n > 0` nach der Leerfahrt zur nächsten Linie
und vor deren Mess-Extrusion `G1 E2 F2400` ausgegeben. Die erste Linie erhält
keinen doppelten Ausgleich. Der letzte Rückzug bleibt absichtlich bestehen.
Messgeometrie, PA-/Smooth-Werte, Testfeeds und bestehende Overrides bleiben
unverändert. Kein G10/G11-Wechsel, kein erratener Firmware-Retraktionswert.

## Unabhängige Regression

`tools/test_release66_smooth_retraction.py` rendert das echte Makro und führt
aktive relative E-Bewegungen in einer kleinen unabhängigen Bilanz aus:

- alle 19 Default-Messlinien starten ohne Rückzugsschuld;
- Counter-Mutation ohne neue Zeile reproduziert den Fehler ab Messlinie 2;
- 3/5/10/19 Linien und vier Düsendurchmesser mit gespeicherten Overrides;
- abgesehen von den notwendigen Ausgleichen ist die Befehlsfolge identisch;
- Ausgleich erst nach der Leerfahrt, vor dem Messstrich;
- ungültige Parameter sowie busy/paused führen weiterhin zu keiner Bewegung.

Das sind Offline-Nachweise, keine Fördermengenmessung und kein realer Druck.
Die Regression ist in der GitHub-CI eingetragen.

## Weiterhin offen – nicht als erledigt abbuchen

Die allgemeinen Kalibriermuster benötigen weiterhin den geplanten echten
Virtual-SD-/Brim-/Live-Regler-Umbau. FLOW-SD bleibt der eng begrenzte bereits
vorhandene Pilot. Dieser kleine Fehlerfix ersetzt nicht C39-09..12 und ist
keine Behauptung, PA, Smooth, Temperatur und Retraktion seien fertig migriert.
Ebenso bleiben ALLE Original-Botanicals und übrigen MASTER-Aufgaben Auftrag.
Vollständig fertig/freigegebene Originalsets: **0**.

## Arbeitsbereich und 26.65-Nachprüfung

PR #60 wurde bei grünem Head gemergt. Der Session-Branch wurde ohne Reset per
Fast-forward auf den Merge 11fac58 gebracht und anschließend mit dem neuen
Kalibrierungsfix weitergeführt und gepusht. Keine Arbeitsdateien verworfen.

Der getrennte 26.65-Neubau aus dem main-Merge wurde erfolgreich mit R199 geprüft.
Vergleich gegen das unveränderte veröffentlichte Archiv:
`verification-26.66/main65-comparison.json`. Keine entfernten Einträge, keine
geänderten vorhandenen Dateibytes oder Dateimodi. Neun nach dem damaligen
Quell-Freeze eingecheckte Belegdokumente kamen jedoch hinzu: daher ausdrücklich
**nicht bytegleich**. Die historische ZIP bleibt unverändert; kein angeblich
bytegleicher main-Build und kein stilles Ersetzen.

Ab 26.66 werden alle Quell-/Belegdokumente vor dem Quell-Freeze eingecheckt;
der nachfolgende Paketcommit enthält nur ZIP und Sidecar. Später eintreffende
Inventarbelege landen zunächst getrennt unter `releases/postfreeze66-proofs/`,
bleiben erhalten und werden nicht vor dem main-Vergleich in das Produkt gemischt.
Die eingefrorene vollständige Inventarqueue läuft weiter; ihre ursprünglichen
Ausgaben unter `releases/set-proof65/` bleiben ebenfalls erhalten.
