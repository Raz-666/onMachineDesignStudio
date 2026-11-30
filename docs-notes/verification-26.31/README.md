# Prüfnachweise zum Zwischenstand 26.31

Diese Dateien enthalten echte Ergebnisse, keine vollständige Druckerfreigabe.
`../RELEASE-26.31-VERIFICATION.md` ist die Einordnung; offene Aufträge stehen
in `../REGISTER-81-26.31.md`.

- `initial-battery.json`: unveränderte Ausgangsbatterie, 120 Suiten. Rote
  Ergebnisse bleiben als Historie sichtbar; erfolgreiche Nachläufe stehen
  separat. Nicht als erfolgreicher finaler Gesamtlauf missverstehen.
- `installer-and-matrix.json`: erfolgreicher Nachlauf r110 (zehn Profile) und
  r217 (1423 Checks), nach Reparatur ihrer konkret erklärten Fixtures.
- `pdf-builders.json`: alle 28 PDF-Builder am Stand nach Metadatenkorrektur.
- `pdf-inspection.json`: Seitenzahl, SHA256 und sichtbarer .31-Stempel jeder
  PDF-Erstseite. Keine Behauptung einer vollständigen visuellen Layoutprüfung.
- `engine-sha256.json`: SHA256 beider byte-identischer Postprozessoren.
- `preset-coverage.json`: echte weitere Offline-Lücke: alle 113 Muster haben
  je genau eine Vorlage; gefordert waren mindestens zwei pro Typ.
- `gate-summaries.txt`: kurze originale Abschlusszeilen unabhängiger Gates.
- `conclusive-results.json` und die drei Summary-Dateien: serieller Schlusslauf
  Makros 2078/2078, r197 480/0 und r234 38/38.
- `megatest-summary.txt`: 224 Läufe, 237 Dateien, 0 Fehler.

## Reproduktion

**Nur im isolierten Entwickler-Checkout ohne realen Moonraker/Drucker!**
Die großen historischen Makro-/Watcher-Suiten betreiben Testdaemons, reservieren
Ports und testen Prozessübernahme. Nicht auf einem laufenden Druckserver
starten. Watcher-Testbatterien nacheinander ausführen: sie prüfen absichtlich
prozessübergreifende Sperren, und parallele Suiten können sich gegenseitig
beenden. Unabhängige PDF-Builder sind davon getrennt.

Entwicklungsabhängigkeiten in einer virtuellen Umgebung bereitstellen:
`jinja2`, `pillow`, `reportlab`, `pypdf`, `pyspellchecker`; außerdem Python 3,
Node.js, Bash und Git. Der Spellcheck ohne Wörterbuch ist nur eine heuristische
Verdachtsprüfung und meldet auch reguläre englische Wortformen.

Gezielte Befehle (aus Repositorywurzel):

```sh
python3 tools/config_validator.py
python3 tools/menu_sync_check.py
python3 tools/r165_doc_check.py
python3 tools/r265_manual_check.py --streng
python3 tools/test_release_regressions.py
python3 tools/test_release31_regressions.py
python3 tools/r81_golden_check.py
python3 tools/r110_setup_sim.py
python3 tools/r142_field_coverage.py
python3 tools/r142_spell_lint.py
python3 tools/r216_shape_check.py
python3 tools/r216_stage7_check.py
python3 tools/r217_gen_matrix.py
python3 tools/r218_webui_check.py
python3 tools/r238_field_check.py
python3 tools/r244_field_check.py
python3 tools/r91_simulate.py
python3 tools/systemtest.py
python3 tools/audit_sweep.py
python3 tools/megatest.py
# Die folgenden drei seriell, nicht zugleich mit anderen Watcher-Tests:
python3 tools/macro_render_test.py
python3 tools/r197_gen_sweep.py
python3 tools/r234_field_check.py
```

Goldens werden im normalen Prüflauf **nicht** aktualisiert. Der bewusste
Re-Freeze in .31 war wegen Releasekennung und danach wegen der reparierten
Metadatensignatur/Endsequenz erforderlich. Eine rote Referenz nicht einfach
mit `--update` übergehen.
