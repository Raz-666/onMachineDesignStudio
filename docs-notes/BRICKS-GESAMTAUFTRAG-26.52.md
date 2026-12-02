# Bricks-Gesamtauftrag: vollständige Listen, keine pauschale Fertigmeldung

## Was sich im Druckpfad geändert hat

Die aktive Originalteileliste wird jetzt vollständig verarbeitet, statt schon
bei mehr als 32 Exemplaren zu scheitern. **32 ist nur noch eine interne
Chargengrenze**, nicht die Grenze des gewählten Satzes. Es bleibt derselbe
`CATALOG_GCODE`-Auftrag mit Original-ID, Menge, Farbe, Lage/Stützprofil,
realen Druckergrenzen, globaler FIFO, LCD-Zweifachbestätigung und STOP.

Jede Teileposition wird in begrenzten Chargen abgearbeitet; höchstens 32
Teiltypen und 32 Exemplare je Charge. Reicht das Bewegungsbudget für die Menge nicht,
wird die Charge verkleinert, niemals das Teil vereinfacht oder weggelassen.
Das unveränderte 350.000-Segmentbudget gilt für jede interne Charge; ein
Einzelteil muss weiterhin innerhalb dieses Budgets planbar sein. Pro Platte
höchstens 32 Instanzen, keine Vermischung von Farb-IDs. Unterschiedliche
Teilepositionen gleicher Farbe und passenden Schichtrasters teilen sich innerhalb
einer Charge weiterhin eine Platte; kein globales Packoptimum über alle Chargen.

Alle Chargen bleiben in einem versteckten Arbeitsordner. Erst wenn **jede**
Teileposition druckbar ist, erscheinen sämtliche G-Code-Platten gemeinsam
in genau einem neuen `Bricks/OriginalGcode-Vnnnn/`. Vor Freigabe:

1. Jede Chargendatei gegen ihren SHA prüfen.
2. G-Code unabhängig zeilenweise lesen: tatsächliche definierte Objekte,
   Extrusion innerhalb der erwarteten Objekte und genau ein Start/Ende.
3. Teil/Farbe/Position/Kopiennummer exakt als Multimenge mit der angeforderten
   Liste vergleichen. Gleiche Gesamtzahl mit falschen Teilen genügt nicht.
4. Ursprüngliche Quellen je Teil über Chargen/Farben konstant halten; bei
   geändertem Quellnachweis keine gemischte Revision freigeben.
5. Eindeutige Versions-/Plattennamen unter Sperre reservieren; Datei- und
   Verzeichnissynchronisierung vor atomarem Rename, Elternverzeichnis danach.

Das Manifest enthält `complete_parts_list=true` **nur für die konkret erzeugte
Liste**. Das bedeutet NICHT: alle Katalogteile unterstützt, montierter
Originalsatz, vollständige Botanicals-Abnahme oder mechanische Passung.
`assembled_set=false` und `physical_fit_verified=false` bleiben ausdrücklich.

## Mengen, Herkunft und tatsächlicher Farbplan

Neben den G-Codes entstehen im gleichen Ordner:

- `manifest.json`: jede Originalposition mit Gesamtmenge, Quellen, Slice/Lage,
  Quellenhash, tatsächlicher Plattenzuordnung und eindeutigen Kopiennummern;
- `BOM.csv`: angefordert/erzeugt pro Position, Teil-ID, Farb-ID, Quellbeleg und
  erhaltene Satzbeiträge (`contributions`);
- `DRUCKPLAN.md`: konkrete Reihenfolge/Dateinamen und vor jeder Platte zu
  ladende Original-Farb-ID. Beide Begleitdokumente sind im Manifest gehasht.

Eine Farbe pro Platte ist ein tatsächlicher Filamentladeplan, **keine**
Filamentseparation mehrfarbig dekorierter Teile. Keine erfundene RGB-zu-Tool-
Zuordnung, kein automatischer Plattenwechsel, kein M23/M24 oder Druckstart
beim Erzeugen. Der bewusste spätere Start nutzt unverändert PRINT_START,
Mesh, Virtual-SD, Pause/Weiter, Z, Fan, Cancel und Cleanup.

