# Automatische Fortsetzung gespeicherter Generatoraufträge

Nach einem Watcher- oder Rechnerneustart werden gespeicherte laufende und
früher als `interrupted` markierte Generatorjobs wieder in FIFO-Reihenfolge in
die Warteschlange aufgenommen. Die eingefrorenen Eingangsdaten bleiben dabei
erhalten. Explizit vom Bediener abgebrochene Aufträge werden nicht neu gestartet.
Dies betrifft die Erzeugung von Dateien, nicht das automatische Wiederanheizen
oder Fortsetzen eines bereits begonnenen physischen Drucks.

Wenn ein Planungsauftrag bereits Plattenkinder dauerhaft eingestellt hat,
wird diese Verbindung zusammen mit den Kindern in SQLite gespeichert. Nach
Neustart werden die vorhandenen Kinder fortgesetzt statt den gesamten Plan
nochmals einzureihen. Dies gilt für neu angelegte Plattenbatches; bei älteren,
schon vor diesem Mechanismus unterbrochenen Planungsaufträgen ist eine
Doppelplanung nicht in jedem Fall erkennbar.

Bereits veröffentlichte strenge und Praxis-Bricksplatten werden bei erneuter
Ausführung nach Möglichkeit wiederverwendet; strenge vorberechnete Platten
werden dafür auf ihren gespeicherten Hash geprüft. Bei anderen Generatoren
kann ein Ausfall unmittelbar nach der Veröffentlichung und vor der
Queue-Bestätigung eine zusätzliche kollisionsfrei benannte Datei erzeugen.
Ein automatisches Wiederholen beliebiger dauerhafter Verarbeitungsfehler ist
noch nicht implementiert; solche Fehler werden weiterhin gemeldet. Es gibt
keine Garantie, dass ein Auftrag bei fehlenden Quellen, nicht verfügbarem
Speicher oder einem dauerhaft defekten Slicer erfolgreich abgeschlossen wird.
