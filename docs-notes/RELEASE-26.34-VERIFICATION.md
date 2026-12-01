# R2-2026-11-26.34 — Benutzerimporte und Roboterpersönlichkeit

Datum: 2026-11-30. Zwischenstand, **keine vollständige Endfreigabe**.

## Eingangsdateien und Integrationsumfang

Beide Benutzeranhänge liegen bytegetreu unter `imported-26.34/`, mit SHA256.
Keine Quelldaten/Alternativen entfernt. Die aktiven Fassungen sind davon
getrennt. Kommentare der anderen KI sind Hinweise, keine Verifikation.

### Bricks > Botanicals (plan)

- Eigene Unterkategorie neben dem bestehenden Katalog, Kit und Figuren.
  25 Pflanzen, Haltungen gerade/geneigt/hängend und Menge 1..12.
- Makro `GEN_BOTANICALS PLANT=rose POSTURE=gerade QTY=1`, LCD mit Doppelbestätigung.
  Ausgabe unter `Bricks/Botanicals/<einmaliger Lauf>/plan.json` und `assembly.pdf`.
- Live-Düse und Bettgrenzen vom Watcher; 6 mm Bettrand, konservative Hüllkreise
  statt zu kleiner Kreise um rechteckige Teile, Ursprung im JSON dokumentiert.
- Teilezählung über alle Platten, Abbruch bei nicht platzierbarem Teil statt
  stiller Auslassung. Echte PDFs, **keine PDF-Binärdaten als `.pdf.gcode`**.
- **Bewusst NICHT als fertiger Pflanzendruck freigegeben:** Der Anhang liefert
  Teilenummern, Hüllmaße, Stücklisten und Slicerwünsche, jedoch keine wirklichen
  Blatt-, Blüten-, Clip-, Kugel- oder Pfannengeometrien. Es gibt keine
  Ersatzklötze, keinen Druck-G-Code und keine automatische Dateiauswahl.
  Print-by-object-Kollisionsfreiheit und Finnenstützen sind nicht bewiesen.
  Diese Geometriearbeit bleibt ein echter offener Offlineauftrag.

### Gemeinsame Bricks-Passungsmaße

`r2_brick_fit.py` wird tatsächlich von `make_bricks()` und `make_brick_kit()`
verwendet, nicht nur als Information mitgeliefert:

- Raster 8 mm, Steinhöhe 9.6, Plattenhöhe 3.2, nominelle Noppenhöhe 1.7 mm;
  Höhen werden wie bisher auf ganze Drucklagen gerastert.
- Spiel `clamp(Düse*0.18, 0.06, 0.14)` mm; Noppen-OD `4.8 - Spiel/2`;
  Noppenwand Düse, empfohlene Körperwand 2*Düse. Bei D0.6 also Spiel .108,
  Noppen-OD4.746 und Körperwand1.2 mm.
- Dünne Hohlnoppen erhalten nur die tatsächlich passende Linienzahl. Zwei
  bedingungslose Ringe würden bei .6/.648 mm überlappen und überextrudieren.
- Pin-/Zahnrad-/Achsständerbohrungen Ziel4.85, Kreuzachsen Außenmaß4.8 mm,
  mit Kompensation der halben Extrusionsspurbreite an der Außenkontur.
- Bar3.18 bleibt im Katalog/Profil, bis wirkliche Stängel-/Clip-Geometrie
  vorhanden ist. Röhren-OD6.31/Wand.657 bleibt Bestandsmaß, weil der Anhang
  keine Röhrengeometrie definiert.
- **Keine Zusage „klemmt garantiert“:** Materialschrumpfung, Elefantenfuß,
  Linienbreite und Röhren/Noppen-Spiel brauchen reale Passungsproben.
  `fit_physically_verified` ist ausdrücklich false. Bestands-ZIPs bleiben
  als Vergleich erhalten; keine historischen Daten überschrieben.

### Tools > Blocks (STL model)

- `GEN_BLOCKS` verwendet die ausgewählte Datei, nicht stillschweigend die neueste.
  X/Y/Z unabhängig 1..8 mm in .1-mm-Schritten. Host-CLI ebenfalls vorhanden.
- Die Idee des zweiten Anhangs ist integriert, aber dessen direkter G-Code-
  Export **nicht** übernommen: relative Bewegungen indizierten fehlende Achsen;
  alte Hilfsbahnen wurden erst nach allen Modellschichten wieder unten angehängt.
  Feste Extrusionskonstante und fehlende Start-/Endlogik wären weitere Risiken.
