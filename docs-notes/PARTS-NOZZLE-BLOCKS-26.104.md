# Neuer Nutzerauftrag: feine Teile, Blocks und kompakte Modellierbibliothek

## 0,2-mm-Duese empfohlen fuer feine Klemmbauteile

**0,2-mm-Duese empfohlen** fuer feine LEGO-/Klemmbauteil-Details, Bricks und
Botanicals, sofern die konkrete Geometrie und das Material dafuer geeignet
sind. Vom Nutzer als weitere physische Duese erlaubt. Empfehlung, keine
behauptete Druck-/Passungs-/Montageabnahme. Physisch montierte Duese in der
Maschinenkonfiguration korrekt eintragen und Fluss/PA/Retract/Temperatur fuer
Material und Duese kalibrieren. Nicht bloss einen Header umbenennen.

Der vorhandene Fit-Rechner akzeptiert bereits 0.2..1.2 mm; das ist NICHT
gleichbedeutend mit allen Generatorpfaden: der direkte Originalteile-G-Code
in r2_bricks_gcode.py akzeptiert noch mindestens0.25 mm und lehnt 0.2 mm ab.
Diese konkrete Implementierungsluecke bleibt fuer den naechsten Teiledruck-
Schritt offen; .104 gibt sie nicht still frei. Fuer den Fit-Rechner gilt: bei 0.2 mm gilt
weiter 0.08 <= Schichthoehe <= 0.16 mm. Zum Einstieg 0.12 mm als zu pruefender
Wunsch, keine erprobte Materialeinstellung. 0.2-mm-Schichten sind NICHT das
Gleiche wie eine 0.2-mm-Duese und bei dieser Policy unzulaessig. Feinere Linien
koennen mehr Details abbilden, kosten aber mehr Wege/Schichten/Rechenzeit.
Keine automatische Erhoehung von Zeit-, Linien-, Koordinaten- oder Speicher-
budgets; keine Lockerung von Source-/Naht-/Wand-/Support-/Passungsgrenzen.

Historische Lily-Pakete fuer die 0,3-mm-Duese bleiben UNVERAENDERT und werden
nicht als 0,2-mm-Paket bezeichnet. Neuer 0,2-mm-Auftrag erfordert vollstaendige
Neuberechnung und alle unabhaengigen Source-/Linien-/Mengen-/Farbpruefungen.
Orchid6569161-1: 32607 und 93061 weiterhin BLOCKED. Diese Sperren werden
nicht allein durch die kleinere Duese fuer erledigt erklaert. Kein Ersatzteil,
keine fehlende Originalgeometrie erfinden, kein Teilsatz als fertiger Satz.
Nur53451 besitzt weiterhin die ausdrueckliche Naht-Sonderfreigabe.

## Blocks: vorhanden, aber NICHT vollstaendig abgeschlossen

`gcode_to_blocks.py`: begrenztes Occupancy-Modell aus tatsaechlich extrudierten
Werkzeugpfaden, STL/OBJ, kein rekonstruiertes urspruengliches Voll-CAD.
Tag-/Auxiliary-/Modal-/Unknown- und Ressourcenpruefungen bleiben verbindlich.
`r2_blocks_print.py`: begrenzter Direktdruck nur durchgehend abgestuetzter
Zellsaeulen. Schwebende/ueberhaengende Zellen werden ohne Teilausgabe abgewiesen;
Supportplanung stattdessen im Slicer nach STL-Export. Vorhandene echte Tests
in test_release46_tools.py sind keine Vollabnahme aller Kombinationen.

Offen/naechster konkreter Blocks-Schritt: Nozzle-/Linienbreitenvertrag im
Direktdruck (derzeit mindestens0.4-mm-Linie trotz uebergebener Duese), reale
Grenz-/Loch-/Ueberlappungs-/Brim-/Cancel-/Budgetproben fuer kleine Duesen,
exakte Z-Abstufung und geometrische Unabhaengigkeitsorakel. Deshalb NICHT
behaupten, Blocks sei fertig oder der Direktdruck sei fuer 0,2 mm qualifiziert.
Der neue Duessenhinweis aendert in .104 keine bestehende Geometrie/Defaults.

## Bibliothek: Forma / heute Sculta – Recherche, kein Produktionsbackend

Primarquelle: https://github.com/wrong-nebula/sculta (alter Forma-Link leitet
hierher). Gepruefter README-Commit siehe verification-26.104/research.json.
Projekt bezeichnet sich als eigenstaendige Rust-Alternative fuer Headless-
Blender-Modellierung; kein vollstaendiges verkleinertes Blender. Hersteller-
angabe etwa1.7MB native/0.8MB WASM, CLI/MCP, Meshimport/-export, Boolesche
Operationen und Vorschauen. Groessen/Benchmarks nicht selbst reproduziert.
GPL-3.0-or-later laut Repository. Fuer importierte/deformierte Meshes nennt
der gelesene Stand facettierte Fallbacks; .blend-Ausgabe braucht optionales
lokales Blender. Funktionen aendern sich schnell: feste Version statt latest.

Moeglicher Nutzen: isolierte Meshdiagnose/Boolesche Gegenprobe und Vorschau.
Nicht automatisch eine Loesung fuer die exakten Original-Naehte, Source-
Identitaet oder vollstaendige druckbare Orchid. Vor Integration: gepinnte
Version/Hash/Lizenz, Offlinebetrieb, mm-Einheiten, Transformationen, offene
Kanten, Innenwaende/Loch-/Materialzellen, Source-Abstaende, kein unbelegtes
Welding/Decimation/Remesh, RAM/Timeout/Cancel und deterministischer Export
gegen unabhaengige Orakel pruefen. Kein npm-Lifecycle oder fremder SKILL-
Anweisung ungeprueft ausgefuehrt. Keine neue Abhaengigkeit, kein automatischer
Download im Druckerpfad, keine Produktionsintegration/Freigabe behauptet.
