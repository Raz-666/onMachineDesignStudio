# .107w – Probe-Kalibrierung und bewusstes Speichern

Der neue gemeldete MCU-Shutdown beim Speichern ist ohne das vollständige
`klippy.log` dieses Vorfalls nicht diagnostiziert. Ein normales Klipper-RESTART
nach `SAVE_CONFIG` ist von einem MCU-Shutdown zu unterscheiden. Ältere
`Timer too close`- und SD-Listenfehler belegen nicht die aktuelle Ursache.

* Das LCD plant nach ACCEPT keinen verzögerten automatischen Neustart mehr.
  Nach erfolgreichem ACCEPT die Klipper-Meldung und unter **System > Save
  config? arm** die ausstehenden Werte prüfen, dann **SAVE+RESTART** wählen.
  Erst SAVE_CONFIG schreibt diese Werte dauerhaft; es speichert alle
  ausstehenden Klipper-Konfigurationsänderungen und startet Klipper neu.
  Nicht ausschalten, während Klipper neu startet. Eine fehlgeschlagene ACCEPT-
  Prüfung kann alte ausstehende Werte zurücklassen; diese nicht für die neue
  Kalibrierung halten. Ohne manuelles Speichern geht der neue Wert beim
  Neustart verloren.
* Klippers echtes `ACCEPT` kann erfolglos zurückkehren, ohne einen G-Code-Fehler
  zu werfen. Die Menü-Rückmeldung behauptet deshalb keinen Erfolg aufgrund
  einer alten ausstehenden Änderung. Der bisherige Delayed-Hook informiert nur.
* Das bestätigte Systemspeichern prüft Druckstatus, virtuellen SD-Reader,
  Flow-SD-Abbruch/Bereinigung, Probe und Generator-Hold, wartet mit M400 auf
  Bewegungen und prüft separat erneut. Dies serialisiert keine fremden
  Schreibprogramme und beweist keine Abwesenheit von Dateisystemlast.
* Der Watcher betrachtet eine interaktive manuelle Probe auch im internen
  Modus `idle` als beschäftigt. Fehlender/ungültiger Probe-Status ist nicht
  Leerlauf. Live-Jobs halten kooperativ an; Generator-Hold und Start der
  Kalibrierung blockieren sich gegenseitig. Die optionale Idle-Stimme ist
  während der manuellen Probe ausgesetzt. Ein bereits laufender Scan/Job kann
  bis zum nächsten Kontrollpunkt weiterlaufen; kein globaler SD-Datei-Mutex.
* Die Extruder-rotation_distance-Anpassung ist nach Upstream-Klipper nur zur
  Laufzeit wirksam. Das Menü verspricht nicht mehr, sie per SAVE_CONFIG zu
  speichern, und startet nicht automatisch neu. Den ermittelten Wert bei
  Bedarf bewusst in der Klipper-Konfiguration hinterlegen.

Offline: echte gepinnte Upstream-ACCEPT-Entscheidung mit simuliertem Toolhead,
Makro-Templates, Watcher-Status/FIFO und weitere bestehende Regressionen.
Kein installierter Klipper, keine echte SD-Karte, MCU, Motoren oder Drucker
wurden getestet. Die Schutzmaßnahmen beseitigen keinen nachgewiesenen
Auslöser des neu gemeldeten Shutdowns. Bei Wiederholung komplettes aktuelles
`~/printer_data/logs/klippy.log` und Doctor-Snapshot sichern, bevor mehrfach
neu gestartet wird.
