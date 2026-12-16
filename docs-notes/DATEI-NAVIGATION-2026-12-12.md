# Dateiauswahl am Display (.60)

Unter **SD Card > Dateien Ordner** lädt Start/Aktualisieren auf Wunsch eine
Seite; Ordner öffnen, zurück, vor/zurück blättern und Datei ausdrücklich
anwählen. Das erreicht auch ältere Ausgaben und tiefe unabhängige Bricks-
Plattenordner, ohne vom 24er-Kurzmenü oder den 200 Root-Links abzuhängen.

Der Intake-Worker liest nur auf Anforderung einen Ordner. Er speichert maximal
acht Einträge im Klipper-Status; die alte Dauerspiegelung des gesamten Baums
bleibt abgeschaltet. Blättern allein ändert die gehaltene Dateiauswahl nicht.
Veraltete Antwortseiten werden verworfen; bei fehlendem Ordner oder vollem
Annahme-Thread erscheint eine Fehlermeldung, erneutes Laden bleibt möglich.
Bei parallelen Dateisystemänderungen kann die Sortierung zwischen Seiten
wechseln; gegebenenfalls aktualisieren. Keine Dateien werden hier gelöscht.

Begrenzungen: sichere ASCII-Pfadzeichen, maximal 512 Zeichen, 100.000 Einträge
pro Ordner; versteckte Dateien, Symlinks und Datenexporte sind ausgeblendet.
Die gepinnte Klipper-Version erkennt in Unterordnern nur kleingeschriebene
Endungen `.gcode`, `.gco`, `.g`; Großbuchstaben-Endungen werden ausgeblendet.
Offline wurden echtes Makrorendering, Klipper-Parser und gehaltener Reader mit
Doubles geprüft, nicht das reale Display oder Druckerhardware.
