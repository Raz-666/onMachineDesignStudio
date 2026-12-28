# Release R2-2026-12-27.116 – Stempel und Golden-Nachweis

- Stempel: `python3 tools/build_release_zip.py 2026-12-27.116 --prepare`.
- Neu gegenüber .115: Testdateien (`tools/test_*.py`) werden jetzt IMMER mitgeliefert. Bisher hat das Bauskript
  sie ausgeschlossen. Das widersprach der Nutzerregel „Testdateien immer mitliefern“. Die übrigen
  Ausschlüsse bleiben unverändert.
- Nachweis (Vorstand ohne Stempel, `git archive HEAD`): `tools/r81_golden_check.py` 23/23 byte-identisch.
- Danach nur Stempel-Abweichung: `r81_golden_check.py --update`, Check 23/23.
- PDF-Versionsparität: alle `tools/make_*pdf*.py` (29) und `make_preview_manual.py` neu; `test_pdf_version_parity.py` rc=0.
