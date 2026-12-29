# Release R2-2026-12-27.118 - Komplettpaket

- Neu: Bauskript `tools/build_release_zip.py --komplett`. Das Paket enthaelt ALLES aus dem
  Projekt ausser Git-Daten, alten Release-ZIPs (releases/), Sicherungen (backups/) und Logs.
  Die Rebrickable-Inventar-CSV (reference-models/thall72/inventory_parts.csv.zip) ist drin,
  weil lego.py sie fuer alle Sets braucht.
- Stempel: `--prepare` fuer 2026-12-27.118.
- Golden: 23/23 nach Neufreeze (nur Stempel).
- Alle make_*pdf*-Skripte und make_preview_manual: rc=0; test_pdf_version_parity OK.
