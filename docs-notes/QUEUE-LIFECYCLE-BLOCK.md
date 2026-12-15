# Generator-Queue: begrenzter Lifecycle-Block

CLEAR, STOP und SKIP entfernen weiterhin Queue-Eintraege und deren Dedup-
Schluessel. Der gemeinsame Helper markiert wartende Registereintraege nun
`cancelled` und entfernt die Key-Zuordnung, sodass derselbe Schluessel spaeter
wieder einen neuen Job bekommen kann. Ein geparkter, vor Ausfuehrung
abgebrochener Job wird ebenso im Register abgeschlossen. STOP leert die
Warteschlange auch dann, wenn gerade kein Build-Thread laeuft. Ein nach Timeout
noch laufender Thread behaelt den Busy-/Zombie-Schutz; erst nach Threadende
wird sein Eintrag als fehlgeschlagen abgeschlossen und ein altes Cancel-Signal
geloescht, bevor der naechste Job beginnt.

Elf bisher breit abfangende Callbacks (Litho, Stencil, Mold, Blank Mold,
ColorPic, Bricks, Kit, Figures, Plot, optimierte Kopie und OBJ) reichen
Generatorfehler und `_JobCancelled` zum Worker weiter. Cancel bleibt kooperativ:
er erfordert einen erreichten Safe-Point. Nicht jeder Generator hat nachweislich
einen. Ein Job, der bereits vor dem Cancel seine Ausgabe/Selektion veroeffentlicht
hat oder nie einen Safe-Point erreicht, ist nicht garantiert rueckgaengig.

Der Worker entfernt bei Cancel keine beliebig gemeldeten Ausgabe-Pfade mehr:
ein Pfad beweist weder, dass er vom Job erstellt wurde, noch dass er nicht vorher
existierte. Einzelne Generatoren koennen eigene, nachweislich private Tempdateien
bereinigen; ansonsten koennen Teildateien verbleiben. Vor Verwendung pruefen.

## Queue-Dispatch und STOP/CLEAR

Ein noch wartender Eintrag bleibt waehrend Drucker-/RAM-Abfrage im FIFO und
kann unter der Queue-Sperre von CLEAR oder STOP entfernt werden. Nach der
Abfrage wird ausschliesslich derselbe noch vorhandene Eintrag atomar aus der
Queue entnommen und als laufend markiert. Ein zwischenzeitlich geloeschter und
unter gleichem Schluessel neu angelegter Auftrag ist nicht derselbe Eintrag.
CLEAR leert wartende Jobs, beendet aber keinen bereits gestarteten Auftrag;
STOP setzt nach der Dispatch-Grenze ein kooperatives Abbruchsignal und leert
zugleich die wartenden Jobs. Vor dem Aufruf des Build-Callbacks wird das Signal
noch einmal geprueft. Die Busy-Markierung bleibt bis zum Ende der Nachbearbeitung
bestehen. CLEAR schreibt den externen `gen_busy`-Spiegel nicht mehr konkurrierend
zum Worker auf null; alte stale-Spiegel werden weiterhin vom Reconciler behandelt.
Offline: reale Worker-/Watcher-Codepfade mit kontrollierten Thread-Gates, auch
CLEAR/STOP waehrend der Abfrage, gleicher Schluessel erneut und STOP/CLEAR vor
Threadstart. Keine Moonraker-, Klipper- oder Hardwareabnahme.

## Nicht geloest

**Stand 2026-12-12 (A38-06, Code im Arbeitsbaum - Tests offen):** Teile
dieses Abschnitts sind implementiert und hier gegenzulesen: leere
Ausgabeliste = `failed` (Worker UND `run_sync`); Register-Dauerhaftigkeit
(`.r2-job-registry.json`, atomare JSON-Persistenz, Schema
`r2-jobs-persist/1`, 2-MiB-Begrenzung) mit Neustart-Recovery (unfertige
Jobs -> `interrupted`, Dedup-Schluessel frei, `_seq` wiederhergestellt);
`_GEN_QUEUE_SKIP` leitet IMMER an den Watcher weiter (kein Makro-Busy-Gate,
der gemeldete Idle-Fall waehrend Builds ist damit behoben, der Kill-Kanal
des Watchers bleibt die einzige Wahrheit); `_genbusy_selfheal` pusht nur
`gen_busy=1` (20-s-Ratenlimit). Weiterhin offen sind die folgenden Punkte
zu atomarer Reservation, hartem Abbruch, vollstaendiger Erfassung aller
Callback-Meldungen und Zustellbeweis.

- Die Sperre ordnet nur Vorgänge dieser lokalen Queue. Ein STOP nach Beginn
  des Build-Callbacks ist weiterhin kooperativ, kein harter Thread-Abbruch und
  kein Rollback. Printstart, gen_busy-Uebertragung/-Reconciliation, unabhängige
  Writer und externe Steuerungen teilen keine atomare Reservation; die Wirkung
  von verzoegerten oder verlorenen Moonraker-Nachrichten ist nicht bewiesen.
  Ein SKIP ueber die Makrooberflaeche kann vor dem externen Busy-Spiegel noch
  als idle abgewiesen werden. Zombie-/Neustart- und Zustellgrenzen bleiben.
