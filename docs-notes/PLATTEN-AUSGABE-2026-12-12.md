# Plattenausgabe und Bricks-Status

Form- und Schablonen-Queuejobs erzeugen Dateien in privaten temporären
Verzeichnissen. Metadaten und Quellenrevision werden vor der Veröffentlichung
geprüft; die Ausgabe erfolgt ohne Überschreiben und verwendet kurze Namen mit
Werkzeugmarker und B bei Kollision. Teilplatten bleiben eigenständige Jobs;
schon veröffentlichte Ergebnisse bleiben beim Fehler eines anderen Jobs erhalten.

Bei strengen Bricks-Platten stehen Abbruch und Verarbeitungsfehler separat im
Plattenmanifest. Sie werden nicht als fehlende Kataloggeometrie ausgegeben oder
in eine möglicherweise zwischenzeitlich geänderte LCD-Fehlteileliste geschrieben.
Die Queue ist maßgeblich für den Zustand auch vor Ausführung abgebrochener Jobs.

Gezielt geprüft: Queue-, Intake-, Katalog- und Platten-Tests (105); der
Konfigurationsvalidator meldet keine Fehler. Keine Hardwareprüfung. Bei sehr
großen strengen Teilelisten über dem Queue-Limit besteht weiterhin der bisherige
Sammel-Vorbereitungsweg; entfernte Katalogquellen werden bei der Vorbereitung,
nicht bereits bei der ursprünglichen Annahme eingefroren.

## Abbruch und Neustart

Abgebrochene wartende strenge Bricks-Platten erhalten nun auch im jeweiligen
Teileplan den Status `CANCELLED`. Das gilt für Einzelabbruch und Queue-Leeren;
bei gleichzeitig laufenden Berichtsschreibvorgängen schützt eine gemeinsame
Dateisperre vor verlorenen Änderungen. Beim Watcher-Neustart werden die letzten
1000 Abbruch-/Unterbrechungseinträge mit ihren Berichten abgeglichen. Bei einem Neustart laufende Aufträge werden automatisch wieder in die
Queue aufgenommen; ausdrücklich abgebrochene Aufträge bleiben abgebrochen. Der SQLite-Queuezustand bleibt maßgeblich, falls ein Bericht fehlt
oder sein Schreiben fehlschlägt; eine unbegrenzte historische Nachholung ist
nicht zugesagt.

## Neustart zwischen Ausgabe und Bestätigung

Neue strenge Bricks-Einzelplatten besitzen ein eigenes, dauerhaftes
Ausgabeverzeichnis innerhalb ihres Teileplans. Ist die Ausgabe vor einem
Neustart bereits vollständig veröffentlicht, aber noch nicht im Teileplan
bestätigt worden, wird sie anhand des eigenen Manifests und Dateihashes
wiedergefunden statt nochmals erzeugt. Unvollständige private Stagingordner
dieses Plattenjobs werden beim erneuten Versuch entfernt. Bereits vor dieser
Änderung angenommene Plattenjobs behalten ihr bisheriges Ausgabeformat.

Nach einem Ausfall zwischen Queue-Abschluss und Fortschrittsmeldung werden
kürzlich abgeschlossene Bricks-Platten beim Neustart erneut mit ihren
Teileplänen abgeglichen; fehlende Fertig-Zähler werden idempotent nachgetragen.
Die Queue bleibt maßgeblich, wenn eine Validierung scheitert: ein zuvor
gemeldeter vorläufiger Fertigstatus wird dann als Fehler ausgewiesen.
Andere Generatoren mit gruppenweiser Veröffentlichung besitzen diesen
platteneigenen Wiederfindemechanismus nicht durchgehend.

## Wiederaufnahme weiterer Einzelausgaben

Für dauerhafte Form-, Schablonen-/Collage-, Frame-, Blank-Mold-, Label-,
Brick-Kit-, Geschenkbox-, Bild-, Plot-, Shape-, Figuren- und Toolchain-Jobs
wird das fertige Ausgabeergebnis vor dem Veröffentlichen mit einer
auftragseigenen temporären Quittung gesichert. Nach einem Neustart kann ein
teilweise veröffentlichtes Dateiset ohne erneute Generierung vervollständigt
werden. Bereits vorhandene fremde Dateien bleiben unangetastet; Kollisionen
verwenden weiterhin `B` für die neue Gruppe. Metadaten und automatische
Segmentkorrektur erfolgen vor der Veröffentlichung. Der private Zwischenspeicher
wird nach Abschluss oder ausdrücklichem Abbruch entfernt.

Die Wiederaufnahme prüft den gespeicherten Dateiinhalt. Zwischenzeitlich
veränderte Ausgaben werden nicht überschrieben oder als unverändert ausgegeben.
Für andere, hier nicht genannte Generatorpfade gilt weiterhin deren jeweilige
Wiederanlauflogik; dies ist kein allgemeiner Nachweis für jeden Generator.