## Wenn ein Teil blockiert

Nicht mehr beim ersten Fehler aufhören und den Rest ungeprüft lassen:
Quell-/Druckbarkeitsfehler werden für jede weitere Teileposition gesammelt.
Die vollständige G-Code-Teilausgabe wird verworfen. Alte veröffentlichte
Aufträge und die editierbare Teileliste bleiben erhalten.

Ein gesonderter Bericht erscheint unter
`Bricks/Pruefberichte/Pruefung-Vnnnn/{PRUEFUNG.md,pruefung.json}`.
Er enthält den eingefrorenen Auftrag, jede gesperrte ID/Farbe/Menge und den
konkreten Fehler. LCD-Status `Gesperrt: n`; keine Quellfehlermeldung wird als
ungeprüfter G-Code an Klipper weitergereicht. Die Berichtdateien lassen sich
über den normalen Dateizugriff lesen. Es wird kein scheinbar fertiger Teilsatz
angeboten. **STOP ist kein Fehlerbericht:** Abbruch entfernt die versteckten
Arbeitsdateien, ohne einen neuen erfolgreichen Druckauftrag zu veröffentlichen.

Globale Speicher-/Platten-/Dateisystemfehler stoppen den Gesamtauftrag sofort,
nicht erst nach weiterer teurer Quellprüfung. Sicherheitsgrenzen:
100.000 Exemplare wie die Teileliste, höchstens 4.096 Teilepositionen/Platten,
4 GiB G-Code und mindestens 256 MiB freier Restplatz vor jeder Charge. Diese
Grenzen sind keine Aussage über den RAM-Verbrauch aller denkbaren Katalogdaten;
Quellnachweise/Metadaten wachsen weiterhin mit der Zahl der Teilepositionen.

## Überschneidende Quellflächen statt erfundener Löcher

Geschlossene, orientierte LDraw-Quellprimitives können sich berühren,
überschneiden oder ineinander liegen. Der bisherige reine XOR-Ansatz würde
bei zwei gleichorientierten verschachtelten Festkörpern ein Loch erfinden.
Jetzt wird in solchen Fällen ausschließlich vorhandenes Schnittkantenwerk
geknotet und mit positiver Windungszahl vereinigt. Offene Pfade,
Orientierungswidersprüche, negative Materialbereiche oder fehlende Kappen
werden NICHT geschlossen/repariert. Keine Voxelnäherung, Skalierung oder
Ersatzform. Eigene Kanten-/Windungsarbeitsbudgets und Cancel-Punkte.

## Abnahme des Nutzerauftrags: ehrlich getrennt

Offline umgesetzt: vollständige Listenverarbeitung, begrenzte Chargen,
atomare Gesamtausgabe, konkrete Mengen-/Farb-/Quellnachweise, Byteprüfung der
Objektmengen, Fehlerbericht über alle Teilepositionen und bestehende Queue/
Bedienung. Geprüfte Testinventare sind ausdrücklich generierte Testdaten;
sie werden nie als echte Botanicals-Sätze oder Originalquellen ausgegeben.
Echte Original-Mischlisten und reale Quellfehler: `verification-26.52/`.

**Bricks ist damit noch NICHT insgesamt komplett fertig.** Implementierungs-
reste sind allgemeine Geometrie-/Supportbehandlung jenseits des begrenzten
Slice-/Bettstützprofils, echte Dekor-/TEXMAP-Filamentseparation und der
End-to-End-Nachweis sämtlicher gewünschter originalgetreuer Botanicals-Sätze.
Das sind nicht bloß Hardwarefreigaben. Hinzu kommen die separat nötigen realen
Haftungs-, Ablöse- und Klemmmaßprüfungen. U46-01 bleibt deshalb offen/teilweise;
keine Anforderungen gestrichen und kein künstlich enger Fertigbegriff.