- Der Registerstatus lebt nur im Prozess, ist keine dauerhafte Transaktion und
  beweist weder Ausgabequalitaet noch Zustellung. Ein Neustart kann wartende
  Jobs/Status verlieren. Veraltete externe Zustandsanzeige ist moeglich.
- Nicht alle moeglichen indirekten Meldungswege sind familienuebergreifend
  nachgewiesen; Mehrdatei-Veroeffentlichung und Meldungszustellung sind
  nicht vollstaendig transaktional. Kein Auto-Start-Beweis
  fuer jeden Pfad. Externe Writer und parallele Dateiaustausche sind nicht
  reserviert; vorhandene Dateien koennen von einzelnen Generatoren anderweitig
  beeinflusst werden.
- Kein Hardware-, Moonraker-, Netz- oder Neustarttest. Die Offline-Tests fuehren
  die tatsaechlichen Worker-/Watcher-/Callback-ASTs mit Stubs, kontrollierten
  Threads und temp. Dateien aus und beweisen nur die getesteten Zweige.

## A38-06: Ausgabe- und Callback-Abgleich (weiter offen)

Ein gesonderter Abgleich der `_spawn_job`-Aufrufer fand falsche Dateipfade:
mehrere Generatoren meldeten nur den Dateinamen im Root, obwohl sie im eigenen
Unterordner erzeugen. Litho/Stamp einschließlich Griff, ColorPic, Mold,
Blank Mold, Bricks und Figures melden und referenzieren jetzt den tatsächlichen
Unterordner. Brick Kit registriert alle erzeugten Platten. Die direkten
Fertigmeldungen von Labels, Kabelbindern, Winkeln, Shapes und Dichtungen
verwenden den tatsächlich zurückgegebenen Pfad. Optimierte Kopie und OBJ
liefern ihre Dateien an den Worker zurück statt implizit `None`. Ein
OBJ-Validator prüft Textvertices, endliche Koordinaten und Dreiecksindizes,
nicht Netzqualität oder Druckbarkeit. Validatorfehler markieren Jobs als
fehlgeschlagen und geben die Queue wieder frei. Der interne Layer-Index ist
explizit ein dateiloser Zustandsauftrag; leere normale Generatorausgabe bleibt
Fehler. Aussagen "selected for printing" wurden als Datei-Listen-Hinweise
korrigiert; eine erfolgreiche Meldung ist keine automatische Auswahl.

Offline wurden die echten Callback-Bodys mit Dateistubs geprüft, Copy/OBJ
zusätzlich durch den echten Worker mit Validator und Registry. Ein realer
OBJ-Export wurde validiert.

### Reihenfolge der Fertigmeldung

Die erfassten Generator-Callbacks puffern ihre Fertigmeldung inklusive
`_SELECT_FILE` im jeweiligen Build-Thread. Erst nach erfolgreicher zentraler
Validierung aller gemeldeten Dateien und Worker-Nachbearbeitung wird sie
versendet; bei Abbruch, Exception, ungueltiger Teilausgabe oder gescheiterter
Nachbearbeitung wird sie verworfen. Nach der Nachbearbeitung geaenderte
Dateien werden nochmals validiert. Auch der Registererfolg folgt der
Nachbearbeitung. Moonraker-Zustellfehler werden protokolliert, nicht als
Dateivalidierungsfehler ausgegeben. Das ist keine garantierte Zustellung und
keine atomare Transaktion mit Journal oder externen Dateischreibern. Ein Zombie
kann nach dem Timeout noch Dateien schreiben, seine gepufferte Erfolgsmeldung
wird nicht nachtraeglich vom Worker ausgesendet. Dateien koennen bei Fehler
liegenbleiben. Die Offline-Tests decken reale Worker und exemplarisch den
realen ColorPic-Callback mit guter und ungueltiger Ausgabe ab; indirekte
Meldungswege und Hardware sind nicht vollstaendig nachgewiesen.

### Ausgabe bei gehaltenem Startdialog

Der grosse Verzeichnis-Scan bleibt bei `waiting` gesperrt; die Schutzgrenzen
fuer Bewegung, Druck und wenig RAM werden nicht aufgehoben. Der explizite
Pre-Print-Job darf bei sicher auf Position 0 gehaltenem Reader laufen. Der
kleine Index fuer den gehaltenen Dialog wartet auf ein Zeitfenster zwischen
Jobs und ausreichend RAM und ist kein Ersatz fuer die komplette Dateiliste.

