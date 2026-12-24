# Arbeitsstand-Abgleich – WIP, noch nicht abgeschlossen

## Verbindliche Regel

Abweichende Arbeitsstände, Wiederherstellungen und Sicherungsarchive werden
unverzüglich inventarisiert und gegen den jeweils aktuellen Projektstand und
spätere Nutzerentscheidungen verglichen. Fehlende weiterhin gewollte Arbeit
wird in das Projekt übernommen und geprüft; ältere, überholte oder ausdrücklich
abgelehnte Änderungen dürfen den neueren Stand nicht blind überschreiben.
Abweichungen und noch ungeklärte Inhalte bleiben einzeln dokumentiert. Eine ZIP
ist eine Sicherung, kein Ersatz für die Integration. Vor Weiterarbeit nach
Wiederherstellung wird zusätzlich ein WIP-ZIP mit Downloadlink bereitgestellt.

## Aktuell untersuchte Sicherung

- Basis `d9d1c7b`, vollständiger Stash `stash@{0}` (Commit `489a9ec`) mit
  veränderten und unversionierten Dateien; vollständige ZIP-Sicherung
  `R2-ARBEITSSTAND-UNGEPRUEFT-NICHT-INSTALLIEREN.zip`, SHA-256
  `46418b07a9f101dda4f48c2738768c4f059cf16bc281b45a4eb517a39bdfc03c`.
- Der aktuelle Branch enthält die Geschichte seit dieser Basis. Die früheren
  Integrationscommits `d070d49`, `d4d1ef6` und `c5da48e` enthalten bereits
  einen großen Teil des Stashs; danach folgten weitere Änderungen. Insbesondere
  Update-Vorprüfung, Transaktionshelfer, Root-Link-Verwaltung und deren Tests
  sind im Projekt. 43 gezielte Tests dazu liefen beim Abgleich erfolgreich.
- Alle 16 Quell-/Dokument-/Testdateien aus dem unversionierten Stash-Teil sind
  unter demselben Pfad im Projekt vorhanden. Einige sind identisch, andere
  wurden zwischenzeitlich weiterentwickelt. `r2_imaging.py` ist mittlerweile
  integriert und verändert. Die damalige `.107b`-ZIP liegt bytegleich als
  versioniertes Archiv im Projekt; SHA-256 `fd142aa015bfdfca66f80a89ab99192ec75ddd4daf0fec521f61f0c90efc6ca1`.
- `.107b`-ZIP: 4.663 Einträge stimmen bytegleich mit dem heutigen Arbeitsbaum
  überein, 95 sind unterschiedlich, keiner der verglichenen Dateien fehlt am
  selben Pfad. Komplettes Stash-WIP-ZIP: 4.831 identisch, 99 unterschiedlich,
  keine fehlenden Pfade. Byteunterschiede sind **keine** automatische Aussage
  über überholte oder fehlende Funktion; Untersuchung der Unterschiede nötig.
- Das ältere Stash enthält einen Recovery-Latch. Dieser wurde auf expliziten
  Nutzerwunsch später durch Commit `7657609` entfernt und darf nicht blind
  wiederhergestellt werden. Das ist eine überholte Abweichung, kein Beleg,
  dass sämtliche Start-/Abbruchprobleme gelöst sind.
- Die bisher nicht übernommene Colorpic-Splitterbereinigung wurde in diesem
  Abgleich funktionsbezogen integriert: Komponentenfläche auf kumulativen
  Bändern bereinigen, verschachtelte Ebenen erhalten. Sie garantiert keine
  minimale Stegbreite und entfernt möglicherweise echte kleine Details.
- Die im Stash vorhandene Collage-/Rundmasken-Skizze ist **nicht fertig**:
  sie beschneidet rechteckige Bilder auf den kleineren Radius; Farbflecken
  können isoliert sein und die Registrierung ist nicht verifiziert. Nicht
  unverändert in einen angeblich fertigen Generator einbauen. Diese Arbeit
  muss gegen die aktuelle Engine zu Ende konstruiert und getestet werden.

## Weitere Sicherungen und offene Prüfung

- Alle 137 im Git geführten ZIP-Dateien wurden auf lesbares ZIP-Verzeichnis
  und ihre Pfadnamen gegenüber dem Arbeitsbaum inventarisiert, **nicht**
  inhaltlich als vollständig integriert oder durchgetestet bescheinigt.
  Die neun Bricks-WIP-ZIPs 26.55–26.63 enthalten keine fehlenden `.py`, `.cfg`
  oder `.md`-Pfade; zahlreiche Inhalte unterscheiden sich aber vom heutigen
  Projekt. Ein funktionsweiser Abgleich der Differenzen ist noch offen.
- 26 ältere Nachweisdateien wurden aus den im Projekt vorhandenen `.delta.xz`-
  bzw. `.xz`-Darstellungen rekonstruiert und bytegleich mit ihren ZIP-Versionen
  verglichen. Weitere Nachweise liegen u. a. als `.json.gz` oder gebündelt in
  `evidence.tar.xz`; deren vollständige Zuordnung ist noch offen. Alte
  Testlogs und generierte G-Codes nicht ohne Inhaltsprüfung in das schlanke
  Installations-/WIP-Paket mischen.
- Historische Font-Quelldateien liegen als `.ttf.xz` samt Manifest vor;
  frühere `r2_setup_lib.sh` liegt heute unter `tools/`; alte LED-Konfiguration
  nicht ohne Prüfung wieder aktivieren. Einzelne alte generierte Samples,
  Status-/Lockdateien und ZIP-Metadaten sind keine neuen Generatorfunktionen.
- `docs-notes/verification-26.74/README.md` erwähnt eine weitere frühere
  Sicherung `releases/recovery-before-source-trace` mit 56 einzigartigen
  Dateien. Dieses Verzeichnis ist im aktuellen Workspace nicht vorhanden,
  und in den überprüften .74-, .100- und Stash-ZIPs nicht enthalten. Deren
  Inhalte sind daher noch nicht verifiziert oder integriert. Andere mögliche
  Quellen und die vorhandenen `docs-notes/recovery-*`-Bestände prüfen; keinen
  vollständigen Verlust und keine vollständige Integration behaupten.
