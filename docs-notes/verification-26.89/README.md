# 26.89: gespeicherte Retract-Anwendung und kompakte Reviewmetadaten

Vertrag ../APPLY-RETRACTION-26.89.md. 18 neue Methoden mit originalem gepinntem
SET_RETRACTION/G10/G11 und sechs echten SD-Readern. Nur aktivierte gespeicherte
Schluessel, vollstaendige effektive Validierung vor nativer Annahme/RAM,
all-off echter No-op ohne Retract-Reset, kein Save oder erfundene Ersatzwerte.
Historische .88-Fixture SHA-fixiert, before.txt.xz zeigt echten No-op-Fehler.
Neun strukturierte native Faelle. Konfigurations-/Status-/Geraetetransport sind
Doubles; E-/Feed-Emissionen sind KEINE physische Extrusionsmessung.

Caller-/AS_SLICED-/LIVE-/Profil-/Printstart-Prioritaet bleibt separat offen.
Ein vorgelagerter Save bleibt bei Ablehnung bestehen, native Wirkung ist kein
Rollback. Nicht aus dem internen Helfer auf Abnahme der kompletten Startkette
schliessen. Der optionale No-op-ohne-Modul-Test verwendet wirklich einen Rig
OHNE nativen Refresh-Wrapper, der sonst den Status wieder einsetzen wuerde;
beide Umgebungen gezielt nachgeprueft, Minimal-Kontexte nicht global erweitert.

Reviewmanifest /1 nur whitespace-kompakt: selbe Dateien/Payload/SHA/Laengen/
Warnung/Basis-Commit, Limits unveraendert 128 MiB und 10000 Eintraege, gleiche
Filter und Rueckwaertslesbarkeit. Vier neue + sieben bestehende Kapazitaets-
methoden. run-review-proof.py baut zwei komplette REVIEW-only Archive und
vergleicht alle Quelldateien gegen den Payload sowie Schema/Werte gegen die
alte eingerueckte Darstellung; Abschlussprotokoll wird nach Stillstand der
Quell-/PDF-/Belegschreiber eingefroren. Kein Reviewarchiv als Update ausgeben.
Keine historischen Archive/Belege geloescht oder ersetzt.

28 PDFs neu gebaut/Stempel/Hashes geprueft. 23 alte Goldens vor Bump und mit
altem In-Memory-Stempel identisch, bewusster Stamp-Refreeze. Sechs Produzenten/
Menuequellen bytegleich .88, Legacy-Engines nur Versionsstempel.

Vollstaendige Workflowausgaben verlustfrei als *.delta.xz gegen unveraendertes
.87 gespeichert. `python restore-log.py 6 /neuer/pfad.txt` rekonstruiert Log 6;
Basis-SHA und volle rekonstruierte Groesse/SHA geprueft, jedes Delta zusaetzlich
byteverglichen. Archiver von Anfang an eigener Prozess, kein geerbter RSS-Peak
in nachfolgenden Benchmarks; keine Grenz-/Assertionaenderung.

Getrennter Paket-/Abschlusscommit ergaenzt summary.json, workflow-results.json,
GitHub-Quell-CI/Tree-Gleichheit und zwei unabhaengige vollstaendige ZIP-Bauten.
Quell-CI bezeichnet den exakten Quellcommit, nicht den spaeteren selbst-
referentiellen Paket-/Belegstand. Native Offlineproben nutzen analyse/-Referenzen
im Repository/CI wie bisher, nicht im Installationsprodukt.
MASTER/A38/C39/Botanicals/32607/93061 insgesamt offen, nur bestehende 53451-
Sondernahtzugabe/.3-mm-Duese. Keine physische Hardware-/Druck-/Montagefreigabe.

Die 24 vollstaendigen nativen Dual-Umgebungslogs sind verlustfrei gemeinsam in
native-dual-logs.tar.xz enthalten statt in 24 separaten XZ-Streams. Inhalt jedes
Members vor Umpacken byteverglichen; native-dual-logs-index.json nennt SHA/Groesse
je Log und Containerhash. `tar -xJf native-dual-logs.tar.xz -C /neues/verzeichnis`
rekonstruiert die TXT-Dateien. Kein Loginhalt gekuerzt und keine historischen
Belege entfernt. Die gezielten echten Abwesenheitsproben bleiben separat.

## Abschluss

181 native Schutzmethoden je Shapely 2.2.0/1.8.5.post1, alle exit 0; Apply-
Suite nach Staerkung des echten Abwesenheitsfixtures auf finaler Quelle in
beiden Umgebungen erneut 18/18. Kapazitaet 11/11 inklusive vier neuer Proben.
Alle acht lokalen Workflowbloecke exit 0: Makros 2078/2078, Goldens 23/23,
R197 481/481, 82 Auditdateien/0 Fehler, 224 Megatestlaeufe/237 Dateien/0 Fehler.
Quell-CI 47489892113 auf 73308f2ff313b7b80cb64aab74b84fa133ec53bd completed/success, PR-Mergebaum identisch.
Alle acht vollen Workflowlogs aus Deltas byteidentisch rekonstruiert.

Zwei komplette Review-only Archive bytegleich, alle aktuellen Quelldateien
gegen Payload verglichen, Manifestwerte alt/neu identisch, Bytevorhersage exakt.
Am SELBEN unveraenderten .88-Payload 108101 Bytes Reserve nur durch
Whitespace zurueckgewonnen; Grenzen/Filter unveraendert. compact-review-proof.json
unterscheidet klar den Arbeitspfad-Snapshot vor Einfrieren des Belegs vom
separaten unveraenderlichen Quellcommit des Updatepakets.

Zwei komplette Produkt-ZIP-Bauten 3843 Dateien/75189196 Bytes
byteidentisch; Git-Blobs/Modi/CRC/Sidecar geprueft, historische .69-.88 Archive
unveraendert. SHA256 2500372a97dd71af92d0952ed8d4ae2c0013afb7ab317c86ea957440e33cf64e. Quell-CI bezeichnet den Quellcommit,
nicht den spaeteren selbstreferentiellen Paket-/Belegstand. Keine Hardwarefreigabe.
