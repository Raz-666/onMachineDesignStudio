# 26.92: Retractpraeferenzen erst nach Pruefung und nativer Annahme

Vertrag: ../RETRACT-PREFERENCES-26.92.md. Neue Suite release94: 14 Methoden,
144 Key/Modus/Ignore/Masken-Kombinationen, invalide Werte/Parameter, fehlendes
Modul/Status, beschaedigte andere aktive Praeferenzen, native Ausnahmen vor
und nach Wirkung sowie Fehler beim ersten/zweiten Save. Echte gepinnte
Klipper-SET_RETRACTION/G10/G11-Handler, GCode-/VirtualSD-/PauseResume-Dispatch;
Motor-/Thermaltransport simuliert. Sechs SD-Familien: paused, laufende positive
Extrusionsgrenze, beide Heizgates, nativer pre-BEGIN-Reactoryield und beide
Cancel-/Restore-Fehlerlatches. Gespeicherter .91-Setter reproduziert den
urspruenglichen Fehler. Keine Firmwareinstallation/physische Abnahme.

Drei Fonttests: Originalhashes, alle Charset-Raster/Metriken roh/komprimiert,
Stroke-/Pixelbauer und beschaedigte/trunkierte/uebergrosse/angehaengte Quellen.
font-source-proof.json vergleicht die Originalbytes mit Git 22c920a sowie
alle neun vollstaendigen Generatoroutputs roh/komprimiert. Generatorlogs
liegen vollstaendig als XZ vor. Runtime-Glyphtabellen unveraendert.

Alte generische Render-/Parserproben erwarten fuer Retract nun ausschliesslich
die unveraenderte Parameterdelegation (Native/Save-Reihenfolge durch reale
release94-Tests statt Parserstub). Nicht-Retract-Proben bleiben erhalten.
Eine bisher nicht in CI ausgefuehrte Webhilfeprobe vergleicht jetzt exakt
mit der aktuellen LCD-Hilfe statt dem veralteten Satz 'no overrides applied';
Web-/LCD-Inhalte bleiben unveraendert. Goldens vorher/mit altem Stamp geprueft,
Refreeze nur Versionsstempel. 28 PDFs mit neuen Stempeln/Hashes.

32 volle Dual-Umgebungslogs verlustfrei in native-dual-logs.tar.xz; Member-
Groessen/SHA/Container in native-dual-logs-index.json, alle byteverglichen.
Alle acht Workflowlogs verlustfreie Deltas gegen die unveraenderte .87-Basis;
python restore-log.py 6 /neuer/pfad.txt rekonstruiert den kompletten Text mit
Basis-/Voll-SHA-/Laengenpruefung. Kein Weglassen von Loginhalten. Archiver
isoliert, 80-MiB-RSS-Schwelle unveraendert. Reviewlimit 128 MiB/10000 und
Dateifilter unveraendert, keine entfernten Belege oder historischen ZIPs.

Quell-CI gilt fuer den exakten Quellcommit, nicht fuer den spaeteren selbst-
referentiellen Paket-/Belegcommit. ZIP aus unveraenderlichen committed blobs,
zweimal unabhaengig und mit CRC/Blob/Modus/Sidecar-Pruefung. Abschlussergebnisse
werden erst nach wirklich beendeten Pruefungen hinzugefuegt. LIVE bleibt
current-only; globaler Prioritaetslock, fehlende Originalsaetze/Teile und
physische Druck-/Pass-/Montageabnahme bleiben ausdruecklich offen.


## Paket-Gate nachgeschaerft

Beim Review des ersten Quellsnapshots 0c27ab7 fiel der noch auf .91 stehende
committed Web-Anzeigestempel auf: die vorbereitete .92-Webdatei war nicht
mitgestaged. Die zwei daraus gebauten Pakete wurden vor jeder Auslieferung
in releases/persist92/rejected-source-0c27ab7 quarantiniert (keine historischen
Veroeffentlichungen veraendert). Jetzt prueft build_release_zip.py auch den
committed Web-Anzeigestempel, nicht nur die drei Macro-/Engine-Stempel.
Zwei echte Repo-Tests verweigern einen veralteten committed Webstempel trotz
korrektem Worktree sowie fehlenden Marker vor jeder Zieldateierzeugung.
Alle lokalen Workflowbloecke und exakte Quell-CI starten auf dem korrigierten
Commit neu; nur diese Quelle kommt in das ausgelieferte ZIP.


Die erste vollstaendige .92-CI auf e4708d3 deckte ausserdem eine alte
RETRACT_SD_RESULT-Positivprobe ohne firmware_retraction auf. Unter dem neuen
Vertrag darf diese Probe nichts mehr speichern. Sie prueft nun explizit die
schreibfreie Ablehnung und installiert nur fuer den danach geprueften
Erfolgsfall die echten gepinnten FirmwareRetraction-Handler; keine globalen
Fake-Defaults und keine abgeschwaechte Assertion. Native Laenge, beide
Geschwindigkeiten und Extra werden am Ergebnis mitgeprueft. Der vollstaendige
fehlgeschlagene Workflow-02-Text bleibt als workflow-02.txt.xz erhalten,
GitHub-Fehllauf 47506597601 als komprimierte API-Antwort. Endgueltige acht
Workflow-Deltas und Quell-CI beziehen sich ausschliesslich auf die korrigierte
Quelle. Andere benoetigte Makros/Produzenten bleiben unveraendert.

## Abschluss

236 Methoden je Shapely 2.2.0/1.8.5.post1 gruen (davon 14 neue Setter- und
3 Fontmethoden). Acht vollstaendige Workflowbloecke exit 0, einschliesslich
der 17 generischen Override-/Flow-Regressionen, 2078/2078 Makros, 23/23 Goldens,
481 Sweeppruefungen, 82 Auditdateien/0 Fehler, 224 Megatestlaeufe/237 Dateien/0 Fehler.
Quell-CI 47507237725 auf 608b2133f284dc81610aa4fd744df75f64d2508e completed/success.
Zwei komplette Review-only Archive bytegleich, jede Quelldatei gegen Nutzlast
verglichen, exakte Byteprognose; Snapshot vor Beleg-Metadatenfreeze.
Zwei komplette Produkt-ZIPs 4017 Dateien/75422301 Bytes bytegleich,
Blobs/Modi/CRC/Sidecar und alle historischen getrackten Archive geprueft.
SHA256 8659e7c58c04c5017994043f7c518b6a953eb25cd0505300aff45834161375cf. Keine globale oder physische Gesamtfreigabe.
