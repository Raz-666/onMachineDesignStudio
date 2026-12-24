# Nachlauf des 26.69-Standes – kein neues Release-/Checkpoint-ZIP

- `actual70-stem-proof.json`: echter separat erzeugter Original-30093-G-Code,
  Originalfarbe288 x1, anschließend alle 19384 ganzen Bauteilmittellinien gegen
  unabhängige Originalreferenz geprüft. Kein vollständiges neues Set, keine
  physische Druck-/Passungs-/Montageabnahme. `.3mm`-Kontrollprofil, nicht als
  unverändertes `.4mm`-Druckerprofil ausgeben.
- `6569161-1-blocked-original-inventory-proof.json`: neuer vollständiger Orchid-
  Versuch mit allen 15 Originalpositionen / 39 Exemplaren. Jetzt 3 statt 4
  Sperren: 24866,32607,93061. Keine Teil-G-Code-Ausgabe dieses Gesamtauftrags.
- `original-failed-overlay/`: die tatsächlichen ursprünglichen Operanden der
  zu großen nativen Union. `replay-disjoint-pair.py` lässt sich direkt vom
  aktuellen Checkout starten. Vergleicht exakte Punktmenge und unveränderte
  WKB jedes Einzelpolygons, nicht gerundete Flächen-/Abstandswerte.
- `disjoint70-actual-replay.json`: separater Replay-Beleg und unabhängige
  tatsächliche 30093-Bahnprüfung. Quellen-/Lizenz-/Autorenhinweise sind in
  `actual70-stem-proof.json` enthalten.
- `initial-ci-reproduction/`: kompletter Host-CI-Schritt lokal nachgestellt,
  einschließlich dokumentiertem Review-Packer-Erstfehler. Kein grün umgedeuteter
  Erstlauf. Die drei neuen Review-Packer-Tests stehen separat im Nachlauf.
- `final-post/`: alle 26 betroffenen Nachlaufsuiten erfolgreich, darunter
  Referenz-/Quelltreue, Stützen, Budgets, Review-Packer und Dokumentationsprüfer.
  361 unittest-Fälle; 13 neue Disjunktheitsfälle zusätzlich mit Shapely1.8.

Die anderen hier gesicherten Entwicklungsskripte verwenden absichtlich die
ursprünglichen lokalen Laufpfade unter `releases/` und die gepinnten Original-
quellen unter `.cache/`. Sie sind kein angeblich quellunabhängiger Komplettbau.
Die 30093-Einzel-Druckdatei wird nicht als vollständiges Orchid-Set verteilt.
Das zuvor gelieferte vollständige Micro-Peace-Lily-Druckpaket bleibt unverändert.

Die .69-Archive bleiben an den Quell-Freeze bce9a47 gebunden; sie enthalten die
späteren Korrekturen nicht. Ein späterer main-Neubau darf NICHT als bytegleich
zu diesem historischen Archiv bezeichnet werden. Aktuelle CI separat ansehen;
kein Merge aus einem roten oder noch laufenden Nachlauf behauptet.
