# Bricks 26.59 – Stützstarts und messbare Original-Fehlerstellen

**Entwicklungsstand, kein installierbares Update. Produktversion bleibt 26.54.
Kein vollständiger Originalsatz fertig; in diesem Schritt keine neue
Original-Inventarposition als druckbar nachgewiesen.**

Der Auftrag bleibt vollständiger direkter G-Code der Originalsets, mit ihren
unveränderten Teile-IDs, Farben und Mengen. Dieser Stand ist ausdrücklich kein
Ersatz dafür und kein Anlass, die bisher gesperrten Teile pauschal freizugeben.

## Tatsächliche Korrekturen

### Neue Stützstarts nach realen Bahnen, nicht allein nach neuer Fläche

Bisher galt jede neue Stütz-Beadfläche außerhalb der 45°-Hülle der vorherigen
Stützschicht als Start auf dem Modell. Das verwechselt bereits zulässige,
gerade Zwei-Anker-Brücken mit neuen, vom Modell abhängigen Stützstarts.

Jetzt zuerst unverändert **alle** Bahnen gegen vorherige Stützextrusion plus
reale Modellextrusion zwei Layer darunter prüfen. Danach dieselben Bahnen nur
gegen die vorherige Stützextrusion prüfen. Nur wenn diese zweite Prüfung
scheitert, wird eine echte Modellbasis benötigt und protokolliert. Die maximale
gültige Stützbrückenlänge wird separat im Layer festgehalten; auch ohne
Modellstart bleibt das bestehende PLA-Brücken-Kühlprofil mit `M106 S255` und
maximal 20 mm/s aktiv. Keine Basis
vor Layer 3, weiterhin genau eine leere Luftschicht. Die zusätzliche Prüfung
kann keine ungültige Bahn durch die erste Prüfung schleusen.

Gegenproben umfassen frische Beadfläche mit zwei gültigen Brückenankern, echten
Modellstart, fehlende/zu frühe Basis, Ein-Anker-Überhang, gekrümmte freie Bahn,
Brücke über 15 mm, Abbruch und integrierten Balkonplan. Die synthetischen
Testkörper sind keine Katalogersatzteile.

### Leere Vorgängerschicht ist kein Brückenanker

Die Gegenprobe fand einen unabhängigen Fehler: Shapely 2 liefert für den
Abstand einer leeren Fläche zu einem Punkt `NaN`. Der Vergleich
`NaN > Toleranz` ist falsch. Eine kurze gerade freie Bahn konnte dadurch ohne
jeden Anker die bisherige Distanzprüfung bestehen. Eine leere gepufferte
Unterlage wird jetzt explizit als fehlender Anker behandelt. Die tatsächliche
erste Bettschicht bleibt separat erlaubt. Keine zusätzlichen Modellflächen,
keine weitere Druckfreigabe durch diesen Sicherheitsfix.

## Konkrete Messwerte statt bloßer Detail-Fehlermeldung

Ablehnungen für zu schmale Komponenten, verloren gehende Offset-Topologie und
fehlende Quellkappen tragen jetzt `geometry_evidence`:

- betroffene Schnitthöhe und Koordinatensystem;
- Gesamtfläche, vollständige Komponentenanzahl;
- maximal acht Komponenten mit Fläche und XY-Grenzen;
- gegebenenfalls die tatsächlich verwendete Bahnbreite.

Bei einer Quellkappe wird nur die tatsächlich nicht abgedeckte Restfläche
zusammengefasst. Bei zu kleinen Details werden die im Offset vollständig
verschwindenden Komponenten gezeigt, nicht ein beliebiger Gesamtrahmen.
Bei Offset-Topologie wird der betroffene gesamte Quellschnitt angegeben.
Koordinaten gelten nach der jeweiligen starren Drucklagenausrichtung, vor der
Bettplatzierung. Alle ausgegebenen Messwerte müssen endlich sein. Keine
Mesh-/Bild-/Fremdtext-Dumps und keine aus Messwerten abgeleitete Reparatur.

Die Daten überleben sowohl die AUTO-Drucklagensuche als auch eine explizite
ORIGINAL-Ablehnung bis in den atomaren `pruefung.json`-Bericht, samt bisheriger
Quellhashbindung. Kein Teil-G-Code wird dadurch veröffentlicht.

