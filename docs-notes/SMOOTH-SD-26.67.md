# 26.67 – ausführbarer Smooth-SD-Pfad mit Haftbasis und Brim

## Bedienweg

`Maintenance > PA Cal. > Smooth time cal > SD-Datei erstellen` friert die
gewählten Smooth-/PA-/Druck-/Hardwarewerte ein. Zweimal bestätigen, wie bei
FLOW-SD. Die vorhandene globale FIFO bearbeitet den Auftrag mit denselben
Idle-/RAM-/STOP-/SKIP-/ACK-/Neustart-ohne-Replay-Regeln. Kein Autostart, keine
Heizer-/Bewegungsbefehle bei Dateierstellung. Gemeinsamer Auftragsstatus und
Unlock bleiben unter Flow Cal. erreichbar; immer nur ein ausstehender
Kalibrierungsauftrag über die gemeinsame Queue-Schnittstelle.

Danach **SD Start (2x)**. Ausgabe `Smooth/Smooth-V0001a-Lines--N19.gcode`,
versioniert und ohne Überschreiben. Der Start ist an die aktuell erstellte
Datei gebunden; nach Neustart erneut erstellen. Der gemeinsame Startknopf
startet die zuletzt erstellte Kalibrierdatei, nicht still mehrere Dateien.
Der Dateipfad ist im Smooth-Status sichtbar. FLOW- und Smooth-Dateien bleiben
getrennt, ältere Ausgaben unverändert erhalten.

Im druckaktiven Hauptmenü **Kalib SD Steuerung**: Phase, SD-Fortschritt,
Werkzeug/Geschwindigkeit, Smooth-Messlinie/-Zeit, Z +/-0,025 mm, Lüfter,
Pause/Weiter und bestätigter Abbruch. Die vorhandenen `PAUSE`, `RESUME` und
`CANCEL_PRINT` nutzen denselben echten SD-Pfad wie FLOW. Keine nur kosmetische
`_STATE.mode=printing`-Simulation. Abbruch wirkt an Dateizeilengrenzen;
Homing/Mesh bleiben nur an Befehlsgrenzen unterbrechbar. Notfall M112.

## Einrichtung vor dem ersten realen Druck

Weiterhin ist der gemeinsame Fehlerhook erforderlich. Im vorhandenen, eigenen
Abschnitt ergänzen, keine zweite Sektion und vorhandene Fehleraktionen erhalten:

```ini
[virtual_sdcard]
path: ~/printer_data/gcodes
on_error_gcode:
    TURN_OFF_HEATERS
    _FLOW_SD_ERROR
```

Makros UND Watcher beider Engines aktualisieren/neustarten. Dateianfang ist
`_SMOOTH_SD_BEGIN`: fehlt diese neue Firmwarehilfe, entsteht schon vor jedem
Heizen/Bewegen ein Fehler. Der gemeinsame `_FLOW_SD_BEGIN` prüft anschließend
den echten SD-Status, Fehlerhook, Mesh und eingefrorene Hardwaregrenzen.
Keine blind angenommene Bettgröße, keine automatische Geometrieverkleinerung.

## Geometrievertrag – nicht identisch mit dem Direktmakro

- L1: eine rechteckige geschlossene Haftbasis unter ALLEN Messlinien, mit
  zusammenhängenden äußeren 2-mm-Brimringen. Ringe und Raster haben bewusst
  höchstens 90 % Linienbreiten-Pitch, keine nur numerisch tangierenden Inseln.
- Die erste Schicht einschließlich Brim ist höchstens halb so schnell wie
  der gewählte Testfeed, zusätzlich höchstens der gewählte SLOW-Wert.
- L2: die bisherigen geraden Smooth-Messlinien an denselben XY-Positionen,
  mit derselben E-Rundung und demselben FAST-Feed, aber **eine Haftschicht höher**.
  Gewählte Liniendistanz und Länge werden nicht ans Bett geklemmt. Passt Basis
  plus Brim und Sicherheitsabstand nicht, wird der Auftrag zurückgewiesen.
- Nominale Bead-Flächen der Haftbasis decken die Messlinien vollständig ab;
  ein unabhängiges Shapely-Orakel prüft vier Düsendurchmesser. Das ist KEIN
  physischer Haftungs-/Volumen-/Fördermengenbeweis.
- Vor jeder Messlinie wird der vorherige 2-mm-Rückzug nach dem Travel exakt
  ausgeglichen. Keine zusätzliche finale Doppelretraktion.

Eine Haftbasis ändert die Kühlung/Haftbedingungen gegenüber einer nackten
Erstschicht. Daher kein behaupteter byteidentischer Druck zum Direktmakro.
Das historische `CALIBRATE_PA_SMOOTH` bleibt für Konsolenkompatibilität erhalten,
wird vom Smooth-LCD-Start aber nicht mehr als langer Moveblock aufgerufen.

## Testwerte, Ergebnis und Livebedienung

Bett und Düse werden wie bei FLOW per abbrechbarer echter SD-Heizpause auf den
Snapshot gebracht; frisches vollständiges konfiguriertes Bettmesh vor der
Messung. Kein M109-/M190-Warteblock. Fan startet bei 0, danach entscheidet der
Nutzer, ohne Schichtmarker-Rücksetzung. Speed/Flow beginnen exakt bei 100 %;
keine Feature-/Erstschicht-/globalen Alt-Overrides. Beschleunigung ist eingefroren.
Normaler Live-PA-, Live-Smooth- und `SET_PRESSURE_ADVANCE`-Zugriff ist während
des gemeinsamen Kalibrierungsjobs gesperrt. Die einzelne bewachte SD-Zeile
`_SMOOTH_SD_VALUE` setzt jeweils den Messwert per BASE-Befehl. Rohe absichtliche
BASE-/beliebige Konsolenbefehle sind keine geschützte Oberfläche.

