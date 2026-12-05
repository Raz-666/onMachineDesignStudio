# 26.84: alte Temperatur-Tower-/Layer-Hooks von SD-Kalibrierungen trennen

## Konkreter Fehler und enger Umfang

C39-10/11/13, Fortsetzung des gemeinsamen Temperaturschutzes aus .78:
TEMP_TOWER_START setzte bisher direkt SET_HEATER_TEMPERATURE und speicherte
seine Stufen auch waehrend einer SD-Kalibrierung. Das umging die gesperrten
M104/M109-/Live-Temperaturwege. TEMP_TOWER_STOP aenderte die gespeicherte
Altsteuerung ebenfalls. Ein manuell/extern aufgerufenes LAYER_MARK konnte
bei altem tt_active direkt heizen und ausserdem fremde Layer-/L2-/Pause-/
Ende-Logik einspielen. Die SD-Dateien selbst benutzen _FLOW_SD_LAYER und
ihre eigenen Stufen; der vorhandene _STATE_WATCHER besitzt schon eine
Kalibrierungssperre. Letztere allein sicherte diese drei Befehle nicht ab.

Ein vor dem Fix gestarteter Ablehnungstest scheitert in allen sechs Tools an
den veraenderten Ziel-/Praeferenzwerten. Die .83-Bodies aus Quellstand fdd4142
sind separat SHA-gepinnt als nicht installierbare Testdaten erhalten. Zwei
bewusste Altcode-Gegenproben zeigen den direkten Heizerbefehl, das Speichern
und die fremde Layer-Uebernahme. Keine angenommene Sensor-/Hardwaremessung.

## Verhalten

TEMP_TOWER_START, TEMP_TOWER_STOP und LAYER_MARK pruefen VOR Parameterlesen,
_SYNC_OV_FEAT, Praeferenz-/Statusschreiben oder Heiz-/Pause-/Ende-Befehlen:

- _FLOW_SD.active ODER abort_pending ODER cleanup_pending: nur erklaerende
  RESPOND-Meldung, keine andere Aktion. Auch eine isolierte Fehlersperre ohne
  active bleibt wirksam; keine Freigabe und kein automatisches Zuruecksetzen.
- Dasselbe gilt im nativen Startfenster: print_stats.state=printing und
  filename beginnt mit Flow/Flow-V, Smooth/Smooth-V, PA/PA-V,
  Retract/Retract-V, Temp/Temp-V oder Iron/Iron-V. Der echte SD-Reader setzt
  printing und gibt den Reactor frei, bevor die erste Dateizeile _BEGIN
  active setzen kann. Namensbasierte Reservierung wie beim bestehenden
  Watcher, keine Authentizitaets-/Signaturpruefung und kein Zugriffsrechtssystem.
- Ein zufaellig vor der Kalibrierung eingeschaltetes tt_active wird NICHT
  geloescht; die alten Normaldruck-Praeferenzen bleiben erhalten. Auch nach
  erfolgreichem Cancel/Cleanup bleiben sie bewusst erhalten. Fuer spaetere
  Normaldrucke im alten Tower-Menue ausdruecklich Stop waehlen, falls ungewollt.
- Die eigene _TEMP_SD_VALUE-Stufen-/Heiz-/Kuehllogik, _FLOW_SD_LAYER,
  print_stats.info-Zaehler und Z/Fan/Pause/Cancel bleiben getrennt nutzbar.
- Keine Aenderung an sechs Produzenten, Messgeometrie, Haftbasis, FIFO,
  eingefrorenen Parametern, Ergebnisformeln oder Firmware-/Bauteilskalierung.

Ohne Kalibrierung bleiben die bisherigen Ausgaben der drei Bodies identisch,
auch wenn der optionale _FLOW_SD- oder print_stats-Status fehlt. Normale Dateien unter Flow/
oder Temp/ ohne versionierten Kalibrierprefix werden nicht reserviert.
Kein globaler Schutz gegen absichtliche rohe SET_HEATER_TEMPERATURE-/interne
Befehle; solche Befehle nicht zum Umgehen von Kalibrierungssperren benutzen.

## Pruefung

`tools/test_release86_calibration_tower_hooks.py`: 13 Testmethoden, gepinnter
Klipper-Dispatcher/VirtualSD/PauseResume und Recording-/Statusgeraete. Alle
sechs Tools paused und an echter positiver Extrusionsgrenze, initiales Bett-
und Hotendgate, Temp-Zwischenstufe mit Heiz- UND Kuehlrichtung, native erste
Reactor-Freigabe vor _BEGIN, Cancel-/Cleanup-Ausnahme mit Retry, isolierte
Fehlersperren und unveraenderte Normal-/fehlender-Status-Ausgaben. Ein altes
LAYER_MARK wird vor jeder Seitenauswirkung abgefangen, nicht nur sein
Heizerbefehl durch M104 ersetzt. Normale Start-/Stopp-Persistenz explizit
weiter geprueft. Beide Altcode-Gegenzeugen bleiben im Test aktiv.

Die erste Testfassung hatte drei Harnessfehler: _STATE.mode zu frueh auf
printing gesetzt (berechtigter _BEGIN-Busy-Guard); Standby direkt nach
Dateiauswahl statt nativer erster Workerfreigabe erwartet; Stats-Objekt vor
sync wie ein Dict behandelt. Zusaetzlich fand der alte Neunertest einen
fehlenden print_stats-Status: native Startfensterpruefung nun ausdruecklich
nur bei vorhandenem print_stats, Normal-Kompatibilitaet dazu erweitert. Korrigiert ohne Abschwaechung der Produkt-
assertionen. Der Startfenstertest nutzt nun die echte erste reactor.pause-
Grenze im gepinnten Reader, keine erfundene Statusumschaltung.

Abschlussbelege separat unter `verification-26.84/`. Keine physische Heiz-,
Motor-, Druck-/Haftungs-/Passungs-/Montage- oder MCU-Stoppzeitfreigabe.
MASTER/A38/C39 insgesamt, alle Botanicals sowie 32607/93061 bleiben offen.
Auch die alten direkten Kalibrier-Druckmakros sind damit nicht global migriert.