- Tatsächlicher R2-Shadow-Parser für Modalzustand, E/G92, G90/G91 und Einheiten.
  Unbekannte Zustände/Befehle und Arcs werden abgewiesen, nicht geraten.
  Unretract in place erzeugt keine falschen Blöcke; Retractschuld berücksichtigt.
- Support/Skirt/Brim/Wipe/Tower anhand expliziter Feature-Tags ausgeschlossen.
  Fehlende/unbekannte Rollen führen zum Abbruch. Nur explizites `ALL=1` nimmt
  alles auf. Tags bleiben unbewiesene Hinweise, keine Geometrie-Garantie.
- Ausgabe `Blocks/<einmaliger Lauf>/blocks.stl` und `report.json`, **kein Druckjob**.
  Das ist Belegung durch gesampelte Extrusionspfade, kein exaktes CAD-Volumen.
  Kanten-/Eckkontakte können Meshreparatur benötigen. Im Slicer kontrollieren,
  neu slicen und Supports neu erzeugen. Alte Supportbahnen werden nie abgespielt.
- Pfadgrenzen, Symlink-Ausbrüche, Byte-/Zeilen-/Zellen-/Samplinglimits;
  Quelldatei nur lesend geöffnet und SHA256 im Bericht.

Beide Exportkanäle sind in NONCE_KEYS, Boot-Priming, Busy-Freeze und der
vorhandenen RAM-/Idle-Jobqueue integriert. Es erfolgt keine Druckauswahl.
LCD/Web-Export gemeinsam aktualisiert. Die neue Kategorie ist damit nutzbar,
die fehlenden organischen Formen jedoch nicht fälschlich als fertig verbucht.

## Ausdrucksstarke Host-Stimme

Der Benutzer bestätigte: Die .33-Hörprobe gefällt ihm sehr gut. Diese Klangfarbe
bleibt erhalten. Neu sind eigenständige Ereignisdialoge statt bloßer Neuvertonung
der MCU-Noten: **21 Namen/Stimmungen mit 33 Varianten**, bis ungefähr 4.5 s
(ohne optionalen Vorspann), etwa Frage, Freude, Pause, Wiederaufnahme, Trauer,
Erfolg, Start und fünf gelangweilte/auffordernde Leerlaufvarianten.

- 16-Bit-PCM, 22050 Hz mono, weich begrenzte Hüllkurven, Tonhöhenbögen,
  Vibrato und dezente FM/Obertöne. Ganze Antworten in einer WAV.
- Varianten zufällig auf dem Host ausgewählt; Wiedergabe bleibt synchron.
  Kurze UI-Bestätigungen bleiben kurz, kritische Warnungen sofort erkennbar.
- **Strikte Beeper-Trennung:** Hostpfade in M300 und _SOUND_LIB erzeugen
  keine SET_PIN/M300-Beep-Kette, auch bei fehlendem Hosthelper nicht. Der
  MCU-Pfad ist nur bei bewusst gewähltem `beep` aktiv. Eine vorhandene
  Beeper-Pindefinition bleibt erhalten, wird für Hosttöne aber nicht angesteuert.
- Bestehende Ruhe-beim-Drucken-Regeln bleiben. Die lange Sounddemo wird bei
  printing/paused abgewiesen. Keine angebliche MCU-Freiheit der gesamten
  Druckersteuerung: geprüft ist die Audio-Pinansteuerung, nicht jeder MCU-Status.
- `SET_IDLE_SOUNDS ENABLE=1`: **opt-in**, standardmäßig OFF. Erster Ruf nach
  mindestens 30 kalten Idle-Minuten; danach zufällige 30–90 Minuten. Der Timer
  prüft jede Minute, erzeugt aber nicht jede Minute einen Ton. Printing/paused,
  nicht echter Idle-Zustand, anderer _STATE-Modus, Heiztargets oder heiße
  Heizungen setzen die Idle-Sammlung zurück. Sound-OFF und Beeperauswahl sperren
  das Idle-Repertoire. `ENABLE=0` deaktiviert es. Keine gespeicherte Dauer-
  Idle-Annahme über einen Klipper-Neustart hinweg.
- `SET_SOUND_THEME ENABLE=1`: optionaler **eigener Weltraum-Vorspann**, keine
  Filmaufnahme und keine Behauptung des originalen Star-Wars-Themas. OFF als
  Voreinstellung. Er wird an den vorhandenen Startsound-Aufruf gebunden.
- Neue Hörprobe `AUDIO-26.34-repertoire.wav` (~31 s); acht Einzel-WAVs samt
  Zeitmarken unter `audio-26.34/`. Die Hörabnahme dieser neuen längeren
  Gespräche und der Live-Idlefunktion steht aus.

## Verifikation

Dauerhafte Belege unter `verification-26.34/`. Abgeschlossene Ergebnisse:

