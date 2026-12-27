# Release R2-2026-12-27.114 – Stempel und Golden-Nachweis

- Stempel: `python3 tools/build_release_zip.py 2026-12-27.114 --prepare` (Makros, `r2_postproc.py`,
  `web/index.html`, `MANUAL.md`, `docs/TOOLS_INVENTORY.md`).
- Inhaltlich neu gegenüber .113: `tools/lego.py` (Ablage `~/printer_data/config/lego/`, NICHT VERFUEGBAR,
  Botanicals-Katalog-Spalte), `tools/test_lego.py`, `docs-notes/LEGO-TEILE-EXPORT.md`. Diese Dateien
  beeinflussen die Golden-Ausgaben nicht.
- Nachweis (Vorstand ohne Stempel): `git archive HEAD` in `/tmp/proof114` mit
  `tools/r81_golden_check.py` → 23/23 byte-identisch zum eingefrorenen Stand.
- Danach nur Stempel-Abweichung: `r81_golden_check.py --update` (Referenzen neu eingefroren), Check → 23/23.
- PDF-Versionsparität: alle `tools/make_*pdf*.py` (29) und `make_preview_manual.py` neu gebaut;
  `test_pdf_version_parity.py` rc=0.
