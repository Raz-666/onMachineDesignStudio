# Einheitlicher Temperaturschutz fuer sechs SD-Kalibrierungen (.78)

## Korrektur und Bedienung

Flow, Smooth, PA, Retract, Temp und Iron verwenden denselben SD-Lebenszyklus.
Bisher waren die Live-Temperatursperre und das Extrusionsfenster aber nur fuer
Temp/Iron aktiv. Die anderen vier Werkzeuge konnten dadurch mit einem anderen
Heizziel weiterlaufen, obwohl die SD-Datei einen eingefrorenen Test beschrieb.
.78 schliesst diese Luecke fuer **alle aktiven gemeinsamen SD-Kalibrierungen**.

- M104/M109/M140/M190 setzen waehrend dieser Tests keine anderen Heizziele.
  **S0 in jedem dieser vier Befehle bricht den gesamten Kalibrierdruck ab**, mit
  beiden Heizern aus und ohne weitere Dateibewegungen nach dem Abbruch.
- SET_LIVE_HOTEND_TEMP und SET_LIVE_BED_TEMP bleiben waehrend des Tests gesperrt,
  auch in Benutzerpause. Keine Speicherung eines neuen Material-Overrides.
- Z und Fan bleiben ueber Kalib SD Steuerung bedienbar. Pause/Weiter und
  bestaetigter Abbruch funktionieren unveraendert.
- Vor jeder positiven Extrusion muessen Hotend- und Bettziel jeweils innerhalb
  0,5C des aktuellen eingefrorenen Testziels liegen, Hotend-Ist innerhalb 3C und
  Klippers can_extrude wahr sein. Die bekannten Fenster werden nicht erweitert.
  Die Pruefung formuliert eine positive Erlaubnis: NaN/ungueltiger Temperatur-
  status darf nicht durch einen Vergleich mit > an der Sperre vorbeigelangen.
- Verletzung des Fensters erzeugt einen SD-Fehlerabbruch vor der positiven
  Extrusion, kein automatisches Umdeuten von Testergebnissen. Retracts und reine
  Reisebewegungen sind durch diese Temperaturpruefung nicht pauschal gesperrt.
  Ein Resume ist kein Reparatur-Heizlauf: bei ungueltigem Fenster wird spaetestens
  vor der naechsten positiven Extrusion abgebrochen.

Der Temperaturschutz ist keine neue Heat-Gate-Implementierung. Aufheizen und
Temp-Tower-Abkuehlen bleiben nichtblockierende echte SD-Pausen, keine M109-
Warteschleifen im Dateikoerper. Die Temp-Stufen duerfen ihr eigenes Ziel weiter
gezielt aendern; Live-Befehle duerfen es nicht ersetzen. Bestehende Fenster und
900-Polltick-Grenze bleiben unveraendert. Native Homing-/Mesh-Befehle sind nur an
Befehlsgrenzen unterbrechbar; dies ist keine physische MCU-Stoppzeitgarantie.

Makros gemeinsam aktualisieren/neustarten. Der vorhandene virtual_sdcard-
Fehlerhook mit TURN_OFF_HEATERS und _FLOW_SD_ERROR bleibt Pflicht. Nach einem
Makro-Neustart neu erstellen und getrennt starten. Alte Legacy-Konsolenmakros
und normale Drucke mit inaktivem gemeinsamen SD-Zustand bleiben unberuehrt.
Direktes SET_HEATER_TEMPERATURE/Heater-Tuning an der Konsole ist kein
unterstuetzter Weg, Kalibrier-Testwerte zu aendern; abweichende Ziele werden
vor positiver Extrusion erkannt. Keine vollstaendige Sperre fremder nativer
Konsolenbefehle und keine neue Firmware-Sicherheitsfunktion behauptet.

## Nachweise und Grenzen

Werkzeuguebergreifende Tests mit echten gepinnten Klipper-Dispatch-/VirtualSD-/
PauseResume-Implementierungen, aber simulierten Heizern und Motoren. Alle sechs
Werkzeuge werden wirklich als erzeugte SD-Dateien geoeffnet, ueber Heizgates
gefahren, pausiert und fortgesetzt bzw. abgebrochen. Getrennte Tests fuer
laufende/pausierte Live-Befehle, alle vier S0-Befehle, native Zielmanipulation,
kalten/zu heissen Hotendstatus, can_extrude=false, nichtendlichen Status,
Fenstergrenzen, Z/Fan und erfolgreiche vollstaendige Abschluesse. Gezielte
Rueckmutationen auf den alten toolgefilterten Code weisen den Bypass nach.

Keine Messgeometrie, Materialkurve, Quellgeometrie, Bauteiltoleranz, Layoutregel,
FIFO oder Ergebnis-Uebernahmeformel geaendert. Keine physische Druck-/Haftungs-/
Passungs-/Montagefreigabe. MASTER/A38/C39 und alle Botanicals bleiben global
offen; 32607/93061 bleiben BLOCKED, ohne Ersatzgeometrie oder neue Ausnahmen.
