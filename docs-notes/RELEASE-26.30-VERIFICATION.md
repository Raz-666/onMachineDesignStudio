# Sicherungsstand 26.30 — Verifikation und Fortsetzung

Datum: 2026-11-30. Branch: `arena/c9270225-onmachinedesignstudio`.
Basis: Merge PR #38, `21d882efa867e9edee53616e993c5edd55e6f549`.

## Status: Zwischenstand, keine Endfreigabe

Auf Nutzerwunsch wird vor weiterer Arbeit der vollständige vorhandene Stand
per ZIP, Commit und Push gesichert. Der Arbeitsbereich wurde geprüft: die
bisherigen Änderungen sind vorhanden. Kein Reset oder Verlust festgestellt.
Die Produktbäume von lokalem HEAD und dem bisherigen Remote-Branch sind gleich;
die flache Git-Historie enthält lokal nur den letzten Merge. Nicht resetten.

## Enthaltene Änderungen

- Postprozessor/Generatoren: Feature-/Sequenzkorrekturen, Label-/Stempelkorrekturen,
  PIXEL-Retirement mit SMOOTH-Fallback, längengewichtete Feature-Geschwindigkeiten.
- Texture: kontinuierlicher Vasenwinkel, Objektzustand, 5×5 Blur, MAP TILE,
  gezielter Segment-Merge. Beide Postprozessoren bleiben byte-identisch.
- Live: Prozentgeschwindigkeit und mm/s-Grenze getrennt, persistentes Live-M220,
  Reset der Maschinenlimits. Fan: entfernte Bridge-/Clamp-Ausgabepfade;
  alte Clamp-Werte bleiben nur als Kompatibilitätsspeicher erhalten.
- Range: `range_armed` deklariert, ungültige Eingabefeld-Ausdrücke repariert.
- Audio: echte 8-Bit-WAV-Synthese mit mehreren Tonpaaren, explizite ALSA-Auswahl
  für Klinke/HDMI, sichere Fallback-Meldungen, SOURCE/SRC, System-Untermenü,
  unabhängige Setup-/Update-Auswahl; Profilimport überschreibt spätere LCD-Wahl nicht.
- Web: überzählige Klammer entfernt, vollständige Moonraker-Objektnamen,
  JSON-RPC 2.0, initialer Status plus verschachtelte Deltas, 3-s-Handshake-Timeout.
- Tests: veraltete LED-Anforderungen korrigiert, Mutationsnachweise erhalten;
  Makro-Harness löscht nur selbst erzeugte temporäre Ordner, keine fremden Logs.
- ZIP-Bauer: synchronisiert Web-Stempel, packt nur getrackte/gestagte Dateien,
  keine Alt-ZIPs, Analyse-Arbeitsdateien, Audio-Caches oder ignorierten G-Code.

## Erneut nachgewiesen

| Prüfung | Ergebnis |
|---|---|
| `cmp tools/r2_postproc.py tools/r2_postproc_next.py` | identisch |
| `tools/config_validator.py` | keine Fehler, 317 STATE-Variablen |
| `tools/menu_sync_check.py` | synchron |
| `tools/test_release_regressions.py` | 5/5 PASS: WebSocket, Range, Audioimport, WAV/Device, Wizard EOF/check |
| `tools/r81_golden_check.py` | 23/23; bewusster Re-Freeze, nicht nur Stamp-Änderung |
| `tools/r212_ultimate_sweep.py` | 20/20 nach Range-Fix (vor letzten Dokuänderungen) |
| `tools/r236_field_check.py` | 45/45 (vor letzten Dokuänderungen) |
| `tools/test_calibration_and_pause_guards.py` | 9/9 (vor letzten Dokuänderungen) |

Weitere bereits ausgeführte Teiltests siehe Chat-/Arbeitsprotokoll; sie ersetzen
keinen abschließenden Lauf am fertigen Releasebaum.

## Noch offen — nicht als erledigt markieren

1. Laufende `macro_render_test.py` auswerten (Prozess/Log unter `/tmp/verify-release/`;
   temporäre Dateien sind keine dauerhafte Sicherung). Ergebnis bei Erstellung
   dieses Dokuments noch nicht bekannt.
2. `r165_doc_check.py`: 67 Befunde zu veraltetem Texturkatalog (55 statt 113,
   7 statt 15 Seiten), Makro-/Umgebungsvariablen-Verweisen und TOOLS_INVENTORY.
3. `r265_manual_check.py`: alter STL_EXPORT-/LED-Hook-Index, Zählungen und Pfade.
   Index aus dem Code regenerieren: `r266_manual_index.py --schreiben`.
4. PDF-Quellen auf aktuellen Funktionsstand abgleichen, alle 28 PDFs neu bauen;
   insbesondere make_texture_pdf hat eine veraltete manuelle 55er PAT_ORDER.
   Reportlab wurde installiert. Keine Behauptung aktueller PDFs in dieser ZIP.
5. Komplette serielle Batterie laufen lassen; Fehler beheben statt verstecken.
   Exakte Upstream-Klipper-Parserreferenz wurde lokal hash-verifiziert geladen,
   ist laut Repository-Konvention nicht Teil des Releasepakets.
6. Aufgabenregister vollständig konsolidieren: Dateinamen-Anforderung #20 ist
   noch nicht vollständig umgesetzt; Hardwareprofile/Travel-Optimierung und
   zurückgestellte Nutzerentscheidungen ehrlich abgrenzen. Keine pauschale
   Aussage „nur Feldtests offen“, solange diese Prüfung nicht abgeschlossen ist.
7. Nächste nummerierte ZIP (26.31 oder höher) nach weiterer Arbeit bauen,
   erneut prüfen, committen/pushen. Erst bei belegtem grünem Abschluss PR
   erstellen/mergen. Nutzer hat den abschließenden Merge beauftragt.

## Hardware bleibt ausdrücklich ungeprüft

Physische Druckqualität, Passungen, Audioausgabe am Pi, RAM-/MCU-Timing,
Abbruch/Homing am realen Drucker und echte Laufgeschwindigkeiten können nicht
offline abgenommen werden. Keine printer.cfg des Nutzers verändert.
