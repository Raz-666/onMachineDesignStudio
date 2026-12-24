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

## Ergänzung .61: Ordnerzugriff bei gleichzeitigem Umbau

Der Seitenleser öffnet Unterordner relativ zum bereits geöffneten
Elternverzeichnis und folgt dabei keinen symbolischen Links. Ein Link, der
während des Öffnens an die Stelle eines Ordners gesetzt wird, lenkt diesen
Seitenleser nicht in ein anderes Verzeichnis. Ein bereits geöffnetes
Verzeichnis bleibt beim Lesen gepinnt. Das konfigurierte SD-Wurzelverzeichnis
darf selbst ein symbolischer Link sein.

Die Anzeige ist kein eingefrorener Dateisystem-Snapshot: Wird ein Ordner nach
dem Lesen umbenannt oder ersetzt, können angezeigte Namen veralten. Die
spätere explizite Dateiauswahl läuft weiterhin über den bestehenden
Klipper-Startdialog und ist kein an den Seitenleser gebundener Dateideskriptor.
Bei gleichzeitigem Umbau daher die Seite vor der Auswahl erneut laden.
Offline-Tests simulieren Austausch vor dem Öffnen und vor dem Lesen sowie
Fehlerpfade; ein gleichzeitiger Umbau am echten Drucker wurde nicht geprüft.
