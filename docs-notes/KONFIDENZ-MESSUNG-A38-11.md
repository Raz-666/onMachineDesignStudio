# A38-11: Konfidenz der Geometrie-Klassifikation – gemessen, nicht kalibriert

Stand: 25.12.2026, Branch `arena/12796a75-onmachinedesignstudio`.
Werkzeuge: `tools/r2_confidence_eval.py` (Messung), `tools/test_r2_confidence_eval.py`
(11 Tests, CI-Liste). Rohdaten: `docs-notes/KONFIDENZ-MESSUNG-A38-11.json`
(300 Drucke, Seed 2, jede Datei mit Wahrheit und Vorhersage).

## Ausgangsbehauptung (reproduziert)

- `tools/r2_postproc.py`, `_GeomScan.compute_conf`: `CONF` ist eine **Formel**
  (Abdeckung der Extrusionslänge minus Widersprüche, Untergrenze 0.3), keine
  Wahrscheinlichkeit. Getaggte Features erhalten `CONF=1.0`.
- Die Docstring (vor dieser Änderung) und die PDFs behaupten dagegen einen
  **festen** Wert `CONF=0.7` (`tools/make_feature_pdf.py`, `tools/make_postproc_pdf.py`).
  Diese Angabe war veraltet.
- Im Ergebnis trägt praktisch **jede** untagged Datei `CONF=1.0`, sobald die
  Abdeckung vollständig ist. Die Zahl sagt also nichts über die Trefferquote aus.

## Methode

1. Synthetische Drucke mit bekannter Wahrheit: 3–5 Schichten, 1 oder 2
   Wandschleifen, Bodenschicht und Deckschicht als Vollfläche, Mittelschichten
   als Füllung mit Lücke 1.0 / 3.0 / 4.0 / 6.0 mm. Alle `;TYPE`-Tags werden
   entfernt, danach läuft der echte `pp.process()`.
2. Wände sind realistisch benachbart (innere Schleife 0.8 mm innen, keine leere
   Ringzone). Eine erste Fassung mit 5 mm leerem Ring hätte die Innenwand
   künstlich erschwert; sie wurde verworfen, bevor Ergebnisse festgehalten wurden.
3. Gemessen werden Präzision und Recall je Feature, die exakte Feature-Menge je
   Datei und eine Kalibrierungstabelle (CONF gegen Trefferquote).

## Ergebnis (300 Drucke, Seed 2)

| Feature | TP | FP | FN | Präzision | Recall |
|---|---|---|---|---|---|
| WALL-OUTER | 300 | 0 | 0 | 1.00 | 1.00 |
| WALL-INNER | 38 | 0 | 100 | 1.00 | **0.28** |
| INFILL-SPARSE | 218 | 0 | 6 | 1.00 | 0.97 |
| INFILL-SOLID | 76 | 6 | 0 | 0.93 | 1.00 |
| SURFACE-BOTTOM | 300 | 0 | 0 | 1.00 | 1.00 |
| SURFACE-TOP | 300 | 0 | 0 | 1.00 | 1.00 |

- **Exakte Feature-Menge pro Datei: 65.7 %** (197 von 300).
- Ein-Wand-Drucke: **162 / 162** exakt. Zwei-Wand-Drucke: **35 / 138** exakt.
  Die Fehler konzentrieren sich vollständig auf die Innenwand.
- Kalibrierung: alle 300 Dateien tragen `CONF=1.0`, die Trefferquote liegt bei
  65.7 %. Eine Stufe „CONF 1.0 = 100 % richtig“ wird damit **widerlegt**. Es gibt
  keine Stufen-Differenzierung, also auch keine verwertbare Kalibrierungskurve.
- Mit Seed 1 (120 Drucke) ergibt sich dasselbe Muster (58 % exakt, Innenwand-
  Recall 0.31).

## Befunde

1. **Innenwand (`WALL-INNER`) wird bei Zwei-Wand-Drucken meist nicht erkannt.**
   Die Regel vergibt Innenwand nur bei beidseitigem Material bzw. über einen
   Nesting-Fallback; in dieser Geometrie greift sie nicht. Ursache im Code
   nicht behoben, weil das die Klassifikation selbst ändert (Entscheidung
   liegt bei Ihnen, siehe unten).
2. **Grenzfall Lücke genau 3.0 mm:** 6 Fälle werden als `INFILL-SOLID` statt
   `INFILL-SPARSE` klassifiziert (`mean_gap >= 3.0` auf Gleitkomma-Mittelwerten).
   Eine Schwelle auf exakte Gleichheit ist fragil.
3. **Die Angabe `CONF=0.7` ist veraltet** (Docstring korrigiert, siehe unten).

## Was geändert wurde (ohne Verhaltensänderung)

- `tools/r2_postproc.py`: Docstring von `_GeomScan` beschreibt jetzt die Formel
  und verweist auf diese Messung. Keine Logikänderung, `tools/r111_geom_test.py`
  bleibt grün.
