# Bricks 26.61 – zehn weitere Originalexemplare als G-Code rückgeprüft

**Entwicklungsstand, kein installierbares Update. Produktversion bleibt 26.54.
Vollständige Originalsets weiterhin nicht fertig.** Original-IDs, Mengen und
Farben bleiben erhalten; keine Ersatzgeometrie und keine pauschale Freigabe.

## Tatsächlicher zusätzlicher Original-G-Code

- **40646-1 Narzissen: 1941 × 8, Farbe 71 (Hellgrau).**
- **40460-1 Rosen: 4733 × 2, Farbe 27 (Lime).**

Die zwei Positionen wurden mit allen zehn tatsächlichen Exemplaren als G-Code
erzeugt. Unabhängige Rückprüfung der emittierten Quellsegment-Mittelpunkte mit
inverser Manifest-Transformation gegen **rohe ursprüngliche Dreieckschnitte**:

- **47.568 Quellsegmente** und 39.270 gezählte Stützsegmente;
- **null getestete Quellmittelpunkte außerhalb** positiven Roh-Windings bzw.
  0,002 mm Abstand zu einer ursprünglichen Quellkante;
- Original-ID-/Farb-/Mengenkontrolle und tatsächliche G-Code-Hashes im Beleg;
- keine Produktions-Schnittflächen oder Nahtreparaturen im Rückprüfer.

Das ist kein lückenloser Volumen-, Festigkeits-, Entnahme- oder Hardwarebeweis.
Der tatsächliche Entwicklungs-Teilauftrag liegt ausschließlich unter dem
ignorierten `releases/actual61/`. Kein unvollständiger Originalsatz wird als
fertiger Komplettdruck veröffentlicht. Keine Druckdateien im Entwicklungs-ZIP.

## Behobene Ursache: bereits gedruckte Wände als reale Füllanker

Die emittierte Reihenfolge war bereits **Wände, danach Füllung**. Der Prüfer
verlangte für Füllbahnen aber ausschließlich Anker aus der Vorgängerschicht
oder einem Stützkopf. Das lehnt echte, schon gedruckte Wandanker derselben
Schicht ab. Außerdem endeten manche Fülllinien noch im Füllkern vor der Wand.

Jetzt bleibt die Prüfung strikt in realer, nicht zirkulärer Reihenfolge:

1. Wände müssen weiterhin allein gegen vorherige Quelle / echte Stützköpfe
   bestehen. Die spätere Füllung darf sie niemals unterstützen.
2. Nur die tatsächliche Beadfläche dieser bereits gedruckten Wände darf danach
   Füllanker liefern, **ohne 45°-/Schichthöhen-Erweiterung** dieser Wandfläche.
3. Die bisherige Füllung und die acht Richtungen aus 26.60 bleiben erste Wahl.
4. Scheitern sie, dürfen ausschließlich bisher ankerlose Enden gerader
   Fülllinien zu ihrer eigenen inset-Quellwand verlängert werden. Schon
   vorhandene Anker bleiben unverändert. Höchstens zwei Bahnbreiten pro Ende.
5. Eindeutige zusammenhängende Quellkomponente, kein Loch-/Luftverbinder,
   kein gelöschter ursprünglicher Pfadteil, keine Bogenvereinfachung. Selbst
   der vollständige Rundkappen-Beadsweep muss in der bestehenden Quellkontur
   innerhalb der bisherigen numerischen Toleranz bleiben.
6. Die gesamte Füllung erneut auf zwei reale Anker, gerade freie Spannen und
   maximal 15 mm Brücke prüfen; Kühl-/Brückenprofil und Bahnbudget erhalten.

Es werden keine Quellflächen, Konturen oder Originalvertices verschoben.
Die Endverlängerung ist ein **Extrusionsweg innerhalb bestehenden Materials**,
keine neue 0,7-mm-Nahtkorrektur. Die erlaubten numerischen Originalnähte bleiben
unverändert auf 0,01 mm begrenzt und einzeln protokolliert.

Konkrete Protokolle unter `support.source_hatch_changes`:

- 1941, Z_NEG: Layer 13 und 24; vier bzw. sechs Enden verlängert,
  maximal ca. 0,45648 / 0,73440 mm bei 0,864 mm festem Limit;
- 4733, ORIGINAL: Layer 37; vier Enden, maximal 0,3672 mm;
- gleiche Anzahl Füllpfade vor/nach jedem dieser Endanschlüsse;
- `already_printed_wall_anchors=true` dokumentiert die reale Ankerquelle.

