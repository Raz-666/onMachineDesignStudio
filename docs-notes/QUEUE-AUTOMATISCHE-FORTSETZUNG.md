# Automatische Fortsetzung gespeicherter Generatoraufträge

Nach einem Watcher- oder Rechnerneustart werden gespeicherte laufende und
früher als `interrupted` markierte Generatorjobs wieder in die
Warteschlange aufgenommen. Bereite Aufträge laufen nach ihrer Wartezeit;
Wiederholungen werden nach ihrer Fälligkeit eingeordnet, damit ältere
Netzwerkfehler später bereite Aufträge nicht dauerhaft verdrängen. Die eingefrorenen Eingangsdaten bleiben dabei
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
werden dafür auf ihren gespeicherten Hash geprüft. Für aktuelle dauerhafte Generatorjobs sichern Ausgabequittungen auch andere
Einzel-, Gruppen- und Baum-Ausgaben vor erneuter Erzeugung; bei älteren Jobs
ohne passenden Beleg kann eine zusätzliche kollisionsfrei benannte Datei
entstehen. Ein automatisches Wiederholen beliebiger dauerhafter Verarbeitungsfehler ist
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

Bei bekannter Teileliste werden in Bricks und Botanical-Teilesätzen erreichbare
Positionen sofort als einzelne Plattenjobs eingeplant. Vorübergehend nicht
abrufbare Positionen erhalten eigene dauerhafte Nachholjobs mit Anzahl, Farbe
und Einstellungen. Ihre Wiederholungen geben die Queue für andere Arbeiten
frei. Nach Abruf werden die Platten automatisch eingereiht. Tatsächlich nicht
vorhandene Teile erscheinen mit Anzahl separat in der Fehlteileliste; es wird
keine Originalgeometrie erfunden.

Am Display zeigt „Nachholen“ die wartenden Positionen und der Fertigzähler die
bereits erzeugten Teile; die Daten stehen auch im jeweiligen Manifest. Der
letzte Plan wird nach Neustart für die Anzeige wiederhergestellt. Explizites
Leeren der Queue beendet auch Nachholjobs. Große strenge Listen werden schrittweise in Einzelplatten aufgeteilt;
ist die Queue vorübergehend belegt, läuft die Vorbereitung später weiter.
Die Anzeige und das reale Verhalten am Drucker sind noch nicht physisch geprüft.

Ungültige Eingaben, nachgewiesene Geometrie-/Validierungsfehler und abweichende
vorhandene Dateien werden nicht endlos erneut erzeugt. Ein dauerhafter Defekt
kann daher nicht als automatisch erfolgreich ausgegeben werden.
Ein nach Zeitüberschreitung noch laufender Worker hält die Queue weiterhin,
bis er wirklich beendet ist. Danach wird ein dauerhafter Auftrag zur
Wiederholung vorgemerkt statt verworfen; ein ausdrücklicher Abbruch bleibt
vorrangig.

## Abbruch und dauerhafter Fehler

Abgebrochene oder dauerhaft fehlgeschlagene Nachholpositionen bleiben im
Manifest als `CANCELLED` bzw. `FAILED`, nicht als echte Fehlteile, erkennbar.
Das Menü „Wart/Fehl“ zeigt sie mit `Abbr` bzw. `Fehl`; auch fehlgeschlagene
Platten werden dort kenntlich gemacht. Ein Neustart gleicht diese Status aus
der dauerhaften Queue ab. Ein ausdrücklicher Abbruch wird nicht automatisch
rückgängig gemacht. Die Anzeige wird nach Queue-Änderungen bzw. beim nächsten
sicheren Leerlauf aktualisiert.

Auch bei mindestens 1000 angeforderten Exemplaren werden Positionen in
kleinen Abschnitten automatisch vorbereitet. Jeder Abschnitt friert seine
Quelle ein und legt eigenständige Plattenjobs an; eine vorübergehend nicht
erreichbare Position wird separat wiederholt und hält andere nicht auf. Der
Fortschritt und die noch wartenden Abschnitte stehen im Teileplan. Am Display
werden bis zu 256 Einträge gleichzeitig angezeigt; die Gesamtzahl bleibt
sichtbar und die vollständige Liste steht im Manifest.

Der spätere Abgleich älterer Queue-Quittungen läuft im echten Leerlauf in
kleinen Abschnitten. So werden auch Einträge jenseits der zuletzt beim Start
geprüften 1000 Jobs erreicht, ohne die gesamte Historie in den Speicher zu
laden. Während eines gehaltenen Wartedrucks und während einer laufenden
Erzeugung wird dieser zusätzliche historische Abgleich ausgesetzt; die
normale Warteschlange bleibt davon unabhängig.

