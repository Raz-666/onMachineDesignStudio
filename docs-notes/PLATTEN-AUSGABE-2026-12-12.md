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
Konfigurationsvalidator meldet keine Fehler. Keine Hardwareprüfung. Auch große strenge Teilelisten werden abschnittsweise in Einzelplattenjobs
eingereiht; entfernte Katalogquellen werden bei der Vorbereitung des jeweiligen
Abschnitts, nicht bereits bei der ursprünglichen Annahme eingefroren.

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
Die anderen Generatoren verwenden je nach Ausgabeform eine Datei- oder
Verzeichnisquittung für die Wiederaufnahme.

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

## Übrige dauerhafte Generatorpfade

Range, Scale, Twist, Mirror, Cake, Texture, Optimized und OBJ veröffentlichen
ihre Enddateien ebenfalls erst aus einem privaten Arbeitsordner über die
dauerhafte Ausgabequittung. Blocks und Botanical-Entwürfe/Audits veröffentlichen
den vollständigen Ergebnisordner inklusive Begleitdateien durch eine atomare
No-Replace-Verzeichnisumbenennung; die Ausgaben bleiben im jeweiligen
Blocks- bzw. Botanical-Ordner sichtbar. Private Quittungen werden nach dem
Queue-Abschluss entfernt. Platten aus Bricks Praxis/Streng verwenden weiterhin
ihre eigenen Plattenquittungen und Prüfungen.

Für vorher bereits begonnene ältere Jobs kann ein vor dieser Änderung
entstandenes, nicht quittiertes Ergebnis nicht in jedem Fall zugeordnet werden.
Nachträglich veränderte Dateien werden nicht überschrieben. Ein Neustart setzt
die Dateierzeugung fort, nicht einen bereits laufenden physischen Druck.

## Große Bricks-Teilelisten

Ab 1000 Exemplaren wird die Liste in Abschnitte mit höchstens 128 Exemplaren
je Teileposition zerlegt. Ein dauerhafter Planer reiht Abschnitt für Abschnitt
ein. Er speichert Liste, Farben, Mengen und Einstellungen vor dem ersten
Abschnitt; nach Neustart wird ein bereits festgeschriebener Abschnitt nicht
doppelt eingeplant. Einzelne vorübergehend nicht erreichbare Teile warten
separat, während erreichbare Positionen weiterlaufen. Am Display zeigt
„Wart/Fehl“ die Gesamtzahl und die jeweils sichtbare Auswahl. Bereits
geplante Platten laufen eigenständig durch die Queue.

## Schablonen und Collage: verbindbare Inseln (R2-2026-12-12.45)

Sprühlagen und runde Collagelagen verbinden Materialinseln über vierseitig
zusammenhängende Zellwege. Die Wege schützen die Passlöcher; bei Collagen
bleiben sie außerdem im runden Träger. Auch mehr als 80 Inseln sind möglich.
Ein nicht vollständig verbindbares Einzelblatt wird als Fehler gemeldet und
nicht als fertige Schablone veröffentlicht; andere dauerhafte Plattenjobs
laufen weiter. Verbindungsstege sind sichtbar und können Bilddetails verändern.
Die nominelle Stegbreite ist kein Nachweis für minimale Breite an Engstellen
oder die mechanische Stabilität, und Passstiftspiel ist praktisch zu prüfen.
