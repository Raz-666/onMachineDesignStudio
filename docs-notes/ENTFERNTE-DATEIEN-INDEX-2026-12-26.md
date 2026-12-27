# Index entfernter Dateien (Stand 26.12.2026)

Zweck: Jede Datei, die seit 26.12.2026 aus dem aktuellen Arbeitsstand entfernt
wurde, ist hier mit Wiederherstellungsweg aufgeführt. Nichts davon ist verloren.

## Was entfernt wurde und wo es liegt

| Gruppe | Anzahl | Wo liegt es | Wiederherstellen |
|---|---|---|---|
| Release-ZIPs (`releases/`) | 159 | Git-Historie, Commit `0d9dea7` (in `main`) | `git show 0d9dea7:<pfad> > <ziel>` |
| Recovery-Binärarchive (`docs-notes/recovery-*`) | 7 | Git-Historie, Commit `0d9dea7` (in `main`) | `git show 0d9dea7:<pfad> > <ziel>` |
| Verwaiste `.sha256`-Sidecars | 78 | Git-Historie, Commit `0d9dea7` | `git show 0d9dea7:<pfad>` |

Vollständige Listen mit Bytes und SHA-256:
- `docs-notes/RELEASE-ZIP-AUSMISTEN-2026-12-26.md` (159 ZIPs)
- `docs-notes/RECOVERY-AUSGELAGERT-2026-12-26.md` (7 Recovery-Archive)

## Geprüft am 26.12.2026

- Alle 166 Pfade sind in `0d9dea7` vorhanden (Ergebnis: 166/166).
- Alle 159 ZIP-SHA-256-Werte stimmen mit dem Manifest überein (Ergebnis: 0 Abweichungen).

## Was NICHT mehr gilt

- Die lokale Sicherungskopie außerhalb des Repos (`/home/user/recovery-ausgelagert-2026-12-26/`)
  ist nicht mehr vorhanden. Maßgeblich ist die Git-Historie, nicht eine lokale Kopie.
- Verweise in alten Verifikationsberichten (`docs-notes/verification-*`) auf die
  entfernten Dateien sind **historische Belege** und bleiben unverändert. Sie zeigen
  den Stand zum damaligen Zeitpunkt. Die Dateien selbst sind über diesen Index
  wiederherstellbar.
- `releases/archiv/verschiebungen.json` führt die entfernten Archive weiter als
  Relokationshistorie. `tools/test_archive_organization.py` akzeptiert diese
  Einträge, weil sie hier dokumentiert sind.

## Behaltene Release-ZIPs

Installiert: `R2-2026-11-30.107x`. Testpaket: `R2-2026-12-26.111` (Datei
`releases/klipper-e3-r2d2-UPDATE-R2-2026-12-26.111.zip`, SHA-256 `e233f17803186a78…`).
Test-referenziert: `R2-2026-12-12.110`. Jedes zehnte übrige ZIP.
