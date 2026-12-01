# Externer Klipper-Konfigurationsabgleich — 2026-11-30

Register #74, **begrenzter Quellabgleich, kein Live-Upgrade**. Quelle per `gh api`
abgerufen: [Klipper Config_Changes.md am festen Commit e6c3e65](https://github.com/Klipper3d/klipper/blob/e6c3e65fd583f2759f60dbec20a559e45d08fbd3/docs/Config_Changes.md).
Zu diesem Zeitpunkt zeigte `commits/master` auf e6c3e65 (2026-11-28).
SHA256, Blob-ID, Quellenumfang und ein unveränderter Auszug stehen unter
`verification-26.35/klipper-*`. Das ist ein prüfbarer aktueller Abruf, keine
Behauptung über die installierte Version des Benutzer-Pi.

| Externe Änderung | Prüfung am Paket / Folgerung |
|---|---|
| 2026-10-18 PID_CALIBRATE-Berechnung korrigiert | `macros/12_maintenance.cfg` nutzt den öffentlichen Befehl, keine eigene PID-Formel. Keine automatische Neukalibrierung oder neuen Werte. Bei bisher stabiler Heizung laut Upstream kein Zwang zum Ändern; bei Schwingungen kontrolliert neu kalibrieren. |
| 2026-09-15 TEMPERATURE_PROBE_CALIBRATE MANUAL_METHOD=tap statt METHOD=tap | Kein alter Aufruf im geprüften Paket. Keine Änderung erforderlich. |
| 2026-05-25 probe:z_virtual_endstop nicht mit anderen Z-Endstopptypen mischen | Im Beispiel nur kommentierte Option. Keine Nutzerkonfiguration ersetzt; konkrete Druckerkonfiguration vor Upgrade prüfen. |
| 2026-05-01 Eddy tap_threshold neu kalibrieren | Kein Eddy-Profil in den geprüften Runtime-Dateien. Falls der Benutzer eines extern eingebunden hat, dessen Kalibrierung gesondert erforderlich. |
| 2026-04-08 canboot/flash_can.py → katapult/flashtool.py | Kein veralteter Flashpfad in Setup/Update oder den geprüften Runtime-Dateien. Kein Firmwareflash ausgelöst. |
| 2026-03-18 Eddy Scan-/Tap-Parameter und z_offset → descend_z | Kein Eddy-Block im geprüften Paket. Externe Profile nicht als geprüft behauptet. |
| 2026-02-14 MANUAL_STEPPER STOP_ON_ENDSTOP | Kein solcher Paketaufruf. |
| 2026-02-07 sx1509/uc1701 I2C-Fehler jetzt Warnung | Upstream-Verhaltensänderung, keine durch Paketcode zu ersetzende Option. Fehlerfreiheit echter Displays nicht behauptet. |
| 2026-01-09 probe.last_z_result und screws_tilt_adjust-Z-Offsets | Kein Zugriff auf last_z_result im geprüften Paket. Keine Z-Kompensation nach Schraubenwerten eingebaut. Textausgaben externer PROBE-Aufrufe nicht live abgenommen. |
| 2025-11-06 veränderliche Koordinatenanzahl / .e-Zugriff | Suche nach `.position.e`, `gcode_position.e`, `.position[3]`, `axis_min/max[3]`, `homing_origin[3]` ohne Treffer in den geprüften aktiven CFGs, Setup/Update und Engine. XYZ-Zugriffe bleiben davon unberührt; kein pauschaler Test aller Drittmodule. |

Die vollständige Suchliste einschließlich leerer Trefferlisten liegt in
`verification-26.35/klipper-config-code-search.json`. Auch negative Suchtreffer
ersetzen keinen echten Klipper-Parser-/Laufzeittest mit der Benutzerkonfiguration.
Die vorhandene Agenda und die unter #74 geführte Live-/Feldprüfung bleiben
bestehen; dieser Nachweis schließt nur den fehlenden **aktuellen externen
Quellenabgleich** der genannten Änderungen. Ältere historische Änderungen und
extern eingebundene Benutzer-/Probe-/MCU-Profile sind nicht neu zertifiziert.