Die Listen „Wart/Fehl“ und Fehlteile behalten ihre gewählte Seite bei
Aktualisierungen. Nachholmeldungen eines anderen Teileplans verändern nicht die
aktuelle Anzeige. „Bereit“ bezeichnet erzeugte Teile-Dateien, nicht bereits
physisch gedruckte Teile. Die Fehlpositionen nennen jeweils Teilenummer, Farbe
und Stückzahl.

Wenn die Speicherung eines Jobstarts oder -abschlusses vorübergehend
fehlschlägt oder ihre Bestätigung ausbleibt, prüft die Queue den tatsächlichen
Datenbankzustand und versucht den Vorgang automatisch erneut. Bereits erzeugte
Dateien werden dabei nicht nochmals erzeugt. Andere Aufträge können während
eines wartenden Abschlusses weiterlaufen. Der Queue-Zähler zeigt den noch zu
speichernden Abschluss; ausdrücklich abgebrochene Wiederholungen bleiben
abgebrochen. Ein Neustart nutzt weiterhin die dauerhaften Ausgabequittungen.

Die Listen am Display sind jetzt auch über die ersten 256 Einträge hinaus
blätterbar. Beim Weiter- oder Zurückblättern wird jeweils nur eine kleine
Seite aus dem aktuellen Manifest nachgeladen; Nummer, Menge und Farbe bleiben
sichtbar. Die Ladeanfrage läuft im Hintergrund. Wird inzwischen ein anderer
Plan angezeigt oder der Fortschritt aktualisiert, verwirft das System veraltete
Antworten. Nach einem Fortschrittswechsel wird eine zuvor gewählte spätere
Seite erneut geladen, soweit sie noch existiert.
Die Lesegrenze für einen einzelnen Teileplan liegt bei 48 MiB; größere oder
beschädigte Berichte werden nicht ungeprüft geladen und bleiben als Datei im
Ergebnisordner erhalten.

Große Katalogkörbe werden bei der Annahme bis 16 MiB als private,
prüfsummengebundene Auftragskopie gespeichert; kleinere und ältere Aufträge
bleiben lesbar. Große Praxis-Bricks-Körbe werden abschnittsweise geplant. Für
vorübergehend nicht erreichbare Geometrien läuft eine eigene Wiederholung,
während verfügbare Abschnitte eigene Plattenjobs erhalten. Die gespeicherte
Planliste zeigt auch noch nicht importierte Abschnitte. Interne Feeder belegen
nicht die normale Annahmequote; ihre eigene Warteschlange und die Zahl der
Plattenjobs bleiben begrenzt. Geometrie wird beim Vorbereiten des jeweiligen
Abschnitts eingefroren, nicht schon beim Einreichen des gesamten Korbes.

Große Teilepläne importieren jetzt bis zu 16 Positionen pro atomarem Schritt;
dadurch muss die gespeicherte Liste seltener erneut gelesen werden. Die
Abschnitte bleiben eigenständige Vorbereitungen, danach bleibt jede Platte ein
eigener Job. Im Gen-Queue-Menü werden noch nicht importierte Stücke separat
als „Teile planen“ angezeigt, nicht als bereits bekannte Plattenzahl. Ältere
Feeder ohne Stückzähler zeigen zunächst einen allgemeinen Hinweis und erhalten
beim nächsten Import ihren Zähler. Auch eine einzelne umfangreiche
Katalogposition wird bei Bedarf als eigene, geprüfte Jobdatei gespeichert;
Wiederholung und Abbruch behalten beziehungsweise bereinigen diese Datei.

Ein im Leerlauf abgeschlossener Abgleich wird nach fünf Minuten erneut in
begrenzten Abschnitten gestartet. Dadurch werden vorübergehend nicht
schreibbare Statusberichte und später entstandene Quittungen auch ohne
Neustart erneut abgeglichen. Ein nach dem Datenbank-Commit, aber vor der
Anzeigeaktualisierung unterbrochener oberster Teileplan wird anhand seiner
Quittung wiedergefunden; ein neuerer oder nicht zuordenbarer ausgewählter Plan
wird nicht überschrieben. Auch ein Plan ohne erzeugbare Platten behält nach
verlorener Commit-Bestätigung seinen Fehlteilbericht.