- Frühere Bildaufgaben bleiben vor dem Geschenkverpackungsgenerator vorrangig:
  Collage, Stempel-/Plotter-Konturen, Porträtproblem und ggf. offene Anbindungen.
  Zuvor diesen Abgleich fortsetzen und einen aktuellen WIP-ZIP-Link ausgeben.

## Zusätzliche ältere Recovery-Bestände (weiter in Prüfung)

Im Projekt liegen außerdem `docs-notes/recovery-26.33`, `.41`, `.47`, `.48`,
`.51`, `.54`, `.58`, `.61`, `.62` und `.93`. Der komprimierte Altstand
`recovery-26.47/unique-workspace-before.tar.gz` enthält 56 Dateien: alle 56
stimmen mit dem zugehörigen Manifest überein und ihre SHA-256 stimmen auch
mit den entsprechenden 56 Dateien im 71-Dateien-Inventar von `.85` überein.
Das ist ein nachgewiesener Wiederfund für das .85-Inventar, aber kein Beweis,
dass jede einzelne Änderung sinnvoll in den aktuellen Code übernommen wurde.
Ob die unter `.74` erwähnte separate Sicherung exakt derselbe Altstand war,
ist noch nicht durch deren eigenes vollständiges Inventar belegt.

Für den Vergleich des `.47`-Bestands wurde dessen Ausgangscommit `9cc3896`
nachgeladen, ohne Branchwechsel oder Reset. Zahlreiche in diesem Altstand
geänderte Textstellen finden sich wortgleich im aktuellen Projekt; andere sind
anders oder nicht mehr vorhanden. Besonders einzeln prüfen: Sound-Ablauf,
Live-Tuning, Scale-/Texturpfade, alte Regressionstests und die beiden alten
unversionierten Dateien `AUFGABEN_ABGLEICH_BERICHT.md` und
`tools/test_release_regressions.py`. Manche Unterschiede sind erwartbar
(Release-Stempel, zwischenzeitlich vereinheitlichte Engine oder spätere
Nutzerkorrekturen); Wortvergleich allein entscheidet nicht darüber.
PDF-Binärunterschiede sind noch nicht inhaltlich abgeglichen.

Nachweise der Versionen `.95` und `.96` liegen teils in `evidence.tar.xz`,
mehrere frühere JSON-Belege als `.json.gz` und einzelne Logs in Deltaarchiven.
Auch hier erst Inhalt und Herkunft gegen die ZIP-Mitglieder verifizieren.
Diesen Abschnitt erst als abgeschlossen markieren, wenn die Änderungen
inhaltlich zugeordnet und gegebenenfalls integriert oder begründet ersetzt sind.

## Nachtrag: .47-Bericht und Regressionstestdatei

Die in `.47` gesicherten `AUFGABEN_ABGLEICH_BERICHT.md` und
`tools/test_release_regressions.py` sind keine bislang fehlenden Produktmodule.
Der historische Bericht beschreibt insbesondere den Stand .28–.30 und selbst
seine nachfolgenden Korrekturen; seine alten Offen-/Fertig-Angaben dürfen nicht
als aktueller Status übernommen werden. Die Regressionstestdatei existiert im
heutigen Baum. Der Vergleich zeigt dieselben fünf Testmethoden und zwei gezielte
Änderungen: Range-Eingaben werden nicht mehr an eine eventuell veraltete
Vorschau-Gesamtschichtzahl geklemmt; der Audiotest prüft den späteren 16-Bit-
Synthese-/temporären Ausgabepfad statt einer alten 8-Bit-Paketcachedatei.
WebSocket-, Audioimport- und Wizard-EOF-Prüfung bleiben vorhanden. Die Datei
war im expliziten CI-Workflow nicht aufgeführt und ist dort nun ergänzt; der
Lauf steht noch aus. Dies ist Quellvergleich, kein neuer Testlauf und keine
Prüfung des gesamten Berichts.

Ein ergänzender AST-Top-Level-Vergleich der `.47`-Pythondateien zeigt fehlende
Namen in der ehemaligen zweiten Engine, deren heutige Datei absichtlich ein
Kompatibilitäts-Shim auf die gemeinsame Engine ist, und in der alten Enginewahl
bzw. den Testhilfen. Diese Namen nicht automatisch restaurieren; insbesondere
bleibt die ausdrücklich entfernte Recovery-Latch-Logik entfernt. Namensgleichheit
beweist keine gleiche Semantik. Die übrigen historischen Unterschiede und die
in den vorherigen Abschnitten genannten Quellen bleiben offen.

## Zwischenstand: Erreichbarkeit und Paketabhängigkeiten

Verbindlicher Abgleich: Fertiger Projektcode muss über reale Installation,
Dienste, Queue und Bedienoberfläche erreichbar sein; ein Archiv oder eine
Datei allein genügt nicht. Historische Abweichungen bleiben einzeln auf ihre
Gültigkeit und spätere Nutzerentscheidungen zu prüfen.

- Botanical-Eigenentwürfe sind als getrennt gekennzeichneter STL-Weg über
  Makro, Watcher und LCD angeschlossen. Der zuvor versteckte übergeordnete
  Menüpunkt wurde aktiviert. Der ursprüngliche Referenz-Audit bleibt Standard;
  Eigenentwürfe sind keine Originalnachbauten, erzeugen keinen G-Code und
  müssen geslicet sowie auf Passung und Druckbarkeit überprüft werden.
- Paketbuilder und Release-Preflight prüfen das bei Import benötigte
  Imaging-Modul. Preflight prüft nun auch die bei konfigurierter Queue-Intake
  notwendigen Dateien, wie zuvor schon der Builder.
- Gezielt getestet: Botanical-Makrorender und Export, Paket-/Preflight- und
  Imaging-Tests, ursprünglicher Original-Audit sowie Drive-Profile-Suite;
  Konfigurationsvalidator und Menü-Synchronisierung erfolgreich. Kein Test am
  Drucker. Ein älterer Range-Watcher-Test referenziert bereits vor diesen
  Änderungen eine nicht mehr vorhandene Codezeile und bleibt offen.