- Neue Messung und Tests (siehe oben). Die Tests fixieren den **gemessenen
  Ist-Zustand** (Innenwand-Recall < 0.5, `CONF` nicht kalibriert). Verbessert
  sich der Klassifikator, schlagen diese Pins absichtlich an, damit dieser
  Bericht aktualisiert wird.

## Nicht geändert (offen)

- `compute_conf` und die Ausgabe `CONF=` bleiben unverändert. Eine neue
  Semantik (z. B. „Anteil bestätigter Features“ statt Formel) ist eine
  Produktentscheidung.
- Die PDFs `FEATURE`/`POSTPROCESSING` (Quellen `tools/make_feature_pdf.py`
  Zeilen ~251, 343, 489, 491, 591 und `tools/make_postproc_pdf.py` ~345–356)
  nennen weiterhin den festen Wert 0.7. Sie sind nicht neu erzeugt.
- Keine Schwelle, kein Wandregel-Umbau, keine Feldmessung.

## Grenzen

- **Synthetische, gerade Geometrie.** Keine echten Slicer-Korpora, keine
  geprüften Referenz-Labels. Die Zahlen beschreiben den Klassifikator auf diesen
  Drucken, nicht auf realen Teilen.
- Keine Aussage über Druckqualität, Festigkeit oder Sicherheit. Keine Hardware.
- Eine kalibrierte Konfidenz braucht ein echtes, versioniertes Ground-Truth-
  Korpus. Dieses existiert im Repo nicht.

## Status A38-11

Von `O/R` auf **`T/O`** (teilweise, offline): Der Ist-Zustand ist gemessen und
dokumentiert, die „100 %“-Behauptung ist widerlegt. Offen bleiben Korpus,
kalibrierte Konfidenz und Fehlerbudget.

## Reale Gegenprobe (25.12.2026): Die synthetische 1.0 hält nicht

Auf echten Slicer-Dateien aus `testfixtures/` (Wahrheit = die eigenen `;TYPE:`-Tags,
Details in `REALE-GROUND-TRUTH-A38-11.md`) schneidet der Klassifikator deutlich
schlechter ab:

- **MAN_V3** (ausgewertet, 228 780 Extrusionszüge, vollständig getaggt):
  `WALL-OUTER` Precision 0.258, Recall 0.721. `WALL-INNER` Precision 0.183.
  `INFILL-SOLID` Recall 0.015. `SURFACE-TOP` Recall 0.0.
  Ursache des größten Teils: **Stützmaterial** (146 830 Züge) wird als Wand
  abgeleitet (101 297 als WALL-OUTER, 45 242 als WALL-INNER). Der Klassifikator
  kennt keine Stützklasse.
- Ohne Stützwahrheit (nur Einordnung): `WALL-OUTER` Precision 0.965, aber
  `WALL-INNER` Precision 0.411, `INFILL-SOLID` Recall 0.015.
- **bigrose_020mm** und **rose_215c_pla**: nicht auswertbar. Die Slicer-Tags sind
  zu selten (0.14 bzw. 0.15 pro Schicht bei Vasendrucken), sodass "letztes Tag
  gilt" keine gültige Wahrheit ist.

**Erweiterter Prüfumfang (25.12.2026):** 14 öffentliche Slicer-G-Code-Dateien
aus GitHub (`docs-notes/KORPUS-A38-11.json`, SHA-256-geprüft, nicht im Repo).
12 davon auswertbar, 228 bis 340 kB, mehrere Slicer-Profile. Gepoolt:
`WALL-OUTER` Precision 0.279, `WALL-INNER` 0.260, `INFILL-SPARSE` 0.339,
`INFILL-SOLID` Recall 0.011, `SURFACE-TOP` Recall 0.002.
**Stützmaterial:** 8 266 Stützzüge (über den Korpus). 0 % davon werden als
SUPPORT erkannt. 55 % landen als WALL-INNER, 41 % als INFILL-SPARSE.
Stützsignale (Geschwindigkeit, Fluss, Geometrie) sind über die Dateien hinweg
nicht konsistent (z. B. FED3: Stütze und Wand identisch bei F900), deshalb
wurde **keine Stützregel** eingebaut. Sie würde auf diesen Dateien passen und
auf anderen scheitern.

**Folgerung:** Die Aussage "CONF 1.0 = richtig" und die synthetische Messung 1.0
sind für reale Slicer-Drucke nicht belegt, sondern widerlegt. Die Konfidenzanzeige
bleibt daher als ungeeicht gekennzeichnet. Diese Messung ist ein Befund, keine
Abstimmung auf die Datei: der Klassifikator wurde dafür nicht verändert.

## Stand nach Regeländerung (25.12.2026, überholt die Zahlen oben)

Die drei Folgepunkte sind umgesetzt:

1. **Innenwand-Regel** (`tools/r2_postproc.py`): Eine verschachtelte Schleife
   wird nur dann als WALL-INNER gewertet, wenn die Materialseite höchstens
   0.5 Leeranteil hat und das Band zwischen 0.8 und 2.5 mm liegt
   (`INNER_BAND_MAX_MM`). Hatch-Schwelle mit Toleranz `3.0 - 1e-3` gegen
   Gleitkommafehler (echte 3.0 mm ergaben 2.9999999999999996).
