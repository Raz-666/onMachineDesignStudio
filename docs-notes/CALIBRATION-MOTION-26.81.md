# SD-Kalibrierung: Live-Bewegung und Flow vor jeder Nebenwirkung sperren (.81)

## Nachgewiesene Umgehungen

M204/M220/M221 waren bereits waehrend SD-Kalibrierungen gesperrt. Einige
uebergeordnete Live-Makros umgingen diese Ebene aber ueber direktes
SET_VELOCITY_LIMIT: Beschleunigung, Geschwindigkeitskap, Minimum Cruise Ratio
und Square Corner Velocity konnten waehrend eines eingefrorenen Messdrucks
veraendert werden. Die alten Infill-Setter hatten denselben Beschleunigungsweg.
Andere Setter schrieben live_velocity, global_flow, L1-Flags oder
ovf_accel_pct bereits VOR dem gesperrten M-Befehl. Der direkte Faktor blieb
dann zwar unveraendert, aber die angeblich abgewiesene Eingabe blieb als
Live-/Folgedruck-Einstellung zurueck.

Zwei negative Tests verwenden die exakt aus .80/64da047 uebernommenen geparsten
Gcode-Bodies, nicht erfundene alte Logik: native Limitveraenderung einerseits,
Status-/Praeferenzschreiben trotz bereits gesperrtem M220/M221 andererseits.
Die Fixture testfixtures/calibration_live_setters_26_80.cfg ist nur ein
Fehlerzeuge, keine zu installierende Druckerkonfiguration.

## Begrenzter neuer Vertrag

Diese zehn oeffentlichen Setter lehnen bei active ODER abort_pending ODER
cleanup_pending jede Aenderung ab, bevor sie Parameter auswerten, andere
Setter aufrufen, Status/Praeferenzen schreiben oder native Limits setzen:

- SET_GLOBAL_SPEED
- SET_GLOBAL_ACCEL
- SET_GLOBAL_ACCEL_PERCENT
- SET_LIVE_ACCEL
- SET_LIVE_VELOCITY (VELOCITY, PERCENT und beide gemeinsam)
- SET_LIVE_MINIMUM_CRUISE_RATIO
- SET_LIVE_SQUARE_CORNER
- SET_FLOW_RATE
- SET_INFILL_SPEED (historischer Konsolenweg)
- SET_INFILL_ACCEL (historischer Konsolenweg)

Die Meldung lautet **Kalib SD: Bewegung/Flow eingefroren - keine Live-Aenderung**.
Das gilt fuer Flow, Smooth, PA, Retract, Temp und Iron: laufende Datei, Benutzer-
pause und Heiz-/Kuehlgate sowie fehlgeschlagener Cancel oder Cleanup. Jede der
beiden Fehlersperren reicht auch ohne active-Flag oder typische Phase aus.
Die acht aktuellen zentralen LCD-Regler verweisen auf diese geschuetzten
Makros; die zwei historischen Infill-Setter werden separat mitgeprueft.

Sobald eine normale Kalibrierung sauber abgeschlossen oder abgebrochen ist,
funktionieren diese Regler wieder. Normale Nicht-Kalibrierdrucke (printing,
paused und idle) behalten ihre bisherigen Einstellungen, Clamps und
Persistenzregeln. Auch eine Installation ohne _FLOW_SD behaelt den bisherigen
Live-Setter-Vertrag. Z/Fan im Kalibrier-Steuermenue bleiben im gueltigen Druck- /
Pausenzustand verfuegbar; waehrend Fehlersperren gelten unveraendert .79/.80.

Dies ist KEINE globale Zugriffskontrolle fuer alle Konsolenbefehle. Native
SET_VELOCITY_LIMIT-/M99xxx-Aliase, SET_GCODE_VARIABLE und absichtliche interne
Aufrufe nicht zum Umgehen der Kalibriersteuerung verwenden. Das gesamte
Vor-Druck-Override-/Feature-Konfigurationssystem wird hier nicht neu gesperrt
oder umgebaut. Die hier behauptete Nebenwirkungsfreiheit gilt fuer genau die
oben benannten zehn Setter, nicht fuer jeden beliebigen Einstellungsbefehl.
Interne native Befehle fuer Dateiaufbau und bewegungslosen Restore bleiben
unveraendert, damit die eingefrorenen Werte korrekt gesetzt/zurueckgegeben werden.

## Bedienung und Nachweise

Fuer andere Messgeschwindigkeit/Flow/Limits den Lauf ordnungsgemaess beenden,
neu konfigurieren, neue SD-Datei erstellen und separat bestaetigt starten.
Bei Stopp/Wiederherstellung offen zuerst Ursache beheben und Cancel erneut
versuchen; keine Sperrvariable manuell zuruecksetzen. Makros gemeinsam
aktualisieren und neu starten; nach Neustart Dateien neu erzeugen.

Die neue Suite prueft alle sechs Werkzeuge und zwoelf Befehlsvarianten in
Pause, am realen laufenden Reader, an beiden Heizgates und bei beiden injizierten
Fehlersperren. Statusmutationen fuer isolierte Latches und Infill-Featurezweige,
LCD-Zuordnung, normale nichtkalibrierte Zustands-Doppelgaenger, fehlendes SD-
Makro, Freigabe nach Cancel/Erfolg und Z/Fan sind ausdruecklich getrennt.
Gepinnte echte Klipper-Dispatch-/VirtualSD-/PauseResume-Implementierungen mit
simulierten Geraeten und Statusplumbing; keine physischen Druckversuche.

Keine Messgeometrie, Gcode-Produzenten, FIFO, Ergebnisformel, Heizfenster oder
Bauteiltoleranz geaendert. Keine physische Druck-/Haftungs-/Passungs-/Montage-
freigabe und kein Hardware-Heizschutz- oder MCU-Stoppzeit-Zertifikat.
MASTER/A38/C39/Botanicals bleiben global offen, 32607/93061 weiter BLOCKED.
