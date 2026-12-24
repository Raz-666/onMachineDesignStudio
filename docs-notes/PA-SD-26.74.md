# PA als echter, separat bestaetigter SD-Druck

## Bedienung und Einrichtung

1. Makros **und** Watcher aktualisieren/neustarten. Im eigenen vorhandenen
   `[virtual_sdcard]` den Fehlerpfad `on_error_gcode` mit `TURN_OFF_HEATERS` und
   `_FLOW_SD_ERROR` einrichten, vorhandene Fehleraktionen erhalten. Keine zweite
   Sektion anlegen. Ohne passenden Hook/bed_mesh/Hardware kein Heiz-/Druckstart.
2. `Maintenance > PA Cal.`: Werte und Pattern LINES/ANGLE waehlen. BASE 1..10,
   Default 3. Die direkte Legacy-Konsole kann weiterhin BASE=0, der SD-Pfad
   bewusst nicht. Zu grosse/ungueltige Bereiche werden abgelehnt, **nicht** wie
   beim alten ANGLE-Makro auf weniger Messwerte reduziert.
3. **SD erstellen (2x)**: bestaetigt den gesamten Snapshot. Aenderungen zwischen
   den Klicks verlangen eine neue Bestaetigung. Gemeinsame globale FIFO mit
   Flow/Smooth, RAM/Idle/STOP/SKIP/ACK und Neustart ohne Request-Replay.
   Dateierstellung heizt/bewegt/startet nichts. Wartestatus/Unlock weiterhin
   unter Flow Cal., keine zweite konkurrierende Queue.
4. **SD Start (2x)**, gebunden an die erstellte Datei. Ausgaben z.B.
   `PA/PA-V0001a-LINES--N10.gcode` oder `PA-V0002a-ANGLE--N3.gcode`.
   Versioniert, atomar, keine bestehenden Dateien ueberschreiben.
5. Im Hauptmenue **Kalib SD Steuerung**: Phase/Layer/Messlinie/PA, Z, Fan,
   Pause/Weiter und bestaetigter Abbruch. Homing/Mesh sind nur an nativen
   Befehlsgrenzen unterbrechbar, kein sofortiger physischer MCU-Stopp. M112
   bleibt Notfallweg. Keine Hardware-/Haftungs-/MCU-Nachlaufabnahme behauptet.
6. Nach vollstaendigem Erfolg: **Best line**, berechnet aus dem abgeschlossenen
   SD-Snapshot. Nachtraeglich editierte Start-/Step-Felder aendern das Resultat
   nicht. Cancel, Mesh-/Cleanupfehler koennen kein neues Erfolgsresultat speichern.

Konsole: `PA_PRINT_CREATE LINES=3 PATTERN=ANGLE BASE=1`, dann getrennt
`FLOW_SD_START CONFIRM=1` zweimal. Ergebnis `PA_SD_RESULT SEG=2`.
`CALIBRATE_PA` bleibt als ausdruecklicher Legacy-Direktaufruf erhalten, nicht
als angeblich gleichwertiger unterbrechbarer SD-Pfad.

## Parameter- und Geometrievertrag

Explizit vor gespeichert vor bisherigen Defaults bzw. Duesen-/Hardwarewerten.
LINES/ANGLE-Messkoordinaten, E-Rundung und Feeds werden gegen den tatsaechlichen
alten Makroausdruck geprueft. Anzahl/Bereich unveraendert. Zusätzliche Haftbasis
und kontaktierender 2mm Brim, L1-Extrusion maximal halber langsamster Messfeed.
Jede Messung liegt ueber der vollstaendigen nominalen Basis. Retract/Hop/Recover
vor jeder Messlinie, ausgeglichene E-Schuld, kein doppeltes Prime.

TEMPERATURE/BED (als TEMP/BED), START/STEP/LINES, LINE_LEN, SLOW/FAST/ACCEL,
LAYER/SPACING, BASE/PATTERN/WIDTH. Zusaetzlich SMOOTH/FLOW/RLEN/RSPD/VEL/SCV/MCR.
Ohne expliziten Wert friert die Makroseite die aktivierten Flow-/Retract-/
Velocity-/SCV-/MCR-Overrides ein, sonst aktuelle Hardware-/Firmwarewerte.
Smooth aus dem aktuellen Extruderstatus. Rueckgewinnung wie bisher mit halber
Retract-Geschwindigkeit. Keine neue automatische Material-/Resultatvererbung.
PA-/Smooth-Liveeingriffe und PA_RESULT sind waehrend des SD-Tests gesperrt,
Z/Fan bleiben bedienbar. Erfolg/Cancel restaurieren PA/Smooth, Velocity/Accel/
SCV/MCR und den vorherigen Gcode-Zustand ohne Rueckfahrbewegung. Heizer aus.

Neue Schema-4-Anfrage, Tool PA. Der erste Helper `_PA_SD_BEGIN` muss vorhanden
sein, bevor gemeinsame Heiz-/Movezeilen laufen. Beide Postprozessoren erkennen
den versiegelten PA-Header und veraendern diese Dateien auch bei erzwungenem
Metadaten-/Retract-Umbau nicht. Normale Generator-Goldens bleiben separat.

## Umfang und verbleibende Aufgaben

Neue Tests: unabhaengiges Alt-Makroorakel fuer beide Pattern, nominale
Bead-/Basissupportpruefung mit vier Duesen, E-Bilanz, Range-/Bett-/Parameter-
Ablehnungen, atomare Publikation und unveraenderte Engines, echte gepinnte
Klipper-Dispatch-/VirtualSD-/PauseResume-Zustandsmaschinen mit simulierten
Geraeten. Pause/Z/Fan/Resume/Cancel, Startfenster, fehlender Helper, Hardware-
wechsel, Probe-/Cleanupfehler, Ergebnis-Snapshot und FIFO-Handshake.

C39-09..12 erhalten damit einen weiteren implementierten Werkzeugpfad, sind
**global nicht abgeschlossen**: Temperatur-/Retract-/weitere Kalibriermuster
und C39-13/MASTER/A38 bleiben Auftrag. 32607/93061 bleiben BLOCKED, die
neuen Geometrieexperimente sind nicht in Produktion uebernommen. Kein fertiger
Botanicals-Komplettsatz und keine physische Druck-/Montagefreigabe.
