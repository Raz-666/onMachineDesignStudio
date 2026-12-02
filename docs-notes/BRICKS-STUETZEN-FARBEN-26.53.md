# Bricks 26.53 – Modellstützen und manuelle Quellfarben im direkten G-Code

**U46-01 bleibt teilweise/offen. Dies ist keine Fertigmeldung für Bricks oder
vollständige Botanicals-Sätze.** Keine Ersatzteile, kein externer Slicer und
kein Modell-Export anstelle der verlangten Druckdateien. Allgemein ungeeignete
Originalquellen und Dekorationen werden weiterhin gesperrt. Die weiteren
Nutzeraufträge in `NUTZERAUFTRAEGE-26.46.md` bleiben verbindlich.

## Bedienung

Bricks > Online > Teileliste: Einstellungen vor **G-Code erzeugen 2x** wählen.
Änderungen am Stütz- oder Farbmodus machen eine vorherige Bestätigung ungültig.
Der globale FIFO-Auftrag friert die Einstellungen ein. Kein automatisches
Auswählen, Starten oder Folgeplattenstart; STOP bricht die Erzeugung ab.

- **Stützen: Aus** bleibt Standard. **Nur vom Bett** bleibt erhalten.
- **Auch auf Modell** erlaubt zusätzlich senkrechte Stützen über bereits
  extrudiertem Quellmaterial. Kein Tree-/Freiformsupport und kein Mesh-Repair.
- **Farbe: Aus** bleibt Standard und lehnt dekorierte Teile ab, statt sie
  einfarbig zu ersetzen. **Manuell wechseln** separiert unterstützte feste
  LDraw-Flächenfarben und PLANAR-PNGs in echte Extrusionsbahnen.
- Beide neuen Profile sind ausdrücklich auf PLA begrenzt. Kein geratenes
  Multimaterial-/Werkzeugprofil. Support benötigt tatsächliche Schichten bis
  0,24 mm; vorhandene übrige Düsen-/Schicht-/Druckraumgrenzen gelten weiter.

## Stützgeometrie

- Dichte, abtrennbare senkrechte Stützen vom Bett oder vom Modell. Beginn auf
  dem Modell braucht **tatsächlich extrudierte Wand-/Füllbahnen**, nicht bloß
  eine ideale Flächenmaske als Untergrund.
- Genau eine tatsächlich freie Schicht zwischen Modell und Stützanfang sowie
  zwischen Stützkopf und abgestütztem Teil. Die Schicht wird nicht mit einer
  bloßen Z-Gap-Angabe ersetzt. Quellen können dazwischen leere Schichten haben;
  ohne aktivierte, nachgewiesene Stützung bleiben schwebende Teile gesperrt.
- XY-Abstand mindestens Linienbreite oder 0,4 mm, auch gegen benachbarte
  Quellschichten geprüft. Gemeinsame Bewegungs-/Flächen-/Arbeitsbudgets und STOP.
- Jede Stützkomponente benötigt in ihrer Schichtebene Verbindung zur äußeren
  Luft, nach Aufweitung der Modellhindernisse um den Sicherheitsabstand.
  Eingeschlossene Hohlräume werden abgelehnt. **Dieser 2-D-Zugang beweist keine
  reale Entnehmbarkeit, Festigkeit oder schadlose Trennung.**
- Stützen und abgestützte Bahnen höchstens 20 mm/s, Lüfter an den modellseitigen
  Stützanfängen und oberen Trennstellen. Bettkontakte erhalten Kontaktbrim.
  Keine Quellfläche ergänzt, geschlossen, skaliert oder durch Stützen ersetzt.
- Manifest enthält obere/untere Interface-Schichten und tatsächliche Basis-
  Herkunft; `physical_removal_verified=false` bleibt ausdrücklich erhalten.

## Was die Farbseparation tatsächlich leistet

- Exakte **Quell-RGB-Palette**, höchstens acht Farben einschließlich angeforderter
  Grundfarbe. Keine automatische Zuordnung zu ähnlich aussehendem Filament,
  Werkzeug, AMS/MMU oder einem anderen Material. RB-Farb-ID und Quell-RGB sind
  verschiedenartige Angaben; du musst geeignete reale Filamente selbst wählen.