- Projektweiter Abgleich, reale Installation und Druck-/Passungsprüfungen
  sind nicht abgeschlossen. Geschenkverpackung bleibt Planung, Bildgenerator-
  Block und historische Abweichungen sind nicht vollständig reconciliert.

### Weitere Prüfung: echter Botanical-Queuepfad

Der Queue-Ausgabevalidator schützt SVG als Bilddatei und hätte den neuen
Eigenentwurf trotz vorhandener Dateien als fehlgeschlagen markiert. Die
Montage-SVG bleibt im Exportordner verfügbar, wird aber nicht mehr als
Queue-Ausgabe gemeldet; Manifest, PDF, Text und STL durchlaufen weiterhin den
Validator. Abbruchkontrollen laufen nun auch während der Plattenbelegung;
bei Fehler/Abbruch wird nur das für diesen Lauf neu angelegte Verzeichnis
entfernt. Ein vorheriger Export bleibt erhalten.

Die Service-Datei startet den kanonischen Watcher aus dem installierten
`tools`-Verzeichnis; der Release-Filter selektiert dessen Botanical-Module,
und der vorherige WIP-Snapshot enthielt sie. Das ist keine Bestätigung einer
Installation am Gerät. Offline: 32 gezielte Queue-/Geometrie-/Paketprüfungen,
zusätzlich 75 Varianten auf geschlossene, orientierte Meshes und weitere vier
Tests erfolgreich; Validator und Menü-Synchronisierung ebenfalls erfolgreich.
Ein Mesh-Test ist keine Slicer-, Passungs- oder Druckfreigabe.

### Altstand .47: Sound, Live und Textur – Teilabgleich

Die .47-Änderungen zur Audioquellenübergabe, SOURCE/SRC, Audio-Wizard,
Hardware-Survey, Layer-2-HARD-Lüfter und Range-Bestätigung sind im aktuellen
Projekt vorhanden bzw. weiterentwickelt. Der heutige 16-Bit-Roboterstimmenpfad
ist neuer als die ältere 8-Bit-Fassung; deshalb diese nicht pauschal
zurückkopieren. Sound-Ausgabe verwendet nun für ihre kurzlebige WAV-Datei den
System-Temporärordner statt eines Schreibordners innerhalb der Installation;
das behebt die Abhängigkeit von einem beschreibbaren Paketverzeichnis. Eine
simulierte ALSA-Ausgabe und Audio-Konfigurationspfade wurden offline geprüft;
ob ein konkreter Pi-Ausgang tatsächlich hörbar ist, bleibt offen.

Beim Vergleich der Texturänderungen wurden u. a. MAP-Z-Wiederholung,
Objekt-/Layer-Erkennung und Loop-Erfassung im aktuellen Code wiedergefunden;
die vollständige semantische Prüfung der Unterschiede ist weiterhin offen.
Dabei wurde ein realer Fehler nach der Namensumstellung behoben: eine nicht
mehr existierende Versionsvariable ließ `apply_texture` vor der Ausgabe in
allen drei Modi FUZZY, BUMPS und DISPLACE scheitern. Die Metadaten tragen für
die nicht mehr verwendete laufende Version nun `None`; Namen und Kollisionen
folgen weiterhin der B-Regel. Alle drei Modi wurden mit tatsächlicher Ausgabe
und Kollision offline geprüft. Der ältere ScaleXY/Textur-Check berücksichtigt
nun die getrennte Z-Naht-Bibliothek statt fälschlich deren Mischung in die
normalen Vorlagen zu verlangen: 16/16 erfolgreich. 34 gezielte Tests,
Konfigurationsvalidator und Menü-Synchronisierung erfolgreich.

Nicht als Gesamtprüfung ausgeben: Ein erweiterter Image-Decode-Testlauf hatte
44 Erfolge und einen Fehler in einem Queue-Testdouble mit veralteter
Aufrufsignatur. Der vollständige historische Makro-Renderlauf brach zunächst
wegen fehlendem Pillow ab; Pillow wurde anschließend lokal installiert, der
lange Gesamtlauf aber nicht erneut ausgeführt. Drucker und physische
Audio-/Textur-Ausgabe wurden nicht geprüft. Alte generische Bricks-/Figuren-
Menüs waren laut .40 ausdrücklich zugunsten originalbezogener Katalogrouten
deaktiviert; nicht ungeprüft als Originalteile reaktivieren.

### Bildpipeline: adaptive Tonstufen und Queue-Teststand

Der bisherige ADAPTIVE-Zweig verglich Pixel ausschließlich mit dem lokalen
Mittel und ließ deshalb selbst breite, gleichmäßige Hell-/Dunkelflächen zu
identischen Stufen zusammenfallen. Stattdessen nutzt er nun einen begrenzten
lokalen Ausgleich relativ zum Gesamtbild und quantisiert anschließend wie die
anderen Modi in absolute Stufen. Einfarbige Flächen behalten ihren Wert;
ein synthetisches Beispiel mit ungleich beleuchtetem Hintergrund gleicht die
lokalen Abweichungen an. Der gemeinsame Pfad wird tatsächlich von Colorpic und
Sprühschablone genutzt: beide Generatoren wurden mit drei breiten Tonflächen
und ADAPTIVE ausgeführt; die Schablone erzeugte drei Dateien. Das ist keine
Garantie für alle Fotos, minimale Stegbreiten, stabile Schablonen oder ein
physisches Druck-/Sprayergebnis.

Das bereits erwähnte Queue-Testdouble wurde an die aktuelle Registry-Signatur
und Worker-Variablen angepasst; erfolgreiche Scheinjobs liefern nun echte
validierbare Testdateien statt leerer Ausgaben. Bild-Decode- und Queue-Suite
laufen damit offline durch. Stencil-Regression 34/34, Konfigurationsvalidator
und Menü-Synchronisierung ebenfalls erfolgreich. Langer Makro-Gesamtlauf
wird separat ausgewertet; der projektweite Abgleich ist nicht abgeschlossen.

