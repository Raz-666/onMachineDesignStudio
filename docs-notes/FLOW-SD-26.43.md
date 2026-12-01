# 26.43 – erster ausführbarer FLOW-Virtual-SD-Pfad

## Tatsächlich neu, nicht nur Plan

`Maintenance > Flow Cal.` hat zusätzlich **SD-Datei erstellen**, **SD Start (2x)**
und waehrend des Drucks im **Hauptmenue FLOW SD Steuerung**. Die beiden ersten Aktionen verlangen jeweils zwei
Betätigungen innerhalb des vorhandenen 10s-Fensters. Erstellen friert dieselben
expliziten/gespeicherten Werkzeugwerte und Hardwaregrenzen wie die .42-Vorprüfung
ein, aber mit separatem Requestschema 2. Accel ist im FLOW-Menue editierbar
und nutzt wie der bisherige FLOW-Snapshot den gemeinsamen gespeicherten
pa_cal_accel-Wert. Das ist keine neue Material-Vererbungsregel. Erstellung läuft über dieselbe globale
FIFO/Idle-/RAM-/STOP-/SKIP-Queue beider Engines. Keine automatische Auswahl oder
Druckausführung – auch nicht bei gen_out=QUEUE oder nach einem Neustart.

Ausgabe: `Flow/Flow-V0001a-Cube--S30-H10-F100.gcode`, fortlaufende gemeinsame
Nummer im eigenen Ordner auch bei anderen Parametern. Alte Ausgaben bleiben.
Eine einzige Datei enthält das kanonische Manifest einschließlich Herkunft,
Hardware, festem Fan-/PA-Vertrag und Body-Hash sowie den ausführbaren Stream.
Vor Freigabe werden Hash und Dateistruktur zurückgelesen. Temporäre Datei,
fsync, gepinntes Verzeichnis, abbrechbares flock und no-clobber-Hardlink sind
dieselbe .42-Publikation; kein unsicherer Überschreib-Fallback. Keine Sidecar-
Datei, die fehlen oder vorzeitig „bereit“ sein könnte. Beide Postprozessoren,
Metadatenfinalisierung und Worker-Moverate-Stempel lassen den versiegelten
FLOW-Stream unverändert. Nach erfolgreichem Bau wird nur der neue explizite
LCD-Start freigegeben. Nach Firmware-Neustart ist erneut Erstellen nötig;
vorhandene Dateien bleiben erhalten, werden aber nicht automatisch reaktiviert.

`Plan erstellen` bleibt die optionale **nicht druckbare** .42-Vorprüfung in
FlowPlan. `FLOW_TEST` bleibt als unverändertes historisches Direktmakro an der
Konsole, ist ausdrücklich NICHT der neue steuerbare SD-Pfad.

## Einmalige Einrichtung – vor realem Druck lesen

Die Makros liegen weiterhin in der vorhandenen `12_maintenance.cfg`, kein
neuer Include nötig. Im **eigenen** `[virtual_sdcard]` zusätzlich den Fehlerhook
installieren, vorhandene eigene Fehlerbefehle dabei erhalten:

```ini
[virtual_sdcard]
path: ~/printer_data/gcodes
on_error_gcode:
    TURN_OFF_HEATERS
    _FLOW_SD_ERROR
```

Nicht einen zweiten virtual_sdcard-Abschnitt anlegen und nicht blind die eigene
Hardwarekonfiguration durch printer.cfg.example ersetzen. Das Beispiel enthält
den Hook zusätzlich mit Existenzprüfung. Ohne Hook verweigert der LCD-Start das
Laden. Ein direkt umgangener BASE-Start verweigert im Dateianfang Temperaturen
und Bewegung; das ist kein unterstützter alternativer Bedienpfad.
Ein funktionierendes konfiguriertes `[bed_mesh]` samt korrekter Probe-/Bettgrenzen
und kalibriertem Probe-Z-Offset ist Voraussetzung. Es gibt kein still geladenes
oder geratenes Mesh als Ersatz. Keine reale printer.cfg wurde hier geändert.

## Reihenfolge und wirksame Einstellungen

