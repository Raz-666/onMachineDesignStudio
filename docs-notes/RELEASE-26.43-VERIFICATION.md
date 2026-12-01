# R2-2026-11-26.43 – ausführbarer FLOW-SD-Pilot

## Umfang und ausdrücklich offene Grenzen

Erstmals eine echte ausführbare FLOW-Datei aus derselben globalen Queue, nicht
nur ein weiteres Planpaket: eingefrorener Schema-2-Request, atomare gemeinsame
Versionierung, eingebettetes Manifest/Bodyhash, expliziter LCD-Start (2x),
kooperative Heizpause, frisches volles Mesh, einzelne bewachte Bewegungszeilen,
Original-Messkontur, Kontaktbrim, L1 50%, echte SD-/Layerstatistik und eigene
Pause/Weiter/Z/Fan/Cancel-/Cleanup-Pfade. Die .42-Vorprüfung bleibt separat,
das alte FLOW_TEST-Konsolenmakro und die übrigen ausgefeilten Muster erhalten.

Voller Bedien-/Sicherheitsvertrag und nötiger Fehlerhook: `FLOW-SD-26.43.md`.
Die Steuerung liegt **im Hauptmenü FLOW SD Steuerung**, NICHT unter dem beim
Druck gesperrten Maintenance-Zweig. Alle Vorfahren bleiben auch bei Heizpause,
Druckpause und Homing sichtbar; dafür gibt es einen eigenen Regressionstest.
Maintenance selbst bleibt aus Sicherheitsgründen während des Drucks gesperrt.

**Keine pauschale C39-09..13-Abnahme:** Homing/Mesh sind native synchrone
Befehle, Abbruch dort erst an Befehlsgrenzen. Geregeltes Unterbrechen mitten im
Probe-/Homingbefehl bleibt gesonderte Firmware-/Messablaufarbeit, nicht durch
Offline-Flags gelöst. Bereits an die MCU übergebene Bewegung wird nicht
rückwirkend gelöscht. Stationäre Pause ohne Parken hat ein Ooze-Risiko.
Zielgerät-/Haftungs-/Temperatur-/Probe-/MCU-Nachlaufabnahme fehlt. Weitere Muster,
Material-/Hardwarevererbung und Resultatgültigkeit sowie alle Analyse-/REGISTER-/
Botanicals-/RC-/Audio-Aufträge bleiben ausdrücklich offen. Kein Druckerzugriff.

## Workspace und unveränderte Altbestände

- Sauberer Start auf dem .42-Main-Merge `24215678b86ca2af0e2433f01ad21f23c269256d`.
  Derselbe Sessionbranch, kein Reset/Branchwechsel/Forcepush/Stash-Pop.
- Alle **42** bisherigen nummerierten ZIPs gegen Git-Bytes verglichen und
  gehasht (`verification-26.43/old-archives-preserved.json`). Alte Recovery-
  Sicherung und Stash erhalten. Elf Audio-WAVs unverändert, eigener Hashbeleg.
- .41-`plan`/`bounds`/`freeze`-Algorithmen unverändert; historisches FLOW_TEST
  bleibt exakt zur eingefrorenen Fixture identisch (unveränderte .41-Tests).
- .42-Numeric-only-Parser, Kommentare-only-Vorschau, Queue-/ACK-/Handshake-/
  Boot-Replay-Vertrag weiter unverändert getestet. Atomare Publikation zu einer
  gemeinsamen Funktion extrahiert; neue und alte Ausgaben überschreiben nie.
- Beide Engines byte-identisch. Neuer Skip greift VOR optionaler Retract-
  Umschreibung, Metadaten und Worker-Moverate-Patches; nur neue FLOW-SD-Dateien.
  Fremde Altgeneratoren werden nicht auf den neuen Ablauf umgedeutet.

## Ausgeführte gezielte Nachweise

`tools/test_release43_flow_sd.py` enthält **19 Testmethoden**, zusätzlich zu
allen 29 .42-Queue- und 16 .41-Geometriemethoden. Wichtigste Testketten:

- Wirkliche Produzentvorlage -> originaler gepinnter G-Code-Parser -> gespeicherter
  Request -> Queuecallback -> zurückgelesene tatsächliche ausführbare Datei.
  Schema, Quell-/Hardwarewerte, FIFO-Aufruf/RAM60, Ready ohne Auswahl/Autostart,
  kein Replay des konsumierten Requests beim Neustart.
- Fehlende neue Firmwarehelfer koennen keinen rohen G28-/Mesh-/Heiz-/G1-
  Befehl im Dateistream freigeben: alle Bewegungs-/Heizpfade liegen hinter
  eigenen aktiven Auftragguards. Orakel prueft auch Klippers nicht-fatalen
  Unknown-command-Fall, statt blind auf einen fatalen Fehler zu vertrauen.
- Tatsächliche gepinnte `VirtualSD`-Dateiöffnung und `work_handler`, native
  `PauseResume`-Methoden, wirklicher Parser und rekursiv gerenderte ausgelieferte
  Makros. Echte Threads/Mutex statt nachgebauter SD-Pause-/Cancel-Logik.
  Geräte/Timer-/Uhrplanung/Status und Audiogerät sind Doubles. Der G1-Double
  simuliert Position und Bewegungsabschluss, keine reale Motionqueue/MCU.
  SHA256 der drei Referenzdateien vor jedem Laden geprüft.
- Mitten im echten Body externe PAUSE, Z/Fan, RESUME, erster Cancel pausiert,
  zweiter Cancel schließt die wirkliche Datei. Kein weiterer Testmove-Dispatch.
  Pausen-Z-/Fanwerte bleiben beim Weiter wirksam. Rückkehr der ursprünglichen
  Faktoren/Offsets/PA/Smooth/Maxima ohne Cleanupbewegung.
- Erfolgsende mit echten print_stats complete und Layerzahl; Heiz-Nutzerpause
  setzt nicht automatisch fort; Cancel und gestoppter Timer wecken nichts auf.
  Heaterzieländerung/Timeout, fehlender Hook, andere Düse/Bettgrenzen und zu hohe
  min_extrude_temp blockieren. Gerätemeshfehler nimmt den wirklichen upstream
  on_error-Pfad, Heizer aus und Datei geschlossen, kein Tail-Resume.
- Homing-/Mesh-Cancel ausdrücklich an der NÄCHSTEN Befehlsgrenze getestet,
  nicht mitten im simulierten Sensorlauf als vermeintlich sofort erledigt.
- Negative Mutation: alter großer Direktblock statt Zeilenstream. Identische
  externe Anforderung wird erst nach **30** weiteren Bewegungen verarbeitet;
  das Orakel mit höchstens einem weiteren Dispatch schlägt erwartbar fehl.
- Aus der tatsächlichen Datei gelesene Mess-XY/E/Feeds gegen unabhängig
  gerendertes historisches FLOW_TEST verglichen. Vertikale Lagenwechsel,
  2mm-Kontaktbrim/Pitch und halbe Feedrate aller Erstschichtextrusionen geprüft.
  Weitere 24 historische Kombinationen im erhaltenen .41-Orakel.
- Vier konkurrierende Publisher, alle Präcommit-Cancelpunkte, Symlink- und
  Hardlinkfehler, alte Dateibytes und Tempbereinigung. Body-/Manifestmutationen
  werden vor Freigabe erkannt. Das ist keine Firmware-Signaturprüfung für
  nachträglich absichtlich bearbeitete Dateien.
- LCD-Start braucht beide Betätigungen, denselben Namen, leere Queue und Hook.
  Sichtbare Hauptmenü-Vorfahren während jeder FLOW-Phase; echte Z-Koordinate
  0.125 aus der Moonraker-Arrayform in Jinja UND Web, eingebetteter Export
  identisch zur JSON-Datei. Keine pauschale Evaluator-/Testausnahme ergänzt.

## Fehlerläufe bleiben erhalten

