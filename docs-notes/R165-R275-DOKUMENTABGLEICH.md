# R165/R275: getrennter Dokumentabgleich

Ausgangsstand: PR #69, Commit `89ad929e`. Dies ist ein statischer
Quell-/Dokumentenabgleich, keine Prüfung auf einem installierten Drucker.
`python3 tools/r165_doc_check.py` meldet 18 Befunde; sie sind nicht pauschal
unterdrückt oder als gelöst markiert.

## Aktueller Stand (25.12.2026, überholt die Zahlen unten)

- `python3 tools/r165_doc_check.py`: **0 Befunde, Exit 0**. Die Korrektur
  erfolgte nach Reproduktion (Alias-Namen aus `rename_existing`, G-Code-Wörter,
  durch Literal oder Benutzermeldung belegte Werte, Parameter über
  `{rawparams}`-Weiterleitung). Gegenprobe: eingeschleuste Fake-Befehle in
  `MANUAL.md` werden weiterhin mit Exit 1 gemeldet. Negativtests
  `tools/test_r165_heuristics.py`: 13/13.
- `python3 tools/r275_docs_mold_pdf_check.py`: **15/15, Exit 0**. A4 war der
  einzige frühere Fehler und hängt an R165.
- Das ist ein statischer Dokumentabgleich. Kein Gerätetest, keine LCD-Prüfung.

Historische Angaben in den folgenden Abschnitten (18 bzw. 17 Befunde, R275
14/15) beschreiben frühere Stände.

## Nachtrag: tatsächlicher Bedienkonflikt behoben

Nach dem unten festgehaltenen Ausgangsstand wurde `__originals` in
`Botanicals Sets` umbenannt, `__botanicals` heißt weiter `Botanicals`.
`enable` und Katalogbefehl bleiben unverändert; Menüexport, eingebettete Seite,
Handbuch und dessen PDF wurden aktualisiert. 99 betroffene Tests und Menü-Sync
bestanden. Ein erneuter tatsächlicher Lauf meldet **17** Befunde, Exit 1,
ausschließlich die unten eingeordneten zehn Token und sieben Parameter; die
Doppelmeldung ist entfallen. R275 bleibt **14/15, Exit 1**, A4 scheitert an
R165. Keine physische LCD- oder Druckerprüfung. Die Tabelle und der folgende
Text sind der historische Befund vor der Umbenennung.

## R165: alle 18 ursprünglichen Meldungen

| Meldung | Abgleich und Bewertung |
|---|---|
| `ADAPTIVE`, `LINEAR` | Zwei benannte Stamp-Algorithmen, keine Makroaufrufe (`MANUAL.md`, Abschnitt Stamp mode). |
| `ADAPTIVE_CONTOUR`, `HATCH` | Zwei wählbare Plot-Rasterverfahren, keine Makros (`MANUAL.md`, Plotter menu). |
| `SPRAY`, `COLLAGE` | Zwei Stencil-Art-Werte, keine Makros (`MANUAL.md`, Rund-Collage). |
| `INDEX` | Bezeichnet den Brick-kit-Auswahlparameter, keinen eigenständigen Befehl (`MANUAL.md`, Brick-kit). |
| `S0` | G-Code-Parameterwert, kein Makroname (`MANUAL.md`, Live-Temperaturen). |
| `SAVED` | Queue-Bestätigungsstatus, kein Makroname (`MANUAL.md`, FileFix). |
| `BASE_SET_VELOCITY_LIMIT` | Tatsächlich genutzter interner Alias: `rename_existing: BASE_SET_VELOCITY_LIMIT` in `macros/10_live_tuning.cfg`. R165 erfasst diesen Alias nicht als Makrodefinition. |
| `FLOW_CAL MEASURE`, `TARGET`, `BASE` | Der öffentliche Wrapper prüft erlaubte Schlüssel und reicht `{rawparams}` an `_FLOW_CAL_CONTEXT` weiter; dieser liest die drei `params` tatsächlich (`macros/12_maintenance.cfg`, ab `[gcode_macro FLOW_CAL]`, insbesondere Zeilen um 1732–1734). R165 sucht nur unmittelbare `params.X` im Wrapper. |
| `PA_SD_RESULT SEG` | Wrapper prüft `'SEG' in params` und leitet `{rawparams}` an `_PA_SD_CONTEXT` weiter; dort wird `params.SEG` gelesen. |
| `RETRACT_SD_RESULT BLOCK` | Wrapper prüft `BLOCK`, leitet an `_RETRACT_SD_CONTEXT` weiter; dieser liest `params.BLOCK`. |
| `TEMP_SD_RESULT BLOCK` | Wrapper prüft `BLOCK`, leitet an `_TEMP_SD_CONTEXT` weiter; dieser liest `params.BLOCK`. |
| `IRON_SD_RESULT CARD` | Wrapper prüft `CARD`, leitet an `_IRON_SD_CONTEXT` weiter; dieser liest `params.CARD`. |
| Zwei `Botanicals` unter `__main __gen __bricks` | **Realer möglicher Bedienkonflikt**, keine Prüfer-Fehlmeldung: `__botanicals` ist das bedingt aktivierte Generatormenü für Entwurfs-Pflanzen; `__originals` öffnet die Original-Quellset-Suche. Bei gleichzeitiger Anzeige tragen beide denselben sichtbaren Namen. Die tatsächliche Darstellung und Verfügbarkeit hängen von Includes/`enable` und LCD ab; ein physischer Test wurde nicht durchgeführt. |