## Nicht übernommene Versuche

Kleinere nominelle Bahnbreite, größere Stützköpfe, experimentelle Projektion
von Quellvertices an Kanten, zusätzliche umgekehrte Nahtflächen sowie starre
Schräglagen für ausgewählte Problemteile brachten keinen belastbaren neuen
Originalnachweis. Diese Versuche sind **nicht** Produktbestandteil.
Beispieldetails von 11476 und 47456 sind im untersuchten Schnitt tatsächlich
nur etwa 0,14935 bzw. 0,32986 mm dünn; das berechtigt bei 0,432 mm Bahnbreite
nicht zum stillen Löschen, Füllen oder Aufdicken.

Die erlaubten eindeutigen numerischen Quellnähte bleiben auf 0,01 mm begrenzt
und einzeln protokolliert. Keine beliebige Lochfüllung, Ersatzgeometrie,
Skalierung oder aufgehobene Abstandsprüfung.

## Verifikation und verbleibender Auftrag

- 14 Suiten (40 und 47–59), insgesamt **239 Tests bestanden**.
- 14 neue Regressionen zusätzlich unter Shapely 1.8.5.post1 bestanden;
  bestehende Suiten 53 (25 Tests) und 58 (14 Tests) dort ebenfalls bestanden.
- Zusätzlich 75 Tests der Suiten 38 und 41–43 (Originalquellen, Plan, FIFO,
  SD-/Streaming-Lifecycle) bestanden; Shellsyntax von Setup/Update bestanden.
- Vorherige 26.58-Quell-CI nachgeprüft: Run 47029893003 erfolgreich. Das ist
  ausdrücklich kein CI-Ergebnis für die neuen 26.59-Commits. Quell-CI für
  `610e228` (Run 47042232085) war beim Belegabschluss noch in Arbeit.
- Vollständiger erneuter Inventardurchlauf: siehe unten und die maschinellen
  Belege unter `docs-notes/verification-26.59-work/`.

Noch offen sind weiterhin die verbleibenden Original-Naht-/Flächenfälle,
druckbare Details, tragfähige Stützpfade und der erfolgreiche atomare
Komplettlauf aller drei Sets. Reale mechanische Passung, Stützentfernung,
Filament-/Farbqualität und Hardwareabnahme sind ebenfalls nicht nachgewiesen.
FIFO, Bestätigung, Abbruch, Lifecycle und kein automatischer Druckstart
bleiben unverändert. Kein Drucker kontaktiert; kein privater API-Schlüssel
verwendet oder im Paket enthalten.

## Ergebnis des endgültigen vollständigen Durchlaufs

| Originalset | Positionen | Exemplare | Noch gesperrte Positionen |
|---|---:|---:|---:|
| 40646-1 Narzissen | 16 | 216 | 8 |
| 40461-1 Tulpen | 19 | 111 | 12 |
| 40460-1 Rosen | 21 | 120 | 13 |

Alle **56 Positionen / 447 Exemplare** mit unveränderten IDs, Farben und Mengen
angefordert. Gegenüber 26.58 weder eine neu gesperrte noch eine neu zugelassene
Position. Alle drei Aufträge bleiben `BLOCKED`; keine Teil-G-Codes veröffentlicht.
**256 unterschiedliche geladene Quelldateien, null Hashabweichungen** gegenüber
den bisherigen gepinnten Originalbelegen. Die neuen Messbelege sind in insgesamt
21 abgelehnten Drucklagen vorhanden (12 Linienbreite, 6 Offset-Topologie,
3 Quellkappen); keine Behauptung, damit alle übrigen Fehler messbar gelöst zu haben.
Bestehende GEOS-Bufferwarnungen traten bei abgelehnten Kandidaten weiterhin auf;
diese Kandidaten wurden nicht nachträglich zu Erfolgen erklärt.

## Paket

`Bricks-26.59-ARBEITSSTAND.zip` ist ein kumulativer Quell-/Prüfstand seit der
26.54-Basis, kein Installationspaket. Keine Originalbibliotheken, Caches,
privaten Daten oder Druckdateien. Hashes/Quellcommit stehen in
`docs-notes/BRICKS-ARBEITSSTAND-26.59-PAKET.json`.