Fehlende Originalgeometrie und nicht verarbeitbare Positionen werden getrennt
geführt: Nur nach erfolgloser Suche an den unterstützten Originalquellen gilt
Geometrie als fehlend. Mehrdeutige Katalogzuordnungen, fehlerhafte Geometrie,
Druckraum- und andere Verarbeitungsgrenzen erscheinen stattdessen unter
„Wart/Fehl“ mit konkretem Grund im Bericht, nicht als Bestell-Fehlteil.
Vorübergehende Netzwerkfehler bleiben automatisch wiederholbare Nachholjobs.
Für Praxis-Alternativen wird ein bestätigtes Fehlen vorausgesetzt; ein
Netzwerk- oder Geometriefehler löst keinen stillen Wechsel der Formnummer aus.

### Botanicals und Praxisplatten (R2-2026-12-12.40)
Bei Botanicals PARTS wird die ausgewählte Entwurfsstückliste samt Herkunft und Kataloghash bereits bei der Annahme gespeichert. Ihre Positionen werden einzeln über den dauerhaften Praxis-Feeder vorbereitet: verfügbare Teile laufen weiter, vorübergehend nicht erreichbare werden separat erneut versucht, tatsächlich fehlende Teile mit Nummer und Menge aufgeführt. Die mitgelieferte Liste ist ein **Entwurf**, keine verifizierte Originalset-Stückliste. Ältere bereits angenommene Jobs ohne Snapshot verwenden ihren bisherigen Katalog-Fallback.

Praxisplatten werden vor der Veröffentlichung pro Queue-ID mit einem dauerhaften Ausgabebeleg gesichert. Nach einem Stromausfall zwischen Veröffentlichung und Queue-Abschluss kann derselbe Beleg die Ausgabe wiederherstellen, ohne sie erneut zu slicen. Fortschrittsberichte und die zuletzt angezeigte Teileliste werden aus der Queue erneut abgeglichen. Keine Aussage über einen tatsächlichen Hardware-Druck oder Originaltreue.

### Verfügbare Cachequellen und Wartezeit (R2-2026-12-12.41)
Während einer Netzstörung oder bei HTTP 429/5xx darf die Teilevorbereitung eine bereits gespeicherte, auch ältere Katalogantwort verwenden. Ein verifiziertes HTTP 404 und andere Fehler werden dadurch nicht als Treffer ausgegeben. Verwendete ältere Cachequellen sind im Herkunftsbericht markiert; bei der Plattenplanung werden die tatsächlich verwendeten Quellbytes eingefroren. Die Katalogsuche selbst verwendet dieses Offline-Fallback nicht. Das friert entfernte Quellen weiterhin **nicht bei der ursprünglichen Annahme** ein: eine noch unbekannte oder nicht gespeicherte Quelle kann erst nach ihrer Erreichbarkeit festgehalten werden.

Die Seite „Warten oder Fehler“ liest den nächsten automatischen Versuch direkt aus der dauerhaften Queue. Bei Netzwerkstörung kennzeichnet „Netz“ die Position und die Sekunden zeigen die beim Laden der Seite verbleibende Zeit. Die Anzeige wird beim erneuten Laden aktualisiert; der Auftrag läuft auch ohne diese Anzeige automatisch weiter.

### Werkzeugketten: Formen einzeln erzeugen (R2-2026-12-12.42)
Mold- und Blank-Mold-Kettenschritte mit mehreren Ausgaben werden nach dem gemeinsamen Vorlauf zunächst nur geplant. Jede Hälfte oder jedes Sektorteil wird mit eigener Quellkopie und Einstellungen als unabhängiger Queuejob erzeugt; nachfolgende Werkzeuge laufen auf der jeweiligen Teilausgabe. Neustart und Fehler eines anderen Teils benötigen keinen manuellen Wiederanstoß. Bei Mold bleiben `AUTO`, `VSPLIT` und `FLAT` einschließlich `BOTH` beim Planen und Erzeugen erhalten; vorher konnte das Aufteilen in TOP/BOTTOM die automatische vertikale Form unbeabsichtigt in eine flache Form ändern.

Blank Mold erzeugt wie gewünscht einen eigenen parametrischen Grundkörper und verwendet nicht die Geometrie des vorherigen Kettenschritts. Die Offlineprüfungen ersetzen keine Passungs- oder Druckprüfung.

### Textur in Werkzeugketten (R2-2026-12-12.43)
Alle Muster der aktiven Textur-Engine, einschließlich der Nahtmuster, sind auch im Kettenvertrag wählbar. FUZZY, BUMPS und DISPLACE sowie Zufallswert, Unschärfe, Neigung und Bildplatzierung werden als Schritteinstellungen übernommen. Vorhandene ältere Ketten ohne Modus behalten die bisherige automatische Moduswahl.

