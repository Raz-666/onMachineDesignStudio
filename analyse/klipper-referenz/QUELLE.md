# Referenz für die Offline-Parserprobe

- Quelle: https://github.com/Klipper3d/klipper/blob/29d4ec2d6d840ee839333306003a400da186d41d/klippy/gcode.py
- Upstream-Commit: `29d4ec2d6d840ee839333306003a400da186d41d`, am 15.11.2026 über die GitHub-API abgerufen.
- Lokale Datei `gcode.py`, SHA-256 `a2bcd6949b4263f608eaa71ba1cdfb713553542b7b90de739241b624f06415ae`.
- Der Originalheader nennt GPLv3. Ab 26.41 wird die unveränderte Referenz mitversioniert: `run_review_checks.sh` braucht sie offline auch nach Workspace-Verlust oder frischem Clone. Kein Runtime-/Drucker-Import; Verwendung nur für Offline-Parserproben, u.a. `analyse/override_material_probe.py`.
- Weitere getrennt gepinnte Referenzen für die noch offene SD-Integration: `virtual_sdcard.py` und `pause_resume.py`; Commit und SHA-256 unter `docs-notes/verification-26.41/upstream-sources.json`. Diese neueren Dateien sind kein Versionsnachweis der installierten Firmware.
- Diese Referenz belegt nicht die installierte Klipper-Version oder -Konfiguration eines realen Druckers. In der Probe wird nur der Parser mit Stub-Handlern verwendet; keine Hardwareverbindung.
