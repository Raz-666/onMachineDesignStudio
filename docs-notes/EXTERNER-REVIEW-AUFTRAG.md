# Auftrag für eine unabhängige Code- und Fehlersuche

**Geltungsbereich:** Dieser historische Auftrag beschreibt das vollständige
Quell-Review-Bundle, nicht die später gewünschte kompakte Produkt-ZIP. Für
`R2-Review-05a887f.zip` gilt stattdessen
`EXTERNER-REVIEW-AUFTRAG-PRODUKTZIP.md`; sie enthält weder Manifest noch
`source/`, `docs-notes/` oder `analyse/`.

Dieses Archiv ist ein **Quellstand zur Prüfung**, kein installierbares Update
und keine Druck- oder Hardwarefreigabe. Den genauen Commit und Datei-Hashes
enthält `MANIFEST.json` im Archiv. `source/` enthält den Projektbaum; Releases,
Git-Historie und ignorierte lokale Daten sind nicht enthalten. Ältere Berichte
und Backups sind historische Quellen, keine unabhängige aktuelle Aufgabenliste.
Zuerst `source/AGENTS.md` und `source/docs-notes/AKTUELLE-AUFGABEN.md` lesen.
`analyse/REVIEW-BUILD-V2.md` ist ein älterer Stichtagsbericht, nicht der heutige
Gesamtstatus. Eine Hardwareänderung erfordert separate Zustimmung. Die vom
Nutzer entfernte Recovery-Latch-Logik nicht aus Altständen wiederherstellen.

## Gewünschte Prüfung

Bitte den aktuellen Code unabhängig auf konkrete Fehler, Sicherheitsprobleme,
Regressionsrisiken und unerfüllte Anforderungen untersuchen. Priorität:

1. Klipper-Start, Ende, Pause/Abbruch, Temperatur, Bewegung, Einstellungen und
   Persistenz: reale Makro-Reihenfolge und Auswirkungen von Fehlern betrachten.
2. Dauerhafte Queue, Neustart/Wiederholung, Dateikollisionen, Eingabe-Snapshots,
   Integrität, Abbruch und die klare Trennung von Erzeugen und Druckstart.
3. Letzte Änderungen: bestätigte Texture-Bildauswahl und Snapshotbindung;
   expliziter Bricks-Leerauftrag; Optimierungs-Baseline-Validierung und
   „Keep current 2x“; Setup-/Update-Dienstbenutzer und Ressourceninventar.
4. Bricks/Botanicals-Quellen, Ersatzteile und Herkunft, Range/COIN-Geometrie,
   Web-/LCD-Erreichbarkeit sowie Dokumentation und Tests gegen tatsächlichen
   Quellstand und spätere Entscheidungen abgleichen. COIN ist experimentell,
   kein Nachweis für einen funktionierenden oder druckbaren Spardosenhohlraum.

Bitte Ergebnisse nach Schwere sortieren und für jeden konkreten Befund Datei,
Zeilen, Bedingungen, tatsächliche Auswirkungen, einen reproduzierbaren
Test/Gegenbeweis und gegebenenfalls einen Reparaturvorschlag angeben. Zwischen
belegtem Fehler, plausibler Hypothese und offener Validierung unterscheiden.
Unverändertes Verhalten und Kompatibilität mit alten Aufträgen berücksichtigen.
Keine Hardware bedienen und nichts installieren oder drucken.

## Grenzen des Prüfstands

Die letzte lokale Prüfung dieses Arbeitsblocks umfasste 38 gezielte Tests,
Konfigurationsvalidator und Menü-Synchronisierung. Ein vollständiger Testlauf
und Hardwarevalidierung für diesen Stand stehen aus. Test-Doubles, statische
Inventare und Heuristiken sind keine Bestätigung der physischen Sicherheit.
Die Review-ZIP enthält auch historische Nachweise und Sicherungen und kann groß
sein. Vor Weitergabe bei Bedarf den Inhalt selbst auf sensible Daten prüfen;
es wird keine vollständige Geheimnisprüfung behauptet.
