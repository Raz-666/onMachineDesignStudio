## 26.44: FLOW-Startfenster gegen Legacy-Eingriff reserviert

Zusaetzlicher Schutz vor dem ersten _FLOW_SD_BEGIN: der native SD-Reader setzt
print_stats bereits vor der ersten Dateizeile auf printing und gibt den Reactor
frei. _STATE_WATCHER reserviert nun auch dieses kurze Fenster fuer FLOW, ohne
Legacy-Dialog/Heiz-/Homepfad einzuschieben. Eigener Negativmutationsnachweis;
aktive FLOW-SD-Suite jetzt 20 Methoden. 26.43 bleibt unveraendert archiviert,
26.44 ist das empfohlene Paket. Alle Grenzen/offenen Aufgaben aus 26.43 bleiben.
Details: `docs-notes/FLOW-START-26.44.md` bzw. `FLOW-START-26.44.md`.

## Stand 26.43: erster echter FLOW-SD-Stream, Abnahme bleibt geteilt

FLOW_PRINT_CREATE baut ueber dieselbe globale FIFO eine ausfuehrbare, versiegelte
SD-Datei mit eingefrorenen Werten. Expliziter LCD-Start (2x), frisches Mesh,
kooperatives Heizen, normaler print_stats/Layer/SD-Fortschritt sowie echte
Pause/Weiter/Z/Fan/Cancel-Routen und Cleanup implementiert. Die .42-Vorpruefung
und alle alten Muster bleiben erhalten. Details: `docs-notes/FLOW-SD-26.43.md`
(bzw. `FLOW-SD-26.43.md` innerhalb docs-notes).
**Keine volle C39-09..13-/Hardwareabnahme:** Homing/Mesh nur an nativen
Befehlsgrenzen abbrechbar, kein sofortiger physischer MCU-Stopp. Stationaere
Pause ohne Parken, Haftung/Probe/MCU-Nachlauf am Zielgeraet noch zu pruefen.
Andere Kalibriermuster weiterhin mit eigenem Altgeometrieorakel zu migrieren;
Material-/Hardwarevererbung und Resultatgueltigkeit separat. Alle aelteren
Analyse-/REGISTER-/Botanicals-/RC-/Audio-Auftraege bleiben offen.

## Stand 26.42

FLOW-Pruefpakete sind jetzt an die globale FIFO angebunden, mit eingefrorenem
Snapshot/atomarer Freigabe/Doppelklick/STOP. **Nur nicht druckbare Vorpruefung**;
kein Planpunkt ist damit werkzeuguebergreifend erledigt. Aktueller Vertrag:
`FLOW-QUEUE-26.42.md`. Naechste Prioritaet: ausfuehrbarer SD-Startvertrag samt
Mesh/Overrides und echtes Stream-Steuerungsorakel, keine weitere reine
Planbibliotheksrunde. Restliche Muster unveraendert offen.

# Nächstes verbindliches Paket: echte Kalibrierungs-Druckjobs

**26.41: Geometriegrundlage fuer FLOW implementiert, aktive Druckintegration weiterhin offen.**
Siehe `FLOW-PILOT-26.41.md`; kein Schritt ist dadurch vollstaendig abgenommen. Nutzerbefunde C39-09..13 haben Vorrang
vor kosmetischer Arbeit/weiteren Kataloglisten. .39 darf nicht als deren
Erledigung dargestellt werden. Keine neue Freigaberückfrage für diese
Offline-Produktarbeit nötig; reale Bewegung erst im eigenen Testfenster.

## Warum kein mode=printing-Patch

`CALIBRATE_PA`, `CALIBRATE_PA_SMOOTH`, `FLOW_TEST`, `TEMP_TOWER_GEN` und
`RETRACT_TOWER` rendern lange Makroblöcke. Ein Zustandsflag macht daraus keine
Virtual-SD-Datei. Ein Abbruch muss die **noch nicht ausgeführten Bewegungen**
stoppen können; ein Z-/Fan-Befehl muss zwischen Dateibewegungen wirksam werden.
Die alte Teststrategie „G1 vorhanden und mode gesetzt“ wäre hierfür blind.

## In kleinen, nachweisbaren Schritten

1. Aktiven Einstieg pro Kalibrierung inventarisieren, einschließlich gedruckter
   Mesh-/Resonanz-/Bridge-/Ironing-/Sensorlos-Vorlagen. Sensor-/PID-/Probe-
   Messmakros sind keine Druckdatei und brauchen eigene Abbruch-/Busy-Verträge.