Luecke im alten Pfad: dauerhafte Range-/Texture-/Blocks-Jobs meldeten ihre
konkreten Ergebnisse nicht an die drei `Use fresh`-Zeilen. Fuer diese Jobs
werden nun maximal drei konkrete G-Code-Ausgaben gepuffert und erst nach
zentraler Validierung/Nachbearbeitung an `_SELECT_FILE` gemeldet. Das schreibt
nur die begrenzte Liste; es oeffnet oder startet keine Datei und fuehrt keinen
Vollscan aus. Der Benutzer waehlt ausdruecklich. Bei Fehlern unterbleibt diese
Meldung. Andere Ausgaben und mehr als drei Platten bleiben auf die vorhandenen
Listen-/Indexwege angewiesen; Zustellung und Druckerbetrieb sind nicht
hardwaregetestet. Offline-Test: echter dauerhafter Range-Callback und Worker
mit gueltiger und leerer Ausgabe, plus Parser-Test der drei frischen Eintraege.

Die Completion-Nachricht aktualisiert bei sicherem Startdialog zusaetzlich
`SD Card > Generated` direkt (bis zu 12 Eintraege), ohne den grossen Watcher
aufzuwecken. Der Pfad bleibt bestaetigungspflichtig; unter Bewegung, nach
Startentscheidung oder bei ungueltigem Namen wird die Liste nicht geaendert.
Der begrenzte Index darf waehrend eines Generatorholds nicht mit einem alten
Scanergebnis die Direktmeldung ueberschreiben. Alte Eintraege werden beim
spaeteren Indexabgleich nachgezogen. Das ist kein Nachweis fuer die native
Klipper-Dateiliste oder die Moonraker-Dateiverwaltung.

## Stencil/Collage: dauerhafte Annahme und Wiederauffindbarkeit (WIP)

Stencil- und Collage-Anfragen werden mit Modus, Algorithmus, Parametern und
Bildrevision ueber die bestaetigte SQLite-Queue angenommen. Eine vor Annahme
oder vor der Verarbeitung ersetzte Bilddatei wird abgewiesen; Symlinks und
unsichere Bildnamen werden nicht als Bildquelle angenommen. LINEAR, KMEANS und
ADAPTIVE bleiben waehlbar. Die alte Nonce-Verarbeitung bleibt fuer bereits
anstehende Altanfragen erhalten. Die Abschlussmeldung und die Dateiauswahl
werden erst nach Worker-Validierung freigegeben; Nachrichtenzustellung bleibt
best effort.

Auch SPRAY baut die Platten nun privat und publiziert kollisionsfrei mit B.
Bei behandeltem Publikationsfehler werden bereits publizierte eigene Platten
bestmoeglich zurueckgenommen. Mehrdatei-Publikation ist nicht crash-atomar,
Rollback nicht gegen konkurrierende Writer garantiert, Hardlinks sind noetig.
Neue Kurznamen werden nach Neustart im Generatorindex innerhalb ihrer jeweiligen
Ordner erkannt; Blocks ist als eigener Ausgabeordner registriert. Die Erkennung
ist eine Namenskonvention, kein Herkunftsnachweis. Bildbestaetigung und Menue
beruecksichtigen nun beide die angezeigte Bildrevision; ausserdem wurden zuvor
unindentierte Klipper-Konfigurationszeilen fuer Bildmakros korrigiert.

Offline geprueft: Makro -> Intake -> SQLite-Neustart -> echter Worker und echte
SPRAY-/COLLAGE-Ausgabe, Revisionstausch, Symlink, Fehler-Rollback, Index und
Menue-Bestaetigung. Keine physische Drucker-, LCD- oder Druckfreigabe; laufende
Scans waehrend wartendem Druck wurden nicht neu eingeschaltet. Die weiteren
Generatoren und Rueckgewinnungsarbeiten bleiben offen.

## Lithophane, Foto-Stempel und ColorPic in der Queue (WIP)

Die Bildauswahl und `GEN_COLORPIC` uebergeben jetzt ebenfalls eigenstaendige,
quittierte und nach Neustart rekonstruierbare Auftraege an die SQLite-Queue.
Gespeichert werden Bildrevision und alle jeweiligen Bild-Einstellungen,
einschliesslich BEER/LINEAR, Stempel-Algorithmus und ColorPic-Quantisierung.
Die bisherigen Nonce-Listener bleiben fuer Altanfragen bestehen. Die
Bildidentitaet wird vor Verarbeitung und vor Publikation geprueft. Die
Ausgabe entsteht zuerst in einem privaten Unterordner; Stempel mit separatem
Griff publiziert beide Dateien ohne Ueberschreiben und bei behandeltem Fehler
mit bestmoeglichem Rollback. Kurznamen verwenden den Bildnamen und Marker
`Litho`, `Stamp`, `Handle` oder `ColorPic`; Kollisionen erhalten `B`. Sehr
lange Bildnamen werden fuer den auswählbaren Dateinamen gekuerzt.

Offline: echte Makros, direkte ColorPic-Konsole, getrennte Snapshots, SQLite-
Neustart und echter Worker mit Lithophane, adaptivem Stempel samt Griff und
KMEANS-ColorPic; Namenskollision und simulierter Fehler beim Griff wurden
geprueft. `LINEAR`, `KMEANS` und `ADAPTIVE` bleiben fuer ColorPic verfuegbar.
Keine transaktionale Mehrdateiveroeffentlichung bei Stromausfall; Hardlinks
sind erforderlich. Kein Praxistest von Druck, Material, Filamentwechsel,
Griffpassung, LCD oder Zustellung. Plotter und weitere Alt-Nonce-Generatoren
sind noch nicht auf diese Annahme umgestellt. Dies ist keine Releasefreigabe.

