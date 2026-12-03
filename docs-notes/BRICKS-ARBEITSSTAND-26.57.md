# Bricks 26.57 – weitere Originalgeometrie tatsächlich bahnfähig, nicht fertig

**Kein vollständiger Botanicals-Abschluss, kein installierbares Update.**
Produktversion bleibt 26.54. Nutzerauftrag weiterhin: vollständige originale
Teilelisten direkt als G-Code, nicht bloß Export, Teilsatz oder Sperrbericht.

## Konkreter Implementierungsfehler behoben

Die Ereignisflächenprüfung konnte numerisch unterschiedliche LDraw-Primitive
nicht zuordnen, wenn eine lange Quellkante mehreren kürzeren gegenüberstand.
Bei 3941 bestand eine weitere Originalkante bereits aus zwei belegten Flächen,
während der offene Rand eines angesetzten Primitivs dieselbe Kante traf. Nur
auf ganze offene Kantenpaare zu prüfen war dafür unzureichend.

`r2_bricks_edge_strips.py` ermittelt jetzt **gegenseitig eindeutige überdeckte
Abschnitte tatsächlicher Quellkanten**. Mindestens ein Rand muss offen sein;
zwei offene Ränder müssen gegenläufig sein. Bereits belegte Kanten sind nur
als vorhandene Gegenkante zulässig. Kein pauschales Verbinden geschlossener
Nachbarkörper. Beide Enden jeder affinen Zuordnung liegen höchstens 0,01 mm
auseinander, damit gilt diese Grenze auf dem gesamten schmalen Streifen.
Konkurrierende Abschnittszuordnungen werden nicht geraten. Die Dreiecke dieses
Streifens sind erklärte Nahtkorrekturevidenz, keine als Original ausgegebenen
Flächen. Alle Quelldreiecke und ihre Farbzuordnung bleiben dabei unverändert.
Die Streifen werden nur für die Kappenprüfung benutzt, nicht als Ersatz für
fehlende druckbare Schichtschnitte, Details oder Stützen.

`r2_bricks_vertex_seams.py` behandelt zusätzlich eine enge T-Anschlussform:
Ein offener, koplanarer Randeckpunkt ragt numerisch auf die falsche Seite einer
vorhandenen Kante, seine beiden Randnachbarn liegen auf der anderen Seite.
Nur bei eindeutigem Gegenstück im Kanteninneren und maximal 0,01 mm darf dieser
Punkt auf die Kante projiziert werden. Keine allgemeine Nahpunktverschweißung,
keine Glättung. Konkurrierende nahe Eckpunkte, mehrdeutige Kanten und nicht
koplanare Anschlüsse ausgeschlossen. Kein neues/gelöschtes/umgeordnetes
Quelldreieck; keine Flächenumkehr. Auch die **kumulierte Verschiebung gegenüber
dem unveränderten Original vor beiden 3D-Schritten** muss maximal 0,01 mm sein.
Ausgang, Ziel, Quellkante, Nachbarn und betroffene Dreiecke im Manifest.

`source_edge_seams` und `source_vertex_seams` ergänzen die bisherigen
`source_mesh_seams`/`source_seams` im tatsächlichen G-Code-Manifest.
Quell-Dateien bleiben unverändert. Paar-, Kandidaten-, Nachweis- und Abbruch-
budgets verhindern unbeschränkte oder mehrdeutige Reparatursuchen.

Bei abgeleiteten 2D-Nahtenden wird nun die **exakt von den bewegten inzidenten
Kanten überstrichene Fläche** dokumentiert. Kleine Kreisscheiben nur um die
Endpunkte waren als Kappennachweis unvollständig; eine großzügige Erweiterung
der ganzen Quellfläche wird ausdrücklich nicht verwendet.

Ein GEOS-Geometriefehler in einem Lagekandidaten führt zur gesperrten Lage mit
fester Diagnose statt zum Abbruch der gesamten Listenprüfung mit Traceback.
Andere Lagen werden weiter geprüft; Abbruchanforderungen werden nicht gefangen.

## Tatsächlich erzeugte neue Original-G-Codes

