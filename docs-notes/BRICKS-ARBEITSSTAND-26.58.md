# Bricks 26.58 – 74 weitere Originalexemplare als G-Code, Gesamtauftrag offen

**Entwicklungsstand, kein installierbares Update. Produktversion bleibt 26.54.**
Vollständige originale Botanicals-Sätze direkt als G-Code bleiben der Auftrag.
Die folgenden Implementierungsfortschritte sind kein Ersatz für diesen Abschluss.

## Tatsächlich korrigierte Ursachen

### Stützenzugang und unveränderte Druckabstände

Der MODEL-Planer konnte einen von unten offenen Hohlraum bisher nur als
seitlich eingeschlossene Stütze behandeln. Er kann jetzt zusätzlich einen
**geraden Abzugsweg nach unten für die gesamte tatsächlich extrudierte Stütze**
nachweisen. Nicht nur ein Punkt, nicht nur der Düsenquerschnitt und nicht nur
eine ausgesuchte Schicht: Jede reale Stütz-Beadfläche muss zu sämtlichen
Quell-Beadflächen ihrer eigenen und aller tieferen Schichten mindestens
0,1 mm freien geometrischen Abstand haben. Ein Boden unter der Stütze sperrt
den Weg weiterhin, auch wenn die aktuelle Schicht frei ist. Ein Deckel darüber
allein versperrt dagegen keinen Weg nach unten.

Die Prüfung setzt voraus, dass das Bauteil vom Druckbett gelöst und ein
verbindender Brim getrennt ist. Das ist eine Entnahmeannahme, keine Bewegung
des Druckers und keine physische Abnahme. Ein Hinweis steht im erzeugten
G-Code, die Bedingungen unter `support.downward_removal` im Manifest.
`physical_removal_verified=false` bleibt ausdrücklich erhalten.

**Der Druckabstand wird nicht auf 0,1 mm verkleinert:** XY-Druckspalt weiterhin
maximal aus Bahnbreite und bisherigem Profilabstand (hier 0,432 mm), obere und
untere Luftschicht, reale Auflage, Quell-/Stützbahnen, Brim und Bahnbudgets werden
unverändert geprüft. Der kleinere Wert betrifft nur den nachträglichen
Entnahmekorridor. Seitlich zugängliche bestehende Pläne brauchen diese neue
Alternative nicht. Sobald ein eingeschlossener Bereich die Alternative
benötigt, muss die gesamte gedruckte Stütze den Abzugsnachweis bestehen;
kein stilles Löschen unzugänglicher Stützfragmente.

Zweite Ursache: Die freie Druckfläche wurde aus `buffer(union(Schichten))`
konstruiert, später aber gegen die separat gepufferten einzelnen Schichten
geprüft. Bei Miter-Ecken und überlappenden Facetten sind diese Operationen nicht
gleichwertig. Konstruktion jetzt als Union derselben separat gepufferten
Schichtflächen, gegen die anschließend geprüft wird. Kein Abschwächen der
anschließenden Bead-Abstandsprüfung.

`r2_bricks_removal.py` hält die Hindernisschichten getrennt und prüft mit
vorbereiteten Geometrien; keine immer weiter anwachsende Union fast gleicher
Ringe. Layer- und Paarprüfbudgets sowie Abbruchpunkte. Ein einfacherer
Hüllflächenpfad darf nur verwendet werden, wenn die Hülle vorher **alle realen
Quell-Beads vollständig abdeckt**. Keine angenommenen Materialflächen anstelle
von nachgewiesenen Extrusionen.

### Stabile Abtastung genau auf einem Quellereignis

Die unabhängige G-Code-Rückprüfung fand zunächst einen weiteren echten Fehler:
`lo + (n+0,5)*h` lag durch Fließkomma-Auslöschung bei einer nominellen Ebene
0,1 mm knapp darunter. Dadurch wurde an einer inneren Quellstufe die Geometrie
der falschen Ereignisseite gewählt. Dieser erste G-Code-Lauf ist **nicht
bestanden**, lokal als `NICHT-DRUCKEN-QUELLPRUEFUNG-FEHLGESCHLAGEN` markiert und
nicht als Erfolg ausgeliefert.

`r2_bricks_sampling.py` stabilisiert jetzt ausschließlich arithmetische
Gleichstände innerhalb 0,000000001 mm an echten Quell-Vertexhöhen: konsistent
die obere Seite der bereits halb-offen definierten Dreiecksschnitte wählen.
Andere Schnittebenen bleiben unverändert; keine Quellreparatur, keine Änderung
der Schichthöhe oder Skalierung. Nominelle und tatsächlich verwendete Ebene
je betroffenem Quelllayer im Manifest unter
`source_seams.layer_sample_adjustments` (`source_layer` zählt vor einer ggf.
zusätzlichen Bettgründung). Farbprojektion und horizontale Farbzeugen verwenden
dieselbe tatsächliche Abtastebene statt einer erneut anders gerundeten Formel.