## Plotterauswahl und PLOT_TEXT (WIP)

Die Auswahl einer PNG/JPEG-, SVG-, PDF- oder TXT-Quelle ueber die SD-Oberflaeche
und `PLOT_TEXT` erzeugen jetzt bestaetigte, dauerhafte Queue-Auftraege. Die
Plottereinstellungen werden bei der Anforderung kopiert und nach Neustart
unveraendert verwendet. Datei-Identitaet wird vor und nach der Konvertierung
geprueft; die Ausgabe entsteht privat und wird als `Bild-Plot.gcode` mit
kollisionssicherem `B` in `Plot/` veroeffentlicht. `PLOT_TEXT` bindet die
Doppelbestaetigung an den Namen. Fuer die alte `name.txt.gcode`-Konvention
wird die Eingabe gelesen und nicht mehr ueberschrieben. Alte Nonce-Pfade bleiben als Kompatibilitaet bestehen: die alte
`plot_text_nonce`-Anfrage verwendet ebenfalls einen privaten Queue-Worker und
ueberschreibt die Quelle nicht, ist aber nicht dauerhaft quittiert.

Die raster-/vektorbasierte Konvertierung fuegt nun wie der gemeinsame
Text-Plot-Writer `_PLOT_END` ein. SVG-Farbangaben werden vor Ausgabe in einen
G-Code-Dialog neutralisiert. Stiftplots ohne Extrusionssegmente koennen keine
uebliche Extrusions-Vorschau erhalten; sie werden dennoch als Plot ausgegeben
und vom Worker validiert, statt nur wegen fehlender Filament-Metadaten zu
scheitern. Offline wurden reale Makros, SVG, Bild und Text, geaenderte
Einstellungen, Queue-Neustart, Kollisionen, unsichere Namen, Bildtausch und
Doppelbestaetigung getestet. Ein synthetischer Vektor-PDF-Stream wurde ebenfalls offline durch die Queue
getestet; der Parser ist kein vollstaendiger PDF-Renderer. Quelldateien und
expandierte PDF-Inhaltsstroeme sind auf 16 MiB begrenzt. MCU, Stift-/
Filamentbetrieb und physische Bettsicherheit sind nicht praktisch abgenommen;
keinen Druck daraus freigeben.

## StringArt SPIRAL: Revision und Druckbett

Ein alter Foto-Revisionswert darf einen späteren SPIRAL-Auftrag ohne Foto nicht
blockieren. Die Bestätigung für SPIRAL bindet deshalb keine Foto-Revision; der
Alt-Nonce-Worker prüft die Revision nur für tatsächlich gewählte Fotos. Der
Worker liest die Bettgrenzen aus `config/printer.cfg` statt versehentlich aus
dem G-Code-Verzeichnis. Offline wurden die realen Makro- und Watcherblöcke mit
altem Fotozustand und abweichendem Bettpfad geprüft. StringArt verwendet weiter
für neue Makro-Aufträge jetzt den dauerhaft quittierten Queue-Weg; der alte
Nonce-Watcher bleibt für bereits vorhandene Alt-Anfragen kompatibel.

PHOTO bindet Bildname und Revision bereits bei der Bestätigung; SPIRAL hat
keine Bildquelle. Queue-Snapshots überstehen einen Worker-Neustart und
verwenden eigene Parameter. Ausgabe entsteht privat, wird validiert und mit
B-Kollisionssuffix veröffentlicht; kooperative Abbrüche räumen den privaten
Arbeitsordner auf. Offline geprüft: echte Makros, Intake, SQLite-Neustart,
beide Muster, Bildänderung, Symlink-Ablehnung, Kollision, Bettkonfiguration,
Abbruch und Generated-Liste. Benachrichtigungszustellung und Verhalten am
Drucker bleiben praktisch zu prüfen.

## Gehaltener Druckdialog: einmalige Aktualisierung

Der Worker setzt bei Ausgaben eine eigene Einmal-Markierung. Während ein
Druckdialog gehalten wird, wird damit höchstens ein begrenzter Generated-Index
pro zusammengefasster Fertigstellung versucht, statt wegen des für den späteren
Leerlauf weiterhin gesetzten Dirty-Merkers alle 15 Sekunden erneut zu scannen.
Bei niedrigem RAM oder noch laufendem Worker bleibt dieser Versuch zunächst
vorgemerkt. Ein Fehler, ein zwischenzeitlich aktiver Druck oder eine nicht
zustellbare Meldung löst keine Dauerschleife aus: direkte `_SELECT_FILE`-
Meldungen beziehungsweise der spätere vollständige Leerlaufscan bleiben die
Fallbacks. Die Klipper-Seite prüft weiterhin vor dem Setzen den gehaltenen
Reader und verändert nicht die aktuelle Auswahl. Das ist offline getestet,
aber kein Nachweis der Ursache oder Vermeidung des früheren MCU-Abbruchs.

