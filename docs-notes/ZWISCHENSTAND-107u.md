# Zwischenstand .107u – gezielt offline geprüft, nicht am Drucker

## Konkreter Fehler aus dem Test

In .107t enthielten einige `RESPOND`-Befehle Semikolons in Meldungstexten.
Klippers G-Code-Parser behandelt ein Semikolon als Kommentarbeginn, auch in
diesen Texten. Der reale Parser im Offline-Harness meldete deshalb bei Range
nach bereits geschriebener Nonce einen fehlerhaften Befehl. Derselbe Fehler
steckte in Blocks, Queue-Bestätigung und einzelnen Start-/Fehler-Meldungen.
Die betroffenen Meldungen wurden korrigiert; das ist ein konkreter Fehler,
aber kein Beweis für die Ursache aller gemeldeten Start-/MCU-Probleme.
Range/Blocks weisen außerdem in den genannten Makros unsichere Quelldateinamen
ab. Texture meldet die Anfrage nicht mehr vorzeitig als angenommen.

Wenn bei Clear/STOP das Speichern eines Queue-Abbruchs fehlschlägt, darf der
noch wartende Auftrag im laufenden Watcher nicht versehentlich starten. Er wird
vorläufig für Abbruchwiederholung gesperrt. Diese Sperre ist RAM-only: Geht
auch der Watcher verloren, bevor der Abbruch gespeichert werden konnte, kann
ein noch als `queued` vorhandener Journaleintrag nach Neustart wiederkommen.
Speicherfehler beheben und den Journalzustand prüfen; keinen erfolgreichen
Abbruch annehmen, solange die Speicherung fehlschlägt.

## Tests und Grenzen

23 gezielte Offline-Tests bestanden: Queue-Abbruch mit simuliertem Schreibfehler,
Restart/Owner-Lock/FIFO/`interrupted`, echte Makros mit referenziertem
Klipper-Parser, ein synthetischer vierwindiger Spiralpfad mit Range 2..3,
Texturübergabe und zwei SD-Stream-/Abbruchtests mit Simulation. Zusätzlich
bestanden 11 getrennte Layer-Evidence-/Spiral-Ring-Tests; diese prüfen andere
Teilmodule, nicht alle Range-Dateien. Kein echter Stromausfall, keine laufende
Moonraker-/Klipper-Installation und kein Drucker, keine Motor-/Heizertests.
Insbesondere beweist das eine synthetische Spiralbeispiel keine allgemeine
Korrektheit von Schichtzählung, Vase, Löchern oder Textur-Normalen.

**Nicht erledigt:** Vor der separaten Queue-Speicherbestätigung ist die Aufnahme
weiterhin nicht dauerhaft. Makroparameter und Nonce können bei mehreren
Anfragen desselben Kanals überschrieben werden; Neustart vor Übernahme kann
Anfragen verwerfen. Andere Generatoren haben diese Journal-Persistenz nicht.
`SAVE_VARIABLE` ist kein atomisches, fsync-gesichertes Auftragsjournal.
Auch nach Bestätigung ist Hardware-/Dateisystem-Power-Loss-Verhalten nicht
nachgewiesen. Klare dauerhafte Aufnahme vor dem Watcher bleibt offen und darf
nicht durch zusätzliche synchrone Datenträgerarbeit im Klipper-Reaktor erkauft
werden. Siehe auch die Einschränkungen aus `ZWISCHENSTAND-107t-WIP.md`.