## Tatsächlich erzeugt und gegen rohe Originaldreiecke rückgelesen

| Originalinventar / neue Position | Menge / Rebrickable-Farbe |
|---|---|
| 40646-1: Achsenverbinder 59443 | 60 × 2 (Grün) |
| 40461-1: Achsenverbinder 59443 | 9 × 27 (Lime) |
| 40461-1: Platte 87580 | 3 × 191 |
| 40460-1: Platte 87580 | 2 × 0 (Schwarz) |

**Alle 74 Exemplare dieser vier Positionen mit den echten Mengen/Farben** als
G-Code erzeugt. Sie waren in 26.57 gesperrt. Rückprüfung aus den tatsächlichen
Druckdateien gegen unveränderte Originaldreiecksschnitte mit eigener gerichteter
Winding-Auswertung oder höchstens 0,002 mm Abstand zur Originalschnittkante:

- 60 grüne Achsenverbinder: 393960 Quellsegmente, 1667040 Stützsegmente;
- weitere 14 Exemplare: 68134 Quellsegmente, 264036 Stützsegmente;
- 74 Quellobjekte, Mengen-/Farbzählung exakt; **0 geprüfte Quellmittelpunkte
  außerhalb** der Originalschnitt-Toleranz.

Das ist keine unabhängige vollständige Slicerimplementierung, keine lückenlose
Volumen-/Beadprüfung des gesamten G-Codes und keine physische Druck-, Festigkeits-
oder Passungsabnahme. Ausgeführte Rückleseskripte, Manifeste, Quellhashes und
Dateihashes in `verification-26.58-work/`. Große Entwicklungs-G-Codes bleiben
im ausgeschlossenen `releases/actual58/`; sie sind kein fertiges Set und kein
Drucker-Test-Go. Kein automatischer Druckstart.

## Vollständige Listen erneut geprüft

| Satz | Positionen / angeforderte Teile | gesperrt 26.57 → 26.58 |
|---|---:|---:|
| 40646-1 Narzissen | 16 / 216 | 9 → 8 |
| 40461-1 Tulpen | 19 / 111 | 14 → 12 |
| 40460-1 Rosen | 21 / 120 | 14 → 13 |

Alle 56 Positionen / 447 Exemplare angefordert, keine neue gesperrte Position.
Vier zuvor gesperrte Positionen zusätzlich bahnfähig. **Kein vollständiger Satz
ist fertig.** Weiterhin atomar keine Veröffentlichung eines Teilsatzes als
ganzen Satz. Offene Geometrie-/Detail-/Stützfälle sind Implementierungsarbeit,
nicht nur Hardwaretests oder pauschal schlechte Quelldaten. Übrige U46-Aufträge
bleiben offen. Kein Fremdslicer-/OBJ-/3MF-Ersatz und keine Ersatzformen.

## Tests, Quellen und Sicherung

13 gezielte Suiten (40, 47–58) mit Exit 0; darunter 14 neue Tests. Neue Suite
und 25 Modellstütz-/Farbtests zusätzlich mit Shapely 1.8 bestanden. Geschlossene
Boden-/Deckelhöhlen, fehlende reale Quellauflage, fehlende Kappen, Farb-/Mengen-
fehler und Arbeitsbudgets bleiben Negativfälle. Neue Suite im CI eingebunden.
Keine Zugangsdaten verwendet, gespeichert oder paketiert. Keine Drucker-
konfiguration, Kalibrierung, Heiz-/Bewegungsparameter geändert.

Nach erneut veraltetem Sandbox-Checkout wurden die alten Änderungen zuerst
gesichert, dann die flache Git-Historie vertieft und tatsächlich auf 41eb10d
vorgespult, ohne Reset/Force-Push/Branchwechsel oder alten Stash-Pop. Der alte
Patch und die abweichenden ungetrackten Dateien sind bytegleich zu bereits
versionierten Sicherungen; Nachweis `recovery-26.58/`. Originalcache neu aus
den gepinnten GitHub-Revisionen hergestellt: 256 bekannte Quellhashes geprüft,
0 Abweichungen. Official `7445329b39b9f28d23e0b4ee8121e9faddddc8fb`, drei
Unofficial-1941-Dateien aus Spiegel `6f7e653882f19734f988c77032491021ed7a4e9a`.
Keine kanonische Bytegleichheit der Unofficial-Dateien behauptet.

Inventare aus den bereits versionierten vollständigen 26.57-Belegen exakt
wiedergegeben, keine neue Live-API-Abnahme oder veränderte Mengenannahme.
Aktuell erneut geladene Quellen gegen die vorherigen Einzelhashes geprüft.