Nur erfolgreicher vollständiger SD-Abschluss speichert `smooth_sd_result` mit
Start/Step/Linienzahl/Jobkennung. Der LCD-Bestlinienrechner verwendet diesen
abgeschlossenen Snapshot, nicht zwischenzeitlich editierte Werkzeugfelder.
Beginn eines neuen Smooth-Jobs entwertet das alte Ergebnis; Cancel/Fehler gibt
kein erfolgreiches Ergebnis frei. Ergebnisübernahme ist im Druck/bei Pause
gesperrt. `PA_SMOOTH_RESULT` akzeptiert nun auch den tatsächlich angebotenen
Bereich bis 0,2 s (zuvor fälschlich nur 0,004..0,02 trotz 0,02..0,2-Testreihe).
Bestehende kleine Werte ab 0,004 bleiben für Konsolenkompatibilität erlaubt.

Cleanup stellt vorherige Modi/Offsets/Faktoren, PA/Smooth und Motion-Limits ohne
Rückfahrbewegung wieder her; Heizer und Fan bleiben aus. Gemessenes Mesh bleibt
in der Sitzung. Kein SAVE_CONFIG, kein automatischer Neustart.

## Tatsächliche Offline-Prüfung und Grenzen

`tools/test_release67_smooth_sd.py` verwendet den vorhandenen Testtreiber mit
gepinntem echten Klipper-G-Code-Dispatcher, VirtualSD-Reader und PauseResume.
Nur Druckergeräte/Status/Zeitplanung sind Doubles. Geprüft werden u.a. echte
Messphasen-Pause mit Z/Fan/Weiter, anschließender Abbruch ohne Tail-Moves,
Abbruch während Bett-/Düsenheizen und Basis-/Messdruck, Erfolg/Cleanup,
Snapshot-Ergebnis, fehlende neue Firmwarehilfe, pre-BEGIN-Watcherfenster,
Queue ohne Autostart/Replay, No-clobber-Publikation und unveränderte Dateien
unter BEIDEN Postprozessoren.

Beim Entwickeln wurden ein Testtreiber-Aufruf ohne laufenden SD-Worker,
fehlende Test-UI-Geräteabstraktion sowie nur tangentielle Brimkontakte im
neuen Entwurf gefunden. Die letztgenannten Kontakte sind geometrisch durch
explizite Überlappung korrigiert, nicht durch eine gelockerte Prüftoleranz.
Erste fehlgeschlagene Testausgabe wird neben dem finalen Lauf aufbewahrt.

**Keine Hardwareabnahme.** C39-09..12 sind für alle Kalibriermuster gemeinsam
weiter offen: PA, Temperatur, Retraktion und andere direkte Kalibrierdrucke
sind durch diesen Smooth-Pfad NICHT automatisch migriert. Auch alle übrigen
MASTER-Aufgaben und ALLE Original-Botanicals bleiben Auftrag. Vollständig
fertig/freigegebene Originalsets weiterhin **0**.

## Testfixture-Nachträge

Der historische R54-Rechnerfall in der großen Makrosuite erbte den Zustand
`printing` vom vorigen Meshfall. Ergebnisübernahme ist nun absichtlich idle-only;
der alte Rechenfall erhält deshalb explizit idle in beiden Statusquellen und
stellt danach den vorherigen Fixturezustand wieder her. Die neue echte
SD-Suite prüft zusätzlich, dass Ergebnisübernahme während Pause wirklich
verweigert wird. Kein Entfernen des Produktionsschutzes, um Altassertionen
künstlich grün zu machen. Initial- und Nachlauf bleiben getrennt belegt.

Ein vollständiger 19-Linien-Default wurde zusätzlich als echte generierte Datei
mit dem gepinnten Klipper-Reader bis `complete` abgespielt: 331 dispatchte Moves,
korrektes Cleanup, erfolgreicher Ergebnissnapshot. Ein erster Durchlauf traf
unter gleichzeitiger PDF-/Inventar-/Gatelast das ursprüngliche 5s-Testtreiber-
Joinlimit. Dieselbe unveränderte Datei wurde mit einem begrenzten 30s-Join
erneut geprüft. Das ändert weder Produktionszeitlimits noch SD-/Cancel-Logik.

Die erste vollständige Gesamtbatterie meldete außerdem fehlende geplante
Menüinventar-Einträge für die drei neuen Pfade, einen fehlenden Null-Default
im Smooth-Wertlabel beim Rendern mit Minimalstatus, vier echte deutsche Wörter
im englischen Spellchecker und den noch veralteten Web-Menüexport. Diese Punkte
sind explizit korrigiert: drei benannte zulässige Ergänzungen ohne Menüverlust,
renderbarer Default, eng begrenztes geprüftes Sprachvokabular und neu generiertes
JSON samt HTML-Fallback. Gen-Sweep danach 481/481; keine Tests ausgeschaltet.
Die neue SD-Suite wird außerdem unter Shapely 1.8 gegengeprüft.
Der Ergebnissnapshot wird erst NACH fehlerfreiem Cleanup gespeichert; eine
explizite Fehler-Injektion beim Restore darf keinen Erfolgssnapshot hinterlassen.
