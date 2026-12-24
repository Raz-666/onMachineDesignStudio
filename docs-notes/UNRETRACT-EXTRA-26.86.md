# 26.86: Extra-Unretract im alten Setter wirklich an Klipper uebergeben

## Konkreter Fehler (A38-13 / C39-13-Teilpfad)

SET_UNRETRACT_EXTRA schrieb ov_unretract_extra und meldete Erfolg, uebergab
aber UNDO_EXTRA_RETRACT_LENGTH an SET_RETRACTION_BASE. Der gepinnte originale
Klipper-Handler kennt nur UNRETRACT_EXTRA_LENGTH. Unbekannte Parameter werden
hier nicht als Fehler abgewiesen: der Extra-Wert blieb unveraendert, waehrend
Praeferenz und Erfolgsmeldung einen anderen Wert behaupteten. Der alte R111-
Makrotest pruefte sogar den falschen Text. Kein Beleg fuer wirkliche Wirkung.

Neue Gegenprobe bindet den unveraenderten originalen FirmwareRetraction-
Handler an den bereits gepinnten echten Klipper-Dispatcher. .85-Fixture:
EXTRA=0.05 wird gespeichert/gemeldet, native Extra-Laenge bleibt bei der
synthetisch gesetzten 0.08; G11 erzeugt weiterhin E0.83 statt E0.80 bei
synthetischem Retract 0.75. Keine echten Filament-/Maschinenmesswerte.
Vor dem Fix scheitert der neue Wirkungs-Test am nativen Status.

## Neuer begrenzter Vertrag

- Richtiger Parameter UNRETRACT_EXTRA_LENGTH. Erst nativer Aufruf, dann
  SAVE_VARIABLE, dann RAM-Spiegel ret_unretx und Erfolgsausgabe. Ein Fehler
  VOR Annahme im nativen Handler darf keine erfolgreiche Praeferenz oder
  neuen RAM-Spiegel hinterlassen. Andere native Retractlaenge/-geschwindigkeiten
  bleiben unveraendert.
- Vor jeder Aenderung atomar alle gelieferten Schluessel/Zahlen pruefen:
  ausschliesslich EXTRA, endlich, bisheriger Konsolenbereich -1..3. 0..3 mm
  setzt Extra, 0 deaktiviert nur die ZUSATZmenge, nicht normales Unretract.
  Fehlendes EXTRA beziehungsweise Werte -1 bis kleiner 0 bleiben wie bisher
  reine Abfrage (kein negatives Extra in der Firmware). NaN/Inf/Text/ausserhalb
  Bereich/unbekannte Schluessel: erklaerende RESPOND-/LCD-Meldung, keine Writes.
- Abfrage zeigt den AKTUELLEN nativen Status statt einer moeglicherweise alten
  gespeicherten Praeferenz. Keine Bewegung und kein Schreiben durch Abfrage.
- Ohne optionales firmware_retraction keine Aenderung/Persistenz und keine
  falsche Erfolgsmeldung. Das fehlende Modul wird auf Konsole/LCD erklaert.
- Bei _FLOW_SD.active, abort_pending oder cleanup_pending und im nativen
  versionierten SD-Startfenster vor BEGIN nur Sperrmeldung auf Konsole/LCD.
  Die sechs Kalibrierdateien behalten manuelle E-Folgen/Snapshots/Praeferenzen.
  Die bekannten Prefixe sind Reservierung, kein kryptografisches Siegel.
- Ohne SD-Sperre bleibt Setzen in idle/printing/paused moeglich. Normale
  Dateien wie Flow/user.gcode nicht allein wegen ihres Verzeichnisses gesperrt.
  Fehlender optionaler SD-Status bleibt kompatibel.

Keine Transaktion ueber Firmware UND Dateisystem: Wenn das Speichern erst
NACH nativer Annahme scheitert, kann der aktuelle Wert schon geaendert sein,
waehrend die alte Praeferenz bleibt. Kein erfundener Rollback/Erfolg. Eine
injizierte SAVE-Ausnahme prueft diese Grenze; die folgende Abfrage zeigt den
wirklichen neuen nativen Wert. Bedienung pruefen/erneut ausdruecklich setzen,
nicht aus einer alten Datei oder Erfolgstext auf den aktuellen Wert schliessen.

## Pruefung und Abgrenzung

`tools/test_release88_unretract_extra.py`: 15 Methoden, native SET_RETRACTION-,
G10- und G11-Handler aus Klipper-Commit e6c3e65fd583f2759f60dbec20a559e45d08fbd3,
GPLv3-Header/Dateibytes erhalten, SHA/URL unter verification-26.86. Konfigurations-
Konstruktion und Motor-/G-Code-State-/Speichertransport sind Recording-/Status-
doubles. Geprueft werden native Parameter, Status, Reihenfolge und tatsaechlich
EMITTIERTE relative E-/Feed-Woerter samt G-Code-State-Restore; keine physische
Extrusionsmenge, Motorbewegung oder installierte Firmwareversion behauptet.

0/0.05/3, Statusabfragen gegen absichtlich stale Praeferenz, Text/NaN/Inf und
unbekannte Schluessel, fehlendes Modul, native Ausnahme und getrennte SAVE-
Ausnahme, Altcode-Gegenzeugnis. Dazu sechs echte gepinnte VirtualSD-Reader:
paused/laufende positive Extrusionsgrenze, initiale Bett-/Hotendgates,
Stop-/Cleanupfehler mit Retry, erste native Reactorfreigabe vor BEGIN,
isolierte Fehlersperren und frueher Guard ohne alte Statusdaten/LCD-Ausgabe.
Der erste 14er-Lauf fand einen echten Textvalidierungsfehler: Jinja float('nan')
lieferte beim Konvertierungsfehler den STRING-Default. Durch numerischen
Ausserbereichs-Sentinel fuer explizite Ablehnung ersetzt, kein Text als 0
angenommen. R111 bekommt nur fuer den positiven Test explizit den optionalen
Firmware-Status; sein bisheriger Minimaldrucker bleibt absichtlich ohne Modul.
Derselbe R111-Check prueft jetzt zusaetzlich die schreibfreie Ablehnung dort.

Der separate Live-LCD-Setter SET_LIVE_RETRACTION und andere Retract-/Override-
Einstiege sind NICHT pauschal repariert/abgenommen. Kein globaler Lock roher
nativer oder interner Konsolenbefehle. Kein Umbau des Retract-Tower-Musters,
keine Aenderung an den sechs Produzenten, Haftbasis, FIFO, Ergebnisformeln,
Geometrie-/Firmware-Skalierung oder Bauteiltoleranzen. Keine neuen Menuepfade.

Wieder zum Turnstart alter .29/.30-Workspace: 71 Dateien unveraendert als
Backup unter releases/recovery-after85 und eigenem Git-Stash gesichert.
Fetch wegen Timeout erst auf Liveness/Ref geprueft, nicht dupliziert; danach
nur fast-forward auf gepushtes .85, kein reset/keine Anwendung alter Daten.

Abschlussbelege unter verification-26.86. MASTER/A38/C39 insgesamt, alle
Botanicals und 32607/93061 bleiben offen. Keine physische Heiz-/Motor-/Druck-/
Haftungs-/Passungs-/Montage-/Hardwarefreigabe. Fuer reale Erprobung eigenes
sicheres Drucker-Testfenster und tatsaechliche installierte Konfiguration pruefen.
