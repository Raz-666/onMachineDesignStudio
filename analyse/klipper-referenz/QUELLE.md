# Referenz für die Offline-Parserprobe

- Quelle: https://github.com/Klipper3d/klipper/blob/29d4ec2d6d840ee839333306003a400da186d41d/klippy/gcode.py
- Upstream-Commit: `29d4ec2d6d840ee839333306003a400da186d41d`, am 15.11.2026 über die GitHub-API abgerufen.
- Lokale Datei `gcode.py`, SHA-256 `a2bcd6949b4263f608eaa71ba1cdfb713553542b7b90de739241b624f06415ae`.
- Der Originalheader nennt GPLv3. Ab 26.41 wird die unveränderte Referenz mitversioniert: `run_review_checks.sh` braucht sie offline auch nach Workspace-Verlust oder frischem Clone. Kein Runtime-/Drucker-Import; Verwendung nur für Offline-Parserproben, u.a. `analyse/override_material_probe.py`.
- Weitere getrennt gepinnte Referenzen für die noch offene SD-Integration: `virtual_sdcard.py` und `pause_resume.py`; Commit und SHA-256 unter `docs-notes/verification-26.41/upstream-sources.json`. Diese neueren Dateien sind kein Versionsnachweis der installierten Firmware.
- Diese Referenz belegt nicht die installierte Klipper-Version oder -Konfiguration eines realen Druckers. In der Probe wird nur der Parser mit Stub-Handlern verwendet; keine Hardwareverbindung.

- Seit .76 zusaetzlich `print_stats.py` aus demselben e6c3e65fd583f2759f60dbec20a559e45d08fbd3: SHA256 `dee95b70bf02b671368a3b2a6b068582b45dcdab9c071f931e34e7854d1a33e1`. Die reale Status-API liefert Schichtzaehler ausschliesslich unter `info`; die SD-Testumgebung wird dagegen geprueft. Original GPLv3-Header erhalten.

- Seit .86 zusaetzlich `firmware_retraction.py` aus e6c3e65fd583f2759f60dbec20a559e45d08fbd3, SHA256 `87d9ad3fe69bf5e563b5e1a68fad6d9346b4e128d3eb08b233347d757e4d4010`. Originaler GPLv3-Header erhalten. Offline-Test bindet echte SET_RETRACTION/G10/G11-Handler an gepinnten Dispatcher, nur Konfigurations-/Geraetetransport simuliert. Kein Import in den Runtime-/Druckpfad, kein Beweis der installierten Firmware. Provenienz: `docs-notes/verification-26.86/upstream-source.json`.

- `manual_probe.py`: unveraenderter Upstream-Stand `9ef7a5b018ce7e5c35ea1a5f25ffe332d9bf9247`, `klippy/extras/manual_probe.py`, SHA-256 `d8952593e9b921513413d6876ac211758a77bad866689e7c909a9e4da631371d`, GPLv3-Header erhalten. Nur Offline-Tests, kein Nachweis der installierten Version.

- `gcode_arcs.py`: unveränderter Klipper-Stand `9ef7a5b018ce7e5c35ea1a5f25ffe332d9bf9247`, SHA-256 `bcb9fcd2833031991a4e4a8c9d4454b0ad8eeea7f0ee75f8b9435a68c5af2fbe`. Offline-Orakel für Bogenebenen, Richtungen und Segmentierung; GPLv3-Header erhalten. Keine Aussage über die tatsächlich installierte Firmware.