Der historische vollständige Makro-Renderlauf wurde erneut mit Pillow gestartet,
erreichte aber nach mehreren Minuten alte Live-Watcher-Tests zum deaktivierten
SD-Browser (`_wfire186`, je bis 240 s Wartezeit) und wurde dort beendet. Daher
liegt kein Gesamtergebnis vor; das ist kein Druckernachweis und auch keine
Aussage, dass die übrigen Makrotests erfolgreich wären. Der gezielte kombinierte
Lauf umfasst stattdessen 62 erfolgreich ausgeführte Offline-Tests; zusätzlich
wurde die adaptive Colorpic-Ausgabe mit drei Tonstufen überprüft.

### Plotter: adaptiver Raster-Konturpfad (WIP)

Der bestehende Plotter bot für Rasterbilder nur Schraffur oder Punkte, nicht
aber die recherchierte lokale Konturwahl. `Tools > Plotter > Raster` wählt nun
zwischen dem unveränderten Standard HATCH und ADAPTIVE_CONTOUR; die Auswahl
wird gespeichert und in Plotter-Presets aufgenommen. Der vorhandene Watcher
liest die Einstellung beim Konvertieren wie die übrigen Plotter-Einstellungen.
Der neue Modus nutzt Polaritätserkennung, Median, begrenzt adaptierte binäre
Tontrennung, einen kleinen Flächenfilter und geschlossene Zellkonturen mit
Innenlöchern. Er zeichnet einfarbig mit einem Stift, nicht Schraffur/Punkte
oder mehrere Farbbänder. SVG/PDF/Text bleiben in ihrem bisherigen Pfad.
Raster werden dafür auf höchstens 512 Pixel Kantenlänge dekodiert; die
Konturen bleiben pixelgitterbasiert, nicht subpixelglatt. Kleine Merkmale
können verloren gehen, reale Stift-/Material- und Pi-Speicherprüfung fehlen.

Offline wurde der echte Konverter mit einer Ringvorlage ausgeführt und Außen-
und Innenpfad, geschlossene Schleifen, Bettgrenzen sowie die Extrusionssumme
gegen die tatsächlich transformierte Pfadlänge überprüft. Standard-Schraffur,
SVG-Verhalten und das Verhalten ohne Motiv wurden regressionsgeprüft. Das
beendet weder den Stempel-/Bildblock noch den Gesamt-Abgleich; die Verfahren
für Stempel, Rund-Collage und zusätzliche Konturqualitätsverbesserungen stehen
weiter aus. Die ältere `PLOTTER.pdf` ist hierfür noch nicht aktualisiert.

### Bildstempel: getrennte Algorithmuswahl (WIP)

Der FLAT-Bildstempel verwendet weiterhin denselben Litho-Generator, aber
`Stamp alg` ist nun unabhängig von der Lithophan-Dickenfunktion wählbar und
wird über das vorhandene LCD/Web-Menü, gespeicherte Variablen, Litho-Presets
und den Watcher in den Generator übergeben. LINEAR bleibt Standard. ADAPTIVE
verwendet Median, lokal korrigierte binäre Tontrennung und eine kleine
flächenbezogene Splitterfilterung; die dunkle Motivfläche erhält eine
einheitliche Reliefhöhe über dem vorhandenen Träger. Bei Kontur=0 werden
Zellkonturwände mit Füllung verwendet, explizite Konturmodi bleiben erhalten.
Ein leeres/vollflächiges Motiv wird gemeldet, nicht gesperrt; Spiegelung bleibt
Nutzerwahl. Das ist keine subpixelglatte Kurve oder Breiten-/Druckgarantie.

Offline: echter Bildstempel mit asymmetrischem Ring, Innenloch und X-Spiegelung,
separate Konturmodi, Warnung bei leerem Motiv und unveränderter Nicht-Stempel-
Litho-Pfad geprüft. 75 kombinierte Tests und bestehender Stempelcheck 19/19
bestanden. Kein tatsächlicher Abdruck, Griff-/Passungs- oder Drucktest. Die
bestehenden PDFs sind für diese neue Wahl noch nicht aktualisiert. Der übrige
Bildblock, die Rund-Collage und der projektweite Altstandsabgleich sind offen.

### Rund-Collage: vorheriger Entwurf (historischer Stand)

`make_stencil(..., mode='COLLAGE')` war bei diesem Zwischenstand noch
nicht über LCD/Makro/Watcher erreichbar; siehe den neueren Integrationsfortschritt unten. Ein synthetisches Querformat
(100 × 60 px, drei Tonwerte, 55 mm Bildkante, Bett 220 × 220 mm) erzeugte
drei Dateien in etwa einer Sekunde; das ist kein Geometrie- oder Drucknachweis.
Der bestehende Spray-Schablonentest lief mit 34/34 durch.
Vor Integration müssen insbesondere Verbindungssicherheit (kein Publizieren
loser Inseln), Loch-/Randgeometrie, Brim und Bettgrenzen, Abbruch-/Fehlerbereinigung
mehrteiliger Ausgaben, Dateiliste/Löschen/Queue sowie reale Druckbarkeit geprüft
und fertiggestellt werden. Die bestehende Dateiliste darf nicht durch einen
breiten Namensfilter zum Löschen beliebiger Nutzerdateien erweitert werden.
Der Projektabgleich und Installationsaudit sind weiterhin offen.

### Rund-Collage: Integrationsfortschritt

Nach Wiederherstellung des gepushten Stands (der Arbeitsbereich erschien zuvor
auf d9d1c7b mit alten lokalen Änderungen; diese sind zusätzlich im Stash und
in `R2-VOR-ABGLEICH-ALTSTAND-NICHT-INSTALLIEREN.zip` gesichert) wurde das
Collage-Menü mit dem Stencil-Watcher verbunden. Die Lagen werden vor
Veröffentlichung privat gebaut und metadatafertig gemacht; ein nicht
verbundenes Motiv führt zum Fehler, bei Publikationsfehler werden bereits neu
angelegte Lagen zurückgenommen. Der Dateisatz ist nicht atomar gleichzeitig
sichtbar und Abstürze/konkurrierende Zugriffe sind nicht transaktional
abgesichert. Das ist keine physikalische Druck- oder Passungsprüfung. Der
Projektabgleich und Installationsaudit bleiben offen.

