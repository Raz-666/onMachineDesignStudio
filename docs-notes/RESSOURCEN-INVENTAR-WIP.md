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

## Indirekte Kandidatenpfade (Quelltext, keine Laufzeit)

`python3 tools/r2_resource_paths.py > resource-paths.json` ergänzt das Inventar
um eine lesende lexikalische Suche von jedem `delayed_gcode` über literal am
Zeilenanfang stehende `gcode_macro`-Aufrufe zu `SAVE_VARIABLE`. Fundstellen
enthalten Pfad/Zeile und einen kürzesten gefundenen Kandidatenpfad; rekursive
Aufrufe terminieren. Bei gleichnamigen Definitionen werden alle Kandidaten
verfolgt, nicht eine installierte Definition erfunden. Quellhashes sind
enthalten; eine Änderung zwischen Inventarisierung und Lesen bricht den Lauf
ab. Die Ausgabe gehört in eine lokale Arbeitsdatei, nicht auf die Drucker-SD.

Beispiellauf auf dem aktuellen Quellstand: `_STATE_WATCHER` erreicht im
lexikalischen Graphen 32 Abschnitte mit 25 möglichen Schreibstellen, darunter
die drei direkten und weitere beispielsweise über `_LEGACY_DIALOG` und
`_PRINT_CLEANUP`. `_START_CONFIRM_WAITER`: 49 Abschnitte / 30 mögliche
Schreibstellen; `_BS_EVAL`: fünf / eine; `_START_LOAD_CHECK`: einer / eine.
Dies sind ausdrücklich **keine** sicheren oder gleichzeitig erfüllbaren
Ausführungspfade und keine Zählung der Schreibvorgänge. Viele Vorbedingungen
und dynamische Zeilen bleiben unaufgelöst. Timer-Neuplanung verbindet die
Einzelberichte nicht automatisch; dynamische Aufrufe, native Befehle,
Includes, mehrzeilige/verschachtelte Templates und Makroumbenennungen können
Pfade verbergen oder falsche Kandidaten erzeugen. Nicht gefundene Pfade beweisen
keine Schreibfreiheit. Ein Bericht markiert zusätzlich sichtbare dynamische
Zeilen und unaufgelöste Unterstrich-Kommandos, aber nicht alle Unsicherheiten.

Offen: manuelle Prüfung der Kandidaten und der nicht erfassten Aufrufarten,
installierte Includes und native Klipper- bzw.
Moonraker-Schreibzugriffe, Dateisystem-/SD-Verhalten, CPU/RAM- und Timerlatenz
unter Drucklast, reproduzierbare Messbedingungen und ein konkretes Budget.
Keine Änderung der Timer oder automatisierte Hardwaremessung ohne gesonderte
Freigabe. Die Skriptprüfungen bestanden im 187-Test-Block; die drei neuen
Pfadtests und zwei Inventartests bestanden gezielt (5/5).

### Exemplarische manuelle Einordnung eines Kandidaten

Die Quellkette `_STATE_WATCHER` → `_END_AT_LAYER` → `PRINT_END` →
`_OPT_END_CAPTURE` → `_OPT_RESTORE_BASELINE` ist kein 1-Sekunden-Schreibloop:
Der erste Aufruf steht im Zweig für eine erkannte neue Schicht und ein aktives,
erreichtes Stoppziel (`macros/01_state.cfg`), der zweite hinter der
Kalibrierungs-SD-Sperre (`macros/06_temp_controls.cfg`). Der Restore-Aufruf
steht im Capture-Zweig für leeren Dateinamen oder `cancelled` und vorhandene
Baseline (`macros/08_print_start_stop.cfg`). Ob diese Zustände nach den
vorherigen Befehlen tatsächlich gemeinsam auftreten, ist damit nicht bewiesen.

Falls der Restore-Zweig mit gültiger Baseline vollständig gerendert und
abgearbeitet wird, enthält sein statischer Templatekörper 16×2 plus 26×5 plus
sieben weitere, also **169 `SAVE_VARIABLE`-Befehle** (`macros/05_materials.cfg`).
Das ist eine bedingte Quellzählung, keine gemessene Anzahl physischer
Dateischreibvorgänge: Abbruch, Fehler, Klipper-Version und Speicherschicht
sind hier nicht ausgewertet. Sie macht den Unterschied zwischen wenigen
Quellstellen und potentiell vielen durch Schleifen erzeugten Befehlen sichtbar.
Andere Pfade, insbesondere dynamisch erzeugte Aufrufe, bleiben zu untersuchen.