2. Bestehende Testmuster/Parameter bewahren. Zuerst FLOW_TEST als echte Datei
   über die vorhandene Idle-/RAM-Jobqueue veröffentlichen, keine automatische
   Druckauswahl/Start nach Generatorneustart. Danach PA/Angle/Smooth/Towers mit
   Vergleichsorakeln gegen die bisherigen tatsächlichen Extrusionsbewegungen.
   Nicht die ausgefeilten alten Muster durch einfache Kästchen ersetzen.
3. Gemeinsamer Kalibrierungs-Startvertrag: explizite eingefrorene Toolparameter,
   Datei/Job-ID, richtige Bett-/Hotendtemperaturen samt Limits/Wait, Homing,
   Probe/Mesh erstellen oder belastbar geladenes Profil nutzen, sichere Prime-
   und Adhäsionsschicht. Tool-Testgeschwindigkeiten dürfen nicht durch alte
   Live-/Optimierungswerte still überschrieben werden.
4. Physische Startgrundfläche jedes Objekts kennen. Mindestens 2mm anliegender
   Brim pro Grundfläche, Platz inkl. Brim prüfen, erste Adhäsionsschicht <=50%
   der normalen vorgesehenen Objektgeschwindigkeit. PA-/Smooth-Messlinien ggf.
   auf gemeinsame Basisschicht setzen, damit der untersuchte schnelle Übergang
   nicht selbst als langsame erste Schicht verfälscht wird. Keine nachträglich
   geratenen globalen Boundingbox-Skirts als Ersatz für echte Objektbrims.
5. Normaler Virtual-SD-/print_stats-Druckstatus und passende _STATE-Übergänge,
   Gesamt-/aktuelle Schicht. Eigene kleine LCD-Kalibriersteuerung zeigt Fortschritt,
   den aktuell wirksamen Testwert, Z/Babystep, Lüfter und Pause/Weiter/Abbruch.
   Z/Fan müssen wirksam bleiben; generelle Geschwindigkeit/Beschleunigung nur
   dort freigeben, wo sie den untersuchten Test nicht entwerten.
6. Erfolgs-/Cancel-/Fehlercleanup: SD-Streaming stoppen, weitere Testbewegungen
   verhindern, Temperaturen/Fan sicher behandeln, PA/Smooth/Accel/Flow/Retraction
   sinnvoll wiederherstellen, keine geplanten Pausen oder stale Testhooks in
   Folgeprints übernehmen. Abbruch während Heizwait/Homing/Mesh getrennt testen.
7. Hardware-/Materialergebnis-Snapshots und Gültigkeit trennen: Rotation/Nozzle/
   Probe vs. Materialtemperatur/Fan/Flow/PA. Ein Temperatur-/Fanwechsel darf
   vorhandene Resultate nicht heimlich „frisch“ nennen. PID-Stabilitätsprüfung
   ist etwas anderes als per Filament neue Heizungsparameter blind erzwingen.

## Harte Abnahme statt sichtbarer Schaltflächen

- Jede Datei darf erst nach vollständiger Prüfung/atomarer Veröffentlichung
  „bereit“ werden; Pfade/Kollisionen/Neustart/fehlende Firmware-Reihenfolge
  abfangen, alte Ausgaben erhalten, keine automatische Wiederholung.
- Eingaben -> tatsächlich geschriebene G-Code-Parameter für alle Tools belegen,
  nicht nur SAVE_VARIABLE/Menünamen vergleichen. Material-/Hardware-Vorgänger
  sowie explizite Overrides müssen im Jobmanifest nachvollziehbar sein.
- Integriertes Stream-Orakel: Druckstatus aktiv; mitten im Body Pause, Z+- und
  Lüfteränderung, Fortsetzen und Abbruch; nach Cancel keine weitere XY/E-
  Testbewegung. Negativmutation mit dem alten Direktskript MUSS scheitern.
- Erstschichtorakel pro Objekt/Schicht für Extrusionsfeed, Brimbreite/-Kontakt,
  Anker und Bettenvelope. Bei PA Geschwindigkeitswechsel oberhalb der Basis
  unverändert; bei Flow Messkontur nicht versehentlich zu massiver Wand ändern.
- Beide Engines, alte Muster-/Sicherheits-/Queue-/Start-/Pause-/Endtests,
  LCD/Web-Datenexport, Handbuch/PDF und Regressions-CI zusammen nachziehen.
- Offline erfolgreich heißt noch nicht realer Z-/Haftungs-/Abbruchnachweis;
  das Feldprotokoll muss separat aufführen, welche der obigen Schritte am
  Zielgerät tatsächlich ausprobiert wurden.
