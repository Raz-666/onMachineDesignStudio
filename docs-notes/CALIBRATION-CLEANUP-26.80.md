# SD-Kalibrierung: Freigabe erst nach vollstaendiger Wiederherstellung (.80)

## Nachgewiesene Luecke

.79 schaltete die Heizer vor Cancel ab und verriegelte einen fehlgeschlagenen
nativen Cancel. Im anschliessenden Cleanup wurde active aber bereits VOR
RESTORE_GCODE_STATE, PA/Smooth- und Bewegungslimit-Restore geloescht. Scheiterte
einer dieser Befehle, fehlten Wiederherstellung und Sperre zugleich. Ein Live-
Heizfeld konnte dann wieder ein Ziel setzen. Der negative Regressionstest
verwendet die exakte alte .79-Cleanup-Sektion aus f4f84e6, nicht eine erfundene
Nachbildung. Die Datei testfixtures/calibration_cleanup_26_79.cfg ist NUR ein
Fehlerzeuge und darf nicht als Druckerkonfiguration installiert werden.

## Neuer Vertrag fuer Flow, Smooth, PA, Retract, Temp und Iron

- Die native Cancel-Sperre aus .79 bleibt erhalten. Keine Cleanup-Freigabe bei
  nicht normal zurueckgekehrtem CANCEL_PRINT_BASE.
- Cleanup setzt cleanup_pending, Benutzerpause und Phase **Wiederherstellung**,
  deaktiviert Auto-Wartegate und beide Kalibrier-Timer. active bleibt erhalten.
- Erst nach Heizer/Fan-Aus, _PRINT_CLEANUP, G-Code-Restore mit MOVE=0,
  PA/Smooth-, Velocity/Accel/SCV-/gegebenenfalls MCR-Restore und CLEAR_PAUSE
  werden der Endstatus und die Freigabe gesetzt. Kein absichtlicher XY/E-/
  Park-/Restore-Move. Auch eine Ausnahme nach teilweise ausgefuehrtem Restore
  darf keine vorzeitige Freigabe erzeugen.
- Bei Ausnahme bleibt Wiederherstellung gesperrt. Weiter/M24/Poller, gemeinsame
  und werkzeugeigene Dateihilfen sowie Z-Verstellung duerfen nicht fortsetzen.
  Temperatur- und PA/Smooth-Eingaben bleiben auch bei bereits geloeschtem
  active-Flag gesperrt, solange eine der beiden Sperren gesetzt ist.
- Der globale Zustandswatcher darf einen solchen Fehler nicht automatisch
  erneut bereinigen oder durch Legacy-Startlogik ersetzen. Er plant lediglich
  seinen regulaeren naechsten Tick; ein verschwundener Fehler allein ist noch
  keine Freigabe. Ein bisher nicht verriegelter externer Druckabbruch behaelt
  den bestehenden Cleanup-Weg.
- Der eingefrorene saved-Snapshot bleibt fuer einen vollstaendigen Retry
  erhalten. Ein erneuter Cancel nach Ursachenbehebung ruft zuerst wieder den
  nativen Cancel auf und wiederholt dann die bewegungslose Wiederherstellung.
  Erst deren Erfolg gibt frei. Der Retry endet als Abgebrochen, niemals als
  nachtraeglich erfolgreicher Messdruck. RESULT=Fertig darf einen bereits
  fehlgeschlagenen Cleanup nicht umetikettieren. Bei einem bereits abgearbeiteten
  Reader-Fehler bleibt Klippers print_stats.state=error erhalten: der nativen
  Cancel-Funktion fehlt dann bereits eine offene Datei. Die Phase Abgebrochen
  bezeichnet den bereinigten Kalibrierauftrag, nicht das Loeschen der originalen
  Klipper-Fehlermeldung; diese wird nicht kuenstlich auf cancelled/complete gesetzt.
- Vollstaendige normale Messlaeufe und deren Ergebnisformeln bleiben bestehen.
  Erfolgsresultate werden weiterhin erst hinter erfolgreichem Cleanup gespeichert.

## Bedienung und Grenzen

Bei Wiederherstellung mit Fehlermeldung nicht Weiter, Heizen oder native Aliase
erzwingen. Ursache im Konsolenfehler pruefen, dann Cancel erneut versuchen.
Kein Hand-Reset von active/abort_pending/cleanup_pending. Bei weiterem Fehler
Zustand vor Ort pruefen und vorgesehenen Firmware-/Notfallweg verwenden; M112
bleibt Notfallweg. Die Sperren sind Softwarezustand, keine Zugriffskontrolle
gegen absichtliche native Konsolenbefehle, keine rebootfeste Auftragsfortsetzung
und keine Hardware-Sicherheitszertifizierung. Makros gemeinsam aktualisieren
und neu starten; Dateien danach neu erzeugen und separat bestaetigt starten.

Normaler Cancel-/Restore-Ruecksprung bedeutet nur Software-Erfolg. Keine MCU-
Stoppquittung, garantierte physische Sofortstoppzeit oder reale Heizmessung.
Die Offline-Nachweise verwenden echte gepinnte Klipper-Dispatch-/VirtualSD-/
PauseResume-Implementierungen mit simulierten Geraeten und Statusplumbing.

Pruefmatrix: alle sechs Werkzeuge, Fehler in sechs Cleanup-Befehlen und Retry;
zusatzlich gezielter MCR-Fehler nach bereits erfolgreichem Velocity-Restore,
Fehler nach Teilanwendung, Reader-Ende und Reader-Fehlerhook, Resume/M24/Live-
Felder, Poller/Watchertick, beide Sperren zugleich, partieller active-Reset,
Erfolgs-Verbot, Reihenfolge der Freigabe und normale vollstaendige Laeufe.
Isolierte Statusmutationen sind Robustheitstests, keine weiteren Drucklaeufe.

Keine Messgeometrie, Produzenten, FIFO, Ergebnisformel oder Bauteiltoleranz
geaendert. Keine physische Druck-/Haftungs-/Passungs-/Montagefreigabe.
MASTER/A38/C39/Botanicals bleiben global offen, 32607/93061 weiter BLOCKED.