Für Bild-MAP wird die ausgewählte Bilddatei bei Queue-Annahme separat vom Preset eingefroren. Entstehen Zweige, erhält jeder Zweig eine eigene Bildkopie; spätere Änderung oder Entfernung des gewählten Bildes ändert bestehende Aufträge nicht. Auch DISPLACE mit MAP ist direkt anwählbar. Bildquellen fehlen weiterhin nicht stillschweigend: eine benötigte, nicht ausgewählte Datei wird vor Annahme gemeldet.


### Fertige Ausgaben auch bei fehlender Quelle wiederfinden (.53)
Nach einem Ausfall zwischen Veröffentlichung und Queue-Abschluss werden
vorhandene, prüfsummengebundene Ausgaben vor der Quellprüfung wiedergefunden.
Dies umfasst die gespeicherten Ausgabebelege für Generatoren und Modifikatoren,
Blocks-/Botanical-Bäume und Praxisplatten; strenge Bricksplatten verwenden
ihren eigenen Ausgabebeleg beziehungsweise den Hash älterer Fertigplatten.
Auch wenn die Eingabekopie oder ein Texturbild danach fehlt, wird ein solcher
bereits fertig erzeugter Auftrag abgeschlossen und sein Fortschritt gepflegt.
Fehlt ein gültiger Ausgabebeleg, wird weiterhin die eingefrorene Quelle
benötigt. Manipulierte Ausgaben werden nicht stillschweigend akzeptiert.

### Unbekannte Teilezuordnung während Katalogstörungen (.62)

Ein fehlgeschlagener Katalogabruf beweist nicht, dass eine Teilenummer keine
Originalgeometrie besitzt. Sind Metadaten wegen Netzfehler, HTTP 429 oder 5xx
vorübergehend nicht verfügbar, wird ein tatsächlich vorhandenes LDraw-Modell
mit derselben Nummer weiterhin ausdrücklich als **ungeprüfte Zuordnung**
verwendet und eingefroren. Fehlt diese gleichnamige Quelle oder eine ihrer
Abhängigkeiten, kommt die Position stattdessen einzeln in die automatische
Nachholung. Verfügbare andere Positionen erhalten weiterhin Plattenjobs.
Insbesondere wird dann keine praktische Ersatzform ausgelöst.

Bei fehlendem API-Schlüssel oder bestätigtem 404 der Katalogmetadaten und
fehlender gleichnamiger Quelle wird die ungeklärte Zuordnung unter Wart/Fehl
mit Grund angezeigt, nicht als bestätigtes Bestell-Fehlteil ausgegeben. Bei
nachgewiesener Zuordnung und fehlender Originalquelle bleibt die bisherige
Fehlteilmeldung erhalten. Dies ändert keine laufenden bereits abgeschlossenen
Altjobs und beweist keine Originaltreue gleichnamiger Modelle. Geprüft mit
Offlinequellen, Queue-Neustart und Fehlerfällen; kein Druckertest.

## .75: unabhängiger Abgleich und Belegprüfung

Durable Dateisätze werden vor dem unveränderlichen Beleg auf doppelte Ziele
geprüft. Änderungen einer Stagingdatei während der begrenzten Kopie werden
erkannt, ohne einen unbrauchbaren Beleg zu bestätigen. Verzeichnisjobs
prüfen beim Hashen ebenfalls Größe und Identität, begrenzen Zusatzdateien und
weisen doppelte oder ungültige Belege ab. Nach einem Neustart laufen
Aufräum- und Berichtsschritte unabhängig weiter, auch wenn ein anderer Bereich
oder ein einzelner alter Arbeitsordner fehlschlägt. Problematische Dateien
werden nicht blind gelöscht; Fehler erscheinen im Log. Die Prüfungen sind
keine exklusive Sperre gegen fremde Writer oder Hardwarefehler.

## .76: identifizierte Bricksplatten und Berichtsnamen

