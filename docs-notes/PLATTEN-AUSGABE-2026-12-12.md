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