Summe: zehn Tokenmeldungen und sieben indirekt weitergeleitete Parameter sind
17 statisch erklärte Fehlalarme; eine Meldung weist auf zwei unterschiedliche,
gleich beschriftete Menüs. Daraus folgt nicht, dass alle dokumentierten
Funktionen korrekt oder druckbereit sind. R165 bleibt unverändert und gibt
weiter Exit 1 aus; ein Umbau seiner Heuristiken oder eine UI-Umbenennung ist
nicht Teil dieses Abgleichs.

## R275 B1: aktueller Generatorbestand statt historischer Zahl

`tools/make_generators_pdf.py` hat aktuell **14** `GEN`-Einträge:
`__litho`, `__cpic`, `__bricks`, `__rc`, `__labels`, `__plot`,
`__stringart`, `__frame`, `__angle`, `__cable`, `__stencil`, `__mold`,
`__seal`, `__shape`. Die vorhandene harte Erwartung 13 ist überholt.
`__mold` liegt tatsächlich unter `__main __preprint __mods __mold`, mit
`Pre-Print > Tools > Casting molds`, nicht unmittelbar unter dem regulären
`Tools`-Menü. Die anderen 13 kontrollierten Hauptzweige stehen unter
`__main __gen`; Bricks beschreibt zusätzlich Katalog/Botanicals als
Sammelhinweis. Das sind im Generator aufgeführte Handbuchabschnitte, keine
Behauptung, dass das gesamte Projekt nur 14 Funktionen enthält.

B1 prüft jetzt die exakten 14 Identitäten, ihre dokumentierten Pfade und die
zugehörigen statischen Menüsektionen einschließlich ihrer wörtlichen Titel.
Regressionstests prüfen auch fehlende oder doppelte Einträge, falschen Mold-Pfad,
fehlenden Menüzweig und geänderten Titel. Die Prüfung
weist nicht nach, dass dynamische `enable`-Bedingungen, Includes oder LCD im
Feld funktionieren.

## Ergebnis

Nach der B1-Korrektur meldet `python3 tools/r275_docs_mold_pdf_check.py`
**14/15, Exit 1**: B1 bestanden; A4 bleibt wegen der 18 oben aufgeführten
R165-Funde fehlgeschlagen. Alle übrigen R275-Einzelprüfungen waren in diesem
Lauf grün. Dies ist ausdrücklich **kein** vollständiger grüner R275-Check.
Die vollständige GitHub-CI für den Ausgangscommit `89ad929e` lief separat
erfolgreich (Run `51674861208`). Für den neuen PR-Stand mit dieser Korrektur
ist ein eigener vollständiger CI-Lauf erforderlich.

## Nachtrag 25.12.2026: R165-Fehlalarme nachweislich korrigiert

Reproduktion vor der Änderung: `python3 tools/r165_doc_check.py` meldete **17**
Befunde, Exit 1; R275 A4 scheiterte deshalb (14/15). Jeder Befund wurde gegen
den Quellcode geprüft:

| Klasse | Befunde | Beleg | Regel nach Korrektur |
|---|---|---|---|
| Wrapper-Weiterleitung | 7 Aufrufbeispiele (`FLOW_CAL MEASURE/TARGET/BASE`, `PA_SD_RESULT SEG`, `RETRACT_SD_RESULT BLOCK`, `TEMP_SD_RESULT BLOCK`, `IRON_SD_RESULT CARD`) | Die Wrapper prüfen die Schlüssel und geben `{rawparams}` an `_..._CONTEXT` weiter, das die `params` liest. | Parameter zählen als gelesen, wenn das Makro sie über `{rawparams}` an ein Makro weitergibt, das sie liest (transitiv, zyklussicher). |
| Alias | `BASE_SET_VELOCITY_LIMIT` | `rename_existing: BASE_SET_VELOCITY_LIMIT` in `macros/10_live_tuning.cfg` | `rename_existing`-Namen sind bekannte Befehle. |
| G-Code-Wort | `S0` | Parameterwert eines Heizbefehls, kein Makroname | Buchstabe plus Ziffern wird als G-Code-Wort gewertet. |
| Modus-Wert | `ADAPTIVE`, `LINEAR`, `ADAPTIVE_CONTOUR`, `HATCH`, `SPRAY`, `COLLAGE`, `INDEX` | Als Literal im Quellcode (`'HATCH'`, `stamp_algorithm`-Vergleiche, `'INDEX'`-Parameter). | Ein Großbuchstabenwort gilt nur als Wert, wenn es als Literal im Quellcode steht. |
| Status-Wort | `SAVED` | Wort in einer `RESPOND MSG` der Makros | Wort innerhalb einer Benutzermeldung gilt als Status. |

Ergebnis: `python3 tools/r165_doc_check.py` meldet **0** Befunde, Exit 0.
`python3 tools/r275_docs_mold_pdf_check.py` meldet **15/15**, Exit 0.

**Negative Gegenproben** (`tools/test_r165_heuristics.py`, 13/13): erfundene Tokens
bleiben Befunde; Wörter nur in Prosa ohne Literal bleiben Befunde; ein
weitergereichter Schlüssel, den das Ziel nicht liest, bleibt Befund; ein Wrapper
ohne Weiterleitung erbt keine Schlüssel; zyklische Weiterleitung terminiert;
unbekannte Ziele werden ignoriert. Die Tests laufen in der CI-Liste
(`.github/workflows/tests.yml`).

**Grenzen:** Das ist ein statischer Dokumentabgleich. Er beweist weder, dass
dynamische `enable`-Bedingungen, Includes oder das LCD auf dem Drucker funktionieren,
noch dass die Befehle im laufenden Klipper ausgeführt werden. Die Heuristik ist
absichtlich eng: neue unbelegte Werte und unbekannte Befehle werden weiterhin gemeldet.
Keine Hardwareänderung.
