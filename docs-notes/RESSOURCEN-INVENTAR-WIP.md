# A38-15: statische Timer- und Schreibstellen – Arbeitsstand

`python3 tools/r2_resource_inventory.py` inventarisiert lesend die eingecheckten
`macros/*.cfg` und `menus/*.cfg`: Abschnitte `delayed_gcode`, explizite
`initial_duration`, Fundstellen von `SAVE_VARIABLE` und
`UPDATE_DELAYED_GCODE`, Pfad, Zeile, Abschnitt und Quellen-SHA-256. Dynamische
IDs/Variablennamen erscheinen als `null`. Der Befehl ändert keine Druckerdateien
und kontaktiert keinen Drucker. Ein JSON-Ablageort kann per Shell-Umleitung
gewählt werden; die Ausgabe ist kein Installations- oder Druckauftrag.

Im gegenwärtigen Arbeitsbaum ergeben sich 19 Quelldateien, 32 statische Timer,
fünf davon mit sichtbarer `initial_duration`, 1.435 Schreibstellen und 77
Timer-Neuplanungsstellen. Das sind **Quellfundstellen**, keine Schreibvorgänge,
Ausführungen pro Sekunde oder Verschleißwerte. Das Skript interpretiert Jinja,
Includes, Bedingungszweige, dynamische Makros und Kommentare nicht vollständig;
Fundstellen können falsch positiv sein, indirekte Aufrufe fehlen. Die Anzahl
kann sich bei laufender Entwicklung ändern; nur die Ausgabe mit Quellhashes
beschreibt den jeweils untersuchten Stand.

Erste manuelle Zuordnung, keine Laufzeitmessung:

- `_WATCHDOG` plant sich in `macros/01_state.cfg` mit fünf Sekunden neu und
  den `_STATE_WATCHER` mit einer Sekunde; Letzterer plant sich ebenfalls neu.
  Auswirkungen von Überlagerung, Reaktorauslastung und Verzögerung sind nicht
  gemessen.
- Die drei sichtbaren persistenten Schreibstellen im `_STATE_WATCHER` betreffen
  Schichtpausen-Einstellungen; sie stehen in bedingten Zweigen, nicht als
  unbedingter Schreibbefehl pro Sekundentakt. Ob weitere Helfer indirekt
  schreiben, bleibt gesondert zu untersuchen.
- `_START_CONFIRM_WAITER` hat fünf sichtbare Schreibstellen in
  Entscheidungs-/Abbruchzweigen; `_START_LOAD_CHECK` eine im Fehlerpfad und
  `_BS_EVAL` eine im Ergebniszweig. Keine dieser Angaben ist eine Messung der
  tatsächlich ausgeführten Schreibfrequenz.

Offen: indirekte Aufrufketten, installierte Includes und native Klipper- bzw.
Moonraker-Schreibzugriffe, Dateisystem-/SD-Verhalten, CPU/RAM- und Timerlatenz
unter Drucklast, reproduzierbare Messbedingungen und ein konkretes Budget.
Keine Änderung der Timer oder automatisierte Hardwaremessung ohne gesonderte
Freigabe. Die Skriptprüfungen bestanden im 187-Test-Block; eine vollständige
Wiederholung nach den späteren Watcher-/Menükorrekturen steht aus.
