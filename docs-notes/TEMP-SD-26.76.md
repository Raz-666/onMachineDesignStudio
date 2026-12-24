# Temperatur-Tower als separat bestaetigter SD-Druck (.76)

## Bedienung und Einrichtung

Makros und Watcher gemeinsam aktualisieren/neustarten. Im vorhandenen
`[virtual_sdcard]` muss `on_error_gcode` `TURN_OFF_HEATERS` und `_FLOW_SD_ERROR`
enthalten; andere Fehleraktionen erhalten, keine doppelte Sektion anlegen.
Explizite Hardware-Bettgrenzen, bed_mesh und passende Heizer sind Pflicht.

`Maintenance > Temp Tower`: fuer den eigenstaendigen Tower die ttg-Felder
Start/Step/Blockhoehe/Blockzahl einstellen, **SD erstellen (2x)**, danach
getrennt **SD Start (2x)**. Aenderungen zwischen Erstellen-Klicks erfordern
neue Bestaetigung des gesamten Snapshots. Erstellung heizt/bewegt/startet
nichts. Globale FIFO wie Flow/Smooth/PA/Retract, RAM/Idle/STOP/SKIP/ACK ohne
Neustart-Replay. Queue/Unlock bleiben unter Flow Cal./Gen jobs erreichbar.
Dateien: `Temp/Temp-V0001a-Tower--N5.gcode`, atomar versioniert, nie ueberschreiben.

Im Hauptmenue `Kalib SD Steuerung`: Phase, Layer, Messblock/Temperatur,
Pause/Weiter, Z/Fan und bestaetigter Abbruch. Auch das Abkuehlen zwischen
Bloecken ist ein echter, abbrechbarer SD-Wartezustand. Homing/Mesh wirken
nur an nativen Befehlsgrenzen unterbrechbar, kein sofortiger MCU-Stopp;
M112 bleibt Notfallweg. Keine physische Druck-/Haftungsabnahme behauptet.

**Best** setzt nach vollstaendigem Erfolg die Temperatur aus dem abgeschlossenen
Snapshot als Hotend-Override fuer erste und folgende Schichten. Spaetere
Aenderungen an START/STEP/BLOCKS beeinflussen das Ergebnis nicht. Kein neues
Erfolgsresultat nach Cancel, Heiz-/Kuehl-Timeout, Probe- oder Restorefehler.

Konsole: `TEMP_PRINT_CREATE BLOCKS=2 BLOCK=1`, getrennt zweimal
`FLOW_SD_START CONFIRM=1`, nach Erfolg `TEMP_SD_RESULT BLOCK=2`.
Die bisherige Bandsteuerung fuer geslicte Dateien (`TEMP_TOWER_START/STOP`)
und die direkten `TEMP_TOWER_GEN/RESULT` bleiben Legacy-Funktionen; sie sind
nicht der neue eigenstaendige SD-Druck und werden nicht automatisch gestartet.

## Eingefrorener Vertrag

Defaults aus dem alten Tower: START 220, STEP -5, BLOCK 10, BLOCKS 5,
SIZE 30, LAYER .2, FAN 100, SPEED 50, BED 60, ACCEL 3000, CENTER_X/Y 110.
WIDTH=0 nutzt Duese mal 1.15. Explizit vor gespeichert vor Legacy-Default.
LAYER bleibt der alte .2-Default, auch bei anderer Duese; unpassende Hoehen
werden abgelehnt. START/STEP ganzzahlig, STEP ungleich 0, beide Richtungen.
Kein stilles Runden oder Kuerzen eines angeforderten Bereichs.

Zusaetzlich FLOW/PA/SMOOTH/RLEN/RSPD/VEL/SCV/MCR; ohne Vorgabe aktuelle
PA/Smooth und aktivierte Flow-/Retract-/Motion-Overrides, sonst Hardwarewerte.
Die konfigurierte min_extrude_temp wird ebenfalls eingefroren und vor Start
gegen die aktuelle Konfiguration verglichen. Jede Blocktemperatur liegt
zwischen max(170, min_extrude_temp+5) und min(280, max_temp-5).

