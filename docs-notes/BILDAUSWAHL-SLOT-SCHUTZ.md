> .107z erweitert ausschliesslich die Jobannahme und das anschliessende Lesen um
> eine Dateirevisionspruefung; Auswahl/erster Klick selbst sind weiterhin nur an
> den Namen gebunden. Details: [DATEI-BILD-WORKFLOWS-107z.md](DATEI-BILD-WORKFLOWS-107z.md).

# Bildauswahl: Slot-, Namen- und Hostgrenzen

Die zehn sichtbaren Bildslots koennen beim Blaettern, Upload oder Sortieren
wechseln. Die zweite bestaetigende Aktion fuer Lithophane, ColorPic und Stencil
muss denselben Generator-Slot UND denselben sicheren Root-Bildnamen zeigen;
aendert sich die Liste, wird das neue Bild erneut scharfgeschaltet statt ein
Job erzeugt. Die LCD-/Web-Markierung und das Menue-Exit folgen derselben
Namenspruefung. StringArt bestaetigt Muster und Bildname, nicht bloss den
festen Generator-Key. Timeout und ein anderer Generator loeschen die Bindung.
Leere/unsichere Slots duerfen keine alte ColorPic-Auswahl wiederverwenden.
Ein expliziter gueltiger Konsolenaufruf ohne CONFIRM bleibt einschrittig.

Die Root-Liste nimmt nur regulaere Dateien und sichere PNG-/JPEG-Basisnamen auf;
Steuerzeichen, Quotes, Semikolon, Doppelkreuz, Backslash und Pfade werden an
den hier erfassten UI-/Hoststellen verweigert. Der bestehende Unterordner-Pick
kopiert weiterhin ohne Ueberschreiben in den Root und verweigert nun auch das
Doppelkreuz. Die betroffenen Watcher-Einstiege normalisieren unerlaubte Pfade
nicht mehr zu einem anderen gleichnamigen Root-Bild. Bildloeschen verlangt
weiterhin zwei bewusste Klicks und ist bei Druck/Pause gesperrt. Fehlgeschlagene
Hostpruefungen melden einen generischen Fehler, ohne gefaehrliche Namen in
G-Code-Nachrichten zu interpolieren; eine Meldung kann trotzdem verloren gehen.

Diese Bindung ist **ausschliesslich ein Name**, kein Inhalts- oder Revisions-
Token. Ein gleichnamiger Austausch zwischen Anzeige, Klick, Warteschlange,
Pruefung, Oeffnen oder Loeschen wird nicht verlaesslich erkannt. lstat ist keine
atomare Writer-/Delete-Reservation; fremde Prozesse koennen den Pfad aendern.
Der Block schuetzt weder alle Bild-/Plotter-/Loeschpfade noch beweist er gueltige
Pixel, Decoder-Speichergrenzen, Jobabschluss, Zustellung, Dateisystem-Crash-
festigkeit, Druckparameter oder Hardwarewirkung. Bei unbekannter Datei nicht
loeschen. Tests verwenden temporaere Dateien, gepinnten Dispatcher und simulierte
Geraete; keine Druckerbewegung oder Installation.

## Stand 2026-12-12: Revisions-Binding (A38-05)

Der beschriebene Restfehler "dieselbe Datei kann zwischen Anzeige,
Bestaetigung und Ausfuehrung ausgetauscht werden" ist im Arbeitsbaum
geschlossen: der Watcher pusht pro sichtbarem Slot die Stat-Revisions
`dev:ino:size:mtime:ctime` (`_SDM.litho_revs`), die Zwei-Tasten-
Bestaetigung vergleicht UND den Namen UND die Revision (Wechsel = erneutes
Armen mit Meldung), `_GEN_GO` speichert `<familie>_file_rev`
(`litho_file_rev` fuer Litho und ColorPic, `stencil_file_rev`,
`stringart_src_rev`) und die vier Nonce-Handler lehnen ab, wenn die frisch
gemessene Revision vom gespeicherten Wert abweicht ("image changed since it
was armed - select it again"). Die Generatoren pruefen die Revision
zusaetzlich beim Lesen (`source_revision`, Doppelpruefung im Read-Pfad).
Unveraendert offen: keine Reservation gegen fremde Writer, keine
Zustellgarantie der Fehlermeldung, Stat-Revisions statt Inhalts-Hashes
und kein Pixel-/Decoder-Nachweis fuer den Vergleich.