1. Der echte SD-Reader beginnt den Druck: normale print_stats und SD-Fortschritt.
   `_FLOW_SD_BEGIN` prüft vor Heiz-/Bewegungsbefehlen SD-Zustand, Fehlerhook,
   Mesh-Konfiguration und eingefrorene Hardware gegen die Live-Grenzen.
   Geänderte Düse, Bettgrenzen, Maxima oder zu hohe min_extrude_temp blockieren.
2. G-Code-Modi/Offsets/Faktoren und PA/Smooth/Maxima werden für Cleanup gesichert.
   Geplante Altpausen werden entfernt. User-XY/Z-Offsets werden ohne Bewegung
   auf null gesetzt; Probe-Kalibrierung wird nicht geändert. Absolute XY,
   relatives E. Speed-/Flowfaktor genau 100%, Testflow steckt allein in E.
   PA=0, Smooth=0.04, eingefrorene Beschleunigung. Keine APPLY_TYPE/LAYER_MARK-
   Übernahmen, keine gespeicherten globalen/Feature-/L1-Overrides im FLOW-Pfad.
   M204/M220/M221 während des Tests werden ausdrücklich abgewiesen. Absichtliche
   rohe BASE-Befehle oder beliebige Konsoleingriffe sind keine geschützte API.
3. Bett auf den eingefrorenen Zielwert. Der Reader pausiert absichtlich per
   echtem PAUSE_BASE. Ein kurzer Heizpoll setzt erst bei +/-2C fort. Kein langes
   M109/M190-Blockmakro; Abbruch und Nutzerpause bleiben in der Heizphase möglich.
   Zielwertänderung oder 900 erfolglose Sekunden führt zum Abbruch. Eine
   zusätzliche Nutzerpause verhindert das automatische Fortsetzen.
4. G28, Mesh löschen, vollständiges konfiguriertes BED_MESH_CALIBRATE. Danach
   erst Düse auf den eingefrorenen Druckwert, eigener gleicher Heizpoll.
   Vor Druckbeginn werden Extrusionsbereitschaft, vorhandenes Mesh und das
   weiterhin richtige Bettziel geprüft. Bed=0 heißt ausdrücklich unbeheizt.
5. Sichere Z-Höhe, XY zum äußeren Brim, dann vertikal auf Erstschichthöhe.
   Die äußeren anliegenden Brimringe primen vor der Messwand; kein separater
   kalter Purge und keine Primelinie außerhalb des validierten Footprints.
   Jede Lage steigt zuerst vertikal. Hohle Vierseiten-Messkontur und E-Rundung
   bleiben wie im historischen FLOW_TEST, kein massiver Ersatzwürfel.
   2mm kontaktierender Brim, erste Schicht einschließlich Wand höchstens 50%
   des normalen Testfeeds. Schichtzahl/aktueller Testflow/SD-Fortschritt sichtbar.
6. Jede Dateizeile `_FLOW_SD_MOVE` expandiert auf **genau einen** bewachten G1,
   nicht auf den ganzen Test. Nach Cancel/Fehler blockiert sie auch einen
   irrtümlichen Wiederaufnahmeversuch. Erfolgreiches Ende: Bewegungen auslaufen
   lassen, 0.6mm Retract, begrenzter Z-Lift, Cleanup. Cancel/Fehlercleanup selbst
   enthält niemals XY/E-Bewegung und führt nicht PRINT_END/Parkpfade aus.

Firmware-Retraktionswerte werden nicht verändert. Fan beginnt bewusst bei 0;
alle weiteren Änderungen gehören dem Nutzer und werden nicht von Schichtmarkern
überschrieben. Gemessenes Mesh bleibt in der Sitzung, kein SAVE_CONFIG/Neustart.
Heizer und Fan enden immer aus. Ursprüngliche G-Code-Faktoren/Offsets, PA/Smooth
und Toolhead-Maxima werden ohne Rückfahrbewegung wiederhergestellt. Der
ursprüngliche Heiz-/Fanbetrieb wird aus Sicherheitsgründen NICHT reaktiviert.

## LCD-Steuerung während dieses Tests

Im **Hauptmenue > FLOW SD Steuerung** (nicht im beim Druck gesperrten Maintenance-Zweig): Phase, Layer/SD-Prozent, eingefrorener Flow/Speed,
Z-Istoffset, **Z +/-0.025mm** (gesamt +/-0.5mm), **Fan 0..100%**, **Pause**,
**Weiter**, **Abbruch (2x)**. Z nur in der Druckphase und mit gehomtem Z.
Fan ist ein echter absoluter Hardwarewert, auch 0 und auch auf Lage 1.

