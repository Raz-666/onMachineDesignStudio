# Kalibrier-Abbruch: Heizer aus vor Cancel, Stopp-Sperre bis Software-Rueckkehr (.79)

## Fehler und Korrektur

Der gemeinsame SD-Abbruch schaltete bisher erst in der nachfolgenden Cleanup-
Phase die Heizer aus. Wenn CANCEL_PRINT_BASE vorher einen Fehler ausloest,
wird Cleanup nicht mehr ausgefuehrt. Bei einem externen S0-Befehl oder einem
Heiztimeout koennen dann die alten Heizziele stehen bleiben. Das ist ein
Software-Fehlerpfad, den die bisher erfolgreichen normalen Abbruchtests nicht
abdeckten. Der bestehende Fehlerhook schaltete zwar bereits zuerst aus;
dessen fehlgeschlagener Cancel durfte aber ebenfalls keinen Weiterweg oeffnen.

Jetzt gilt fuer Flow, Smooth, PA, Retract, Temp und Iron:

1. TURN_OFF_HEATERS vor dem falliblen nativen Cancel.
2. abort_pending setzen, Benutzerpause verriegeln, Auto-Wartegate deaktivieren,
   Phase **Stopp angefordert**, Poll-/Cancel-Timer abstellen.
3. CANCEL_PRINT_BASE aufrufen.
4. Erst nach normaler Rueckkehr dieses Softwarebefehls die Sperre loesen und
   den bestehenden bewegungslosen Cleanup ausfuehren. Kein Erfolgsresultat.

**Normaler Funktionsaufruf ohne Ausnahme bedeutet hier Software-Bestaetigung,
keine physische MCU- oder Motor-Stoppquittung.** Wenn Cancel einen Fehler wirft,
bleiben beide Heizziele bereits aus, der Auftrag bleibt gesperrt, und die Anzeige
behauptet weder einen abgeschlossenen Abbruch noch erfolgreichen Druck.
Es erfolgt noch kein Restore und kein bewusstes Freigeben des aktiven Auftrags.

RESUME, LCD-Weiter, M24 und die gemeinsamen Dateihilfen duerfen den nicht
bestaetigten Stopp nicht aufheben. Auch eine nachtraeglich geaenderte Phase darf
Homing/Mesh/Heizen/Move/Layer/Finish nicht freigeben. Der Fehlerhook nutzt dieselbe
Verriegelung. Temperatur-Livefelder bleiben auch bei einer partiell bereinigten
Statuskombination gesperrt, solange abort_pending wahr ist.

M24 benutzt bei aktivem SD-Kalibrierlauf jetzt generell denselben Weiterweg wie
RESUME. Es darf ein noch nicht fertiges Bett-Heizgate nicht mit dem internen
nativen M9924 umgehen. Normale Drucke ohne aktiven/gesperrten Kalibrierzustand
behalten ihren bisherigen Startdialog und M24-Vertrag.

## Bedienung bei einem echten Fehler

Bei **Stopp angefordert** und nativer Cancel-Fehlermeldung nicht mehrfach Weiter
oder Heizbefehle erzwingen. Ursache pruefen. Nach Behebung kann Cancel erneut
angefordert werden; erst ein erfolgreicher nativer Cancel gibt Cleanup frei.
Falls der Fehler fortbesteht: Anlage/Status vor Ort pruefen und den vorgesehenen
Firmware-/Notfallweg nutzen. Sperrvariablen nicht von Hand zuruecksetzen und keine
privaten nativen Aliasbefehle zum Fortsetzen benutzen. M112 bleibt Notfallweg.
Die Sperre ist keine Zugriffskontrolle gegen absichtliche native Konsolenbefehle
und kein Ersatz fuer Hardware-Heizschutz, Stromabschaltung oder Aufsicht.

Makros gemeinsam aktualisieren/neustarten; nach Neustart Dateien neu erzeugen
und separat bestaetigt starten. virtual_sdcard on_error_gcode muss weiterhin
TURN_OFF_HEATERS und _FLOW_SD_ERROR enthalten. Keine zweite Konfigsektion anlegen.
Homing/Mesh sind nur an nativen Befehlsgrenzen unterbrechbar. Keine Behauptung
einer physischen Sofortstoppzeit oder realer Heizleistungs-/Temperaturmessung.

## Nachweise und Grenzen

Alle sechs Werkzeuge laufen mit echten gepinnten Klipper-Dispatch-/VirtualSD-/
PauseResume-Implementierungen und simulierten Geraeten. Fehler wird gezielt in
CANCEL_PRINT_BASE injiziert: S0 in allen vier M-Befehlen, Bett-/Hotend-Timeout,
SD-Fehlerhook und laufender Reader. Pruefungen fuer Reihenfolge der Abschaltung,
verriegeltes Weiter/M24, ruhigen Poller, keine weitere Dateibewegung/kein neues
Erfolgsresultat sowie erfolgreichen Cancel-Retry nach Entfernen des Fehlers.
Gezielte Statusmutationen pruefen Dateihilfen bei irrtuemlich gewechselter Phase
und Weiter bei bereits geloeschtem active-Flag. Das sind isolierte Robustheits-
tests, keine zusaetzlichen kompletten physischen Drucklaeufe. Negative Mutationen
weisen die alte Cancel-vor-Aus-Reihenfolge und den alten rohen M24-Bypass nach.

Messgeometrie, Produzenten, FIFO, Bauteiltoleranzen und Ergebnisformeln bleiben
unveraendert. Keine physische Druck-/Haftungs-/Passungs-/Montagefreigabe.
MASTER/A38/C39/Botanicals bleiben global offen, 32607/93061 weiter BLOCKED.
