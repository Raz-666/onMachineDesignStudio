# .107y: begrenzte Profil- und Material-Pruefung

Vor dem Ausfuehren von `_PROFILE_APPLY` prueft dessen Template die gelesenen
Profilfelder aus Default, Depot, Datei und Optimierung auf Format, endliche
nichtnegative Zahlen, Schalter, Merkmalslisten, PA-Smoothing und einige native
Maschinengrenzen. Heizwerte werden gegen konfigurierte `max_temp` geprueft,
sofern vorhanden. Alte fehlende Felder und vierstellige Feature-Listen behalten
ihre Defaults; aktivierte Fluss-, Beschleunigungs-, Geschwindigkeits- und
Retraktionsgeschwindigkeitswerte muessen positiv sein. Ungueltige Eingaben
loesen einen Fehler aus, bevor `_PROFILE_APPLY` eigene Befehle ausfuehrt.

`SET_MATERIAL` prueft bei Preset-Uebernahme alle gelesenen gespeicherten oder
Defaultwerte vor dem ersten Save. Die reine Auswahl (`APPLY_PRESET=0`) bleibt
moeglich. Depot- und manuelles Datei-Laden loeschen ihre Bestaetigung erst nach
Apply; Auto-Load meldet Erfolg und aktualisiert die Dateikarte erst danach.
Bestehende Zeichenketten mit Leerzeichen, Punkt und Plus sind zulässig; unsichere
Zeichen fuer die G-Code-/Literal-Einbettung werden abgewiesen.

Grenzen: Dies ist keine globale Validierung aller Writer, kein Nachweis, dass
Werte zur realen Hardware oder zum Filament passen, und keine Transaktion.
Fehler nach Beginn eines gueltigen Apply koennen weiterhin teilweise speichern
oder native Werte geaendert haben. `_OPT_BAKED` muss sein Textliteral zuerst per
`SAVE_VARIABLE` einlesen; bei anschliessender Ablehnung bleibt `opt_baked`
gespeichert, aber die Profilwerte werden nicht angewendet und kein Erfolg
behauptet. `AS SLICED` speichert es ohne Apply. Bei fehlendem Heater-Limit wird
kein Limit erfunden. Bestaetigung und Dateikarte sind nur fuer die getesteten
Ablehnungspfade nach Beginn des Apply gegen Aenderung geschuetzt; eine erste
LCD-Bestaetigung darf weiterhin die Bestaetigung scharfstellen. Keine Diagnose
oder Reparatur aller anderen defekten Profilstrukturen.

Offline: gepinnter Klipper-GCode-Dispatcher, simulierte Geraete/Speicher;
keine Drucker-, Heizungs-, Bewegungs- oder Stromausfallabnahme. Die separaten
SD-Sperren bleiben bestehen. Historische Gleichheitspruefungen vergleichen
geplante Reihenfolge dort nicht blind, wo Meldung/Bestaetigung absichtlich
verschoben wurden; der neue Test vergleicht erfolgreiche Endzustaende und
Save/native Reihenfolge dieser Aufrufer separat.