Pause hält stationär, **kein Parken**. Dadurch gibt es beim Weiter kein
RESTORE_GCODE_STATE mit altem Z/Fan und keine Rückfahr-Extrusion am Bauteil.
Z-/Fankorrektur während einer Nutzerpause bleibt im fortgesetzten Stream wirksam.
Düsenkontakt/Ooze während langer stationärer Pause ist ein verbleibendes
physisches Risiko; kein automatisches Filamentwechsel-/Purgeprogramm verwenden.

Auch die allgemeinen PAUSE/RESUME/CANCEL_PRINT-Routen werden bei aktivem FLOW
auf diese Steuerung umgeleitet. Erster Cancel-Klick pausiert und wartet auf
Bestätigung, zweiter schließt den SD-Job. Nach 60s verfällt nur die Bestätigung;
Weiter entwaffnet sie. Heiz-Timer werden beim Cleanup gestoppt und können einen
abgebrochenen Job nicht wieder aufwecken.

## Harte Grenzen – keine Hardwareabnahme behauptet

- G28 und BED_MESH_CALIBRATE bleiben jeweils native, synchrone Firmwarebefehle.
  Ein normaler Abbruch wird **an der nächsten Befehls-/Dateizeilengrenze**
  verarbeitet, nicht mitten im aktiven Homing-/Probevorgang. Im Notfall M112.
  Sofortiger geregelter Abbruch mitten in diesen Befehlen benötigt einen
  gesonderten Firmware-/Messablaufvertrag. Dieser Nutzerpunkt bleibt offen.
- Bereits an Toolhead/MCU übergebene Bewegungen können wie bei normalen
  Klipper-SD-Pausen nicht rückwirkend gelöscht werden. Bewiesen wird das Ende
  **weiterer Testbefehls-Dispatches**, nicht ein physischer Stopp ohne Nachlauf.
- Offline wird der gepinnte upstream SD-Reader/PauseResume tatsächlich mit
  den ausgelieferten Makros ausgeführt, aber gegen simulierte Geräte/Status,
  Timer und Bewegungsabschluss. Das ist wesentlich mehr als ein Flagsimulator,
  aber keine Aussage zur installierten Firmwareversion oder Zielhardware.
- Haftung, Temperaturstabilität, Düsenabstand, tatsächlicher MCU-Nachlauf,
  Pause-Ooze, Probe-/Mesh-Verhalten und 12864-Bedienung am Zielgerät sind
  gesondert real zu prüfen. Kein Zugriff auf den Drucker erfolgte hier.
- Weitere Muster (PA/Angle/Smooth/Towers/Bridge/Ironing usw.), übergreifende
  Material-/Hardwarevererbung und Resultatgültigkeit sind NICHT mitmigriert.
  C39-09..13 sind damit nicht pauschal geschlossen. Alle alten Analyse-,
  Botanicals-/RC-/Audio-/REGISTER-Aufträge bleiben bestehen.

## Reproduzierbare Nachweise

`tools/test_release43_flow_sd.py`: echte Produzentvorlage -> gepinnter Parser ->
Queue -> tatsächliche Datei, Hashprüfung, altes Extrusionsorakel, atomare
Konkurrenz-/Cancel-/Symlinkfälle, Rewrite-Schutz beider bytegleichen Engines.
Tatsächliche gepinnte `VirtualSD.work_handler`, Dateiöffnung/Bytefortschritt und
`PauseResume` laufen mit realen Threads/Mutex und rekursiv gerenderten aktiven
Makros. Nur Geräte/Timer/Status und Audioausgabe sind Doubles. Getestet werden
u.a. Erfolg/print_stats, Heizpause/Nutzerpause/Timeout/Zieländerung, echter
Pause-Z-Fan-Resume-Cancel, fehlender Hook/geänderte Hardware, Fehlercleanup,
Homing-/Mesh-Abbruch an Befehlsgrenzen sowie der Negativfall mit einem großen
alten Direktblock: exakt dasselbe Orakel erkennt dann 30 statt höchstens eines
weiteren Moves. Referenz-SHA256 werden vor jedem Lauf geprüft.

Ergebnisprotokolle und vollständige Regression: `verification-26.43/`.
