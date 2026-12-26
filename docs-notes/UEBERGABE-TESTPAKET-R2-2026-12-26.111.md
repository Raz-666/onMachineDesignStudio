# Übergabe: Testpaket R2-2026-12-26.111 (Stand 26.12.2026)

## Paket
- Datei: `releases/klipper-e3-r2d2-UPDATE-R2-2026-12-26.111.zip`
- SHA-256: `e233f17803186a781f04e952cd4d6ff6e447a1f236dc315d8b43fc1b0f5e5557`
- Sidecar: `releases/klipper-e3-r2d2-UPDATE-R2-2026-12-26.111.zip.sha256`
- Quellcommit des Pakets: `68e4ca3` (Produktinhalt identisch zu `a1ef5303` plus Entfernen des alten ZIP).
- Stempel: `R2-2026-12-26.111` in Makro, Daemon, Web-UI, MANUAL, TOOLS_INVENTORY, allen 60 PDFs.
- Inhalt: 351 Dateien, `klipper-e3-r2d2/` als einziges Top-Level, kein verschachteltes ZIP, keine Testskripte, keine docs-notes, keine Fixtures, keine Zugangsdaten. R199-ZIP-Prüfung 12/12.
- Direkter Download (Branch, bis zum Merge): https://github.com/Raz-666/onMachineDesignStudio/raw/arena/12796a75-onmachinedesignstudio/releases/klipper-e3-r2d2-UPDATE-R2-2026-12-26.111.zip
- Nach Merge in main: https://github.com/Raz-666/onMachineDesignStudio/raw/main/releases/klipper-e3-r2d2-UPDATE-R2-2026-12-26.111.zip

## Installation (Dokumentation INSTALL.md)
- Update bestehender Installation: ZIP in den Config-Ordner hochladen, dann `bash ~/printer_data/config/klipper-e3-r2d2/update.sh`. update.sh entpackt über das alte Paket.
- Erstinstallation: `setup.sh` (Umgebungs-Assistent, Health-Check).
- Nicht ausgeführt: keine Installation auf Raspberry Pi oder Drucker. Keine Hardwarefreigabe.

## Prüfstand (Commit 5794cfc, PR #71)
- CI: success (Run 51914131624).
- Lokal alle Schritte der CI-Suite gelaufen: Host-Verträge, R81 (23/23), Megatest (224 Läufe, 0 FAIL), R91, R197 (476 Checks), R225, Golden-Baseline stable/next, Review-Bundle check (Quellgröße 132,97 MB von 134,2 MB, Reserve ~435 KB).

## Was in main ist
- main = `3f98496` (Merge PR #70). Darin enthalten: PR #69 (Head `48f7577`) vollständig, A38-11-Arbeit bis `60e997d`.
- Main-CI auf `3f98496`: success (Run 51899717472).
- Agenten-Branches gegen main: 10 von 12 sind vollständig in main enthalten.
- Nicht in main:
  - `arena/21794c12-onmachinedesignstudio`: 2 Commits vom 19.11.2026 an `docs-notes/MASTER-TODO.md`, veraltet. Nicht gemergt, nicht gelöscht.
  - `codespace-supreme-space-couscous-x6g7v9q9ww9fvwvg`: Import mit README und einer 34-MB-Bundle-Datei (`r2d2-repo.bundle`). Kein Projektinhalt. Nicht gelöscht.
- Nichts davon wurde ungeprüft gelöscht.

## Offen / bekannte Einschränkungen
- Erkennung G-Code: Außenwand P 0,69 / R 0,60 (Korpus, 12 Dateien). Innenfüllung, Deckflächen und Stützen werden kaum bis gar nicht erkannt.
- MAN_V3 ist ein Sonderfall und kein Maßstab.
- Korpus-Dateien sind fremde Projekte, Lizenz ungeklärt, nicht im Repo.
- Abgeleitete Ausgaben ändern sich (Marker-Position, `CONF_CALIBRATED=0`). Makros, die CONF lesen, sind zu prüfen.
- Quellgröße des Repos nahe am Limit (Reserve ~435 KB). Jedes weitere große Artefakt vorher prüfen.
- Pi-Audio, Systemdienste, reales Pause-/Filamentverhalten, Druckerablauf: nicht getestet.
- Experimentelle Bereiche laut TESTKANDIDAT.md (Geschenkverpackungen, Range-3D-COIN, Plotter/Bildgenerator) nicht am Drucker erprobt.

## Für weitere Agenten
- Ausgangsbasis ist `main`. Vor Arbeit Stand prüfen (`git fetch`, `gh pr list`).
- Änderungen nur über Arbeitsbranch und PR. Kein direkter Push auf main. Merge nur nach ausdrücklicher Freigabe.
- Vor Paketbau: `tools/build_release_zip.py <version> --prepare`, PDFs regenerieren (alle `tools/make_*_pdf.py` und `tools/make_preview_manual.py`), committen, dann `--ref HEAD --output-dir releases`.
- Golden-Referenzen: Bei reinem Stempelwechsel nur nach Nachweis (alle Abweichungen stempelklassen-only) neu einfrieren.
