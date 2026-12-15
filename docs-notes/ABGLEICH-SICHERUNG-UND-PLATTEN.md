# Sicherung und integrierte Funktionen

Verglichen: `recovered-local/reset-backup-next.tar.gz` (58 gesicherte Pfade)
mit dem Arbeitsbaum nach .19. Alle gesicherten Pfade sind vorhanden. In den
abweichenden Python-Dateien fehlt keine frühere Definition auf oberster Ebene
(automatischer AST-Namenvergleich; keine Aussage zur Gleichheit der inneren
Implementierung). Bei den Klipper-Menü-/Makroabschnitten fehlten die früheren
Recovery-Latches, fünf Live-Retract-Freigaben, drei gespeicherte Motion-Toggles
und die Blocks-Ausgabewahl. Die Recovery-Latches bleiben entsprechend der
Nutzerentscheidung entfernt. Die fünf Live-Freigaben und die Blocks-Wahl sind
wieder erreichbar. Die drei alten Motion-Toggles werden nicht blind übernommen:
die heutigen zugehörigen Eingabefelder steuern direkt LIVE statt die alten
Speicherwerte; die alten Schalter würden eine andere Einstellung umschalten.

Strenge Bricks-Teile werden bei passender Queuekapazität vorab quellengebunden
und danach pro Exemplar in eigene ausführbare, einzeln abbrechbare Plattenjobs
zerlegt. Jede Platte besitzt eine eigene Kopie sämtlicher beim Laden tatsächlich
benötigter Katalogantworten und Originalquellen, inklusive Dekorbilder bei
manueller Farbtrennung. Fehlende Quellen stehen im Plan, andere Teile bleiben
in der Queue. Das Quellladen geschieht in der Vorbereitung nach deren Annahme,
nicht beim ersten Annahmezeitpunkt. Sehr große Listen nutzen bei nicht
hinreichender Queuekapazität den bisherigen gestaffelten Gesamtplan.

Blocks bietet wieder STL oder direkten G-Code. STL ist ein voxelbasiertes
Modell und wird nicht als fertige Druckdatei bezeichnet; Ausgabemodus,
Quelldatei und Einstellungen werden in den persistenten Job übernommen.

Die neun Bricks-Arbeitsstände 26.55 bis 26.63 wurden zusätzlich gegen die
aktuellen Python-Produktionsmodule verglichen: 8, 11, 13, 17, 19, 20, 21,
22 beziehungsweise 24 vorhandene Modulpfade pro Archiv. Keine darin definierte
Top-Level-Funktion oder -Klasse fehlt unter demselben Namen im aktuellen
Modul. Das ist ein Symbolabgleich, keine Gleichheitsbehauptung für Funktions-
inhalte oder für andere Archive.
