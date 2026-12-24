# Feld-Diagnose 13.12.2026 (offline)

Der bereitgestellte Diagnoseauszug belegt: Klipper `virtual_sdcard.py`
`get_file_list(check_subdirs=True)` -> `os.path.getsize` eines fehlenden
`.gcode`-Eintrags -> `FileNotFoundError` -> Internal error und Shutdown.
Die zweimalige Nennung desselben Eintrags ist mit einem verwaisten Symlink
vereinbar, seine Art ist im Auszug selbst nicht nachgewiesen. Es ist nicht
die gewählte Shape-Datei. Der gepinnte Klipper-Code hat diesen Fehlerpfad;
dieser Block ändert weder Klipper noch entfernt er fremde Dateien/Links.
Das Problem kann bis zur lokalen Prüfung/Bereinigung weiter auftreten.

Snapshots existierten im `crash_archive/` als `.log`; Mainsail listet diese
nicht unbedingt. Das Diagnosepaket enthält aktuelle Snapshot-Ausschnitte.
Der Timer-too-close-Vorfall beim Meshen ist ein separater, ungeklärter Fall.

Der alte Evidenz-Watchdog sendete außerdem unabhängig von `SET_RECOVERY` nach
Ablauf des Timers einen Restart. Sein Zeitfenster blieb bei READY bestehen,
sodass ein zweiter Shutdown innerhalb desselben Fensters ungewollt vorzeitig
neu gestartet werden konnte. In diesem Stand ist der Restart dieses
Watchdogs entfernt; er erfasst weiterhin Evidenz. Die separate Recovery-Leiter
kann bei eingeschaltetem Recovery weiterhin freigegebene Fälle neu starten.
Kein vollständiger Beweis gegen alle externen Neustartauslöser, keine
Hardware-/Installationsfreigabe. Auf bereits installierter .107c unverändert.

## Folgestand: Crash-Download und LCD-Generated (noch kein Release)

Der erneute Shutdown nach Löschen und Neustart ist nicht diagnostiziert: Es
fehlt das nach diesem Ereignis erstellte Doctor-Paket. Der frühere Pfad
`Frames_V01_…` war ein Root-Eintrag/Alias; `Frames` ist nach Nutzerangabe der
Ordner, der Originalname beginnt mit `V01`. Keine Aussage, dass Entfernen des
Eintrags den Fehler behoben hätte.

Offline-Arbeitsstand: Der Recovery-Watcher erzeugt bei erkanntem Shutdown
neben dem rohen `mcu-….log` eine `mcu-….log.gcode` in `crash_archive/`. Die
Downloadkopie besteht aus Kommentarzeilen; Binär-/Steuerzeichen und sehr
lange Zeilen werden escaped bzw. aufgeteilt. Die rohe `.log` ist deshalb der
bitgenaue Nachweis, die `.gcode` eine lesbare Kopie. Sie ist kein Druckauftrag:
**nicht auswählen oder drucken**. Eine `.gcode`-Endung kann von Mainsail und
externen Clients als druckbar behandelt werden; Kommentarzeilen verhindern
insbesondere keinen Startablauf außerhalb der Datei. Der bereits bestehende
Doctor-Download ist ebenfalls kein gegen Auswahl geschützter Druckauftrag.
Die Erstellung hängt vom laufenden Watcher und ausreichendem Speicherplatz ab;
die Kopie erzeugt zusätzliches I/O und Speicherbedarf. Bei Fehler der
Downloadkopie bleibt das rohe Log bestmöglich erhalten und der Fehler wird
im Watcherjournal gemeldet. Sieben Rohlogs und zugehörige markierte neue
Kopien werden rotiert; vorhandene Altsnapshots werden nicht nachträglich
konvertiert. Dateisystemrennen/fremde Writer sind damit nicht ausgeschlossen.

Der LCD-Generated-Index liegt in Klippers flüchtiger `_SDM.gen_files`-Variable.
Bei ausgeschaltetem alten SD-Browser kann dessen `sd_gen`-Neustartsentinel den
weiterlaufenden Watcher nicht zur Wiederholung veranlassen. Der Arbeitsstand
vergleicht die tatsächliche Liste daher höchstens alle 30 Sekunden und nur bei
bestätigtem Leerlauf; fehlgeschlagene Statusabfragen lösen keinen Push aus.
Der bestehende Push-Backoff und Retry bleiben erhalten. Das Verhalten ist
lokal anhand des echten Watcher-Codeblocks simuliert, nicht auf einem Drucker
oder mit Mainsail validiert. Ob der Nutzer dieses LCD-Menü oder eine andere
Ansicht meint und ob seine Dateien noch existieren, ist nicht bestätigt.
Kein Fix für den Klipper-Dateilisten-Shutdown und keine Druckfreigabe.


## Neues Doctor-Paket 16:11:55: wiederholter Fehler

Das Paket `R2-DOCTOR-20261213-161155.txt.gcode.txt` trägt den installierten
Makro-Versionsstempel `.107c`. Der Raw-Tail und der Snapshot
`mcu-20261213-160933.log` zeigen beim letzten Shutdown denselben vollständigen
Traceback: `BASE_SDCARD_PRINT_FILE` → `virtual_sdcard._load_file` → rekursive
`get_file_list` → `os.path.getsize` → `FileNotFoundError` für den Root-Eintrag
`/home/pi/printer_data/gcodes/Frames_V01_Frame_MINI_FLATx3.gcode`. Das ist
nicht die Aussage, dass die Originaldatei so heißt: Der Nutzer beschreibt
`Frames` als Ordner und den Originaldateinamen als mit `V01` beginnend.

