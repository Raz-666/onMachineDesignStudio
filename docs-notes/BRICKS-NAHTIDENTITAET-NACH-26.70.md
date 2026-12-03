# Nach .70: jedes tatsächlich veränderte Mesh-Koordinate belegen

## Konkreter Fehler und eng begrenzte Korrektur

Die 3D-Nahtreparatur berechnete für jede eindeutig gepaarte Originalkanten-
Vertexgruppe einen gemeinsamen Zielpunkt. Bewegungen bis 1e-12 mm wurden
aber nicht in `vertex_corrections` aufgenommen. Ein Dreieck mit einem anderen,
größer verschobenen Vertex erhielt auch diesen unprotokollierten Zielpunkt;
ein benachbartes Dreieck ohne größeren Move blieb unverändert. So konnte ein
Originalpunkt zwei tatsächliche Zielkoordinaten erhalten. Die unabhängige
Originalreferenz rekonstruierte nur die protokollierten Punkte, nicht exakt
den produktiv geschnittenen Mesh.

**Korrektur:** jede tatsächlich positive Verschiebung protokollieren, auch
reine Rundung. Der unabhängige Audit verlangt dieselbe Vollständigkeit und
berechnet Gegenkanten-/Gruppen-/Zielpunktnachweise weiterhin eigenständig.
Kein Aufruf des Produktions-Reparierers durch den Audit. Die Anwendung bleibt
an die schon vorhandene gegenseitig eindeutige Paarung entgegengesetzter
Original-Randkanten gebunden. Keine zusätzliche Vertex-Nächste-Nachbar-Suche,
kein fehlendes Dreieck, keine neue Kontur-Schließerlaubnis oder Toleranz.

Die vorhandenen 4096-Korrekturen-/2m-Arbeitsgrenzen bleiben unverändert;
auch die sehr kleinen Bewegungen zählen jetzt zum Nachweisbudget. Weiterhin
0,01-mm-Gap/Punktgrenze; einzig53451 behält seine genehmigte0,013/0,0065mm-
Ausnahme. Weder Originaldateien noch Dreiecksanzahl/-reihenfolge verändert.

## Reproduzierbare Ergebnisse

Neue Tests `test_release72_bricks_mesh_identity.py`: **8/8 aktuell und8/8
mit Shapely1.8**. Vor Korrektur6/8 FAIL; Erstlog erhalten. Prüfen komplette
Koordinatenabbildung, einen dritten Nur-Kleinmove-Nachbarn, Rundungs-only-
Paare, unabhängige exakte numerische Rekonstruktion, fehlende/gefälschte Kleinstmoves,
unveränderte Grenzen, Budget und Abbruch. Neue Suite in CI aufgenommen.

Finaler gezielter Nachlauf **28 Prüfprogramme /395 unittest-Testfälle PASS**.
Nicht als erneuter vollständiger globaler System-/Hardwaretest bezeichnet.

Originalmesh-Vergleich gegen den unveränderten .70-Archivcommit dd83f1e:

| Original | .70 Producer/Referenz ungleiche Dreiecksvertices | .70 veränderte, nicht protokollierte Originalvertices | Neu ungleich/unprotokolliert |
|---|---:|---:|---:|
|32607|0|0|0/0|
|93061|28|14|0/0|
|24866|0|0|0/0|
|30093|21|10|0/0|
|53451|0|0|0/0|

Größte frühere Producer-/Referenzabweichung93061:
8,881784197001252e-16mm;30093:4,440892098500626e-16mm.
Kein pauschaler Abstandstest ersetzt jetzt die Koordinatenidentität.
Die maximale Originalpunktbewegung pro Teil bleibt unverändert. Die neue
vollständige Protokollierung kann zusätzliche Kleinstbewegungen korrekt auf
alle Vorkommen desselben Originalpunkts anwenden.

## Orchid bleibt gesperrt – keine falsche Erfolgsmeldung

Die isolierte Probe mit konsistenter Protokollierung lässt die bisherigen
Quellzellen-Sperren32607 und93061 **nicht** verschwinden. Das ist ein echter
Belegtreue-Fix, kein fertiges neues Set. Bei32607 liegen Schnittenden aus
verschiedenen, nur annähernd deckungsgleichen Originalkanten rund2e-11mm
auseinander. Bei93061 existieren freie Ereignisspuren im Bereich3e-5mm.
Das sind Diagnosen an dokumentierten Schnittebenen, keine Erlaubnis, die
Kontur-Endengrenze zu erhöhen, Spuren zu löschen oder Flächen zu erfinden.
Ein versuchter exakt endpunktgebundener Gegenkanten-Kettennachweis fand für
beide Teile keine eindeutige zulässige Kette und wurde NICHT eingebaut.

Reale Produktions-/vollständige Inventarnachläufe und neue versionierte
Softwareverpackung folgen separat; laufende Aufträge werden nicht als PASS
bezeichnet. Die ausgelieferte vollständige Lily bleibt an physisch montierte
0,3-mm-Düse gebunden. Keine physische Druck-/Passungs-/Montageabnahme und
keine globale Botanicals-Freigabe.

Belege: `verification-26.70-mesh/`, inklusive Erstfehlern, getrenntem
Original-Replay und protokollierten Schnittkanten. Textlogs haben ausschließlich
normalisierte Zeilenend-Leerzeichen. Replay-Skripte mit `releases/`-Pfaden
setzen die lokal gespeicherten gepinnten LDraw-Quellen/Diagnosemeshes voraus;
kein automatischer Netzdownload. Das Hashmanifest umfasst die Belege außer
sich selbst. Die .70-CI am Archivcommit dd83f1e war erfolgreich; neue Commits
brauchen ihre eigene CI.