## Plotter und Stempel: lokale Hell-Dunkel-Erkennung

Der binäre ADAPTIVE-Konturweg für Rasterplotter und Stempel verwendet jetzt
lokale Kontraste auf drei Skalen plus eine absolute Dunkel-Schwelle. Damit
bleiben große schwarze Vollflächen erhalten; zugleich werden im Offline-Test
blasse Linien vor unterschiedlich hellem Papier erkannt, die die bisherige
absolute Zweistufenquantisierung ausließ. Die mehrstufige ADAPTIVE-Auswahl für
ColorPic und Schablonen bleibt unverändert. Getestet wurden reale Plotter- und
Stempelgeneratoren, Konturschluss und Aussparungen, flache Hintergründe und
ungültige Eingabewerte sowie die Queue-Regressionen. Grenzen: harte Schatten
können wie Tinte wirken; sehr breite blasse Flächen können innen unvollständig
sein; der Flächenfilter garantiert weder Strichbreite noch mechanische
Druckbarkeit. Vorschau und echte Materialtests sind weiterhin wichtig.

## Geometrie, Dichtungen, Kabelbinder, Winkel und Formrohlinge

Neue Aufträge dieser fünf Generatoren werden jeweils mit ihren Parametern über
die bestätigte SQLite-Queue aufgenommen, anstatt bei rascher Mehrfacheingabe
nur den letzten Nonce-Wert zu sehen. Der Alt-Nonce-Watcher bleibt für bereits
vorhandene Anfragen kompatibel. Der Worker baut im privaten Ordner, validiert
vor der Veröffentlichung, nutzt bei Namenskonflikten `B` und meldet die fertigen
Dateien an die Generated-Liste, ohne die gehaltene Auswahl zu ersetzen. Für
Formrohlinge mit mehreren Teilen wird nach behandeltem Linkfehler bestmöglich
zurückgerollt; eine stromausfallsichere atomare Mehrdateitransaktion ist dies
nicht. Die Motor-/Dateisystem- und physische Produktprüfung bleibt offen.

Die konfigurierte Düse wird jetzt auch im Formrohling bis zur eigentlichen
Form-Engine durchgereicht: Der bisherige Watcher übergab `nozzle`, obwohl die
Funktion diesen Parameter nicht akzeptierte. Für Console `GEN_SEAL OD=... ID=...`
wurden die zuvor zusammengeklebten SAVE_VARIABLE-Zeilen getrennt. Der laufende
Build fragt an Layergrenzen kooperativ nach Abbruch; bei nicht kooperierenden
oder festhängenden Teilfunktionen ist die Abbruchverzögerung nicht garantiert.
Offline: alle fünf Familien über echte Makros, Intake, SQLite-Neustart und
Worker; Duplikat, konfigurierbare Düse, Mold BOTH und simulierter zweiter
Publikationsfehler. Alte Printdateien und Eingaben bleiben unüberschrieben.

## Bilderrahmen

Auch FRAME_GENERATE/GEN_FRAME übergeben ihre Einstellungen jetzt einzeln an die
bestätigte Queue. Die bestehende Nonce-Verarbeitung bleibt als Altpfad erhalten.
Ein- und Mehrplattenrahmen entstehen privat und werden erst nach Validierung
veröffentlicht. Format, Preset und Plattennummer stehen im Kurznamen; `B`
kennzeichnet Namenskollisionen. Hinweise auf mehrteilige Bausätze und bis zu drei
Engine-Hinweise werden nach Erfolg gemeldet. Abbruch wird an Platten- und
Layergrenzen geprüft. Der Rahmen selbst und seine Passungen wurden nicht am
Drucker erprobt. Bett und Düse werden wie bei den anderen Generatoren beim
Start des Workers aus der aktuellen Konfiguration gelesen; sie sind nicht im
Auftrags-Snapshot eingefroren.

## Klemmbausteine und Figuren

BRICK_CREATE/GEN_BRICKS und GEN_FIGURES übernehmen jetzt unabhängig gespeicherte
Aufträge mit Teileliste, Farbeinstellung, Modus, Skalierung und Layerhöhe in
die bestätigte Queue. `AX4` und ähnliche Achs-Codes bleiben bei GEN_BRICKS
korrekt großgeschrieben; nur das Größen-Trennzeichen wird zu `x`. Die
bestehenden Alt-Nonce-Pfade bleiben für alte Anfragen erhalten. Ein- und
Mehrfarbplatten werden zunächst privat erzeugt, geprüft und anschließend als
zusammengehörige Gruppe veröffentlicht. Kollidiert nur eine Platte, bekommen
alle Platten desselben Satzes gemeinsam das nächste `B`, damit neue und alte
Sätze nicht verwechselt werden. Ein behandelter Abbruch oder Linkfehler rollt
bestmöglich zurück; ein Stromausfall kann dennoch einen Teilsatz hinterlassen.
Abbruch wird zwischen Platten und Layern abgefragt. Klemmkraft und Passung sind
nicht physisch geprüft. Neue Brick-Kit-Aufträge nutzen ebenfalls die bestätigte
Queue. Bei Farbwechseln BY_OBJECT wird M600 in
der Ausgabedatei verwendet, BY_LAYER erzeugt mehrere Platten.

