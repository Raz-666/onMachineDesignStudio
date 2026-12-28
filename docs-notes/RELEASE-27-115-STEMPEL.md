# Release R2-2026-12-27.115 – Stempel und Golden-Nachweis

- Stempel: `python3 tools/build_release_zip.py 2026-12-27.115 --prepare`.
- Inhaltlich neu gegenüber .114: Bricks-Teilauftrag wird als TEIL-G-Code mit Anzahl fehlender Positionen
  gemeldet (`tools/r2_catalog_service.py`), Test für gemischte Zeilen (`tools/test_release52_bricks_whole_job.py`),
  `tools/lego.py` Botanicals-Marker in `suche`.
- Nachweis (Vorstand ohne Stempel, `git archive HEAD` in `/tmp/proof115`): `tools/r81_golden_check.py` 23/23 byte-identisch.
- Danach nur Stempel-Abweichung: `r81_golden_check.py --update`, Check 23/23.
- PDF-Versionsparität: alle `tools/make_*pdf*.py` (29) und `make_preview_manual.py` neu gebaut; `test_pdf_version_parity.py` rc=0.