Dauerhafte Praxisplatten übernehmen eine bestehende Datei nur anhand ihres
eigenen Ausgabebelegs. Ohne solchen Beleg wird bei belegtem Namen die fertige
neue Platte mit B veröffentlicht; das fremde Original bleibt unangetastet.
Der konkrete Name und Pfad wird in den Batchbericht und gegebenenfalls in
den ursprünglichen Nachholbericht geschrieben. Ein Fehler beim Speichern
dieser Angaben hält den Beleg für einen automatischen Wiederholungsversuch;
das bereits erzeugte G-Code wird nicht erneut gesliced. Die optionale
Nebeninformation überschreibt keine vorhandene Datei. Eigene Strict-Platten
vertrauen bei der Wiederaufnahme ihrem eigenen geprüften Ausgabebeleg, nicht
nur einer im Plan als fertig benannten Datei. Ältere nichtdauerhafte
Kompatibilitätsaufrufe behalten ihren bisherigen Wiederaufnahmepfad.

## .77: Ausgabenindex, Quell-Retry und Fortschrittsbelege

Praxisplatten mit B-Kollisionssuffix erscheinen im Ergebnisindex.
Fortschrittsbelege für Praxisplatten akzeptieren nur reguläre Dateien im
zugehörigen Batch; Nachholberichte dürfen auf den jeweiligen Kind-Batch
verweisen. Strikte Plattenbelege werden begrenzt und revisionsgeprüft
eingelesen; doppelte Ausgabeeinträge sind ungültig. Änderungen während des
Hashens werden erkannt. Katalogberichte sind größenbegrenzt und ihre
Verzeichnisänderungen werden vor Erfolgsbestätigung synchronisiert, auch
wenn ein Retry die bereits geschriebene Fassung vorfindet. HTTP 408/425 und
vorübergehende DNS-Fehler gelten als vorübergehender Quellfehler; bestätigte
fehlende Geometrie bleibt davon getrennt. Diese Prüfungen sind keine
exklusive Fremdwriter-Sperre.

## Einzelne beschädigte Queue-Einträge

Ein zerstörter oder andersförmiger JSON-Eintrag in SQLite verhinderte auf dem
aktuellen Stand nachweislich, dass `queued()` nachfolgende intakte Aufträge
zurückgibt. Auch ein laufender strikter Plattenauftrag mit beschädigtem
`data`-Typ konnte beim Neustart den Journalstart beenden; die schreibgeschützte
CLI konnte an demselben Formatfehler scheitern. Die Fälle wurden vor der
Korrektur einzeln reproduziert.

Der Scan überspringt nur unlesbare, zu große oder strukturell ungültige
**fällige** Einträge und gibt andere in ihrer bestehenden Reihenfolge zurück.
Der beschädigte Datenbankeintrag bleibt `queued`, seine privaten Eingangsdaten
bleiben erhalten und werden nicht automatisch repariert, ausgeführt oder
entfernt. Die Queue zeigt `Defekte Auftraege: N`, zählt diese Einträge mit und
protokolliert die ID einmal pro Scan-Lebenszyklus des Watchers. Wird ein
Eintrag anderweitig wieder lesbar, wird er beim nächsten Scan normal behandelt.
Der Zustand ist eine Diagnose, kein Integritätsnachweis für gültig aussehende
Aufträge; tiefere fachliche Validierung folgt weiterhin bei der Ausführung.

Tests decken JSON-Syntaxfehler, falsche Datentypen, übergroße und extrem tief
verschachtelte Daten, Neustart, explizites Abbrechen, schreibgeschützte CLI,
Anzeige und tatsächliche Ausführung eines intakten Folgejobs ab. Ein erster
kombinierter Lauf bestand 144 Tests vor Ergänzung des CLI-Falls; der abschließende
kombinierte Lauf bestand 155 Tests. Eine defekte/gesperrte SQLite-
Datenbank oder ein blockierendes Dateisystem kann weiterhin die ganze Queue
behindern. Explizites Leeren/Abbrechen darf die betroffenen privaten Kopien
löschen; für eine spätere Untersuchung vorher sichern. `MANUAL.md` und der
separat gepflegte PDF-Generator wurden ergänzt; das neu erzeugte `MANUAL.pdf`
enthält den Hinweis auf Seite 153 (158 Seiten insgesamt). Der Test prüft den
Hinweis auch im PDF, nicht die vollständige fachliche Übereinstimmung. Die
PDF-/Queue-Auswahl bestand anschließend 56 Tests. Der zusätzliche historische
R275-Dokumentcheck meldet 13/15: A4 wegen der bereits bekannten 18 R165-Funde
und B1 wegen seiner alten Erwartung 13 statt heute 14 Generatoren und eines
geänderten Menüpfads; `make_generators_pdf.py` ist gegenüber dem Ausgangscommit
bytegleich. Der R275-Gesamtlauf ist daher nicht grün.
