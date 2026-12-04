# Pruefbelege 26.81: Motion-/Flow-Live-Setter vor jeder Nebenwirkung sperren

Zehn benannte Setter werden bei active, abort_pending ODER cleanup_pending
vor Parameterbehandlung, Delegation, nativen Limits und Live-/Praeferenzschreiben
gesperrt. Acht aktuelle zentrale LCD-Regler und zwei historische Infill-Setter;
kein pauschaler Lock aller Vor-Druck-Overrides oder nativen Konsolenbefehle.
Vertrag und Grenzen: docs-notes/CALIBRATION-MOTION-26.81.md.

Die neue Suite prueft zwoelf Befehlsvarianten ueber alle sechs SD-Werkzeuge:
Benutzerpause, laufender Reader an nativer G1-Grenze, Bett-/Hotend-Heizgate,
fehlgeschlagener nativer Cancel und fehlgeschlagener Restore. Isolierte Latch-
/Phasen-/Infill-Statusmutationen sind getrennte Robustheitstests. Normale nicht-
kalibrierte printing/paused/idle-Zustaende und ein fehlendes SD-Makro werden
mit expliziten Status-Doppelgaengern geprueft, nicht als echte Normaldruck-
Readerlaeufe ausgegeben. LCD-Zuordnung, Z/Fan, Erfolg und Freigabe nach
sauberem Cancel/Finish sind separat abgesichert.

Zwei historische Gegenzeugen verwenden die exakt aus .80/64da047 geparsten
Gcode-Bodies (nur Parserformat serialisiert, SHA und Body-Gleichheit separat
geprueft): echte native Limitveraenderung und Status-/Praeferenzschreiben vor
schon gesperrten M220/M221. Die erste Fixture-Serialisierung hatte eine leere
Anfangszeile zu viel; der exakte Parservergleich hat das abgelehnt. Vor Einsatz
korrigiert und erneut auf Body-Gleichheit geprueft; keine Produktassertion oder
Betriebsgrenze abgeschwaecht. Der alte Ablehnungs-Regressionslauf scheitert
absichtlich am vorherigen Statusschreiben. Initialer neuer 12-Test-Lauf gruen;
finale Suite um Normaldruck-/Freigabepruefungen erweitert.

Zusaetzlich strukturierte Readerbelege je Werkzeug: paused und running mit
abgewiesenen Reglern und anschliessendem complete sowie beide injizierten
Fehlersperren mit unveraenderten Einstellungen und erfolgreichem Cancel-Retry.
Alle sechs Produzenten bytegleich zum .80-Paketstand 64da047; keine Geometrie,
FIFO, Ergebnisformel, Heizgrenze oder Bauteiltoleranz geaendert. Gepinnte echte
Klipper-Dispatch-/VirtualSD-/PauseResume-Implementierungen mit simulierten
Geraeten und Statusplumbing; keine physischen Druckversuche.

Abschliessende Testergebnisse, Quell-CI und das reproduzierbare komplette ZIP
werden nach erfolgreichem Abschluss ergaenzt. Keine vorweggenommene Freigabe.
MASTER/A38/C39/Botanicals und 32607/93061 bleiben offen. Keine physische Druck-,
Haftungs-, Passungs-, Montage-, Hardware-Heizschutz- oder MCU-Stoppzeitfreigabe.
