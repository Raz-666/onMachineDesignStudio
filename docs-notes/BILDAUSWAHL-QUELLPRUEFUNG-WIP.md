# A38-05: Bildkopie aus Unterordnern – Arbeitsstand

Bei der Auswahl eines Bildes aus einem Unterordner kopiert der Watcher es wie
bisher begrenzt in eine private Datei im G-Code-Hauptverzeichnis und publiziert
sie ohne Überschreiben. Neu sind ein zweites, auf dieselben 16 MiB begrenztes
Lesen mit SHA-256-Abgleich, die Prüfung der kopierten Länge und eine Kontrolle
von Gerätestat/Dateistat und letztem Pfadbestandteil gegen den geöffneten
Ursprung. Übliche Änderungen oder ein Austausch während dieser Prüfung führen
zur Fehlermeldung und Aufräumung der temporären Datei. Der zweite Lesevorgang
ist zusätzliche I/O; reale Laufzeit und Druckpriorität auf dem Pi sind nicht
vermessen. Dateimodus und Zeitstempel der Kopie bleiben wie bisher erhalten.

Die Prüfung ist weder eine atomare Momentaufnahme noch eine Pfadreservierung:
übergeordnete Ordner und der Dateiname können nach der letzten Kontrolle
verändert werden; speziell koordinierte Änderungen können zwischen den
Lesevorgängen unbemerkt bleiben. Der Kopiervorgang prüft keine Bildpixel, und
eine später erzeugte Datei ist kein Nachweis der Druckbarkeit. Bereits im
Hauptordner liegende Bilder werden nicht kopiert; bei bestätigter Auswahl
werden sie begrenzt zur Hashbildung gelesen. Ein Fehler überschreibt vorhandene
Ziele nicht; eine schon publizierte Kopie kann bei einem späteren Fehler bleiben. Die regulären
Bilddecoder und Queue-Prüfungen bleiben separat zuständig.

Gezielte Tests: Bildkopie 16/16 für aktive Engine und Kompatibilitätseinstieg,
darunter gleicher Name, parallele Kollision, Symlinks/FIFO, abgebrochener
Kopierlauf, gleich große Änderung mit zurückgesetztem mtime, Pfadaustausch,
verkürztes Lesen und echte Watcher-Fehlermeldung. Bilddecoder 15/15,
Auswahl-/Bestätigungsblock 14/14. Ein erster Testlauf für die rein
statbasierte Zwischenversion scheiterte bei geändertem Inhalt und identischem
mtime/ctime auf diesem Dateisystem; deshalb wurde der begrenzte erneute
Bytevergleich ergänzt. Kein Gesamtlauf und kein Hardwaretest.

## Bestätigte Auswahl für Texture MAP

Die neue Auswahl speichert Sequenz und Quellpfad als **einen** Request. Der
Watcher behandelt ihn bei Idle und sendet eine Completion an Klipper; das
Makro übernimmt das Ergebnis nur, wenn dessen Sequenz noch der aktuellen
Anfrage entspricht. Texture und Toolchain verwenden den Browser-Fallback nur,
wenn Request und Ergebnis zusammenpassen. Die sichtbare Texture-Zeile
`Img: next/clear` wechselt durch die aktuelle Seite der Root-Bildliste; sie
löscht zuerst einen ausdrücklich gespeicherten `texture_map`, falls vorhanden.
Es wird auf die Abschlussmeldung gewartet. Der alte umfassende SD-Browser
bleibt geparkt; sein weiter vorhandener `SDNAV_GO`-Pfad verwendet dieselbe
Bestätigung, falls er wieder aktiviert wird. Menüexport und Web-Abbild wurden
aktualisiert.

