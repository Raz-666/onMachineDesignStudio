# Vollständiges .72-Software-UPDATE: tatsächliche Prüfbelege

## Kernfix

43b322b74e1a92638fbb489b6f0bafb13a7f6142 korrigiert ungültige native negative
Stützoffsets unter Shapely1.8. Ganze Außenringe erodieren minus erweiterte ganze
Originallöcher; nur bei verletztem exaktem Einschluss. Keine Original-/Stützmaske
verändert, keine GEOS-übergreifende Bytegleichheit behauptet. Gemeinsames Budget,
kein Clip/Snap/Simplify oder Aufweichen von Anker-/Entfernungs-/Druckguards.
Staged-Byte-Quellprüfung verpflichtend, bevor ein Fallback-Auftrag publiziert wird.

13 neue Tests aktuell+1.8 PASS; alter .71-Producer scheitert ausdrücklich am
gespeicherten echten Fall (`offset-tests/offset73-baseline-regression.txt`).
Der komprimierte WKB-Fall inklusive Herkunft und Originalautoren/Lizenzhinweisen
liegt unter testfixtures/bricks_support_erosion_30093.*. Die 44KB sind keine
neue Teilebibliothek und kein Ersatzteil. Replay benötigt lokale Quelldaten
für reale Aufträge; keine Inventare oder Bibliotheken ins Produkt aufgenommen.

## Reale vollständige Nachläufe

- Original30093x1: aktuell und1.8 **PASS19384 ganze Körperlinien/224 Felder/0
  außerhalb**, unabhängige tatsächliche Bytes vor und nach Veröffentlichung.
  Neuer echter1.8-Auftrag benötigt genau einen Ersatzoffset; gemeinsames
  Arbeitsbudget22651194/50000000. Diese Läufe erfolgten mit Fixcode vor dem
  anschließenden reinen .72-Release-Stempelwechsel, nicht mit alten .71-Modulen.
- Original24866x4: aktuell und1.8 **PASS8908 ganze Körperlinien/0 außerhalb**,
  unabhängige staged und finale Byteprüfung, unter .72-Release-Stempeln.
- Orchid6569161-1:15 Positionen/39 Exemplare **BLOCKED32607/93061**, kein G-Code.
  Alle Positionen wurden versucht; keine verfügbare Teilmenge als komplettes Set.
- Lily6614217-1:16 Positionen/46 Exemplare/15 Dateien/151921 ganze Körperlinien/
  0 außerhalb. Frische letzte Dateibytes und Quellhashes unabhängig geprüft.
  Alle15 Dateien exakt bytegleich zum gelieferten .71-Druckauftrag; daher kein
  neues Lily-ZIP, historisches .71-Druckpaket bleibt unverändert.

.3mm-Düse physisch erforderlich. Keine physische Druck-, Passungs-, Stützen-
entfernungs- oder Montageabnahme. Keine All-Botanicals- oder Hardwarefreigabe.
Mittellinienprüfung ist kein Beweis für das ganze extrudierte Volumen.

## Prüfprogramme, Erstfehler und abschließende Wiederholungen

- `targeted/`:29 Programme/408 unittest PASS.
- `shapely18/`:25 gezielte Programme/405 unittest PASS.
- `gates/`:vollständiger50-Programm-Nachlauf,621 unittest,2078 Makrochecks,
  481 Generatorchecks,58 Presetchecks,82 Auditdateien. **49/50 zuerst PASS**:
  nur r81-Goldens hatten nach dem Versionswechsel erwartbar alte Headerhashes.
  Dieser ursprüngliche Fehler bleibt unverändert im Log und results.json.
- Vor jedem Refreeze alle23 .71-Referenzen mit NUR in-memory zurückgesetztem
  POSTPROC_RELEASE exakt reproduziert (golden72-before.py/.txt). Beide echten
  Legacy-Enginedateien sind gegenüber4a7a08c nachweislich nur stempelgeändert
  (engine72-stamp-only.json). Danach beabsichtigter Stamp-Refreeze und23/23
  PASS (golden72-after.txt), keine Geometrie-/Bewegungsreferenz gelockert.
  Zusammen mit diesem dokumentierten Wiederholungslauf alle50 Programme PASS,
  nicht die Behauptung eines fehlerfreien ersten Gesamtaufrufs.
-28 PDF-Bauer Exit0, alle28 tatsächlichen ersten Seiten auf .72 und SHA256
  geprüft (pdf72-stamps.json). MANUAL.pdf enthält den neuen aktuellen Befund.
- Finale Review3/3 und Dokumentprüfungen3/3 nach dieser Evidenzstufung
  separat unter final-checks/ PASS; auch23/23 Goldens nochmals PASS. Ein
  Shell-Zeitlimit zwischen den Checks wurde durch einzeln bestätigte Exit0-
  Wiederholungen geklärt, nicht als erfolgreicher Gesamtlauf ausgegeben.

Vollständiges Software-ZIP aus anschließend committetem Quell-Freeze, separat
versionierter Archiv-/SHA256-Commit. Validator prüft CRC, exakte Git-Dateiliste,
Blobs, Modi, Sidecar und unveränderte historische .69/.70/.71-Archive. Das
ZIP selbst und sein Hash sind wegen des Quell-Freeze-Zyklus nicht Bestandteil
dieses eigenen Freeze-Belegs. Kein automatischer Merge; CI separat beobachten.

## Speicherform ab .73 (keine Aenderung der urspruenglichen Belegbytes)

Vier grosse JSON-Belege liegen jetzt als `.json.gz` vor. `gzip -dc DATEI.json.gz`
liefert exakt die urspruenglichen JSON-Bytes aus d0db95a; keine Felder geloescht,
keine Messwerte veraendert. Urspruengliche und komprimierte SHA256/Laengen unter
`../verification-26.73/lossless-evidence-compression.json`; die urspruengliche
SHA256SUMS-Datei ist dort separat erhalten. SHA256SUMS hier bindet die jetzigen
Speicherdateien. Das ausgelieferte .72-ZIP bleibt unveraendert.
