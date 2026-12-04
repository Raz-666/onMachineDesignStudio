# Pruefbelege 26.80: transaktionaler bewegungsloser SD-Cleanup

Die native Cancel-Sperre bleibt erhalten. Der neue cleanup_pending-Zustand
haelt active und Benutzerpause bis nach allen Restore-Befehlen. Bei Ausnahme
bleiben Wiederherstellung und saved erhalten. Erst vollstaendiger Retry via
Cancel gibt frei, nie nachtraeglicher Messerfolg. Ein bereits eingetragener
nativer Reader-Fehler bleibt in print_stats erhalten; er wird nicht erfunden
zu cancelled/complete korrigiert. Keine physische MCU-Quittung.

Neue Suite: alle sechs Werkzeuge, sechs Cleanup-Fehlerpunkte mit Retry, MCR-
Fehler nach Velocity-Restore, teilweise angewandter Restore, Fehler bei echtem
Reader-Ende/Fehlerhook, beide Latches zugleich, partieller active-Reset,
verriegelte gemeinsame/eigene Dateihilfen, Live-Temperatur/PA/Smooth, Z,
Pause/Resume/M24, Heizpoller und Zustandswatcher. Ein fehlerfreier Watchertick darf
einen fehlgeschlagenen Cleanup nicht automatisch freigeben. Freigabereihenfolge
und normale vollstaendige Laeufe werden separat geprueft. Negative Mutation
nutzt die exakte .79-Cleanup-Sektion und zeigt den vorher freigegebenen
Live-Heizweg vor erfolgreichem Restore. Isolierte Statusmutationen sind keine
weiteren kompletten Drucklaeufe.

Initiale Diagnosen bleiben erhalten: CLEAR_PAUSE war im bisherigen Device-
Ereignislog nicht erfasst. Ein beobachtender Wrapper protokolliert nun diesen
nativen Aufruf, ohne dessen Logik zu ersetzen. Der alte Harness nahm active=false
als zwingendes Reader-Ende an; er stoppt jetzt auch an echtem error/cancelled
bei ruhendem Reader. Produktassertionen fuer Fehler, Resultate und Sperren
bleiben erhalten. Native Wiederholungs-Cancels ohne offene Datei lassen einen
vorherigen Reader-Fehler korrekt als error stehen; die neuen Assertions pruefen
diesen Status ausdruecklich statt einen nativen cancelled-Status zu erfinden.

Zusaetzlicher strukturierter Nachweis: je Werkzeug fehlgeschlagener Cancel-
Cleanup mit Retry, fehlgeschlagener Finish-Cleanup mit Retry und ein erfolgreicher
vollstaendiger Messlauf. Echte gepinnte Klipper-Dispatch-/VirtualSD-/PauseResume-
Implementierungen mit simulierten Geraeten und Statusplumbing; kein Druckerzugriff.
Alle sechs Produzenten bytegleich zum .79-Paketstand f4f84e6. Kein Geometrie-,
FIFO-, Ergebnisformel- oder Bauteiltoleranzwechsel.

Beim Sitzungsstart lag ein alter verschmutzter .30-Arbeitsordner auf der Basis
9cc3896 statt des gelieferten .79 vor. Vor dem ausschliesslichen Fast-forward
auf den unveraenderten Remote-Branch wurden alle Aenderungen per Stash sowie
binaerem Patch und abweichende ungetrackte Dateien unter releases/recovery80
lokal gesichert. Die alten .29/.30-ZIPs waren bytegleich zum Remote-Stand.
Keine Benutzerdatei wurde ungesichert verworfen; kein Branchwechsel/Force-Push.

Final: 14/14 Cleanup-, 13/13 Stopp- und 13/13 Temperaturtests unter Shapely
2.2.0 und 1.8.5.post1 erfolgreich. Alle acht lokalen Workflow-Schritte
exit 0: 2078/2078 Makrochecks, 23/23 Goldens, R197 481/481, 82 Auditdateien ohne
Fehler, 224 Megatestlaeufe/237 Dateien ohne Fehler. GitHub-Quell-CI 47390776717 auf
8cf0b58 completed/success, PR-64-Mergebaum identisch zum Quellbaum.
Alle 28 PDFs neu gebaut, Stempel/Hashes geprueft. Vollstaendiges ZIP mit
3256 Dateien aus genau diesem Quellcommit: exakte Git-Blobs/Modi/CRC/
Sidecar, zwei komplette Bauten bytegleich. Historische Archive .69 bis .79
unveraendert. Paket-/Belegcommit folgt separat; Quell-CI-Erfolg ist keine
Behauptung ueber einen spaeteren selbstreferentiellen Paket-/Belegstand.
Keine Gesamtfreigabe.
MASTER/A38/C39/Botanicals und 32607/93061 bleiben offen; keine physische Druck-,
Haftungs-, Passungs-, Montage- oder Hardware-Heizschutz-Freigabe.