Schnelle neue Anfragen invalidieren die ältere Auswahl. Ein bereits laufender
alter Kopiervorgang kann eine zusätzliche kollisionsgeschützte Bildkopie
hinterlassen, aber dessen verspätete Bestätigung überschreibt die aktuelle
Auswahl nicht. Nur der zuletzt gesehene Request wird bearbeitet; das ist keine
verlässliche Mehrfachauftrags-Queue. Beim Watcher-Neustart wird ein offener
Request wie bisher nicht automatisch erneut ausgeführt: erneut auswählen. Eine
nicht zugestellte Completion meldet keinen Erfolg und bleibt unbestätigt.

Alte `img_pick_file`-Werte sind nicht nachweisbar bestätigt und werden daher
nicht mehr als MAP-Fallback übernommen: bitte neu auswählen. Explizites
`MAP=...`, ein bereits gespeichertes `texture_map` und bestehende Queue-Jobs
bleiben unverändert; historisch gespeicherte explizite Maps können nicht
nachträglich auf ihre damalige Auswahlbestätigung zurückgeführt werden.

Die Bestätigung enthält Geräte-/Inode-/Größen-/Zeitrevision **und SHA-256**
des gelesenen Rootbildes. Bei Texture MAP und MAP-Werkzeugketten prüft die
Queue die Revision und vergleicht den Hash der in den privaten Snapshot
kopierten Bytes mit dem bestätigten Hash, bevor der Auftrag gespeichert wird.
Auch ein erneuter Versuch mit vorhandenem Snapshot prüft den Hash. Bei
Abweichung wird keine Queue-Bestätigung erteilt; neu auswählen. Der danach
privat abgelegte Snapshot bleibt nach neuer Auswahl oder Neustart unverändert.
Explizite Maps tragen absichtlich keine Browserbindung.

Dies beweist keine atomare Momentaufnahme, keine Herkunfts-Authentizität und
keine Bild-/Druckqualität. Gleichzeitige Schreiber sind nicht reserviert, und
auch der private Snapshot ist nicht gegen beliebige spätere externe Änderung
abgesichert. Die Prüfung bindet die bei der Auswahl tatsächlich gelesenen
Bytes an die bei Annahme kopierten Bytes. Negative oder ungewöhnlich große
Statwerte werden beim Pick als nicht unterstützt gemeldet. Die nicht-aktuelle
Legacy-Nonce kann weiterhin eine Bildkopie auslösen, aber keine neue
MAP-Bestätigung setzen.

Gezielte Prüfungen: 9/9 neue Tests (echte Makro-/Klipper-Parser-Harness,
aktueller Watcherblock, Kollisionsname, alte/neue Anfrage, Fehler, Neustart,
LCD/Web-Aktion, explizite Maps und Legacy-Zustand), Handoff 8/8, bestehende
Bildauswahl 14/14, Kopie 16/16. R237-Check zunächst 12/14 wegen zweier bereits
im Ausgangscommit veralteter Strukturbehauptungen; nach Anpassung an aktuelle
MAP-Übergabe und den bestehenden Accel-Cap-Setter 14/14. Das ist kein
Gesamt- oder Hardwaretest. PDF-Handbuch und Menüexport sind neu erzeugt.

Der Revisions-/Queue-Folgeblock bestand `tools/test_image_map_provenance.py`
6/6: Austausch vor/nach der Auftragseingabe scheitert für direkte Texture-
und Toolchain-Jobs; bereits bestätigte Snapshots überstehen Neuauswahl und
Queue-Neustart. Ein echter direkter Texture-Worker lief mit dem eingefrorenen
Bild (das einfarbige Testbild erzeugte dort keine Verschiebung; dies ist kein
Nachweis der sichtbaren Textur). Explizite Maps bleiben unabhängig von der
Browserrevision. Die Auswahlprüfung 9/9 umfasst auch einen Austausch des
veröffentlichten Ziels vor der Revisionsbindung. Eine Gegenprobe umgeht den
Stat-Guard und zeigt, dass geänderte Bytes trotzdem über den Hash abgelehnt
werden; sie ist keine vollständige Simulation aller Dateisystemrennen.
