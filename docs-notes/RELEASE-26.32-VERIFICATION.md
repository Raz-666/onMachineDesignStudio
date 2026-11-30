# Sicherungsstand 26.32 – sichere GitHub-Synchronisierung

Datum: 2026-11-30. Weiterhin **Zwischenstand, keine Endfreigabe**.

## Warum eine zusätzliche Version?

26.31 wurde als `d84ef26` lokal committed und als eigene ZIP gesichert. Beim
normalen Push meldete GitHub neue, zwischenzeitlich hinzugekommene Commits.
Der Push wurde zu Recht abgelehnt. Es erfolgte **kein Reset, kein Force-Push,
kein Löschen von ZIPs und kein Wechsel des Arbeitsbranches**.

Remote-Spitze `6333a8a` enthält einen main-Merge und drei Änderungen an
`.github/workflows/tests.yml`. Diese werden per normalem Merge auf demselben
Arbeitsbranch mit 26.31 zusammengeführt. 26.32 ist die separate, fortlaufende
ZIP für diesen Merge-Commit; 26.31 und 26.30 bleiben unverändert erhalten.
Das ist **kein Merge des Arbeitsstands nach main**.

## Inhaltliche Unterschiede zu 26.31

- Produktlogik unverändert. Releasekennung in STATE, beiden Engines, Web und
  allen 28 neu gebauten PDFs auf 26.32 angehoben; Engine-Build bleibt R285.
- Goldenreferenzen ausschließlich wegen der neuen Releasekennung aktualisiert,
  danach normal ohne Update geprüft: 23/23.
- Neue CI-Zeitlimits übernommen; die auf GitHub deaktivierte Megatest-Stufe
  bleibt deaktiviert. Der vollständige lokale Megatest an 26.31 war erfolgreich
  (224 Läufe, 237 Dateien, 0 Fehler).
- Konkreten CI-Pfadfehler behoben: Die entfernten `test_`-Präfixe hatten sechs
  nicht existierende Dateien und viele reine Module statt Tests aufgerufen.
  Alle Aufrufe dieser Stufe zeigen wieder auf die vorhandenen Tests. Kein
  Test durch Ausführung eines folgenlosen Moduls ersetzt. Alle 32 in der
  Workflowdatei genannten Python-Skriptpfade existieren.

## Geprüft

- Konfigurationsvalidator, Menüsynchronisierung und Dokumentationsgates
  r165/r265 erneut erfolgreich.
- Release-Regressionssuiten erneut 5/5 und 11/11.
- r81 erneut 23/23; beide Engines byte-identisch.
- Alle 28 PDF-Builder erneut erfolgreich; alle 28 Erstseiten tragen 26.32.
  Prüfbelege mit Seitenzahlen/SHA256 unter `verification-26.32/`.
- Die vollständigen Makro-/Generator-/Git-Tests an 26.31 sind im unveränderten
  `RELEASE-26.31-VERIFICATION.md` und `verification-26.31/` belegt: Makros
  2078/2078, r197 480/0, r234 38/38 und Megatest 224 Läufe/237 Dateien/0 Fehler.
  Diese teuren Gesamtläufe wurden wegen der bloßen Umstempelung nicht noch
  einmal als angeblich neue 26.32-Läufe ausgegeben.

## Noch offen

Das gesamte 81-Punkte-Register ist **nicht vollständig erledigt**. Maßgeblich:
`REGISTER-81-26.31.md`. Unter anderem bleiben das komplette Dateinamenschema
und die echte Presetlücke (113 Muster, je ein statt mindestens zwei Presets)
Offlinearbeit. Hardwareabnahmen sind getrennt dokumentiert. Erst nach deren
sauberer Abgrenzung und Abschluss aller Offlineaufträge folgt die beauftragte
Endfreigabe/PR nach main.