Hohle Quadratkontur mit unveraenderten Legacy-XY/E/Dezimalfeeds, pro Block
`int(BLOCK/LAYER)` Schichten. Manifest nennt tatsaechliche Blockhoehe und
Schichtzahl. Keine zusaetzliche Basisschicht, kein Messhoehenversatz.
Kontaktierender 2mm-Brim statt Prime-Linie mit unaufgeholter E-2-Schuld.
Erste Schicht inklusive Brim halber Messfeed, Fan auf L1 aus, ab L2
angeforderter Fan; spaetere Live-Fan-Bedienung bleibt moeglich.

Vor jedem Block: M400, ausgeglichener Retract und Z+2, dann Temperatur setzen
und Heizen **oder Kuehlen** bis innerhalb 2 Grad abwarten. Der gemeinsame
nichtblockierende Heat-Gate pausiert den SD-Reader, prueft Zielveraenderung
und bricht nach maximal 900 Pollticks ab. User-Pause bleibt bis Weiter
wirksam. Vor positiver Extrusion muessen Hotend-/Bettziele dem Snapshot
entsprechen, Ist-Hotend maximal 3 Grad vom Testwert abweichen. Ein Verlassen
des Fensters erzeugt Fehlerabbruch, keinen falsch beschrifteten Testblock.

Normale Live-Hotend-/Bettfelder sowie M104/M109/M140/M190 duerfen waehrend
Temp SD keine anderen Ziele setzen. S0 in diesen vier M-Befehlen bricht den
Kalibrierdruck sicher ab, statt einen Endlos-Wartezustand zu erzeugen.
Direkte native Konsolenmanipulation bleibt kein empfohlener Bedienweg;
veraenderte Ziele werden am Heat-Gate/vor positiver Extrusion erkannt.
PA/Smooth-Liveeingriffe bleiben wie bei den anderen SD-Tests gesperrt.

800 Layer/2MiB sowie Hardware-Bett/Z/Duese/Temperatur/Motion-Grenzen;
ungueltige Werte werden abgelehnt, nicht passend gemacht. Erfolg/Cancel/
Fehler: Heizer aus, PA/Smooth/Velocity/Accel/SCV/MCR und vorherigen Gcodezustand
ohne Rueckfahrbewegung restaurieren. Beide Postprozessoren erhalten den
versiegelten Temp-SD-Stream auch bei erzwungenem Rewrite bytegleich.

## Umfang

Unabhaengiger Vergleich mit dem tatsaechlichen Legacy-Makro, beide
Temperaturrichtungen, Brimkontakt mit vier Duesen, E-Bilanz, Parameter-/
Hardwareablehnungen, atomare Publikation, FIFO und Doppelklick-Vertrag.
Echte gepinnte Klipper-Dispatch/VirtualSD/PauseResume-Implementierungen mit
simulierten Geraeten fuer Heizen/Kuehlen, Pause/Z/Fan/Weiter/Cancel, Timeout,
Zielmanipulation, Hardwarewechsel, Watcherfenster, Probe-/Restorefehler und
abgeschlossene Ergebnis-Snapshots. Keine physische Druck-/Montagefreigabe.

MASTER/A38/C39 und alle Botanicals bleiben global offen. 32607/93061 bleiben
BLOCKED, ohne Quellersatz oder neue Toleranzen. Weitere Kalibriermuster sind
nicht durch diesen einzelnen Werkzeugpfad automatisch fertiggestellt.

Zusaetzlicher Fehlerfix: Retract SD (.75) las beim Abschluss irrtuemlich
`print_stats.current_layer` statt Klippers echtem `print_stats.info.current_layer`.
.76 korrigiert dies und prueft den Status-Doppelgaenger gegen die unveraenderte,
gepinnte Upstream-Datei print_stats.py. Ein Negativtest weist den alten flachen
Zugriff nach; die bisherigen .75-Simulationen allein hatten diesen API-Fehler
nicht erkannt. Kein frueherer physischer Erfolg wird daraus abgeleitet.