| Prüfung | Ergebnis |
|---|---|
| Neue Integrationssuite | **13/13**, inkl. 25 Pflanzen x 3 Haltungen und aller 33 Stimmvarianten |
| Audio-Regressionssuite .33 | **6/6** |
| Audio-Audit r286 / Quellen-Audit | **10/10** / alle Checks erfolgreich |
| Bricks-Öffnungen r288 | **6/6** |
| Bricks-Familien r289 | **12/12** |
| Makrotest am abschließenden Produktcode | **2078/2078**, Exit 0 |
| Generatorsweep r197 am abschließenden Produktcode | **480 Checks, 0 Fehler** |
| Release-Regressionssuiten .30/.31 | **5/5 und 11/11** |
| Goldenprüfung ohne Update | **23/23** (Releasekennung zuvor bewusst neu eingefroren) |
| Konfigurationsvalidator / Menüexport | **keine Fehler / synchron**, 2468 Sektionen |
| Dokumentationsgates r165/r265 streng | **sauber / keine Abweichung** |
| Alle PDF-Builder / Erstseitenstempel | **28/28 erfolgreich / 28/28 .34**, finale SHA256/Seitenbelege |

Die Bricks- und MANUAL-PDFs wurden nach den letzten Geometrie-/Textkorrekturen
zusätzlich neu gebaut. Beide Engines sind byte-identisch. Der neue r197-Nachlauf
benötigte eine korrekte erwartete Zahl von vier statt drei 110-MB-Aufrufstellen:
die neue gemeinsame Import-Queue hat bewusst ebenfalls eine 110-MB-RAM-Untergrenze.
Ein einzelner allumfassender neuer 120-Suiten-/Megatest-Lauf ist nicht behauptet.
Die Goldenfälle betreffen versionierte Range-/Metadaten-Ausgaben, sie ersetzen
nicht die separaten Geometrieprüfungen und schon gar keine physische Klemmprobe. Die erste komplette
Makroprüfung ergab 2073/2078: fünf Erwartungen waren durch die beauftragten
Erweiterungen veraltet (2 neue Nonces, neue Passungsmaße, 43 ausdrücklich
geplante neue Menüpfade und 2 neue Bestätigungszeilen). Die festen Erwartungen
wurden entsprechend aktualisiert, nicht die Prüfungen abgeschaltet.
Ein zweiter Lauf ergab 2076/2078: zusätzlich fielen die auf .1 mm gerundeten
EXCLUDE-Polygone beim neuen .108-mm-Spiel auf (jetzt auf .001 mm präzisiert)
und die alte Prüfung des exakten Quiet-Listenendes musste das neue r2_idle
berücksichtigen. Die historische Indexprüfung wurde auf die tatsächlichen
413 statt 407 Makros/Hooks aktualisiert (4 neue öffentliche Makros, Idle-State
und Idle-Hook). Beide bleiben im Prüfverlauf sichtbar.

Die neue Integrationssuite prüft alle 25 Pflanzen in allen drei Haltungen,
Teileerhaltung, nicht platzierbare Teile, PDF-Signatur, fehlende Druckjobs,
Passungsformeln und Hohlnoppenring, tatsächliche relative Achsen/E-Zustände,
STL-Validierung, Hilfsstrukturen, unbekannte Befehle/Arcs, Pfadgrenzen,
alle Stimmvarianten, Host-ohne-Beeper-Fallback, Idle-Sperrbedingungen und
Watcherkanäle. Neue Audiotests laufen auch in der bestehenden GitHub-CI.

## Offen / keine Endfreigabe

- Botanicals: echte organische Geometrien, Clips/Gelenke, druckbare Platten,
  wirkliche Finnenstützen und detailgetreue Montagebilder sind Offlinearbeit.
- Blocks: keine exakte CAD-Volumenrekonstruktion; geeignetes Slicing und
  Support-Neuberechnung bleiben erforderlich, unbekannte Dialekte werden
  bewusst nicht als druckfertig ausgegeben.
- Bricks: Röhrenbahnen sind Bestandsgeometrie, teils mit doppelten/eng
  benachbarten Ringpfaden. Quantitativer Materialpfad-/Röhrenaudit bleibt
  zusätzlicher Offlineumfang, kein als Hardwaretest versteckter Abschluss.
  Physische Klemm-/Maßproben; neue Stimme/Idle live hören und abnehmen.
- Die älteren offenen Punkte des 81er-Registers (u.a. Dateinamenschema,
  mindestens zwei Presets je Muster) bleiben unverändert offen.
- Kein Merge nach main, keine vollständige Offline- oder Hardwareabnahme.
