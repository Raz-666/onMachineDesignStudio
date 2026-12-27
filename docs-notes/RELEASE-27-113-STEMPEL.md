# Release R2-2026-12-27.113 – Stempelnachweis

- Vorbereitung: `python3 tools/build_release_zip.py 2026-12-27.113 --prepare`
  (Stempel in macros/01_state.cfg, tools/r2_postproc.py, web/index.html, MANUAL.md, docs/TOOLS_INVENTORY.md).
- Nachweis, dass nur der Stempel die Golden-Ausgaben ändert: auf dem Vorstand (R2-2026-12-26.112, Export
  von `git archive`) läuft `r81_golden_check.py` mit 23/23 byte-identisch. Mit dem neuen Stempel weichen
  die 23 Referenzen ab (versionsbedingt). Danach `--update` und erneuter Lauf: 23/23.
- Die Abweichungen betreffen ausschließlich die Versionsangabe im Ausgabetext.
