# R2-2026-11-26.71 – vollständiges Software- und separates Lily-Druckpaket

## Endstand der lokalen Freigabeprüfungen

- Vollständiger Runner: **49/49 Prüfprogramme PASS**, darunter608 unittest-
  Fälle,2078 Makrochecks,481 Generatorchecks,58 Presetchecks und82 Auditdateien.
  Vollständige Ausgaben und Ergebnisse in `gates/`; abschließende stabile
  Review-/Dokumentprüfungen zusätzlich separat. Kein behaupteter globaler
  Hardware-/Botanicals-Abschluss.
-23/23 Goldens VOR dem Versionswechsel reproduziert, nur Release-Stempel
  der beiden Legacy-Engines geändert und23/23 nach Refreeze PASS. Die
  eigentliche Geometriekorrektur liegt in getrennten Bricks-Modulen/e0e4b59.
-28 PDF-Bauer Exit0; MANUAL.pdf nach aktualisierten aktuellen Ergebnissen
  nochmals erzeugt. `pdf71-stamps.json` bindet alle28 tatsächlichen PDF-
  Titelseiten, Seitenzahlen und SHA256, nicht nur Builder-Behauptungen.
- Neue Mesh-Identitätssuite8/8 aktuell+Shapely1.8 PASS; vor Fix6/8 FAIL und
  direkter Originalvergleich bleiben in `verification-26.70-mesh/` erhalten.
 28 gezielte Vorprüfprogramme /395 unittest PASS dort separat.

## Reale vollständige Aufträge – keine Teilmengen als Sets

**Micro Orchid6569161-1:** frischer regulärer Gesamtversuch15 Positionen /39
Exemplare, weiterhin **BLOCKED32607/93061**, kein Teil-G-Code. Beleg
`6569161-1-blocked-proof.json`. Keine Löschung einer Quelle, kein Ersatz oder
Aufweichen von Toleranzen. Isolierte Gegenkanten-Kettenidee fand keinen
zulässigen eindeutigen Nachweis und wurde nicht produktiv eingebaut.

**Micro Peace Lily6614217-1:** frischer regulärer Gesamtauftrag16 Positionen /
46 Exemplare /15 Platten; nach endgültiger Chargenzusammenführung nochmal
unabhängig aus tatsächlichen veröffentlichten Dateien gelesen und vollständige
Originalquellhashes/IDs/Farben/Mengen geprüft. **151.921 ganze Bauteilmittellinien
/0 außerhalb ohne Abstandstoleranz**,256.794 Stütz- und28.669 Brimsegmente
separat. Neuerzeugung und nochmaliger Schlusscheck erhalten, Manifest-
staged Belege identisch zu erneutem finalen Audit. Kein physischer Druckbeleg.

Der neue Auftrag ist NICHT bytegleich zu .69: alle15 Header neu, bei6 Dateien
zusätzliche Änderungen. `lily72-gcode-comparison.json` dokumentiert das. Die
erste Annahme gleicher Hashes wurde beim Vergleich verworfen, nicht durch
Ignorieren von Headern/Pfaden als PASS kaschiert. Neues vollständiges .71-
Druckpaket separat; altes .69-Archiv unverändert. Dieser Vergleich ist kein
Bytevergleich eines main-Software-UPDATEs.

**Physisch montierte/eingerichtete0,3-mm-Düse erforderlich.** PLA/1,75mm/
220×220mm, nicht unverändert mit0,4-mm-Profil starten. Keine physische Druck-,
Steck-/Klemmpassungs-, Stützenentfernungs- oder Montageabnahme. Mittellinien-
prüfung beweist nicht das vollständige extrudierte Volumen.

## Einzelaufträge und ehrliche Shapely1.8-Grenze

-24866x4 regulär aktuell+Shapely1.8.5.post1 erzeugt und tatsächliche finale
 Bytes unabhängig gelesen:8908 ganze Bauteilmittellinien /24 Felder /0 außerhalb.
