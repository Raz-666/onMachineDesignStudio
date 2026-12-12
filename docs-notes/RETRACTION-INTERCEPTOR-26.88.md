# 26.88: SET_RETRACTION-Dateiinterceptor

## Nachgewiesene Fehler und begrenzte Reparatur

Die .87-Fixture (SHA in verification-26.88/fixture.json) verliert den nativen
Parameter UNRETRACT_EXTRA_LENGTH. Der neue Wirkungs-Test scheitert vor Fix:
angeforderte .05, nativer Wert weiterhin .08. Bei nur einem aktiven gespeicherten
Override setzt der Altcode ausgelassene Felder auf erfundene Defaults oder
kopiert die Retract- in die Unretract-Geschwindigkeit. File-Spiegel werden schon
vor nativer Annahme geschrieben; ein spaeter ungueltiges Feld kann zudem den
nativen Handler teilweise aendern. Historische Gegenbeispiele bleiben aktiv.

Neuer Vertrag:

- Vier native Schluessel RETRACT_LENGTH, RETRACT_SPEED, UNRETRACT_SPEED,
  UNRETRACT_EXTRA_LENGTH. Andere Schluessel/Text/NaN/Inf werden erklaert abgelehnt.
  Laenge/Extra >=0, Geschwindigkeiten >=1, endliche Laenge-plus-Extra-Summe.
  Native API-Minima, keine Maschinenempfehlungen oder neuen Softwaremaxima.
- Erst komplette Dateianfrage validieren, auch wenn ein Override einen falschen
  Wert verdecken wuerde. Dann effektive aktivierte gespeicherte Werte und Summe
  validieren. Kein nativer/RAM-/Dateischreibzugriff bei ungueltiger Anfrage.
- Bisherige Prioritaetsbedingung bleibt: _STATE.mode printing/paused und
  ignore_overrides=False. Drei gespeicherte On-Schalter wirken pro Schluessel,
  auch wenn der betreffende Schluessel im nichtleeren Aufruf fehlt. Nur gelieferte
  ODER so aktivierte Schluessel gehen nativ; andere bleiben im aktuellen Status.
  Extra wird bei Lieferung wirklich weitergegeben, kein neuer Extra-On-Schalter.
  Deaktivierte/ignorierte veraltete Praeferenzen werden nicht angewendet.
- Native Annahme VOR file_retract_len/file_retract_speed und vier ret_*-Spiegeln.
  File-Spiegel erfassen nur gelieferte angeforderte Werte, nicht ersetzende
  Overridewerte. Keine neuen File-Extra-/Unretract-Spiegel erfunden.
  Kein SAVE_VARIABLE, kein Aendern der gespeicherten Praeferenzen/live-Flags.
- Ohne Parameter reine aktuelle native Abfrage, ohne Override-Anwendung,
  RAM-Writes oder Reset von is_retracted. Ohne Modul/benoetigten brauchbaren
  Status keine Ersatzwerte. Ausnahme vor Annahme laesst RAM unveraendert;
  Ausnahme NACH nativer Wirkung ist kein Rollback. Folgeabfrage bleibt wahr.
- Guard vor Parametern/fehlendem Kontext: SD active/abort_pending/cleanup_pending
  und natives printing-Startfenster vor BEGIN der sechs reservierten Version-
  Prefixe. Nur Console/LCD-Sperrhinweis. Normale Dateien wie Flow/user.gcode
  bleiben in idle/printing/paused editierbar. Prefixreservierung ist kein Siegel.

## Beleg und Abgrenzung

18 neue Methoden in test_release90_retraction_interceptor.py: alle acht
Override-Masken in idle/printing/paused und mit ignore_overrides; Einzelfelder,
Dateianfrage versus effektive Werte, Roh-/Praeferenzvalidierung, native Minima/
Summenueberlauf, fehlendes Modul/Status, reine Abfrage mit Retract=True, getrennte
Ausnahmen vor/nach nativer Wirkung und echte G10/G11-E-/Feed-Emissionen mit
G-Code-State-Restore. Dazu alle sechs echten gepinnten SD-Reader: Pause,
laufende positive Extrusionsgrenze, initiale Bett-/Hotendgates, erste native
Reactorfreigabe vor BEGIN, Stop-/Cleanupfehler mit Retry und isolierte Latches.

Originale SET_RETRACTION/G10/G11-Handler aus Klipper e6c3e65fd583f2759f60dbec20a559e45d08fbd3,
SHA256 87d9ad3fe69bf5e563b5e1a68fad6d9346b4e128d3eb08b233347d757e4d4010,
GPLv3-Quelle/Provenienz wie .86. Dispatcher/SD-Reader gepinnte Originale;
Konfigurations-, Status- und Geraetetransport-Doubles, keine installierte
Firmwareversion oder physische Extrusionsmenge behauptet. Normale Druckmodi
sind Status-Doubles; kein vollstaendiger normaler Slicer-Dateidurchlauf behauptet.

Live-Prioritaet gegen Dateien/Profile/PRINT_START ist weiterhin NICHT umgesetzt.
_APPLY_OV_RETRACT und weitere interne/rohe Einstiege sind separat offen. .88
repariert den Dateiinterceptor, nicht alle Retract-/Speicher-/Profilwege oder
die gesamte A38/C39-Abnahme. Sechs Produzenten/Menuequellen bleiben bytegleich
.87, Legacy-Engines nur Stempel. Keine Geometrie-/Toleranz-/Planformelaenderung.

Vollstaendige Workflowlogs werden platzsparend VERLUSTFREI als Deltas gegen die
unveraenderten .87-Logs archiviert, keine gekuerzten Erfolgsausgaben. Basis-SHA,
rekonstruierte Groesse und SHA jedes Logs werden geprueft; restore-log.py
rekonstruiert sie mit Python-Standardbibliothek. Kein Budget angehoben und keine
historischen Archive/Belege geloescht. Alter 71-Dateien-Workspace erneut als
Tar/Manifest/Patch/Stash bewahrt und nur zum gepushten .87 fast-forwarded.

MASTER/A38/C39/Botanicals bleiben insgesamt offen, 32607/93061 blockiert.
Bestehende .3-mm-Duese und nur 53451-Sondernahtzugabe unveraendert. Keine
physische Druck-/Haftungs-/Passungs-/Montage-/Heiz-/Motor-/Hardwarefreigabe.

Die erste Gesamtpruefung fand einen unpassenden positiven Konsolenfixture ohne
optionales firmware_retraction (1020 sichtbare Ablehnungen, keine Erfolgs-
Echos). Nur positive Faelle um den Status ergaenzt, Minimal-Kontext nicht global
veraendert, Sicherheitsausgabe nicht entfernt. Quiet/verbose pruefen zusaetzlich
die schreibfreie sichtbare Ablehnung ohne Modul. Unveroeffentlichten ersten ZIP-
Kandidaten aus 9975008 bytegenau gesondert bewahrt, nichts ueberschrieben;
komplette Gesamtpruefung und Quell-CI auf korrigiertem Quellcommit wiederholt.
