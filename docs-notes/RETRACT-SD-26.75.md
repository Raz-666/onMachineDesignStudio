# Retract Tower als separat bestaetigter SD-Druck (.75)

## Bedienung

Makros und Watcher gemeinsam aktualisieren/neustarten. Im vorhandenen
`[virtual_sdcard]` muss `on_error_gcode` sowohl `TURN_OFF_HEATERS` als auch
`_FLOW_SD_ERROR` enthalten; vorhandene Fehleraktionen behalten, keine zweite
Sektion anlegen. Hardware-Bettgrenzen und bed_mesh sind erforderlich.

Unter `Maintenance > Retract Tower` Werte einstellen, **SD erstellen (2x)**,
dann erst **SD Start (2x)**. Die erste Bestaetigung gilt nur fuer genau diesen
Snapshot, Aenderungen verlangen erneute Bestaetigung. Die Erstellung erzeugt
weder Heiz- noch Bewegungsbefehle am Drucker und startet keinen Druck.
Globale FIFO wie Flow/Smooth/PA, RAM/Idle/STOP/SKIP/ACK ohne Replay nach Neustart.
Queue/Unlock stehen weiterhin unter Flow Cal./Gen jobs bereit.

Dateien: `Retract/Retract-V0001a-Tower--N6.gcode`, atomar versioniert, keine
Ueberschreibung. `Kalib SD Steuerung` zeigt Phase/Layer/Messblock und R-Wert;
Z/Fan/Pause/Weiter/zweifach bestaetigter Abbruch bleiben bedienbar. Homing und
Mesh sind nur an nativen Befehlsgrenzen unterbrechbar, kein behaupteter
sofortiger MCU-Stopp. M112 bleibt Notfallweg.

Nach vollstaendigem Erfolg setzt **Best** den Wert aus dem abgeschlossenen
Snapshot als Retract-Laengenoverride. Spaetere Aenderungen an START/STEP/BLOCKS
aendern dieses Resultat nicht. Kein neues Erfolgsresultat nach Abbruch,
Meshfehler oder fehlgeschlagener Zustandsrestaurierung.

Konsole: `RETRACT_PRINT_CREATE BLOCKS=2 BLOCK=1`, getrennt zweimal
`FLOW_SD_START CONFIRM=1`, nach Erfolg `RETRACT_SD_RESULT BLOCK=2`.
`RETRACT_TOWER` und `RETRACT_TOWER_RESULT` bleiben ausdrueckliche Legacy-
Direktaufrufe, nicht der neue unterbrechbare LCD-Ablauf.

## Parameter und Geometrie

START .5 / STEP .5 / BLOCK 5 / BLOCKS 6 / DIST 40 / TOWER 10 /
RETRACT_SPEED 40 / LAYER .2 / SPEED 50 / TRAVEL_SPEED 150 /
EXTRUDER 210 / BED 60 / ACCEL 3000 / CENTER_X und CENTER_Y 110.
WIDTH=0 bedeutet wie bisher automatisch Duesendurchmesser mal 1.15.
Explizit vor gespeichert vor Legacy-Default. Anders als PA bleibt LAYER=.2
auch bei anderer Duese der Retract-Legacy-Default, wird aber gegen die
Duesenhoehe validiert. Keine stille Ersatzgeometrie bei ungueltigen Werten.

Zusaetzlich FLOW/PA/SMOOTH/VEL/SCV/MCR. Ohne explizite Vorgabe friert der
Producer aktuelle PA/Smooth sowie aktivierte Flow-/Velocity-/SCV-/MCR-
Overrides ein (sonst aktuelle Hardwarewerte). Manuelle G1 E-Retracts testen
die eingefrorene Laenge; keine Umschreibung auf G10/G11.

Die zwei quadratischen Masten behalten Legacy-XY, E-Rundung, Feed-Ausdruecke
auch mit Dezimalgeschwindigkeiten und die vollstaendige Retract/Cross/Hop/
Unretract-Folge. Pro Block exakt `int(BLOCK/LAYER)` Schichten wie bisher;
Manifest benennt Schichten und tatsaechliche Blockhoehe ausdruecklich.
BLOCK muss daher kein ganzzahliges Vielfaches von LAYER sein. Z aus der
tatsaechlichen Schichtzahl, nicht aus einer erfundenen Vollhoehe.

Neu: je Mast ein kontaktierender 2mm-Brim auf der ersten Schicht, getrennte
nicht ueberlappende Inseln; der Brim druckt nicht nochmals die nominelle
Mastkontur. Erste Schicht inkl. Brim mit halbem Messfeed. Keine zusaetzliche
Basisschicht, also kein Versatz der Messhoehen. Die alte Prime-Linie mit
unaufgeholtem E-2 entfällt; vor jeder XY-Extrusion ist E-Schuld ausgeglichen.
800 Schichten, 2 MiB, Hardware-Z-/Bett-/Duesen-/Temperatur-/Bewegungsgrenzen;
zu grosse Bereiche werden abgelehnt, nicht passend gemacht. START/STEP,
LAYER und Mastkoordinaten unterliegen der Legacy-Praezision, ACCEL ganzzahlig.

Erfolg/Cancel/Fehler: Heizer aus, PA/Smooth/Velocity/Accel/SCV/MCR und
Gcode-Zustand ohne Rueckfahrbewegung restaurieren. Beide Postprozessoren
behalten versiegelte Retract-SD-Dateien selbst bei erzwungenem Rewrite bytegleich.

## Nachweis und offene Aufgaben

Tests vergleichen den tatsaechlichen alten Makroausdruck mit SD-XY/E/Feeds,
pruefen jede manuelle Retractfolge, Brimkontakt mit vier Duesen, erste Schicht,
E-Bilanz, Ablehnungen, atomare Publikation, FIFO und zwei Bestaetigungen.
Die gepinnten echten Klipper-Dispatch/VirtualSD/PauseResume-Implementierungen
laufen mit simulierten Geraeten: Erfolg, Pause/Z/Fan/Weiter/Abbruch an mehreren
Phasen, fehlender Helper, Hardwarewechsel, Watcher-Startfenster und Fehler.
Das ist keine physische Haftungs-/Druck-/MCU-/Montageabnahme.

C39/MASTER/A38 sind global nicht fertig. Temperatur-/weitere Kalibriermuster
bleiben offen; 32607/93061 bleiben ohne Quellersatz oder Toleranzerweiterung
BLOCKED. Kein vollstaendiger neuer Botanicals-Drucksatz wird behauptet.