Auch der Snapshot `mcu-20261213-160710.log` enthält denselben Fehlerpfad.
Das Watcherjournal protokolliert zwischen den Ereignissen Link-Erstellungen und
-Entfernungen (15:49–15:50 sowie 15:59–16:00), benennt aber die betroffenen
Links nicht. Es belegt daher weder einen bestimmten verwaisten Symlink noch
dass genau dieser Alias wiederhergestellt oder beim Listen entfernt wurde.
Ein offline simulierter Race zeigt unabhängig davon: Sogar ein ursprünglich
gültiger Symlink kann zum identischen Traceback führen, wenn er nach dem
Verzeichnislesen und vor `getsize` verschwindet. Ein alleiniger Cleanup oder
Lock der eigenen Linkverwaltung schützt nicht vor Fremdprozessen und dem
Klipper-Dateilistenlauf. Die Root-Eintragsursache und die tatsächliche Art des
Eintrags bleiben ungeklärt; keine weiteren Druckversuche oder Löschungen als
Diagnose empfehlen.

Der `.107g`-Zwischenstand ist laut dem Versionsstempel nicht der in diesem
Paket dokumentierte Makrostand; er war ohnehin kein Fix für Klippers
Dateilistenfehler. Auch die Änderungen für neue `.gcode`-Snapshots und den
LCD-Generated-Index sind noch kein veröffentlichtes Update und auf dem Gerät
nicht nachgewiesen. Das Paket listet mehrere tatsächliche Dateien unter
`Shapes/`, `Texture/` und `ColorPic/`; es beweist nicht, welche Generated-
Ansicht der Nutzer meint oder ob jede vermisste Datei noch existiert.

### .107h-Arbeitsstand: Dateilisten-Schutz

Die im Doctor-Paket genannte Klipper-Revision `9ef7a5b018ce7e5c35ea1a5f25ffe332d9bf9247`
wurde mit der gepinnten `virtual_sdcard.py` verglichen: beide Dateien SHA-256
`df21babd834915f06063d3bb6d27ee8d0cfe8dfc15b861409c151ebe7a7626d1`.
Das neue Klipper-Extra lässt reguläre Dateilisten unverändert. Nach
`FileNotFoundError` bei rekursiver Auflistung scannt es erneut und überspringt
verschwundene Einträge, ohne sie zu löschen; bei anderen I/O-Fehlern oder
Scanlimits wird der Befehl abgelehnt. Tests verwenden den tatsächlichen
Klipper-Loader und prüfen sowohl kaputten als auch während des Scans entfernten
Alias, die Bytes der angeforderten Datei, den Abbruch bei nicht wählbarer
Datei und unveränderte Links. Externe Schreib-/Austauschrennen sowie
unbekannte Klipper-Versionen und Hardwarewirkung sind damit nicht allgemein
abgesichert. Update installiert den Extra-Link vor dem Neustart; manueller
Unzip allein nicht. Ein Konflikt mit einer fremden Datei wird nicht
automatisch überschrieben. Das neue Konfigurationsmodul muss installiert sein,
sonst verweigert Klipper den Konfigurationsstart statt ungeschützt zu laufen.

## Doctor 16:58:43 und Statusabfrage-Korrektur .107j

Auf dem Drucker war `.107i` aktiv. Der SD-Guard meldet den Fehler der
nativen Dateiliste und überspringt anschließend den verschwundenen Root-Eintrag;
im sichtbaren Ablauf ist der frühere Dateilisten-Traceback nicht der Shutdown.
Zwei spätere Abschaltungen betreffen `MCU 'mcu' shutdown: Timer too close`
während Y-Homing. Vor beiden wurden Reactor-Verzögerungen von ungefähr 0,2 s
in `DelayedGcode._gcode_timer_event` protokolliert; der konkrete Callback und
seine ursächliche Beteiligung sind nicht identifiziert. Ein weiterer Stall
in `VirtualSD.work_handler` lag vor dem letzten Ereignis etwa 19 s zurück.
Daraus folgt kein Nachweis für ein bestimmtes Makro oder ein reines Hostproblem.

Der Klipper-Log belegt wiederholte fehlerhafte Objektabfragen vor dem Ereignis:
`print_stats gcode_macro _STATE idle_timeout toolhead` wurde als **ein**
Objekt angefragt. Die drei Abfragen für Beschäftigung, Bewegung und sicheren
Leerlauf verwendeten im Code genau diese falsche URL-Konstruktion. Damit konnte
bei einem Abfragefehler der normale Hintergrunddienst fälschlich Leerlauf
annehmen und bei einer unvollständigen Antwort die Vorschau dauerhaft als
Bewegung behandeln. Dies ist ein tatsächlicher Fehler und ein Risikofaktor,
aber kein Beweis, dass er den Timer-Shutdown verursacht hat.

`.107j` fragt die einzelnen Objekte und nur die benötigten Felder separat ab.
Der laufende Watcher interpretiert nicht verfügbare, unvollständige oder
unbekannte Antworten nicht als Leerlauf. Laufende Generatoren warten
kooperativ, wartende Anforderungen bleiben vorgemerkt. Der explizite Offline-
`--once`-Lauf darf bei Transportfehlern weiterhin ohne Drucker arbeiten.
Die Abfragen sind Momentaufnahmen, kein atomarer Lock gegen parallel startende
Bewegungen oder andere Schreiber. Bei dauerhaft unerreichbarem Moonraker
werden Hintergrundaufgaben bis zur Wiederverbindung zurückgestellt. Tests
simulieren die Objekt-/Feldselektion und Antwortfehler; sie sind keine echte
Moonraker-/Druckerprüfung. Keine Homing- oder Schrittparameter geändert. Ob
`.107j` die realen MCU-Shutdowns beseitigt, ist nicht nachgewiesen.
