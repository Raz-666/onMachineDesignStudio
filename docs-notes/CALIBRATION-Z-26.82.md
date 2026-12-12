# 26.82: alle vier LCD-Babystep-Aliase durch die gemeinsame SD-Z-Sperre

## Konkreter Fehler / begrenzter Auftrag C39-11

Das Hauptmenue Live Tuning bietet BABYSTEP_UP/DOWN (+/-0.04mm) und die
historisch FINE genannten Tasten (+/-0.12mm). In .81 riefen alle vier direkt
SET_GCODE_OFFSET MOVE=1 auf, ohne die fuer FLOW_SD_Z bestehenden Phasen-,
Schrittweiten-, Offset- und Fehlersperren. Das erlaubte unter anderem eine
Z-Bewegung waehrend initialem Heizgate oder fehlgeschlagenem Cleanup und
+0.12mm ueber die zulassige SD-Schrittweite beziehungsweise Gesamtgrenze.
Die dedizierte SD-Z-Taste allein schloss diesen zweiten LCD-Weg nicht.

Zwei SHA-gepinnte historische Gegenzeugen belegen diese Unterschiede an
exakt aus 4a511f2 geparsten .81-Bodies. Fixture ist Testdaten, nicht installierbar.
Der vor dem Fix gestartete Ablehnungstest faellt am fehlenden MOVE_SPEED=2
fuer alle sechs Werkzeuge durch. Der allererste Versuch blieb zuvor am nicht
modellierten Soundstatus haengen; mit reinem Soundtransport-Doppelgaenger
wiederholt, keine Bewegungs-/Produktpruefung abgeschwaecht.

## Verhalten ab .82

Wenn _FLOW_SD existiert und active ODER abort_pending ODER cleanup_pending
setzt, delegieren die vier alten Tasten ausschliesslich ihren originalen
Schritt an FLOW_SD_Z. Kein eigener nativer Offsetbefehl, keine zweite Bewegung,
kein nachgeschalteter Sound-/Anzeige-Erfolg bei Ablehnung. Auch isolierte
Fehlersperren ohne active greifen. Kein Zuruecksetzen einer Sperre.

Gemeinsamer FLOW_SD_Z-Vertrag:

- Keine Bewegung bei abort_pending oder cleanup_pending, auch vor Auswertung
  von DZ beziehungsweise Offsetstatus.
- active, nativer print_stats.state printing/paused und gehome-te Z-Achse sind
  Pflicht. Erlaubt ist die Messphase Druck sowie die bisherige eng begrenzte
  Temp-Zwischenstufen-Heiz-/Kuehlpause (test_line > 0, auto_wait, user_pause,
  Duese heizt, nativer Status paused).
- Endliche Zahl, Betrag Schritt <=0.05mm, resultierender absoluter Z-Offset
  <=0.5mm. NaN/Inf, fehlende und nichtnumerische Eingaben werden abgewiesen,
  nicht still als Nullbewegung ausgefuehrt.
- Genau ein SET_GCODE_OFFSET Z_ADJUST=... MOVE=1 MOVE_SPEED=2 bei Annahme,
  dann Anzeige des berechneten neuen Offsets. Sonst erklaerende RESPOND-Zeile.
- Die +/-0.04mm-Tasten funktionieren im erlaubten Kalibrierdruck; die
  +/-0.12mm-Tasten werden dort absichtlich abgewiesen, nicht automatisch in
  mehrere Bewegungen zerlegt oder still verkleinert. Fuer feinere Schritte
  die dedizierten Kalib SD Steuerung +/-0.025mm verwenden.
- FAN bleibt unveraendert verfuegbar. Keine Messwerte, Live-/Folgedruck-
  Praeferenzen oder gespeicherten Restore-Snapshots durch Babystepping aendern.

Ohne Kalibrierung und ohne Fehlersperre bleiben die vier bisherigen Bodies
parsergenau erhalten, inklusive +/-0.12mm und Sound. Fehlendes _FLOW_SD bleibt
kompatibel. Normale idle/printing/paused-Zustaende werden explizit als
Status-Doppelgaenger geprueft, nicht als reale Normaldruck-Reader ausgegeben.

## Pruefung und Abgrenzung

`tools/test_release84_calibration_z.py`: sechs gepinnte echte VirtualSD-Reader
mit nativer Dispatch/PauseResume-Logik, simulierten Geraeten. Laufender Reader
uebernimmt angenommenes +0.04 in die naechste positive Extrusionsbewegung;
Pause, initiale Bett-/Hotend-Gates, Temp-Zwischenstufe, beide injizierten
Cancel-/Restore-Fehler mit Retry, Schritt-/Gesamtgrenzen, NaN/Inf und ungueltige
Phasen/Zustaende. Alle vier LCD-Zuordnungen und historischen Normal-Bodies
werden unabhaengig kontrolliert. Offsetgeraet ist ein Recording-/Statusdouble,
kein Nachweis physischer Motorbewegung oder MCU-Stoppzeiten.

Keine globale Sperre beliebiger nativer Konsolenbefehle; SET_GCODE_OFFSET oder
interne Aliase nicht zur Umgehung benutzen. Keine Aenderung an den sechs
Produzenten, Geometrie, FIFO, Ergebnisformeln oder Bauteiltoleranzen. C39-11
ist fuer diese sechs SD-Wege weiter eingegrenzt, nicht fuer ALLE direkten
Kalibriermuster/historischen Einstiege global abgeschlossen. C39-09..13,
MASTER/A38, Botanicals und 32607/93061 bleiben insgesamt offen. Keine
physische Druck-/Haftungs-/Passungs-/Montage- oder Hardwarefreigabe.

Abschlussbelege und Paketvalidierung: `verification-26.82/`.
