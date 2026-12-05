# Pruefbelege 26.87: separater Live-Retraction-Setter

Vertrag: `docs-notes/LIVE-RETRACTION-26.87.md`. Vollstaendige Eingabepruefung
vor nativer Aenderung, nur gelieferte native Felder, native Annahme vor RAM,
kein Speichern. Abfrage ohne Reset, fehlendes Modul/Status ohne Ersatzwerte.
SD-active/abort/cleanup/natives Startfenster vor BEGIN sperren alle vier
bestehenden LCD-Eingaben. Falsche Zusage einer Printstart-Prioritaet entfernt:
nur aktuell/RAM, gespeicherte Profile und normale Dateiinterception separat.

20 neue Methoden mit originalem gepinntem SET_RETRACTION/G10/G11 und sechs
realen gepinnten SD-Readern. Konfigurations-/Status-/Geraetetransport-Doubles,
emittierte E-/Feed-Woerter sind KEINE physische Extrusionsmessung. Historische
.86-Fixture SHA-fixiert: fehlerhafte spaete Validierung und Text->0 bleiben als
Gegenbeispiele. before.txt.gz: neue Abfrageprobe scheitert vor Fix am echten
nativen is_retracted. 6 strukturierte native Faelle separat reproduzierbar.

Vor Quellcommit: zehn Schutzsuiten jeweils unter Shapely 2.2.0 und 1.8.5.post1,
145 Methoden je Umgebung, alle exit 0. Makros 2078/2078. 28 PDFs neu gebaut,
28 gelesene Stempel/Hashes. 23 alte Goldens vor Bump und mit altem In-Memory-
Stempel identisch, dann bewusster Stempel-Refreeze 23/23. Sechs Produzenten und
Menuequellen bytegleich .86, Legacy-Engines nur Versionsstempel. MANUAL-Index
aus vorhandenen Makros aktualisiert, kein neuer Menuepfad oder Geometrieumbau.

Quellcommit, kompletter lokaler Workflow, GitHub-CI und zwei unabhaengige
ZIP-Bauten werden im getrennten Abschluss-/Paketcommit durch summary.json,
workflow-results.json, github-source-ci.json, archive-validation.json und
reproducible-archive.json belegt. Die Quell-CI bezeichnet genau den Quellcommit,
nicht den selbstreferentiellen spaeteren Paket-/Belegstand. Produkt-ZIP aus
unveraenderlichem Git-Ref, nicht aus Arbeitspfad; keine verschachtelten Archive.
Historische Archive werden per SHA geprueft, nie ersetzt.

Backup der zum Start wieder alten 71 Dateien/Tar/Patch und eigener Stash bleiben
bewahrt; nur Fast-forward zum gepushten .86, kein Reset/Stash-Anwenden. SHA-
Manifest separat komprimiert. MASTER/A38/C39/Botanicals insgesamt bleiben offen,
32607/93061 weiter blockiert, nur 53451 bestehende Sondernahtzugabe. Keine
physische Druck-/Passungs-/Montage-/Heiz-/Motor-/Hardwarefreigabe.

## Abschluss

Alle acht lokalen Workflowbloecke exit 0: 2078/2078 Makros, 23/23 Goldens,
R197 481/481, 82 Auditdateien/0 Fehler, 224 Megatestlaeufe/237 Dateien/0 Fehler.
GitHub-Quell-CI 47476621435 completed/success auf 035a9d22d7b4585f9d8c90c4b9b7dda2812670ea; PR-64-Mergebaum gleich.
Zwei komplette ZIP-Bauten mit 3716 Dateien/74950940 Bytes bytegleich;
Git-Blobs/Modi/CRC/Sidecar geprueft. Historische Archive .69 bis .86 unveraendert.
ZIP-SHA256: 7a79b312d487c1f6aa3ab2c50b7ab6948adbf265e4fb0b7953794c63d4cabce4.
Quell-/Paketbelegstand getrennt, kein selbstreferentieller CI-Nachweis.
