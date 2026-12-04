# Pruefbelege 26.79: fehlgeschlagenen Cancel sicher verriegeln

Der gemeinsame Abbruch schaltet Heizer vor dem falliblen CANCEL_PRINT_BASE aus.
Bei Ausnahme bleiben Stopp angefordert und abort_pending gesetzt; keine
Freigabe durch Weiter/M24 oder Dateihilfen und kein Erfolgsresultat. Erst normale
Software-Rueckkehr des nativen Cancel gibt bewegungslosen Cleanup frei. Keine
physische MCU-Stoppquittung, keine garantierte Sofortstoppzeit.

Alle sechs Werkzeuge werden mit echtem gepinntem Klipper-Dispatch, VirtualSD und
PauseResume getestet; Heizer, Motoren, Uhr und Statusplumbing sind simuliert.
Die neue Suite prueft alle vier S0-Befehle, beide Heiztimeouts, den SD-Fehlerhook,
Fehler bei laufendem Reader, Weiter/M24/Poller, direkte gemeinsame und eigene
Werkzeughilfen, Cleanup/Finish sowie erfolgreichen Cancel-Retry. Isolierte
Statusmutationen pruefen auch versehentlich geaenderte Phasen/user_pause und
bereits geloeschtes active. Die sind keine weiteren kompletten SD-Drucke.
Zwei negative Mutationen zeigen die alte Cancel-vor-Aus-Reihenfolge und den
rohen M24-Bypass des Bett-Heizgates. Erfolgreiche Laeufe bleiben unveraendert.

Zusaetzlicher strukturierter Readerbeleg: je Werkzeug ein fehlgeschlagener
Cancel mit gesperrtem Weiter und anschliessendem erfolgreichen Retry sowie ein
vollstaendiger erfolgreicher Messlauf. Produzenten bytegleich zum .78-Paketstand
1f29730. Keine Messgeometrie, FIFO, Ergebnisformel oder Toleranz geaendert.

Final: jeweils 13/13 Stopp- und Temperaturtests unter Shapely 2.1.2 und
1.8.5.post1 erfolgreich. Alle acht lokalen Workflow-Schritte exit 0: 2078/2078
Makrochecks, 23/23 Goldens, R197 481/481, 82 Auditdateien ohne Fehler,
224 Megatestlaeufe/237 Dateien ohne Fehler. GitHub-Quell-CI 47361938576 auf
8e1f432 completed/success, PR-64-Mergebaum identisch zum Quellbaum.
Alle 28 PDFs neu gebaut, Stempel/Hashes geprueft. Vollstaendiges ZIP mit
3211 Dateien aus genau diesem Quellcommit: exakte Git-Blobs/Modi/CRC/
Sidecar, zwei komplette Bauten bytegleich. Historische Archive .69 bis .78
unveraendert. Paket-/Belegcommit folgt separat; Quell-CI-Erfolg ist keine
Behauptung ueber einen spaeteren selbstreferentiellen Paket-/Belegstand.
Keine Gesamtfreigabe.
MASTER/A38/C39/Botanicals und 32607/93061 bleiben offen. Keine physische
Druck-/Haftungs-/Passungs-/Montageabnahme oder Hardware-Heizschutz-Zertifizierung.