Offline-Nachweise: fünf Collage-Integrationstests einschließlich realem
Watcher-Callback, Hoch-/Querformat, verbundenen Masken, Löchern, Bettgrenzen
inklusive Brim, Kollisionen, Abbruch und Fehler-Rollback; Spray-Regression
34/34. Dies ersetzt weder Klipper-/Moonraker-Betrieb auf einem Drucker noch
mechanische Prüfungen der rasterisierten Stege und Lochpassung.

### Wiedererschienener Arbeitsstand d9d1c7b: erneuter Vergleich

Der beim letzten Fortsetzen vorgefundene Altstand wurde als Stash
`73e776b86d1e7c5ba21da9ee40b59b047a49a870` und im Delta-ZIP
`R2-VOR-ABGLEICH-ALTSTAND-NICHT-INSTALLIEREN.zip` gesichert, Basis
`d9d1c7b5daf8610d3507e64feda1ee1001b0c9fe`; danach wurde der aktuelle,
zuvor gepushte Branch per Fast-Forward wiederhergestellt. Das ZIP enthält
nur geänderte/unversionierte Dateien und benötigt die genannte Git-Basis.
Von 18 ehemals unversionierten Dateien einschließlich zweier ZIP-Dateien sind
alle vorhanden, neun bytegleich und neun verändert. Der frühere Stash
`489a9ec` war in der neu bereitgestellten Git-Datenbank nicht vorhanden; trotz
passender Inventarmerkmale ist Byteidentität der beiden Stashes nicht belegt.

Die 40 veränderten, bereits versionierten Altdateien wurden auf gegenüber der
Basis hinzugefügte, heute anderslautende Zeilen untersucht. Die gefundenen
Recovery-Latch-/Resume-Sperren sind ausdrücklich überholt und werden nicht
wiederhergestellt. Die atomare Archivkopie prüft erwartete Bytes heute vor
Publikation und unterstützt zusätzliche Revisions-/Nebenläufigkeitsbehandlung.
Live-Accel validiert auch heute endliche und gerundet positive Werte vor dem
nativen Aufruf, verwendet aber den späteren separaten Cap-Vertrag. Der alte
Beer-Mapping-Ansatz, Imaging und Colorpic-Bereinigung sind inzwischen über
weiterentwickelte Implementierungen angeschlossen. Der alte Collage-Rundschnitt
mit abgeschnittenem Rechteck und losen Inseln ist durch den neuen Rundweg
ersetzt, nicht blind übertragen. Der dort skizzierte Bild-Flächenfilter war
jedoch für Schablonen noch nicht bedienbar: er ist nun optional über LCD und
Watcher integriert. 0 mm² erhält das bisherige Verhalten; positive Werte
filtern Bildkomponenten, nicht Passerlöcher, und garantieren keine Stegbreite.

Dies ist ein funktionsbezogener Teilabgleich, kein Vollständigkeitsbeweis für
alle historischen Archive, PDFs oder sämtliche Zustände auf dem Gerät. Der
weiter oben aufgeführte Projekt- und Installationsabgleich bleibt offen.

Beim Ausführen des alten Auswahltests fiel zusätzlich ein reales
Integrationsproblem auf: `_SELECT_FILE` übergab die Liste neuer Dateien ohne
äußere Anführungszeichen an den Klipper-G-Code-Parser; bei normalen Pfaden wie
`Range/job.gcode` gingen dadurch die inneren String-Anführungszeichen verloren.
Die Liste wird jetzt als ein quotiertes Argument übergeben. Ein Test mit dem
beigelegten Klipper-Parser prüft mehrere Namen einschließlich Leerzeichen,
Duplikat-Reihenfolge und dass ein gehaltener Reader unverändert bleibt. Dies
führt keine automatische Auswahl oder einen Druck aus.

Offline: 77 gezielte Tests (Abgleich, Flächenfilter, Collage, Imaging, Archiv,
Update, Live-Accel, gehaltene Auswahl und Queue) erfolgreich, dazu 34/34 im
Sprühschablonen-Altcheck sowie Konfigurations-/Menüprüfung. Ein zuvor breiterer
Lauf enthielt auch die alte `test_generator_selection_safety`-Suite: deren
zahlreiche Erwartungen an den ausdrücklich entfernten Recovery-Latch und an
überholtes automatisches Auswählen bleiben rot; sie sind weder ein grüner
Gesamttest noch ein Grund, die abgelehnte Sperre wieder einzubauen. Ein bei
jenem Lauf durch die erste Filteränderung eingeführter Colorpic-NameError wurde
vor dem erfolgreichen Wiederholungslauf behoben. Keine Druckerprüfung.

### Nachfrage A38-07 und weiterer Queue-Abgleich

Die frühere `AGAIN=1`-Sperre ist entsprechend der späteren Nutzerkorrektur
entfernt. Scale eigener Ausgaben bleibt möglich; automatisches Reselect ist
nicht der heutige Completion-Vertrag. Die drei frischen Datei-Zeilen und ihr
expliziter Wechsel im gehaltenen Startdialog sind vorhanden, einschließlich
des kürzlich reparierten Klipper-Argumentformats. Das MCU-Dokument ist nur ein
Code-Audit ohne nachgewiesene Ursache, keine Gerätediagnose. Alle Aussagen
bleiben Offline-Befunde, kein Nachtest am Gerät.

Bei der Fortsetzung von A38-06 wurden fehlende oder falsch verortete
Callback-Ausgabe-/Auswahlpfade aufgedeckt und behoben, siehe
`QUEUE-LIFECYCLE-BLOCK.md`. Das schließt die noch dort beschriebenen
Meldungs-, Validierungs- und Zustellgrenzen nicht ab. Historischer
Projektabgleich und Installationsaudit bleiben die höchste Priorität.