## Brick-Kit aus G-Code

GEN_BRICKKIT nimmt jetzt wie die anderen Pre-Print-Generatoren eine separat
quittierte Anfrage mit Quelldatei, Revision und Einstellungen an. Mit INDEX
wird die konkrete Datei einmalig im Intake vor der Speicherbestätigung
ermittelt; ein später neu hinzugefügter Druck verschiebt die angenommene
Anfrage nicht. Explizit ausgewählte Dateien in Unterordnern sind ebenfalls
zulässig. Historisch wurden Aufträge bei einer nachträglichen Quelländerung abgebrochen. Für neu bestätigte Aufträge gilt stattdessen die private Kopie, wie im folgenden Abschnitt beschrieben. Erfolgreiche Mehrplatten-Kits
werden gemeinsam kollisionssicher benannt und in Generated angeboten. Der
ältere Nonce-Pfad bleibt für alte Anfragen erhalten. Die Umsetzung prüft
Abbruch auch während beider Voxelisierungsdurchgänge. Dateisystemrennen und
Stromausfall zwischen einzelnen Links bleiben Einschränkungen der
bestmöglichen Gruppenveröffentlichung. Geometrie und Klemmkraft sind nicht
physisch geprüft. Der ältere Nonce-Pfad gilt nur noch für Altanfragen.

## Feste Auftragsgrundlage statt aktiver Dateiauswahl

Für neue Anfragen der bestätigten Queue kopiert der asynchrone Intake die
ausgewählte Quelldatei vor der SAVED-Bestätigung in einen privaten Ordner
`printer_data/.r2-queue-inputs/<Auftrags-ID>/` außerhalb des SD-Baums. Auch
verwendete Texture-Maps und Toolchain-Presetdateien werden für den jeweiligen
Auftrag kopiert. Die SQLite-Queue speichert den ursprünglichen Namen für die
Ausgabe und einen Bezug auf diese Kopien. Spätere Auswahl einer anderen Datei,
Änderung, Ersetzung oder Löschung des Originals verändert einen bestätigten
Auftrag nicht. Es sind echte Kopien, keine Hardlinks. Läuft die ursprüngliche
Datei während des Kopierens noch durch einen externen Writer, ist keine
konsistente Kopie nachweisbar: Dann wird **nicht bestätigt**, sondern ein
Fehler gemeldet. Dasselbe gilt bei fehlendem Speicherplatz. Erst SAVED bedeutet,
dass Kopie und Auftrag gespeichert sind. Für alte, bereits vor diesem Update
angenommene Aufträge ohne Kopie bleibt die frühere Revisionsprüfung erhalten.

Abgeschlossene, fehlgeschlagene oder regulär abgebrochene Aufträge räumen ihre
Kopie bestmöglich auf; bei laufendem/stuck oder durch Neustart unterbrochenem
Auftrag bleibt sie zunächst erhalten. Bei Absturz während der Aufnahme können
verwaiste private Reste entstehen. Große Dateien und viele wartende Aufträge
benötigen entsprechend freien Speicherplatz. Kopien werden niemals im SD-Menü
angeboten oder vom SD-Watcher gescannt.

Toolchain: Jeder Schritt erhält tatsächlich die Ausgabe des vorangehenden
Schrittes (bei Verzweigung je Ast). Zwischenstände liegen in verborgenen
privaten Arbeitsordnern, werden nicht im SD-Menü registriert und anschließend
gelöscht. Sie erhalten keinen Watcher-/SD-Dateicheck; lediglich eine kleine
interne Existenz-/Lesbarkeitskontrolle schützt den nächsten Schritt. Range
erstellt in der Kette keine zeitaufwendigen Vorschau-Metadaten je Zwischenstand;
die fertigen Ergebnisse werden finalisiert und über `_SELECT_FILE` in Generated
angeboten, wie die einzeln ausgeführten Modifikatoren auch.

### Wiederaufnahme nach unvollständiger Annahme

Bleibt nach einem Absturz eine bereits vollständig kopierte Eingabedatei ohne
Queue-Eintrag zurück, darf dieselbe Anfragekennung die Kopie nur nach einem
Inhaltsvergleich mit der erneut eingereichten Quelle verwenden. Bei abweichendem
Inhalt wird die Anfrage nicht bestätigt; die vorhandene Kopie wird nicht
überschrieben. Neu erzeugte Kopierverzeichnisse tragen eine Markierung. Beim Journalstart
werden markierte, nicht zu einem Auftrag gehörige oder terminale Verzeichnisse
unter einer gemeinsamen nichtblockierenden Sperre entfernt. Langsame laufende
Kopien sind durch dieselbe Sperre geschützt; unterbrochene, wartende, laufende
und unbekannte Zustände bleiben erhalten. Nicht markierte Altverzeichnisse
bleiben unangetastet, da ältere Intake-Versionen die Sperre nicht kennen.

