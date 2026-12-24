# LIVE-Temperaturen und archivierte Dateirevisionen

## Temperatur waehrend eines Druckjobs

`SET_LIVE_HOTEND_TEMP T=…` und `SET_LIVE_BED_TEMP T=…` setzen bei tatsaechlicher Aenderung das native Ziel zuerst. Waehrend `printing`, `paused` oder `filament` wird der angenommene Wert zusaetzlich als fluechtiger LIVE-Pin gespeichert. Datei-M104/M109/M140/M190 mit positivem Ziel, markierte und Z-geschaetzte Layerwechsel sowie der automatische naechste Objektstart beruecksichtigen diesen Wert. Auch AS SLICED unterdrueckt ihn nicht. Der Legacy-M109-Preheat-Sicherheitsdeckel geht vor. Kein Pin wird gesetzt, wenn der unveraenderte Schieberegler bestaetigt wird.

`RELEASE_LIVE_TEMP FIELD=HOTEND|BED|ALL` und die drei LCD-/Webbefehle entfernen nur die Prioritaet, ohne ein Heizungsziel zu schreiben. Der naechste gueltige Temperaturbefehl bzw. automatische Layerwechsel verwendet wieder die vorhandenen Datei-/Profilregeln. Die vorhandenen gespeicherten Temperatur-Overrides werden durch den LIVE-Setter weiter wie bisher aktualisiert; Freigabe loescht sie nicht. `_LIVE_RESET` loescht die RAM-Pins beim Druckstart/Ende/Abbruch, ohne sie auf einen spaeteren Job anzuwenden. Ein Neustart loescht die Pins ebenfalls, nicht die gespeicherten Overrides.

S0 in M104/M109/M140/M190 wird nie zu einem positiven Pin umgeleitet und loescht nach dem nativen Befehl den zugehoerigen Pin. `SET_LIVE_BED_TEMP T=0` schaltet das Bett aus, loescht den Bettpin und speichert keine Null als Profil. Hotend T=0 im LIVE-Editor bleibt als versehentlicher LCD-Wert ungueltig; fuer Aus `M104 S0` oder die regulaeren Abbruch-/Heater-Off-Befehle verwenden. Automatische Layer-/Z-Track-/Objektheizung heizt ein bereits auf Ziel 0 stehendes Heizgeraet nicht wieder auf. Ein anschliessender ausdruecklicher positiver Heizbefehl darf gemaess Datei-/Profilregeln wieder heizen. SD-Kalibrierungen einschliesslich pre-BEGIN sperren LIVE-Aenderung und Freigabe.

Ein `SET_HEATER_TEMPERATURE` direkt oder andere externe Makros koennen die regulären M-Befehl-Pfade umgehen. Ein globaler Shutdown-/Writer- oder Transaktionsschutz ist damit nicht behauptet. Keine physische Druckerpruefung.

## Snapshot-Historie und Wiederherstellung

Das bestehende Archiv `gcodes/.r2_originals` behaelt das erste Original je relativem Pfad als Standard. Watcher und File-Fix sichern weitere unterschiedliche **Vor-Schreib-Bytes** unter ihrem SHA-256, auch wenn ein Dateiname erneut hochgeladen wird. Eine Revision kann schon vorher von einem anderen Programm bearbeitet worden sein; die Software behauptet dafuer keine Herkunft als urspruenglicher Slicer-Upload. Unterschiedliche Pfade bleiben getrennt. Hashgleiche Bytes werden nicht doppelt abgelegt. Die Pruefung kontrolliert Erstdateien und Revisionen; fehlender/beschaedigter Blob sperrt dessen Wiederherstellung.

Vor einer Wiederherstellung Drucker und Dateischreiber stoppen. Der Helfer prueft dies nicht selbst; die Bestaetigung ist eine Bedienererklaerung. Die Ausgabe muss ein neuer Pfad innerhalb des G-Code-Roots sein und wird atomar nur erzeugt, wenn sie noch nicht existiert:

```sh
python3 tools/r2_archive.py --root /pfad/zu/gcodes list
python3 tools/r2_archive.py --root /pfad/zu/gcodes verify
python3 tools/r2_archive.py --root /pfad/zu/gcodes restore --file 'sub/teil.gcode' --to 'sub/teil-restored.gcode' --sha256 SHA_AUS_LISTE --confirm-printer-and-writers-stopped
```

Ohne `--sha256` wird die zuerst archivierte Fassung benutzt. Fuer weitere Wiederherstellungen einen jeweils neuen Ausgabepfad waehlen. Eine Restore-Datei kann vom Watcher erneut bearbeitet werden, sobald dieser wieder laeuft. Archive belegen zusaetzlichen Speicher und werden nicht automatisch geloescht. Die Prozesssperre koordiniert nur teilnehmende `OriginalArchive`-Instanzen, keinen externen Writer und keine Drucker-Reader-Reservation. Ein Fehler bei der Verzeichnissynchronisation kann nach der Veroeffentlichung auftreten; der Helfer verspricht dann keinen automatischen Rollback.
