# Release R2-2026-12-27.117 - Stempel-Nachweis

Aenderung: Bricks-LDraw-Geometrie mit GitHub-Spiegel als Rueckfall (commit 08b896fd).
Wenn library.ldraw.org nicht erreichbar ist oder ein Teil dort fehlt, holt der
Bricks-Katalog Teile, p/-Primitive und LDConfig.ldr aus gkjohnson/ldraw-parts-library
(CC BY 4.0). Das Archiv wird einmal geladen, nur exakt diese URL.

Pruefung:
- tools/test_bricks_ldraw_mirror.py: 9 Tests OK (Netzfehler, 404, Spiegel-Quelle,
  Primitive, Farbtabelle, einmaliges Laden, Pfad-Schutz).
- 13 Bricks-/Katalog-/Botanicals-/Lego-Module zusammen: 336 Tests OK.
- Echter Lauf ohne library.ldraw.org: 3001.dat (Teil) und p/stud.dat ueber den Spiegel geladen,
  Geometrie ueber part_mesh erzeugt.
- R81 Golden: Referenzen wegen neuem Stempel aktualisiert, danach 23/23 byte-identisch.
- Alle make_*pdf*-Skripte und make_preview_manual rc=0; test_pdf_version_parity OK.