- Farben werden auf eine Oberflächenhaut projiziert und entlang vorhandener
  Wand-/Füllbahnen mit höchstens halber Linienbreite Abstand abgetastet.
  Beispiel 0,4-mm-Düse: Linienbreite 0,432 mm, Abtastabstand 0,216 mm.
  **Nicht pixelgenau und kein volumetrischer oder vollständiger Dekorbeweis.**
- Bahnen werden tatsächlich aufgetrennt und mit der passenden geladenen Farbe
  extrudiert; Geometrie, Lochkonturen und Soll-Extrusionsvolumen bleiben erhalten.
  Gleichfarbige Abschnitte werden nur innerhalb derselben Schicht/Bahnart
  gesammelt; Wände bleiben vor Kernfüllung, Support zuerst. Keine neue Form.
- Jede dekorierte Quellfläche braucht einen nachgewiesenen Farbkontakt;
  unvertretene Farben, zu kleine/unerreichte Flächen, mehrdeutige Projektionen,
  unaufgelöste Paletten, transparente feste Farben oder transparente Grundfarbe
  werden nicht still verworfen. Bestehende TEXMAP-Prüfungen gelten weiter.
- Alpha-PNGs nur über belegtem opakem Grund-RGB, inklusive Quell-/Ableitungshash.
  Bei gleicher PNG-Quelle auf unterschiedlichen Grundfarben darf die abgeleitete
  Bilddatei unterschiedlich sein; die Original-Quellrevision bleibt trotzdem
  über Chargen/Farben gebunden. Original-PNG-Änderung bleibt ein Fehler.
- Budget: 250000 Farbabtastungen, 100000 Indexzellen und maximal 128 tatsächliche
  manuelle Wechsel pro Platte, zusätzlich zu allen bestehenden Auftragsbudgets.
  Nicht passende Originale ergeben einen Prüfbericht und **keinen** scheinbar
  fertigen monochromen oder unvollständigen Teilsatz.

## Manuelles Laden während eines bewusst gestarteten Drucks

Vor dem Start die in `DRUCKPLAN.md` angegebene Original-Grundfarbe laden.
Der Plan und das Manifest nennen weitere Wechsel mit Platte, Objekt, Schicht
und sicherem Farbcode. Die Freigabe liest die ausgegebenen Wechsel unabhängig
zurück und gleicht sie mit dem Plan und tatsächlicher Folgeextrusion ab.

`_BRICKS_COLOR_CHANGE` darf nur im aktiven SD-Druck laufen. Es benutzt die
vorhandene normale **PAUSE** einschließlich des vorhandenen Park-/Rückkehrwegs.
Ein nachgeschalteter Helfer prüft die tatsächlich ausgeführte Pause. **Kein
M600, automatisches Entladen oder automatisches Purgen.** Am bestehenden
Parkpunkt neues Filament manuell laden und sauber primen, Austritt entfernen;
erst danach bewusst **RESUME**. Nach dem manuellen Priming wird der alte
Park-Retract nicht nochmals nachgefüllt. Normales RESUME/CANCEL bleibt erhalten.
Die Implementation ändert kein Drucker-Bewegungsprofil und erteilt kein Test-Go.

## Verifikation und weiter offene Implementierung

`tools/test_release53_bricks_printing.py`: synthetische, ausdrücklich als solche
bezeichnete Geometrie-/PNG-Orakel für tatsächliche Extrusionen, zwei Kopien,
beide Luftinterfaces, echte Basismaterialprüfung, eingeschlossene Hohlräume,
Abstände/Budgets/STOP, Quellimmutabilität, reale Farborte im G-Code,
Volumenerhaltung, Alpha-Untergrund, Paletten-/Wechselplan-Manipulation und
Makrorendering mit normalem PAUSE/RESUME. Keine Druckerkommunikation.

Aktuelle Nachweise und Originalbefunde: `verification-26.53/RELEASE.md`.
Noch offen sind allgemeine sichere Druckbarkeit vorhandener Originalquellen,
weitergehende Stützgeometrien und die vollständige originalgetreue Abnahme
aller geforderten Botanicals-Teilelisten einschließlich Dekoration/Mengen.
Diese Lücken sind **Implementierungsarbeit**, nicht bloß physische Abnahme.
Physische Passung, Stütztrennung und Farbqualität bleiben zusätzlich ungeprüft;
keine reale Bewegung ohne separate Freigabe und aktuelle Konfiguration/Logs.
