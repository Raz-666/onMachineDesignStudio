# Getrennte LIVE-Beschleunigungsregler

Nutzerentscheidung: Acc (`SET_GLOBAL_ACCEL`) ist der globale Basiswert fuer
Segmente ohne eigenen Feature-/Travelwert. Eigene Featurewerte gewinnen gegen
den Basiswert; Feat x skaliert Feature- und Travelwerte. Acccap
(`SET_LIVE_ACCEL`) ist unabhaengig davon eine obere Grenze fuer alle Kandidaten:
Datei-M204, global, Feature und Travel. Die Begrenzung gilt auch bei As sliced;
gespeicherte Featurewerte gelten dort weiterhin nicht. M204 S sowie P/T werden
unterstuetzt, P/T wie in Klipper auf das Minimum reduziert. Ein zuletzt von einem abgefangenen
M204 angeforderter Wert kann beim Verlassen eines Features wiederkehren.

Acccap setzt beim Einstellen den nativen Wert auf das kleinere von aktuellem
Wert und Cap, erhoeht ihn also nicht. Wird die Grenze erhoeht, kann erst ein
spaeterer anwendbarer Beschleunigungsbefehl den nativen Wert wieder erhoehen.
`RELEASE_LIVE_ACCEL_CAP` bzw. Live > Motion > Velocity > Acccap release loescht nur den
Cap, ohne unmittelbaren nativen Effekt. `_LIVE_RESET` setzt Basis und Cap beim
Start/Ende/Abbruch zurueck. Die LCD-Zeile Eff und PARAM_SOURCES zeigen den
nativen Zustand bzw. den Cap. Die Kalibrier-SD-Sperre verhindert die Setter
auch bei erkanntem Dateipraefix vor BEGIN.

Validierung endlich/positiv und nativer Aufruf vor Spiegelcommit; teilweise
Effekte nach einer nativen Exception, nachfolgende RAM-/Save-Fehler und
Prozessabbrueche sind nicht transaktional zurueckgerollt. Der M204-Dedupe
vergleicht den aktuellen toolhead-Status, nicht einen moeglicherweise veralteten
Spiegel. Unbekannte/ungueltige M204-Formen werden an Klipper weitergereicht.

Die Regeln gelten nur fuer die hier erfassten Makropfade. Direkte M99204- oder
SET_VELOCITY_LIMIT-Befehle, einzelne Wartungsroutinen, Fremdmakros und externe
Schreiber koennen sie umgehen. Keine MCU-/Hardwaregrenze, kein Schutz gegen
Rohbefehle, keine Aussage ueber die installierte Klipperversion oder sichere
Bewegung. Tests laufen offline mit dem gepinnten G-Code-Parser und simuliertem
Toolhead; es wurden keine Drucker bewegt.