### Fortsetzung: SD-Ausgabe und Setup-Dienst

Ein erfolgreicher, an `_SELECT_FILE` gemeldeter Generator aktualisiert bei
sicher gehaltenem Startdialog nun unmittelbar auch `SD Card > Generated`:
ein begrenztes RAM-Listenupdate ohne Verzeichnis-Vollscan, ohne Readerwechsel
und ohne Druckstart. Der unabhaengige kleine Index darf bei laufendem
Generatorhold kein zuvor ermitteltes, aelteres Ergebnis mehr aufspielen.
Der normale grosse Watcher-Scan bleibt waehrend des Dialogs und Drucks
pausiert. Der Pfad haengt von der Zustellung der Completion-Meldung ab;
ein nicht gemeldeter oder nur teilweise abgeschlossener Job ist nicht
automatisch sichtbar. Die bestehende Index-Auffrischung und die drei
`Use fresh`-Zeilen bleiben erhalten. Kein Nachweis fuer native `vsdlist` oder
Moonraker-Ansicht, keine reale MCU- oder Druckerpruefung.

Setup-Abgleich: Das Diensttemplate ersetzte frueher nur `/home/pi/`; eine
Paketkopie an anderer Stelle konnte so trotz Setup auf den falschen Watcher
zeigen. `setup.sh` rendert User, konkreten Paketpfad und G-Code-Verzeichnis
nun explizit mit `r2_service_unit.py`; Sonderzeichen werden fuer systemd
escaped und ungueltige Vorlagen abgewiesen. Der Check weist nun auch auf
fehlendes Pillow fuer bildbasierte Texture-MAPs im System-Python hin. Der
Daemon-Kern und die anderen Imaging-Wege benoetigen nicht pauschal Pillow.
Das ist ein Offline-Abgleich, keine durchgefuehrte Installation, kein
systemd-/Pi-Hardwaretest. `update.sh`, weitere Archiv-/Legacy-Pfade sowie
alle anderen projekweiten Integrationsfragen bleiben offen.

### Pre-Print-Quellen, gehaltener Dialog und Fehlerausgabe

Der Pfadabgleich fand drei Modifier-Makros (Twist, Mirror, Cake), die ein
explizites FILE aus einem Unterordner ablehnten, obwohl deren eigene Ausgaben
in Unterordnern liegen. Sie akzeptieren jetzt relative G-Code-Pfade sowohl
explizit als auch aus `preview_file`. Auch Toolchain validiert die
Vorschauquelle, nicht nur ein explizites FILE. Der Watcher verwirft bei Scale,
Twist, Mirror, Cake und Toolchain ungueltige oder aus dem SD-Root weisende
Quellen statt sie still auf einen gleichnamigen Root-Basename umzudeuten.
Wiederholte Anwendung und explizite Auswahl bleiben moeglich.

Mold war im gehaltenen Startdialog bei Klipper-Status `paused` faelschlich
blockiert, und der Watcher kuerzte zusaetzlich seine Quelle auf den Basename.
Ein sicher bei Position 0 gehaltener und noch nicht entschiedener Dialog darf
Mold jetzt annehmen; sein Nonce darf in diesem Zustand bis zum Queue-Worker
laufen und der Unterordner bleibt erhalten. Wirklich aktive/fortgeschrittene
Reader bleiben gesperrt. Cake verarbeitet zudem einen eingestellten Z-Wert 0
nicht mehr still als 5 und erkennt den bestaetigten LCD-Aufruf `CONFIRM=1`.

Queue-Fehler geben ausser dem Jobnamen auch eine begrenzte, fuer G-Code
neutralisierte Fehlerursache aus, statt nur auf das Hostlog zu verweisen.
Kein Zustellnachweis bei nicht erreichbarem Moonraker. Offline-Parserpruefung
umfasst explizite und zuletzt ausgewaehlte Unterordnerquellen im Dialog sowie
nach simuliertem Abbruch; der Cleanup-Hook wird dort ersetzt. Echte
Drucker-/Service-Integration und alle Familien sind damit nicht abgenommen.
Einige aeltere Modifier uebergeben Auftraege noch ueber einzelne Nonces und
konnten bei schneller wiederholter Eingabe ueberschrieben werden; das ist
keine nachgewiesene verlustfreie mehrfache Queue-Annahme und bleibt offen.

### Dauerhafte Queue: Scale, Twist, Mirror

Scale, Twist und Mirror uebergeben neue LCD-/Makroanfragen nun wie Range und
Texture an die asynchrone Klipper-Intake mit je eigenem Parameterschnappschuss
und Request-ID. Erst die Persistenz bestaetigt `saved`; der bestehende
Watcher/Worker uebernimmt die Auftraege in Reihenfolge, prueft die Quelle
erneut und meldet validierte Ausgaben. Bereits vorhandene alte Nonce-Aufrufe
bleiben im Watcher als Legacy-Pfad; neue Makroaufrufe erzeugen dort keinen
Nonce. Queue-Clear/Stop nutzt die vorhandene Journal-Barriere. Ein geaenderter
Quellstand wird als Fehler gemeldet, nicht unbemerkt auf einer anderen Datei
ausgefuehrt. Ungueltige gespeicherte Anfragen melden nun auch den Grund in
der Konsole. Die Auswahl ist weiterhin explizit.

Offline: sieben direkt nacheinander eingegebene reale Makroaufrufe, darunter
zweimal identisches Scale, wurden separat gespeichert, nach Journal-Neustart
wieder geladen und vom realen Queue-Worker mit den drei echten Modifiern
verarbeitet; sieben verschiedene Dateien, jeweils Abschlussstatus. Eine
Mittelpunkt-only-Scale-Aenderung wird im Makro nicht mehr irrtuemlich als
wirkungslos abgewiesen. Bei der Wiederholung zeigte sich eine `_2`-Kollision
im gemeinsamen Transaktionspfad; er verwendet jetzt das vereinbarte `B`, und
`B`-Marker bleiben bei erneutem Verkettungs-Namen erhalten. Keine wirkliche
Druckerinstallation, kein Stromausfall-/hardwareseitiger End-to-End-Nachweis.

