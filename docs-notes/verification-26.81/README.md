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

Final: 14/14 Motion-, 14/14 Cleanup-, 13/13 Stopp- und 13/13 Temperaturtests
unter Shapely 2.2.0 und 1.8.5.post1 erfolgreich. Alle acht lokalen
Workflow-Schritte exit 0: 2078/2078 Makrochecks, 23/23 Goldens, R197 481/481,
82 Auditdateien ohne Fehler, 224 Megatestlaeufe/237 Dateien ohne Fehler.
GitHub-Quell-CI 47397964938 auf 169d42c completed/success, PR-64-Mergebaum
identisch zum Quellbaum. Alle 28 PDFs neu gebaut, Stempel/Hashes geprueft.
Alle zehn normalen Setter-Bodies nach Entfernen der aeusseren Kalibriersperre
parsergenau gleich .80. Vollstaendiges ZIP mit 3300 Dateien aus genau
diesem Quellcommit: exakte Git-Blobs/Modi/CRC/Sidecar, zwei komplette Bauten
bytegleich. Historische Archive .69 bis .80 unveraendert. Paket-/Belegcommit
folgt separat; Quell-CI-Erfolg ist keine Behauptung ueber einen spaeteren
selbstreferentiellen Paket-/Belegstand. Keine Gesamtfreigabe.
MASTER/A38/C39/Botanicals und 32607/93061 bleiben offen. Keine physische Druck-,
Haftungs-, Passungs-, Montage-, Hardware-Heizschutz- oder MCU-Stoppzeitfreigabe.
