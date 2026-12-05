# Pruefbelege 26.78: gemeinsamer Temperaturschutz

Flow/Smooth/PA/Retract/Temp/Iron laufen durch dieselben real gepinnten Klipper-
Dispatch-/VirtualSD-/PauseResume-Implementierungen. Heizer, Motoren und Status-
plumbing simuliert; keine physische Druck-, Haftungs- oder Montageabnahme.

Die neue Suite prueft alle sechs Werkzeuge: laufende und pausierte M104/M109/
M140/M190 und Live-Felder inklusive ausdruecklicher Sperrmeldung, alle vier
S0-Befehle, native Zielmanipulation, kalten/zu heissen Status, can_extrude=false,
NaN, Grenzwerte, Z/Fan, Temp-Kuehlgates und vollstaendige Abschluesse. Zwei
gezielte Mutationen auf die alte Werkzeugfilterung weisen den Bypass nach.
Direkte Grenzwert-/Move-Mutationstests setzen den simulierten PrintStats-Status
explizit auf printing; sie sind keine eigenstaendigen kompletten SD-Laeufe.
Alle anderen Zustandswechsel verwenden den echten Reader. NOTIFY ist fuer diese
Temperaturtests ein stummer UI-Doppelgaenger, keine nachgebaute Heizerlogik.

Initiale Harnessdiagnosen bleiben erhalten: native Reader-RESUME registriert
printing erst beim naechsten Worker-Aufruf; direkte Einzel-Move-Tests vor diesem
Aufruf sahen noch paused. Fuer diese isolierten Grenztests wurde die erwartete
Statusgrenze explizit modelliert. Die bestehende Fixture modellierte NOTIFY-
Ausgabe nicht vollstaendig; fuer diese thermischen Tests nur die UI stummgeschaltet.
Eine alte M104-Mutation konnte wegen des Legacy-L1-Floors denselben Zielwert
waehlen; der negative Zeuge mutiert stattdessen das echte Live-Hotend-Feld und
zeigt die zuvor moegliche Zielaenderung.
Keine Produktassertion entfernt und keine Temperaturfenster erweitert.

Zusaetzlich zwoelf vollstaendige Reader-Nachweise: pro Werkzeug ein erfolgreicher
kompakter Messdruck und ein Abbruch vor weiterer positiver Extrusion nach nativer
Zielmanipulation in Pause. Alle sechs Produzenten sind bytegleich zum .77-
Paketcommit 247449f; keine Gcode-Geometrie, Toleranz oder Ergebnisformel geaendert.
Die echten .77-Produzentenquellen werden bei Ausfuehrung gegen Git verglichen.

Ein weiterer Dokumentationsfehler wurde korrigiert: das separat gepflegte
MANUAL-PDF-Quellskript beschrieb Ironing noch als automatisch angewandte
Overrides. Es beschreibt jetzt denselben report-only SD-Pfad wie LCD und
Markdown-Handbuch. Ein Regressionstest sichert die PDF-Quelltexte dagegen ab.

Final: 13/13 Tests unter Shapely 2.1.2 und 1.8.5.post1 erfolgreich. Alle acht
lokalen Workflow-Schritte exit 0: 2078/2078 Makrochecks, 23/23 Goldens, R197
481/481, 82 Auditdateien ohne Fehler, 224 Megatestlaeufe/237 Dateien ohne Fehler.
GitHub-Quell-CI 47353676129 completed/success auf 640b7b8; PR-64-Mergebaum
identisch zum Quellbaum. Alle 28 PDFs neu gebaut, Stempel/Hashes geprueft.
Vollstaendiges ZIP mit 3172 Dateien aus genau diesem Commit: exakte Git-
Blobs/Modi/CRC/Sidecar, zwei komplette Bauten bytegleich. Historische Archive
.69 bis .77 unveraendert. Paket-/Belegcommit separat nach dem Quellcommit;
Quell-CI-Erfolg ist keine Behauptung ueber einen spaeteren selbstreferentiellen
Paket-/Belegstand. Keine Gesamtfreigabe. MASTER/A38/C39/Botanicals sowie 32607/93061 bleiben offen.