Die Umstellung gilt nicht automatisch fuer Cake, Mold, Toolchain oder alle
uebrigen alten Nonce-Kanaele; deren Mehrfachannahme bleibt offen. Auch die
bestehende Transform-Preflight akzeptiert nicht nachgewiesen jede beliebige
G-Code-Syntax. Diese Grenzen nicht als vollstaendige Erfuellung des
uneingeschraenkten Modifier-Wunsches darstellen.

### Cake-Queue und kollisionsfreie Ausgabe

Auch Cake-Aufrufe nehmen ihre Schnittparameter und Quelle jetzt einzeln ueber
die bestehende persistente Queue an. Beide Dateien bei `BOTH` werden an den
Worker zur Validierung und anschliessend an die begrenzte Dateiliste gemeldet.
Der bisherige Watcher-Nonce-Pfad bleibt fuer Altanfragen erhalten; neue
Makroanfragen loesen ihn nicht mehr aus. Yaw bleibt wie bisher im Watcher auf
0, die Annahme aendert diese historische Produktentscheidung nicht.

Beim Vergleich fiel ein moeglicher Dateiverlust auf: Cake waehlte zuerst einen
freien Namen, veroeffentlichte spaeter aber mit `os.replace`; ein anderer
Schreiber konnte in der Zwischenzeit unter diesem Namen angelegte Dateien
verlieren. Die fertiggestellte temporaere Datei wird nun mittels Hardlink ohne
Ueberschreiben publiziert und verwendet bei Kollision B-Marker. Zwei Teile
sind trotzdem keine atomare Gesamttransaktion: ein Fehler beim zweiten Teil
kann die erste Datei hinterlassen. Hardlink-Unterstuetzung ist Voraussetzung;
eine Kopie oder ein Umbenennen mit moeglichem Ueberschreiben ist kein Ersatz.
Cake hat noch keine nachgewiesene kooperative Abbruchabfrage waehrend seines
Builds. Keine Drucker-/Dateisystem-Hardwarepruefung.

Offline: wiederholte echte Cake-Aufrufe zusammen mit sieben Scale-/Twist-/
Mirror-Auftraegen durch Parser, persistente Queue, Neustart und echten Worker;
zwei Dateien je Cake und B bei Wiederholung. Eine erzwungene Kollision beim
Publizieren behaelt die fremde Datei bytegleich. Zwei alte Cake-Tests waren
bereits auf dem Baseline-Commit rot: Sie erwarteten das durch die neuere
Namenskonvention abgeloeste `_CUT-U` und das inzwischen durch explizite
Fehlermeldung ersetzte stille Abschneiden eines zu grossen Layerbereichs.
Die Erwartungen sind an den aktuellen Vertrag angepasst; der restliche Test
wird weiterhin ausgefuehrt. Weitere Queue-Familien, Transform-Syntax und der
projektweite Installations-/Release-Abgleich sind weiterhin offen.

### WIP: Cake-Abbruch und Mold-Queue
Cake prüft kooperativen Abbruch auch beim Geometriescan, Aufbau und vor der Veröffentlichung; Worker übergeben den Tick. Bereits veröffentlichte Teile eines mehrteiligen Ergebnisses bleiben bei späterem Abbruch/Fehler bestehen: die Ausgabe ist nicht transaktional. Mold-Aufträge aus `MOLD_CREATE` werden mit Dateirevision und Parametern dauerhaft aufgenommen und seriell verarbeitet; alte Nonces bleiben für ältere Aufrufer erhalten. Mold veröffentlicht ohne Überschreiben durch Hardlinks; bei Konflikten oder Fehlern nach dem ersten Teil können bereits veröffentlichte Teile bleiben. Hardlink-Unterstützung ist erforderlich. Offline wurden zwei unterschiedliche Mold-Snapshots nach Journal-Neustart mit realer Engine und Worker verarbeitet und registriert; Hardware und weitere Mold-Varianten sind nicht geprüft. Weitere Nonce-Familien und Recovery-Abgleich bleiben offen. Kein Release.

### WIP: Gruppenausgabe und konfiguriertes Bett
Cake baut beide Dateien zunächst privat fertig und veröffentlicht sie erst danach; Mold veröffentlicht seine vorbereiteten Teile ebenfalls als Gruppe. Ein abgefangener Fehler beim Linken rollt bereits erzeugte eigene Links bestmöglich zurück; vorhandene Dateien werden nicht überschrieben. Fehler beim zweiten Link und ein später Cake-Abbruch wurden mit echten Engines getestet, ebenso der Austausch eines Ziels vor dem Rollback. Das ist **keine atomare Mehrdatei-Transaktion**: Absturz/Stromausfall oder ein gleichzeitiger Austausch während des Rollbacks können einen unvollständigen Satz hinterlassen. Auch spätere Worker-Validierung kann vorhandene Ausgaben nicht garantiert zurücknehmen. Nach Abbruch/Fehler Ausgabeverzeichnis prüfen; Hardlinks bleiben Voraussetzung.

Bei den dauerhaften Scale-, Twist- und Cake-Jobs wurde außerdem eine falsche Übergabe an `_bed_limits` korrigiert: nun wird die tatsächliche `config/printer.cfg` (mit `r2_hardware.cfg`) gelesen, statt die Quelldatei als Konfiguration zu interpretieren und dadurch ungewollt auf Standardmaße zurückzufallen. Test mit nichtstandardmäßigen Bettwerten und den realen Queue-Callbacks. Keine physische Druckerprüfung oder Releasefreigabe.