## Labels: bestätigte, getrennte Aufträge

`LABEL_GENERATE` reicht jetzt Textliste, Einzelkonfigurationen und globale
Label-Einstellungen als getrennten dauerhaften Auftrag ein. Erst `SAVED`
bestätigt die Speicherung; mehrere Anfragen bleiben auch nach Neustart
unabhängig. Bett und Düse werden beim Start des Workers ermittelt. Druckplatten
und ein optional separater Stempelgriff entstehen zunächst privat und werden
anschließend als Gruppe veröffentlicht und im SD-Menü angeboten. Ein Abbruch
wird zwischen Layern und Platten geprüft; ein Stromausfall während der
Gruppenveröffentlichung kann wie bei anderen Mehrplattenaufträgen einen
Teilsatz hinterlassen. Der alte Nonce-Leser bleibt für historische Anfragen.

## FileFix und Botanicals: getrennte dauerhafte Anfragen

Die acht `FIX_FILE`-Varianten binden neue Anfragen an eine private Quelldatei
und veröffentlichen ein eigenes Ergebnis in FileFix statt das ausgewählte
Original umzuschreiben. Während ein Startdialog gehalten wird, bleibt dessen
Auswahl erhalten; die Arbeit wartet auf das sichere Workerfenster. Jeder Fix
ist auch über „Add fix to chain“ als Verarbeitung des vorherigen Ergebnisses
wählbar. Zwischenstände bleiben privat. Quality/Speed können weiterhin nicht
modellierbare G-Code-Syntax mit Fehler ablehnen; der ursprüngliche Auftrag wird
nicht als erfolgreich gemeldet. Die ältere File-Check-/Retag-Funktion ist eine
separate In-place-Funktion und nicht durch diese Änderung erfasst.

Neue Botanicals-Audit- und Eigenentwurf-Aufträge werden ebenfalls einzeln
bestätigt und wiederhergestellt. Der native Weg liefert STL und Montage,
keine druckfertige G-Code-Datei; der Originalaudit bleibt als solcher kenntlich.
Ausgabe und Queue wurden offline geprüft, nicht am Drucker.

### Ergänzung: OBJ und optimierte Kopie
Neue OBJ- und Optimized-Anfragen werden wie die anderen dateibasierten Jobs
mit eigener privater Quellkopie dauerhaft angenommen. Optimized bindet auch
seine aktuellen Tuningwerte; die Ausgabe erhält einen eigenen Namen im
optimized-Ordner. OBJ wird vor der Veröffentlichung strukturell geprüft und
bleibt eine nicht druckbare `.obj.gcode`-Datei im STL-Ordner. Beide Varianten
benutzen temporäre versteckte Staging-Verzeichnisse und kollidierende Namen
werden nicht überschrieben. Die alten Nonce-Handler bleiben für ausstehende
Anfragen früherer Installationen erhalten. Die Übernahme des Optimized-Profils
in die Klipper-Variablen erfolgt weiterhin bestmöglich; die eigentlichen
Tuningdaten stehen auch in der Ausgabedatei. Drucker- und mechanische Tests
stehen noch aus.

### Cake: einzelne Hälften in der Queue

Bei direktem `CAKE_APPLY PART=BOTH` speichert die Annahme jetzt zwei
Queue-Einträge (UPPER und LOWER) in einer Datenbanktransaktion. Beide besitzen
je eine unabhängige Kopie der Quelldatei; die Kopien werden beim Annehmen auf
identischen Inhalt geprüft. Jede Hälfte kann einzeln abgebrochen werden; ein
Fehler der zweiten entfernt eine bereits fertiggestellte erste Hälfte nicht.
Die eigentliche geometrische Prüfung erfolgt weiterhin pro Job, nicht vor der
Annahme: Eine ungeeignete Schnittebene kann daher fehlgeschlagene Jobs ergeben.
Cake innerhalb einer Toolchain behält das bisherige Verzweigungsverhalten.
Andere Mehrplatten-Generatoren sind noch nicht allgemein aufgeteilt; die
Online-Katalogannahme und deren externe Quelldaten sind weiterhin nicht beim
Annehmen dauerhaft eingefroren.

### Weitere Plattenjobs

Bei den eingebauten Bricks und Figuren werden getrennte BY_LAYER-Farbplatten
bereits bei der Annahme als einzelne Queue-Einträge gemeinsam gespeichert;
BY_OBJECT und einteilige Figuren bleiben ein Job. Bei mehrteiligen Rahmen und
G-Code-Brick-Kits läuft zunächst ein Planungsjob. Dieser legt die Plattenjobs
zusammen in einer Transaktion an. Jeder Kit-Plattenjob besitzt eine eigene
Kopie des bereits bei der Annahme eingefrorenen Eingabe-G-Codes; Bett und Düse
für die Platte stammen aus der Planung. Einzeln abgebrochene oder fehlerhafte
Platten beeinträchtigen fertiggestellte Ausgaben nicht. Ein bei der Planung
unterbrochener Elternjob wird zur Prüfung markiert, nicht automatisch erneut
angelegt. Pläne erscheinen als JSON-Protokoll im jeweiligen Ausgabeordner.