| Originalinventar, ausdrücklich nur diese Position | echte Menge/Farbe | Quellobjekte | rückgelesene Quellsegmente | Stützsegmente |
|---|---|---:|---:|---:|
| 40460-1: 3941 | 2 × Farbe 4 (rot) | 2 | 19360 | 5442 |
| 40646-1: 3942c | 4 × Farbe 25 (orange) | 4 | 61936 | 3816 |

Beide Positionen waren in 26.56 gesperrt. Jetzt echter direkt generierter
G-Code mit Originalmengen/-farben und normalem Manifest. Rückleseprüfung jedes
Quellsegment-Mittelpunkts gegen Schnitte der **unveränderten Originaldreiecke**:
Originalorientierte Dreiecksschnittkanten, eigene gerichtete Winding-Auswertung
oder höchstens 0,002 mm Abstand zu einer Originalschnittkante. Keine Verwendung
des neuen Mesh-Reparatur- oder Schnittkontur-Schließers in dieser Zusatzprüfung.
**0 geprüfte Quellmittelpunkte außerhalb.** Das ist keine unabhängige komplette
Slicerimplementierung, keine flächendeckende Volumen-/Bead-Abnahme und keine
physische Druck-/Passungsprüfung. Ausgeführte Skripte und Belege im Unterordner
`verification-26.57-work/`. Die tatsächlichen Entwicklungs-G-Codes liegen unter
`releases/actual57/`, nicht als vermeintlich fertige Sets im Quellpaket.

## Vollständige Inventare, nicht nur Erfolgspositionen

| Satz | Positionen / angeforderte Exemplare | gesperrt 26.56 → 26.57 |
|---|---:|---:|
| 40646-1 Narzissen | 16 / 216 | 10 → 9 |
| 40461-1 Tulpen | 19 / 111 | 14 → 14 |
| 40460-1 Rosen | 21 / 120 | 15 → 14 |

Alle Positionen erneut geprüft, keine neue gesperrte Position. **Keiner der
drei vollständigen Sätze ist fertig.** Atomare Ausgabe gibt daher keinen
unvollständigen Satz als vollständig aus. Details pro Teil/Lage in den drei
`*-proof.json`. Geometrie-/Stütz-/Detailfälle bleiben echte Implementierungs-
arbeit. Es wäre falsch, diese lediglich als schlechte Quelldaten oder fehlende
Hardwaretests abzutun. Die übrigen U46-Aufträge bleiben ebenfalls offen.

Versuche mit allgemeineren internen offenen Flächen, zusätzlichen schrägen
Drucklagen sowie axialen Stütz-Entnahmekorridoren/Untergrundbeschnitt haben
keinen hinreichenden neuen Originalausgabenachweis geliefert; **nicht in den
Produktionspfad übernommen**. Insbesondere keine globale Lochfüllung,
Puffertoleranz, Voxelnäherung, Flächenreparatur oder abgeschaltete Detailprüfung.

## Prüfstand und Grenzen

Zwölf gezielte Suiten (40, 47–57) grün, darunter zwölf neue Anschluss-, Negativ-,
Budget-, Abbruch- und Manifesttests. Neue Tests zusätzlich unter Shapely 1.8.
Bestehende Fehlkappen-, Farb-, Mengen-, Stütz-, Erstlagen- und Queueprüfungen
bleiben aktiv. CI enthält die neue Suite. GEOS-Buffer-Warnungen bei manchen
Originalkandidaten bleiben sichtbar und sind keine Freigabe.

Quellen/Inventarsnapshot unverändert wie 26.56: Official
`7445329b39b9f28d23e0b4ee8121e9faddddc8fb`, drei 1941-UnOfficial-Dateien aus
Spiegel `6f7e653882f19734f988c77032491021ed7a4e9a`. Keine kanonische
Bytegleichheit der Unofficial-Dateien und keine aktuelle Live-API-Inventarabnahme
behauptet. Alle geladenen Quellhashes im Beleg. Private Zugangsdaten nicht
verwendet, gespeichert oder ausgeliefert. Keine Druckerkonfiguration geändert,
keine Hardwarebewegung, kein Druckstart und keine physische Freigabe.