### WIP: dauerhafte Toolchain-Aufträge
`TOOLCHAIN_APPLY` übergibt Dateirevision und entweder die unveränderliche LCD-Jobliste oder die Revision eines JSON-Presets an die bestätigte SQLite-Eingabe. Die Presetdatei wird beim Übernehmen validiert und ihr Inhalt danach im Auftrag gespeichert; eine Änderung vor dem Lesen erzeugt eine Fehlermeldung. Ausführung in privatem Arbeitsordner, vor Veröffentlichung Metadaten und Kollisionsschutz, finaler Name `-Chain` mit `B`-Folgen; niemals ein bestehendes Ziel überschreiben. Bei Neustart ausstehende Jobs wiederhergestellt; Source-Revision wird vor und nach Verarbeitung geprüft. Chain-Adapter verwenden nun auch für Cake den Abbruch-Tick; Bettkonfiguration wurde auch beim alten Nonce-Weg repariert. Bestehende Nonces bleiben kompatibel. Offline zwei verschiedene mehrstufige Aufträge nach Neustart mit echten Engines und Worker erfolgreich; Preset-Änderung und UI-Pfade geprüft.

Offen: Die historische Toolchain sperrt weiterhin mehrteilige Cake-/Mold-Einstellungen in linearen Ketten. Das widerspricht dem Nutzerziel uneingeschränkter verketteter Modifier und muss mit einer echten Verzweigungssemantik aufgehoben werden; nicht als fertig ausgeben. Ebenfalls stehen weitere Nonce-Familien, Abgleich und Drucker-/Hardwaretests aus. Die historische Suite `test_toolchain.py` enthält zwei bereits bestehende Fehler: Registry-Default außerhalb Minimum und ein veralteter Cake-Mehrfachausgabe-Test (Cake wurde inzwischen als Einzelteil erlaubt). Kein Release.

### WIP: Wiederherstellung und Kettenparameter
Nach einer Workspace-Wiederherstellung lag lokal erneut die ältere Basis mit uncommittierten Dateien vor. Vor dem Fast-Forward auf den bereits gepushten Branch wurden alle 58 vorgefundenen Dateien in `R2-RESET-FUNDSTAND-NICHT-INSTALLIEREN.zip` verifiziert gesichert und zusätzlich als Git-Stash erhalten. Die Sicherung ist ein Altstand, kein Installationspaket. Branch anschließend ohne Reset auf `4ea5a49` nachgezogen. Die Kettenadaption behält nun die gültige ScaleXY-Mittelposition 0 statt sie durch 50 zu ersetzen; nichtendliche Bettgrenzen werden als ungültig behandelt statt weitergegeben (bestehender Default-Fallback). 131 gezielte Tests und Konfigurations-/Schablonenprüfungen bestanden offline. Mehrteilige Werkzeugketten und die übrigen Arbeiten bleiben offen.

### WIP: mehrteilige Werkzeugketten
`TOOLCHAIN_APPLY` akzeptiert nun Cake BOTH, Mold BOTH sowie Mold-/Blank-Sektoren. Eine Mehrfachausgabe verzweigt die Kette: jeder folgende Schritt läuft separat auf jedem Ergebnis. Alle Zweige werden im privaten Arbeitsordner geprüft, erst danach einzeln kollisionsgeschützt als `-Chain1`, `-Chain2` usw. veröffentlicht; ein Fehler während der Erzeugung meldet keinen Erfolg und veröffentlicht keinen Teilsatz. Die alte lineare Adapter-API bleibt ausdrücklich einteilig; der aktive Queue-Weg und der alte Nonce-Weg routen Mehrfachaufträge auf den verzweigten Runner. Bestehende physikalische Engine-Prüfungen (z.B. Hinterschneidungen) bleiben bestehen. Die LCD-Jobliste/Preset-Validierung akzeptiert die Mehrfachmodi, ihre Ausgabe landet in Toolchain. Für bis zu zwölf neu erzeugte Dateien wird das gehaltene SD-Untermenü direkt aktualisiert; die drei Schnellzugriffe bleiben auf drei begrenzt. Größere Ergebnismengen und verlorene Moonraker-Meldungen sind auf spätere reguläre Indexierung angewiesen.

Offline getestet: echte Queue mit Cake BOTH → Twist (einschließlich Journal-Neustart) und Mold BOTH → Mirror; echte Blank-Mold-BOTH-Erzeugung, Sektorparameter/-ausgabemenge mit Engine-Mock, Fehler im zweiten Zweig ohne Veröffentlichung/Erfolgsmeldung und vier Ausgaben im SD-Meldepfad. Keine Hardware- oder realen Drucktests; vollständige Sektor-Geometrie in Ketten, lange/mehrfache Verzweigungen und Absturz während der Veröffentlichung bleiben offen. Mehrdateiveröffentlichung bleibt nicht absturz-atomar. Texture-Delta 0 als Aus-Sentinel im Kettenvertrag berichtigt, LCD-Displacement beginnt unverändert bei 0,5 mm.


### .47-Teilabgleich: Setup und Update (Dienstbenutzer)

`setup.sh`, `update.sh` und `r2_setup_lib.sh` wurden gegen den wiedergefundenen
.47-Stand und den heutigen Dienst-/Katalogcode verglichen. Neuere Änderungen
umfassen unter anderem SD-Guard-/Queue-Installation, sichere Restart-Antworten,
optionale Praxis-Einrichtung und Prüfungen der Shell-Erweiterung. Sie sind kein
Grund, ältere Skripte zurückzukopieren. Ein echter Widerspruch zur späteren
Dienstbenutzer-Regel wurde korrigiert: Eine geladene systemd-Unit ohne `User=`
läuft als root; Setup und Update meldeten bisher stattdessen den sudo-Aufrufer.
Sie fragen nun wie das Praxis-Setup `LoadState` ab. Die Katalog-CLI verweigert
Schlüsselspeicherung als root bewusst; solche Installationen brauchen einen
passenden nicht-root Dienstbenutzer. Falls die Unit nicht sichtbar ist, bleibt
der bisherige Fallback auf den Aufrufer nur eine Annahme. systemd-Umgebungs-
Overrides (z. B. abweichendes HOME/Katalogpfad) und reale Pi-Installation sind
nicht verifiziert. Andere historische Unterschiede und PDFs bleiben offen.

Offline-Tests führen nur den extrahierten Katalog-Setupblock mit Stub-Befehlen
aus: expliziter Dienstbenutzer, geladene root-Unit und nicht sichtbare Unit für
beide Skripte. Keine Installation, keine Credentials, keine Hardwareänderung.