Die ersten neuen Integrationsläufe fanden echte unzulässige `X10`-Argumente am
Extended-G-Code-Makro (müssen `X=10` heißen), einen Semikolonvergleich im Jinja-
Startguard (Klipper kürzt schon beim Einlesen) sowie zwei Harnessfehler
(doppelt literal_eval auf bereits geparstem Dict und fehlende Stage für die
Negativmutation). Im Code/Orakel behoben; anfängliche Fehlerprotokolle behalten.
Audio wird im Druckharness als Gerät gestubbt, die vollständigen bestehenden
Audiotests laufen weiterhin separat.

Der erste R197-Lauf erkannte rohe Weblabels der neuen Z-Anzeige: Moonraker
liefert die Koordinate als Array, nicht als `.z`-Attribut. Neue Anzeige liest
explizit Index 2, mit eigenem Nichtnull-Orakel; keine Null-Fakefixture als Fix.
JSON UND eingebetteter Webexport erneuert, zuletzt 2588 Sektionen: 353 Listen,
1586 Befehle, 1 VSD-Liste, 648 Eingaben, SHA-Präfix `81a733ce4d91d9aa`.

Erste Makrosuite fand die verbotene Doppelklammer am gespeicherten Zustandsdict,
No-Argument-Kompatibilitätsrender, Menüinventar und die Parserannahme type-vor-
enable. Dict lokal gebunden, Guard mit echtem else bleibt fail-closed, fehlende
Configsektion robust abgefragt, type im neuen Listenmenü zuerst; Inventar führt
alle neuen Pfade ausdrücklich. Der zweite vollständige Lauf fand noch die
explizite Liste der Hauptmenüs ohne FLOW-Zweig; diesen konkreten Eintrag ergänzt
(keine Mindestanzahl statt Bestandsprüfung). Keine Assertion entfernt oder minimiert.

Review fand zusätzlich einen alten Identitätsvergleich in r218: die ausdrücklich
auszunehmende eingebettete LCD-JSON-Zeile wurde bei erneutem split() anhand
von Objektidentität statt Inhalt entfernt. Nun nach eindeutigem Zeilenpräfix
filtern; eigener Mutationsbeleg stellt sicher, dass ein deutsches Wort im
Web-Chrome NICHT ausgefiltert wird. Ein zweiter Reviewversuch kollidierte mit
der laufenden Aktualisierung eigener Nachweisdateien: der Reproduzierbarkeits-
Hash erkannte die Aenderung zwischen zwei Archivbauten. Versuch erhalten;
endgueltige Review erst nach stabilen Quellen/Nachweisen erneut ausgefuehrt.
Sprach-/ASCII-Gates bleiben aktiv, LCD-
Nutzersprache im eingebetteten Datenpayload wird wie vorgesehen ausgenommen.

## Vollständige Freigabebatterie

Endgültige Einzelprotokolle und Exitcodes in `verification-26.43/`:
57 Programme plus `run_review_checks.sh`, 2078 Makroprüfungen, R197 mit 481
Prüfungen. Initiale Fehlversuche separat behalten; korrigierte Programme erneut
vollständig ausführen, nicht nur einzelne Assertions. Kein paralleler R197-/
Makrolauf (Port 7125). Neue 19er-Suite nach letzten Code-/Menüänderungen erneut.

Alle 23 .42-Goldens vor Versionswechsel bytegleich geprüft; danach reiner
Versionsstempel-Re-Freeze, Endchecks und vollständige alte Geometrie-/Queue-/
Sicherheits-/Audio-/Katalognetze. Sämtliche 28 PDF-Builder ausführen und Texte
auf aktuellen Stempel prüfen; MANUAL/KALIBRIERUNG müssen 26.43 und den echten
_FLOW_SD_ERROR-Einrichtungshinweis enthalten, nicht nur die alte Vorprüfung.
Endgültige PDF-Hashes/Seiten/Textinspektion in `pdf-inspection.json`.

Paketnachweis nach unveränderlichem Bau separat in
`verification-26.43-package.json`: CRC, genaues Produktmanifest, sämtliche
Dateibytes, Versionen und alte Archive. Kein altes ZIP wird ersetzt.