2. **`CONF`**: Die Datei trägt jetzt `CONF_CALIBRATED=0`. Anzeigetexte in
   Makro, LCD-Menü, Handbuch und PDFs nennen keine feste Prozentzahl mehr
   und sagen, dass die Konfidenz ungeeicht ist. Der Schlüssel `CONF=` bleibt
   aus Kompatibilitätsgründen erhalten.
3. **PDFs** (`FEATURE_TAGGING.pdf`, `POSTPROCESSING.pdf`) neu erzeugt.
   `MANUAL.pdf` wurde nicht neu erzeugt (nicht beauftragt, Text in
   `MANUAL.md` ist aber korrigiert).

**Messung nach der Änderung** (`tools/r2_confidence_eval.py`, 300 Drucke je Seed):

| Seed | Rolle | Exakte Feature-Menge pro Datei |
|---|---|---|
| 2 | Entwicklungsseed (Regel wurde daran entwickelt) | 1.0 |
| 11 | Holdout | 1.0 |
| 12 | Holdout | 1.0 |

Alle Klassen Precision und Recall 1.0. **Grenze:** Das sind Werte des eigenen
synthetischen Generators. Seed 2 ist kein unabhängiger Beleg. Ohne reale
Drucke und Ground Truth ist das keine Aussage über echte Teile. Die frühere
Zahl 65.7 % gilt nur für den Stand `05dc429`.

Die Gate-Konstanten und der Hatch-Vergleich sind durch `r111_geom_test`,
`r190_tag_ladder` und `r110_gcode_dialects` abgesichert. Golden-Referenzen
`pr03`/`pr08` wurden nach diffgeprüfter Änderung neu eingefroren: einzige
Zeilenänderung ist `CONF_CALIBRATED=0`, Klassifikation identisch.

## Entscheidungsvorlage

1. Innenwand-Regel gezielt verbessern (Ursache zuerst reproduzieren, Gegenproben
   mit Ein-Wand-Drucken, damit die 162/162 nicht kippen).
2. `CONF` umbenennen oder ersetzen, bis eine Kalibrierung vorliegt, und die
   Ausgabe entsprechend anpassen.
3. Die veralteten PDF-Texte mit `CONF=0.7` neu erzeugen.

## Nachtrag: Marker-Versatz bei abgeleiteten Bereichen (A38-11 follow-up)

Befund: Bei abgeleiteten Dateien stand der `APPLY_TYPE`-Marker nach dem
ersten Extrusionszug des neuen Bereichs. Dieser Zug trug dadurch den Typ des
vorherigen Bereichs. Behoben in `tools/r2_postproc.py`: der Marker steht jetzt
vor dem ersten Zug. Getaggte Pfade bleiben unverändert.

Nachweis: Für `pr03`/`pr08` ist der sortierte Zeileninhalt gegenüber `HEAD`
identisch (md5 `5b6653d7…`), nur die Position des Markers wechselt. Die
Goldens wurden daher neu eingefroren (`r81`: 23/23 byteidentisch).

Messung nach dem Fix (gepoolt, 12 Korpusdateien):
- WALL-OUTER: Recall 0.560 → 0.603, Präzision 0.637 → 0.686
- WALL-INNER: Präzision 0.382 → 0.397
- INFILL-SPARSE: Präzision 0.386 → 0.393
- INFILL-SOLID: Recall 0.006 (unverändert schwach)
- SURFACE-TOP: Recall 0.002 (unverändert schwach)
- MAN_V3 WALL-OUTER: Präzision 0.257 → 0.259, Recall 0.715 → 0.721

Ehrliche Lage: Die Verbesserung ist moderat. Stützen (0 % erkannt),
Innenfüllung und Deckflächen sind weiterhin nicht erkannt. Das ist die
eigentliche Arbeit der nächsten Runde und nicht durch einen Schreiber-Fix lösbar.
Die synthetische 1.0 ist kein Beleg.

## Einordnung MAN_V3 (Nutzerhinweis, A38-11 follow-up)

MAN_V3 ist ein Sonderfall und kein Maßstab. Es ist eine der ersten
Testdateien des Nutzers: eine einwandige Hülle (vasenartig, kaum Deckschichten,
keine Füllung), deren Innenraum fast vollständig mit Stützmaterial gefüllt ist.
Das Modell war so nicht gedacht und ist nicht stabil gedruckt worden.

Konsequenz:
- MAN_V3 wird nicht mehr als Referenz für Regeln, Schwellen oder Stützen-Kriterien herangezogen.
- Entscheidungen orientieren sich an gängigen Slicer-Abläufen und am Korpus
  (öffentliche Dateien mit üblichem Aufbau).
- Die MAN_V3-Werte bleiben nur als Messung dokumentiert, nicht als Ziel.
