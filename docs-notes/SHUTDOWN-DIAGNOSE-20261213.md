# Feld-Diagnose 13.12.2026 (offline)

Der bereitgestellte Diagnoseauszug belegt: Klipper `virtual_sdcard.py`
`get_file_list(check_subdirs=True)` -> `os.path.getsize` eines fehlenden
`.gcode`-Eintrags -> `FileNotFoundError` -> Internal error und Shutdown.
Die zweimalige Nennung desselben Eintrags ist mit einem verwaisten Symlink
vereinbar, seine Art ist im Auszug selbst nicht nachgewiesen. Es ist nicht
die gewählte Shape-Datei. Der gepinnte Klipper-Code hat diesen Fehlerpfad;
dieser Block ändert weder Klipper noch entfernt er fremde Dateien/Links.
Das Problem kann bis zur lokalen Prüfung/Bereinigung weiter auftreten.

Snapshots existierten im `crash_archive/` als `.log`; Mainsail listet diese
nicht unbedingt. Das Diagnosepaket enthält aktuelle Snapshot-Ausschnitte.
Der Timer-too-close-Vorfall beim Meshen ist ein separater, ungeklärter Fall.

Der alte Evidenz-Watchdog sendete außerdem unabhängig von `SET_RECOVERY` nach
Ablauf des Timers einen Restart. Sein Zeitfenster blieb bei READY bestehen,
sodass ein zweiter Shutdown innerhalb desselben Fensters ungewollt vorzeitig
neu gestartet werden konnte. In diesem Stand ist der Restart dieses
Watchdogs entfernt; er erfasst weiterhin Evidenz. Die separate Recovery-Leiter
kann bei eingeschaltetem Recovery weiterhin freigegebene Fälle neu starten.
Kein vollständiger Beweis gegen alle externen Neustartauslöser, keine
Hardware-/Installationsfreigabe. Auf bereits installierter .107c unverändert.
