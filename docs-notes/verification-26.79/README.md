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

Abschliessende Testergebnisse, Quell-CI und reproduzierbares komplettes ZIP
werden erst nach erfolgreichem Abschluss ergaenzt. Keine vorweggenommene Freigabe.
MASTER/A38/C39/Botanicals und 32607/93061 bleiben offen. Keine physische
Druck-/Haftungs-/Passungs-/Montageabnahme oder Hardware-Heizschutz-Zertifizierung.
