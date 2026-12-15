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

## Wiederholung bei vorübergehenden Fehlern

Gespeicherte Generatorjobs bleiben bei Speicher-/Dateisystemfehlern,
Arbeitsspeichermangel, expliziten Netzwerkfehlern bzw. HTTP 429/5xx und
Slicer-Prozessfehlern erhalten. Sie werden automatisch nach 30 Sekunden,
anschließend mit zunehmenden Abständen bis maximal 30 Minuten erneut versucht.
Andere wartende Aufträge laufen währenddessen weiter; ein Neustart erhält die
Wartezeit. Die Queue-Anzeige zählt auch wartende Wiederholungen. Explizites
Leeren der Warteschlange entfernt diese ebenfalls.

Ein vorübergehender Netzwerk- oder Ressourcenfehler wird in Bricks-Praxis und
strenger Vorbereitung nicht als fehlendes Originalteil ausgegeben. Bis die
Quelle wieder erreichbar ist, wartet die betroffene Vorbereitung insgesamt;
die Aufteilung einer nur teilweise erreichbaren Liste in sofort ausführbare
und später nachzuholende Positionen ist hierdurch noch nicht umgesetzt.
Ungültige Eingaben, nachgewiesene Geometrie-/Validierungsfehler und abweichende
vorhandene Dateien werden nicht endlos erneut erzeugt. Ein dauerhafter Defekt
kann daher nicht als automatisch erfolgreich ausgegeben werden.
Ein nach Zeitüberschreitung noch laufender Worker hält die Queue weiterhin,
bis er wirklich beendet ist. Danach wird ein dauerhafter Auftrag zur
Wiederholung vorgemerkt statt verworfen; ein ausdrücklicher Abbruch bleibt
vorrangig.