-30093x1 aktuellShapely2.2.0:19384 ganze Bauteilmittellinien /224 Felder /0
 außerhalb. **Vollständiger Auftrag unterShapely1.8.5.post1 FAIL/BLOCKED**
 wegen freiem Überhang ohne zwei Anker. Keine G-Code-Datei veröffentlicht.
- Identischer Shapely1.8-Versuch mit authentifizierten unveränderten .70-
 Reparatur-/Auditmodulen ebenfalls BLOCKED mit demselben Guard; andere Bricks-
 Module identisch zu .70. `mesh72-compat-check.py/json/txt` ordnet das ein,
 `actual72-extra/results.json` und Rohfehlerlogs halten den Fehllauf sichtbar.
- **Nicht alle Kompatibilitätsaufträge bestanden.** Frühere13 Shapely1.8-
 Union-Tests und Operanden-Replays waren keine komplette30093-Produktions-
 freigabe unter1.8. Kein Supporttest abgeschwächt und kein Fehler als PASS
 umgedeutet. Das bleibt weitere Arbeit, ist kein durch diesen Fix neuer Fehler.

## Freeze, ZIPs und Nachvollziehbarkeit

Aus zuvor committetem Quell-Freeze vollständigen Produktbaum packen; das
Software-UPDATE darf keine verschachtelten Liefer-ZIPs, Caches oder ungetrackte
Arbeitsdateien enthalten. Separates .71-Lily-ZIP mit15 G-Codes und fünf
Begleitdateien, internem Hashmanifest und externer SHA256-Sidecar. Packskript
verweigert Überschreiben und bindet tatsächliche Geometrie-/Engine-Quellhashes
an den angegebenen Freeze-Commit. Von Repository-Wurzel aus ausführen.

`validate-archive.py` prüft Software-ZIP unabhängig gegen genaue committed
Produktliste, Blob-IDs und Dateimodi, CRC, Duplikate, Sidecar sowie unveränderte
.69/.70-Archive; r199 zusätzlich separat. `validate-print-archive.py` liest
alle20 tatsächlich gelieferten ZIP-Einträge und prüft vollständiges Inventar,
15 G-Code-SHAs, Manifest/Referenzbeleg, interne/externe Hashlisten, Version und
Druckwarnungen. Finale Commit-IDs/ZIP-SHAs/Bytezahlen und Prüfung im PR;
ZIPs+Sidecars nach Quell-Freeze separat committen. Branch-ZIP nicht als main-
Archiv oder laufende neue CI als grün bezeichnen; kein automatischer Merge.

Die finale Review-Wiederholung nach Hinzufügen der gesamten neuen Evidenz
scheiterte zunächst an der festen128-MiB-Quellgrenze (135.211.143Bytes).
Erstlog erhalten. Große NEUE .71-Beleg-JSONs anschließend ausschließlich
verlustfrei kompakt formatiert; dekodierte JSON-Werte vorher/nachher exakt
gleich und Bytezahlen separat dokumentiert. Keine Quelle ausgeschlossen,
kein alter Beleg gelöscht und kein Budget erhöht. Finale Wiederholung
mit3/3 Tests PASS separat protokolliert. Der49-Programm-Lauf lief vor dem neuen Evidence-Staging;
diese zusätzliche finale Review-Sperre wird deshalb nicht versteckt.

Alle Quelldateien und Grenzwerte bleiben erhalten. Textlogs sind nur an
Zeilenend-Leerzeichen normalisiert. Replay-Skripte benötigen lokal gepinnte
LDraw-Quellen und die dort benannten releases/-Ausgaben; kein Netzdownload.
`SHA256SUMS` bindet die hier archivierten Belege außer sich selbst. ALLE
übrigen Botanicals-/System-/Kalibrierungs-/Hardwareaufgaben bleiben offen.
