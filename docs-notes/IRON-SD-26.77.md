# Ironing-Karten als separat bestaetigter SD-Druck (.77)

## Einrichtung und Bedienung

Makros und Watcher gemeinsam aktualisieren/neustarten. Im vorhandenen
`[virtual_sdcard]` muss `on_error_gcode` `TURN_OFF_HEATERS` und `_FLOW_SD_ERROR`
enthalten; andere Fehleraktionen erhalten, keine zweite Sektion anlegen.
Explizite Hardware-Bettgrenzen, bed_mesh und passende Heizer sind Pflicht.

`Maintenance > Ironing Cal.`: Temperatur, Basisschichten und Kartenzahl
waehlen, **SD erstellen (2x)**, danach getrennt **SD Start (2x)**.
Der gesamte Snapshot muss zwischen den Erstellen-Klicks identisch bleiben.
Globale FIFO mit Flow/Smooth/PA/Retract/Temp, RAM-/Idle-/STOP-/SKIP-/ACK-
Vertrag ohne Neustart-Replay. Erstellung heizt/bewegt/startet nichts.
Dateien: `Iron/Iron-V0001a-Cards--N3.gcode`, atomar versioniert, nie ersetzt.
Queue/Unlock unter Flow Cal./Gen jobs, gemeinsame Drucksteuerung im
Hauptmenue **Kalib SD Steuerung**: Karte/Flow/Speed, Phase, Layer,
Pause/Weiter, Z/Fan und bestaetigter Abbruch.
Homing/Mesh sind nur an nativen Befehlsgrenzen unterbrechbar, kein sofortiger
physischer MCU-Stopp; M112 bleibt Notfallweg. Keine physische Druckabnahme.

**Best** zeigt `IRON_SD_RESULT CARD=n` aus dem abgeschlossenen Snapshot.
Es setzt KEINE Overrides. Spaeter geaenderte Menuewerte aendern das Resultat
nicht. Flow ist Prozent einer Vollinie (zusaetzlich zum eingefrorenen
Gesamtflow), Speed absolut in mm/s, kein relativer Feature-Speed-Prozentwert.
Uebertragung in den Slicer separat entscheiden. Bei Druckbeginn wird der
vorherige SD-Ergebnisdatensatz ungueltig; kein neues Erfolgsresultat nach
Cancel, Heiztimeout, Probe-, Extrusionsfenster- oder Restorefehler.

Konsole: `IRON_PRINT_CREATE CARDS=3 START_LAYER=2`, dann separat zweimal
`FLOW_SD_START CONFIRM=1`. Ohne CONFIRM bleibt Erstellen wie bei den anderen
Produzenten ein bewusster Konsolen-Einzelbefehl. Parameter: TEMP/BED, CARDS,
START_LAYER, LAYER, LEN/WID/WIDTH, ACCEL/PSPEED, F1..F6/S1..S6 sowie
FLOW/PA/SMOOTH/RLEN/RSPD/VEL/SCV/MCR. Aktive Motion-/Flow-/Retractwerte
werden beim Erstellen eingefroren. Gespeicherte iron_cal-Werte liefern die
bekannten Menuevorgaben; explizite Parameter haben Vorrang.

## Geometrie: bewusst kein neues vollflaechiges Ironing-Muster

Unveraendert gegen das echte bisherige `IRONING_CAL` geprueft:
- 1..6 Karten, 8mm Abstand, X ab 10, Y ab 10; Kartenlaenge
  `round(min((195-8*(CARDS-1))/CARDS,LEN),1)`. Dies ist die bestehende explizite
  Layoutregel, keine neue stillschweigende Bereichskuerzung.
- Messhoehe `(START_LAYER+1)*LAYER`, 1..30 Basisschichten.
- `int(int(WID/WIDTH)/2)+1` Messlinien, halber Linienabstand, gerundete
  Y-Schritte, E-Rundung und dezimaler Legacy-Messfeed bleiben erhalten.
- Das ergibt nur einen **Messstreifen**, NICHT vollflaechiges Buegeln der Karte.
  Es wird weder eine fehlende Vollflaeche erfunden noch als vorhanden behauptet.

Bewusst geaenderte Haftbasis: dichte durchgehende Raster plus Rand statt
Legacy-Raster mit Leerfahrten. Alle Karten schichtweise drucken, nicht jede
Karte bis oben mit anschliessendem Z-Reset. Eine Linienbreite Stuetzrand,
kontaktierender 2mm-Brim, erste Schicht halber Basisfeed/Fan aus, ausgeglichene
Retracts und Z-Hops, keine Prime-Linie mit unaufgeholter Extrusionsschuld.
Messbahnen liegen vollstaendig auf der dichten Basis. Frisches Bettmesh.

Temperatur-/Hardware-/Duesen-/Bett-/Z-/Motiongrenzen werden geprueft;
ungeeignete Bettgroesse wird abgelehnt, das Legacy-Layout nicht verschoben.
Maximal 50000 Moves und 4MiB Stream. Ungueltige Werte/ungeeignete Praezision
werden abgelehnt, nicht geklemmt. Keine stille Kuerzung der Kartenzahl.

Heizgates pausieren den SD-Reader, statt in M109 zu blockieren. Temperaturen,
PA/Smooth, Motion und Gesamtflow sind eingefroren. Normale Live-Temperatur-
felder sowie M104/M109/M140/M190 ersetzen keine Testwerte; S0 bricht ab.
Vor positiver Extrusion muessen Hotend-/Bettziele dem Snapshot entsprechen,
Ist-Hotend maximal 3C abweichen. Z/Fan bleiben bedienbar. Direkte native
Konsolenmanipulation ist kein empfohlener Bedienweg. Erfolg/Cancel/Fehler:
Heizer aus, Gcodezustand ohne Rueckfahrbewegung und PA/Smooth/Velocity/Accel/
SCV/MCR restauriert. Beide Postprozessoren erhalten den Stream bytegleich.

Der alte Konsolenpfad `IRONING_CAL`/`IRONING_RESULT` bleibt getrennt erhalten;
seine historischen Snapshotvariablen sind kein Beleg fuer einen SD-Abschluss.
Der LCD-Best-Eintrag liest ausschliesslich `iron_sd_result`.

## Nachweisgrenzen

Unabhaengige Legacy-Messbahnen-Oracle, Flaechen-/Brim-/Stuetztests auf vier
Duesen, Parameter-/Budgetablehnungen, atomare Publikation/FIFO und echte
gepinnte Klipper-Dispatch/VirtualSD/PauseResume-Implementierungen mit
simulierten Geraeten. Layerzugriff `print_stats.info.current_layer` einschliesslich
negativer Mutationen. Heizgates, Pause/Z/Fan/Weiter/Cancel und fehlerhafte
Snapshots/Hardware/Temperaturen/Probe/Restore werden getrennt geprueft.
Das ist keine physische Druck-, Haftungs-, Passungs- oder Montagefreigabe.

MASTER/A38/C39 und alle Botanicals bleiben global offen; 32607/93061 bleiben
BLOCKED, ohne Quellersatz oder neue Toleranzen. Weitere Kalibriermuster sind
nicht durch diesen einzelnen Werkzeugpfad automatisch abgeschlossen.