## Keine erfundenen Stützköpfe oder alten Basisnachweise

Bei 1941 war nach gültiger endgültiger Wand-/Füllprüfung außerdem eine alte
Stützanforderung übrig geblieben. Ein leerer Kopf wurde noch verlangt, obwohl
in der bestandenen Prüfung nur reale vorherige Quelle / bereits gedruckte
Wände als Anker verwendet worden waren. `on_support` behauptet jetzt nur dann
Kopfkontakt, wenn tatsächlich Kopfextrusion vorhanden ist. Die vorausgehende
vollständige Bahnprüfung darf dabei keinesfalls entfallen. Freie Wände über
leerem Grund bleiben gesperrt; sie können sich nicht durch spätere Füllung
selbst tragen. `support.used` beruht auf tatsächlichen Stützbewegungen.

Alle nach einer Fülländerung betroffenen Quell-Beads werden aktualisiert.
Sämtliche Modellstützstarts und gegebenenfalls der Gesamt-Abzug werden gegen
diese endgültigen realen Beads erneut geprüft. Keine Auflagenbehauptung aus
einer ersetzten Füllung. Bestehende XY-/Z-Abstände, Luftschichten, Entnahme-,
Bauraum-, Abbruch- und Arbeitsgrenzen bleiben unverändert.

## Tests und offener Auftrag

- **16 Suiten (40 und 47–61), insgesamt 265 Tests bestanden.**
- 14 neue Gegenproben: vollständiger Beadsweep, keine Lochverbinder, Erhalt
  aller alten Pfadanteile/Richtungen, feste Endgrenze, Anker ohne Höhenpuffer,
  15-mm-/Kurvengrenzen, keine gegenseitige Scheinunterstützung, kein erfundener
  Kopf nach tatsächlicher Endprüfung, reale Emitter-Reihenfolge und Abbruch.
- Suiten 53/58/59/60/61 zusätzlich mit Shapely 1.8.5.post1 bestanden.
- Vorherige 26.60-Quell-CI (Run 47047566627) erfolgreich nachgeprüft. Daraus
  folgt kein CI-Erfolg für den neuen 26.61-Code.

Die synthetischen Tests sind ausdrücklich keine Katalogersatzteile.
27262-Stützbahnen, weitere Original-Naht-/Flächenfälle und druckbare Details
bleiben offen, ebenso erfolgreiche vollständige Sets und physische Abnahme.
FIFO, bewusste Bestätigung, Cancel/Lifecycle und kein automatischer Druckstart
bleiben erhalten. Kein Drucker kontaktiert, kein privater API-Schlüssel benutzt
oder paketiert.

## Endgültiger vollständiger Inventardurchlauf

| Originalset | Positionen | Exemplare | Gesperrt vorher | Gesperrt jetzt |
|---|---:|---:|---:|---:|
| 40646-1 Narzissen | 16 | 216 | 8 | **7** |
| 40461-1 Tulpen | 19 | 111 | 12 | 12 |
| 40460-1 Rosen | 21 | 120 | 12 | **11** |

Alle **56 Positionen / 447 Exemplare** erneut mit eingefrorenen Original-IDs,
Mengen und Farben angefordert. Zwei zusätzliche Positionen mit insgesamt zehn
Exemplaren zugelassen, **keine neu gesperrten Positionen**. Alle **256 geladenen
Original-Dateihashes** stimmen mit 26.60 überein. Alle drei Gesamtaufträge bleiben
`BLOCKED`, ohne veröffentlichte Teil-G-Codes. GEOS-Bufferwarnungen traten bei
abgelehnten Kandidaten weiter auf; daraus wurde keine Druckfreigabe gemacht.

Der neue Code ist unter `0f93365` gesichert und gepusht. Seine CI
(Run 47055464572) war beim Belegabschluss noch in Arbeit; die 265 angegebenen
Tests sind die erfolgreichen lokalen Läufe.

## Belege und Paket

`docs-notes/verification-26.61-work/` enthält die Original- und Komplettlaufbelege.
`Bricks-26.61-ARBEITSSTAND.zip` ist ein kumulativer Quell-/Prüfstand seit 26.54,
**kein Installer**. Keine Originalbibliotheken, Caches, privaten Daten oder
Druckdateien. Paketgröße, SHA256 und Quellcommit stehen unter
`docs-notes/BRICKS-ARBEITSSTAND-26.61-PAKET.json`.
