# Zwischenstand .107v – Queue-Aufnahme und Range-Schichtindex

## Umgesetzt

* Range, Blocks und Texture übergeben ihre Parameter als einzelne unveränderliche
  Momentaufnahme an das Klipper-Extra `r2_queue_intake`. Eine beschränkte
  Hintergrund-Warteschlange speichert sie einzeln und bestätigt erst nach dem
  SQLite-Commit mit `saved` und eindeutiger ID. Wiederholte Anforderungen
  überschreiben sich nicht mehr. Range und Blocks schreiben beim Erzeugen nicht
  mehr viele `SAVE_VARIABLE`-Dateien; Texture übernimmt Presets/Parameter in
  die Momentaufnahme, ohne die gespeicherten Menüeinstellungen umzuschreiben.
* Der Watcher übernimmt gespeicherte Aufträge auch nach Neustart und später
  eintreffende Aufträge während sicherer Ruhe. Druck/Bewegung und RAM haben
  weiterhin Vorrang. Eine bei Annahme aufgenommene Quell-/Bildrevision wird
  vor Übernahme und Ausführung erneut geprüft. Bereits laufende Aufträge nach
  Watcher-Neustart sind `interrupted`, werden nicht ungefragt wiederholt.
* Clear/STOP durchläuft die Intake-FIFO als Barriere. Schon gespeicherte
  wartende Einträge werden transaktional gestrichen; eine Rowid-Grenze schützt
  spätere gespeicherte Einträge vor einem verspäteten Clear. Der Watcher
  behandelt laufende und bereits übernommene Jobs weiterhin separat. Fehler
  beim Speichern werden nicht als erfolgreicher Abbruch ausgegeben.
* Der Generator-Hold hieß `_R2_ACQUIRE_GEN`. Klippers Parser zerlegt diesen
  Namen bei der Ziffer, sodass der Befehl in der realen Dispatch-Logik nicht
  den registrierten Handler traf. Der Handler heißt jetzt `_GEN_ACQUIRE_HOLD`;
  der Offline-Test führt ihn durch den referenzierten Klipper-Parser aus.
* Range zählte eine geometrisch ergänzte Spiralgrenze unmittelbar vor einem
  echten `LAYER_MARK` doppelt. Die Kollision wird aufgelöst, ohne eine andere
  Grenze vor einem neuen Z-Verfahrweg zu löschen. Der Postprozessor liest die
  Layerhöhe vorab auch aus dem Footer und ergänzt Schichtgrenzen nach wenigen
  vorhandenen Kommentaren ohne Segmentzahl-/Objektgrößenschwelle. Das behebt
  auch die getesteten Floor-/Top-Anker und fehlenden Cap-Marker der Vase.
* `update.sh` installiert beide Klipper-Extras vor dem Neustart und bricht bei
  Konflikt ab. Die Aufnahme verwendet einen Hintergrundthread mit niedrigerer
  CPU-Priorität; keine SQLite-Arbeit läuft im G-Code-Handler selbst.

## Sicherheit und Umfang

Die erste Meldung `pending storage` ist keine Speicherbestätigung: erst
`[queue] ... saved` bedeutet, dass SQLite den Commit gemeldet hat. Vorheriger
Strom-/Klipperausfall kann die RAM-Anfrage verlieren. Bei fehlender Bestätigung
vor erneutem Absenden den Journalstatus prüfen, um Duplikate zu vermeiden:
`python3 /PFAD/ZU/tools/r2_durable_queue.py --data-dir ~/printer_data`.
Bei `interrupted` Ausgabe/Teildatei prüfen und nur bewusst neu einreichen.
Dateisystem, SD-Karte und Hardware können trotz SQLite FULL bei Stromausfall
versagen; dies wurde nicht physisch getestet. Asynchrones Schreiben vermeidet
Blockieren des Klipper-G-Code-Handlers, kann aber trotzdem Datenträgerlast
während des Drucks erzeugen; es beweist keine Behebung von MCU-Timingfehlern.
Andere Generatoren nutzen weiterhin ihre bisherigen Nonce-Kanäle und sind
nicht Teil dieser persistenten Aufnahme. Bestehende Logs beweisen keinen
alleinigen Auslöser für `Timer too close`.

61 gezielte Tests bestanden. Getestet offline: echte referenzierte Klipper-Parser/SD-Abläufe mit simulierten
Geräten, Queue-Commits/-Neustart/-Clear, verzögerter Clear mit jüngerer Anfrage,
Spiral-/Range-/Floor-/Top-Regressionen sowie Konturorientierung für beide
Umlaufrichtungen, Loch und mehrdeutigen offenen Pfad. Keine reale
Drucker-, Wärme-, Motor- oder Stromausfallprüfung. Offene Wandkonturen bleiben
physikalisch nicht eindeutig; Ausgaben vor dem Druck prüfen.