Nicht umgestellt sind unter anderem mehrteilige Form-, Stencil-, Label- und
Bildausgaben. Insbesondere sind Online-Katalogaufträge vor abgeschlossener
Praxisplanung und entfernte Quellen bei der Annahme weiterhin nicht dauerhaft
gesichert. Nur die nach der Planung erzeugten Praxisplatten besitzen eigene
Geometriekopien. Diese Einschränkung bleibt ausdrücklich offen.


### Vorbereitung und weitere Einzelplatten

Praxis, Minifig und Streng-GCode verwenden nun dauerhafte Vorbereitungsjobs.
Die immutable Teileliste und die Einstellungen werden vor der Meldung
„Vorbereitung gespeichert“ übernommen. Dies ist ausdrücklich keine Bestätigung
der entfernten Quelldaten: Der sichere Abruf und die Planung finden erst beim
ruhenden Drucker statt. Erst danach sind pro Platte private STL-Kopien (Praxis)
bzw. bereits vollständig geprüfte G-Code-Kopien (Streng) dauerhaft in der
Queue. Die Streng-Engine erzeugt ihre Platten während der Vorbereitung; einzelne
Plattenjobs veröffentlichen danach die jeweils vorhandenen, hashgebundenen
Bytes. Vorbereitungen im Zustand running werden nach Neustart als unterbrochen
markiert; ein möglicher bereits gespeicherter Plattensatz wird nicht automatisch
doppelt erzeugt. Katalogsuche und Modell-Exporte bleiben beim Nonce-Kanal.

Stencil/Collage, Litho-Stempelgriff, Labels/Stempelgriff, Mold und Moldblank
verwenden nach der Planung ebenfalls unabhängige Plattenjobs. Bei Bild- und
quelldateibasierten Formen werden private Einzelkopien angelegt. Die eigentliche
geometrische Detailprüfung kann pro Platte erst bei Ausführung fehlschlagen.
Verzweigte Toolchains und nicht explizit genannte Mehrfachausgaben sind davon
nicht erfasst. Frühere gegenteilige Aussagen auf dieser Seite sind historisch.


### Minifig-Import bei Annahme eingefroren

Eine neue Minifig-Vorbereitung kopiert die acht lokal importierten STL-Dateien
und deren Herkunftsmanifest vor der Speicherbestätigung in ein privates,
prüfsummengebundenes Archiv. Ein veränderter oder unvollständiger Import wird
abgelehnt. Die Kopie gehört der Vorbereitung und wird nach Abschluss oder
Abbruch entfernt; die späteren Platten besitzen ihre eigenen STL-Kopien.
Bereits vor dieser Änderung gespeicherte, noch nicht geplante Minifig-Jobs ohne
Kopie werden mit Fehlermeldung abgelehnt und müssen neu angelegt werden.
Online-Katalogquellen werden weiterhin erst in der Vorbereitung abgerufen.


### Klipper-Umgebung für Minifig-Aufnahme

Die Aufnahme läuft im Python-Prozess von Klipper und wird per Symlink aus
`klippy/extras` geladen. Sie darf deshalb keine Module aus dem Watcher-
Verzeichnis oder dessen Python-Umgebung voraussetzen. Die Aufnahme des
Minifig-Archivs verwendet ausschließlich die Standardbibliothek. Ein isolierter
Python-Test lädt die tatsächliche Datei durch einen Klipper-artigen Symlink
ohne `PYTHONPATH` und speichert einen Minifig-Auftrag. Die in .16 eingeführte
Kopie ist damit auch in dieser Installationsform erreichbar.


### Verzweigte Werkzeugketten als eigene Aufträge

Der gemeinsame Vorlauf wird privat verarbeitet. Cake/Mold/Blank Mold BOTH
ohne Sektoren speichern danach zwei eigene Jobs mit je einer Quellkopie; erst
diese erzeugen die jeweilige Hälfte und wenden alle weiteren Kettenschritte an.
Sektormodi erzeugen ihren gemeinsamen Satz zunächst privat und speichern
anschließend jeden Zweig separat. Weitere Verzweigungen wiederholen das
Verfahren. Einzeln abgebrochene oder gescheiterte Zweige entfernen keine
bereits veröffentlichten Endergebnisse; Zwischenstände werden gelöscht.
Bett und Düse werden nach Verzweigung eingefroren, ein später kleineres Bett
führt zu einer Fehlermeldung. Die Zahl aller Endzweige ist vor dem jeweiligen
Vorlauf noch nicht bekannt. Ältere gegenteilige Aussagen sind historisch.
