# Recherche: Displacement, Tiefenmaps, Konturen – und was das für R2 bringt

> Status: RECHERCHE-DOKUMENT (26.37). Quellen: Fachartikel/Hersteller-
> dokumente (Stand 2026, siehe Quellenangaben am Ende). Ziel: Verständnis
> schaffen, BEVOR wir umbauen. Hauptaugenmerk = Texturing-Tool mit
> Displacement-Mapping; Nebenthemen (Colorpic/Lithopane/Stempel/Plotter/
> Schablonen) sind dokumentiert und folgen später.
>
> **Der Leitgedanke (User, Pixar „Cars"):** Im Film bestand das komplette
> Stadion-Publikum geometrisch aus einfachen Würfeln – positioniert wie
> Zuschauer, und über eine **Displacement-Map** bekamen sie ihre
> tatsächliche Geometrie. Ressourcenschonend: einfache Basis + Map =
> komplexe Endgeometrie. **Genau das wollen wir:** einfache G-Code-
> Geometrie (Zylinder, Würfel) über Displacement-Maps aus dem 3D-
> Animationsbereich wirklich umformen – aus dem Zylinder wird der
> Baumstamm, aus dem Quader die Felswand.

---

## 1. Bump-Mapping vs. Displacement-Mapping (Kernunterschied)

| | Bump Map | Normal Map | Displacement Map |
|---|---|---|---|
| Gespeichert | Höhe (1 Graukanal) | Flächenneigung (RGB-Richtungen) | Höhe (Grau) oder 3D-Versatz (RGB = Vector Displacement) |
| Wirkung | nur **Schattierung** (Normalen gekippt) | nur Schattierung | **bewegt echte Geometrie** |
| Silhouette | bleibt flach | bleibt flach | ändert sich wirklich |
| Selbstbeschattung | nein | nein | ja (echte Schatten) |
| Bedarf | keine Zusatzgeometrie | UVs/Tangenten | **dichte Geometrie/Tessellation** |
| Kosten | gering | gering | hoch (mehr Dreiecke) |
| Bittiefe | 8 Bit ok | 8 Bit, 16 Bit vermeidet Bändern | **16/32 Bit**, sonst Stufen |

- Bump-Mapping (Blinn 1978): die Grauwert-Höhenkarte wird nur genutzt,
  um die **Oberflächennormale** je Punkt aus Nachbarhöhen zu berechnen –
  das Licht „sieht" Riefen, die Geometrie bleibt glatt. Gut für: Poren,
  Kratzer, feine Webstruktur – alles, was man nur im Streiflicht sieht.
- Displacement: die Höhenkarte **verschiebt echte Punkte/Vertices** entlang
  der Normalen. Weiß = raus, Schwarz = rein, Grau (Midlevel, default 0.5)
  = keine Änderung. Die Silhouette bricht auf, Strukturen werfen echte
  Schatten, können sich verdecken. Voraussetzung: **genug Punkte, die
  sich bewegen können** (Tessellation). Ein Würfel mit 8 Ecken wird durch
  keine Map zum Kopf – erst Unterteilung+Versatz = die Form.
- Vector Displacement (RGB): volle 3D-Versätze, kann auch **seitlich**
  versetzen → Überhänge möglich (Ohren, Pilzkappen, Blattränder), die
  eine reine Höhenkarte nicht beschreiben kann.
- **Bewährte Kombination:** Displacement für die großen Formen (die die
  Silhouette brechen) + Bump/Normal fürs feine Korn OBEN DRAUF. Dasselbe
  Detail nicht doppelt (wenn Displacement die Steine schon bewegt, kein
  Bump derselben Steine mehr).
- Umwandlungen: Höhe→Displacement ist direkt (Midlevel+Stärke).
  Normal→Höhe ist nur näherungsweise (Integration der Steigungen,
  Fehler sammeln sich als Drift) – im Zweifel Originalhöhe nutzen.

**Übersetzung auf unser System (G-Code statt Mesh):**

| CG-Konzept | Unser G-Code-Pendant |
|---|---|
| Vertex/Mesh-Dichte (Tessellation) | **Punktdichte entlang der Kontur** (Auflösung der Wandpfade) |
| Höhe verschiebt Vertex entlang Normalen | Höhe verschiebt **Konturpunkt entlang der Flächennormale** in XY |
| Bump (nur Schattierung) | unsere heutigen BUMPS/FUZZY: sub-mm-Versatz – optische Struktur, Geometrie „bleibt im Grundriss flach" |
| Displacement (echte Geometrie) | **großer XY-Versatz der Außenwand** (mm bis cm) mit Flow-Neuberechnung |
| Midlevel 0.5 | Parameter „Nullpunkt" der Map |
| Vector Displacement | Versatz in XY-Richtung (bei uns: Normale = Radialrichtung der Wand) |
| Höhenkarte 16/32 Bit | kontinuierliche Formelfunktionen (keine Bänderung) bzw. bilineare Glättung bei Bild-Maps |

**Wichtigster 3D-Grundsatz für uns:** „Real displacement can only move
vertices that exist" – bei uns: **der Displacement-Effekt ist nur so fein
wie die Stützpunkte der Wandpfade**. Für tiefe, grobe Strukturen
(Baumrinde) brauchen wir keine Rasterauflösung wie im Rendering, aber die
Konturpunkte müssen die Musterfrequenz überhaupt abbilden können (Nyquist:
mindestens ~2-3 Stützpunkte pro Musterperiode), sonst entstehen
Knicke/Faltungen – das ist die Geometrie-Entsprechung der „Verpixelung".

---

## 2. Tiefenmaps (Depth/Height Maps) erzeugen

### 2.1 Aus Bildern

Es gibt keine „eine" Wahrheit – je nach Ziel unterschiedliche Familien:

1. **Luminanz→Höhe (klassisch, Lithopane):** Grauwert = Dicke/Höhe
   (hell = dünn/hoch). Einfach, aber die bekannten Fallen (siehe §4).
2. **Physikalisch korrekte Abbildung (Beer-Lambert):** Licht-Durchlass
   fällt **exponentiell** mit der Dicke ab (I = I₀·e^(−μt)), nicht linear.
   Korrekt: gewünschten Licht-Durchlass aus der Helligkeit berechnen
   (inkl. Gamma-Linearisierung), dann Dicke = −ln(T)/μ invertieren.
   μ ist materialabhängig (Filament/Licht messen!). Effekt: Mitten
   bleiben offen, Schatten behalten Trennung (siehe §4).
3. **Kontur-geführte Diffusion (TU Delft „Depth Map Design"):** der User
   (oder ein Algorithmus) setzt Tiefen-Scribbles/Regionen als harte
   Bedingungen; dazwischen wird die Tiefe über eine **Poisson/Laplace-
   Diffusion** aufgelöst, die **an Bildkanten stoppt** (Kanten = Barrieren
   → saubere Tiefensprünge an Objektgrenzen). Problem: Schatten/
   Reflexionen erzeugen starke Kanten, die falsche Tiefensprünge
   erzeugen – solche Gradienten müssen **ignoriert** werden (Maskierung).
4. **Segmentierung + regionenweise Zuordnung (MST/Graph-Cut):** Bild in
   farb-/ortszusammenhängende Regionen zerlegen (Minimum Spanning Tree
   über Farbähnlichkeit+Lage), jede Region bekommt **eine** Tiefenstufe
   oder einen weichen Verlauf → konsistente Tiefe pro Objekt (kein
   „Pupille tiefer als Haar"-Chaos, weil Regionen zusammenhängen).
5. **Multi-Scale-Features/Machine Learning (Saxena et al., Cornell):**
   Texturenergie, Gradienten, Farbe über mehrere Auflösungen + MRF-
   Glättung; lokale Merkmale allein reichen nicht – globaler Kontext
   nötig. Praktisch: für uns als Ideenpool (Merkmale + Glättung), nicht
   als Modell.
6. **Schatten-/Unschärfe-Kues:** depth-from-focus, Schattenkanten
   (Luftbilder-Paper: Schattenkarte als Zusatzkanal hilft Höhen-
   schätzung), atmosphärische Perspektive (ferne Objekte = geringerer
   Kontrast/unschärfer).

**Unser Sonderfall „Tiefenmap AUS G-Code":** Dafür gibt es keinen
Standard-Literaturzweig – aber unsere Engine liest ja schon Konturen aus
G-Code. Konzept (Eigenentwicklung, dokumentiert):
- pro Schicht die Wandkonturen (Außenwand/Innenwände) → Rasterisieren
  eines **Radius-/Abstandsfeldes** (jede Zelle: Abstand zur nächsten
  Wand) oder eines Höhenfeldes über Z (Dach-/Sockelbildung),
- daraus eine Tiefenmap (z.B. Innenraum = tief, Wandstärke = hoch) –
  nutzbar als Displacement-Quelle für Folge-Tools („nimm diesen Körper
  und trag die Rinde auf") oder als Vorlage („druck dieses Relief").
- Praktisch umgesetzt über die vorhandene `_parse_move`/Kontur-Logik –
  reine Auswertung, kein neuer Parser nötig.

### 2.2 Midlevel/Gamma/Quantisierung (das Handwerk)

- **Midlevel** (0 = keine Bewegung bei Vektormaps, 0.5 bei Höhenmaps):
  muss zur Map-Quelle passen; sonst „schwebt" alles.
- **Gamma:** Bilder speichern Helligkeit sRGB-komprimiert; für physikalische
  Abbildungen erst linearisieren (≈l^2.2), sonst stimmen die Stufen nicht.
- **Quantisierung:** 8-Bit-Bilder staffeln bei sanften Verläufen (Band-
  ing); für echte Displacement-Maps 16 Bit/Float bzw. Glättung nach dem
  Abtasten. Flachdruck-Lithopane: Schichthöhe limitiert die Graustufen
  (0.2 mm → ~12 Stufen über 0.8–3 mm!) – hochkant sind es Hunderte.

---

## 3. Verpixelung vermeiden: Konturen erkennen → saubere Pfade

Die Pipeline der Profis (Potrace, Subpixel-Tracer, CNC-CAM):

1. **Vorverarbeitung:** Rauschen glätten mit **Median-Filter** (kanten-
   erhaltend) – **kein Gauss direkt vor der Tracing-Kante** (Gauss macht
   aus sauberen Kanten Rampen = genau das, was wir nicht wollen). Regel:
   **erst glätten, dann quantisieren – nie umgekehrt.**
2. **Binarisierung/Posterisierung:** Graustufen hart auf 2+ Töne
   reduzieren (Schwellwert oder k-means/Posterize). Anti-Aliasing-Grau-
   ränder sind der Tod jedes Tracers (Mikroregionen → Treppen/Halo):
   Schwellwert bewusst setzen, nicht „Default schlucken".
3. **Konturfindung:** Gradient (Sobel) → Non-Maximum-Suppression →
   Hysteresis (Canny) **oder** Flächen-Trace (Suzuki-Abe/findContours,
   Potrace: Zusammenhangskomponenten, Außen- UND Innenkonturen/Löcher).
4. **Subpixel-Genauigkeit:** Coverage-Feld je Farbebene, **Marching
   Squares** an der 0.5-Iso-Linie mit linearer Interpolation → Kanten
   sitzen zwischen Pixeln, nicht auf dem Raster (das ist der eigentliche
   Anti-Pixel-Trick). Bei 1-px-Linien: mit 2× Überabtastung arbeiten,
   damit der Strich einen Kern hat.
5. **Vereinfachung + Kurven:** Douglas-Peucker (Toleranz-Parameter),
   dann Linien/Bögen oder **kubische Béziers** mit Ecken-Erkennung
   (alphamax-Regel: scharfe Ecken vs. glatte Kurven) und Fehler-
   toleranz (opttolerance). Ergebnis: skalierbare Pfade ohne Treppen.
6. **Feinfilter:** „turdsize" entfernt Splitter < N px; Mindest-Merkmals-
   breite; offene Pfade schließen (CNC braucht geschlossene Konturen).

**Übertragung auf die Tiefenmap:** Dieselben Konturen sind die **Barrieren**
für die Diffusion (§2.1-3) und die **Kanten der Reliefsprünge**. Also:
Bild → glätten (Median) → Konturen subpixel-exakt extrahieren → Regionen
fluten → pro Region weiche Tiefenverläufe (Diffusion) → Konturen als
stufenförmige/saubere Kanten in die Höhenfeld-Ausgabe übernehmen. Damit
vermeiden wir „ausfransende" Reliefränder UND Treppenpixel.

---

## 4. Color Picture vs. Lithopane (und das Pupillen-/Haar-Problem)

**Lithopane:** dünne, lichtdurchlässige Platte; die **Dicke** variiert mit
der Bildhelligkeit (hell = dünn = leuchtet durch). Das Bild existiert nur
mit **Gegenlicht**. Physik: Beer-Lambert (exponentiell!), s.u.

**Color Picture (unser Generator):** Farbbild wird **schichtweise in
Farben** nachgebaut (Flächen = Druckfarben/Materialien), nicht über
Lichtdurchlass. Flaches Bildprinzip wie Siebdruck/Stapeldruck.

**Color-Lithopane** sind die Mischform: Helligkeitsbänder → Höhenbänder,
jedes Band bekommt ein anderes Filament (2–8 Farben, dunkel unten, hell
oben).

**Warum „einfach Grauwert = Tiefe" scheitert (User-Beispiel):**
Dunkles Haar + schwarze Pupille → beide WERT-tief; das helle Gesicht
liegt „davor" → Haarzone wirkt wie Glatze, obwohl semantisch Haar das
Gesicht umschließt. Dasselbe zeigt die „Pale-Face"-Messung der
Lithopane-Literatur: bei Linearmapping liegt der Gesicht/Haar-Unterschied
bei ~0.27 mm = **eine** Druckschicht – die echte Kontrastspannung des
Bildes sitzt aber zwischen „helle Person" und „dunkler Hintergrund".
Die dunklen Bereiche (Robe/Korridor) fressen den kompletten Dickenumfang.

**Lösungs-Algorithmen (deshalb „Algorithmen-Auswahl pro Tool/Bild"):**

1. **Levels/Histogramm-Stretch** (1%–99%): Ausreißer (schwarze Pupille)
   komprimieren, Nutzkontrast spreizen – Standard für Lithopane.
2. **Beer-Lambert-invertiert statt linear** (physikalisches Mapping,
   Gamma 2.2 linearisieren, μ pro Filament messen): Mitten offen, Schatten
   getrennt; „linear ist nicht falsch, sondern eine Wahl" (manche mögen
   das glühende Haar).
3. **Regionen-/Segment-basierte Tiefenordnung:** Konturen finden
   (Haar-/Gesichts-/Pupillen-Regionen), pro Region eine **Tiefenbasis**
   (z.B. Gesicht vorn, Haar leicht dahinter, Pupille innerhalb des
   Auges = lokaler Tiefton), innerhalb der Region weicher Verlauf →
   semantisch korrekte Reihenfolge statt globaler Wertordnung. (MST/
   Diffusion-Barrieren aus §2/§3.)
4. **Lokale Kontrast-Normalisierung** (CLAHE-artig): gleicht
   Beleuchtungsunterschiede aus („Gesicht hell, Wange dunkel" wird nicht
   zur Tiefenstufe).
5. **Pro-Tool-Presets/Algorithmenwahl:** „Porträt" (3+Stufen, regionen-
   geführt), „Kontrastgrafik" (2 Stufen), „Landschaft" (linear+Levels),
   „flach/konturscharf" (Plotter/Stempel: nur Kanten). Der User wählt
   oder „Auto" (Bildanalyse: Histogrammform, Kantendichte, Farbvarianz).

Für **Stempeltool/Plotter** gilt dasselbe in reduziert: Konturen statt
Flächen, Schwellwert adaptiv (lokaler Mittelwert − Offset), Splitter
filtern, Mindest-Linienstärke – keine Graustufen (die Maschine kann nur
„an/aus").

---

## 5. Schablonen (Sprühschablonen + Collage-Stapel)

**Sprühschablone (eine Ebene):** Schwarzweiß, **Inseln** (O-Mitte,
A-Schenkel) fallen raus → **Bridges** (Stegbreite ~2 mm) verbinden jede
Insel mit dem Rest (kürzeste Distanz, „Jump Flood"; solange bis nichts
mehr schwebt). Mindest-Merkmalsbreite + Splitterfilter, sonst reißt das
Material. Moduswahl: Schwellwert (global/lokal-adaptiv) oder **Kanten-
Modus** (Sobel – ergibt weniger Inseln als Flächenmodus!). Feine Details
verdicken (sonst Materialversagen).

**Mehrschicht/Collage (der Batman/Joker-Gedanke):** ein Bild → **k-means/
Posterize in N+1 Töne** (Grundfläche + N Lagen) → je Ton eine **eigene
Schablone/Ebene** (kumulative Masken: Schicht 1 = alles dunkler als
Grund, Schicht N = nur der dunkelste Ton) → gestapelt/aufgesprüht von
hell nach dunkel (oder als **gedruckte, übereinandergelegte Ebenen** wie
die Joker-Collage: schwarzer Hintergrund, dann Farbe für Farbe).
Praxisregeln der Literatur:
- **Registrierungsmarken** an IDENTISCHER Stelle jeder Ebene (Kreuze/
  Passermarken) + Jig/Scharnier/Passstifte – nie „nach Augenmaß".
- Bridges der unteren Ebene gezielt platzieren, wo die nächste Ebene
  übermalt (Bridges verschwinden so im Ergebnis).
- Detail-Ebene (Kontur/Schatten) zuletzt, dünnste Elemente nur dort.
- Material: Mylar/Acetat (mehrfach verwendbar), Papier nur einmal.
- Für gedruckte Collagen gilt dasselbe – nur ist jede Ebene ein Druck
  statt ein Schnitt; Registermarken bleiben Pflicht.

**Unser heutiges Schablonentool** bildet das offenbar nicht ab (schlechte
Ergebnisse, keine sinnvollen Ebenen) – die Algorithmen oben (adaptive
Schwellwerte, Insel-Bridging, Posterize/k-means, Mindestmerkmale,
Registermarken) sind der Bauplan für die Neu-Implementierung
(Hauptaugenmerk liegt jetzt noch nicht hier; Recherche+Konzept stehen).

---

## 6. Nutzen für unser System (Bestandsaufnahme + Lücken)

| Tool | Nutzen | Heute / Lücke |
|---|---|---|
| **Texturing (BUMPS/FUZZY/MAP)** | Bump-Welt: sub-mm-Struktur | existiert; MAP-Modus = Bild→Amp (Luminanz?) – Verbesserbar über Kontur-Glättung/§2 |
| **Texturing DISPLACE (NEU)** | echte Geometrie: Baumrinde cm-tief | **Hauptauftrag** – Konzept §7 |
| Colorpic | saubere Farbkanten, gestaffelte Stufen | Algorithmus-Wahl (§4) fehlt, „Ausfransen" |
| Litho (Relief) | korrekte Tiefen, Beer-Lambert, Regionen | lineares Mapping offenbar unzureichend (§4) |
| Stempel | Konturqualität, Splitterfilter, Mindeststärke | „schreckliche Schablonen"-Klasse |
| Plotter | Konturpfade statt Pixel, adaptiver Schwellwert | Verpixelung heute sichtbar |
| Shapes/Schablonen | Sprühebenen + Collage-Stapel | neu zu bauen (§5) |
| Alle (Flow) | keine Risse bei Pfadlängenänderung | Flow-Konvention (§8) |

**Warum das zusammengehört:** Jedes dieser Tools wandelt ein Bild in
Geometrie um. Sobald die **Kontur- und Tiefen-Pipeline** (§2+§3) einmal
sauber als Modul existiert (Glättung → Konturen → Regionen → Tiefen/
Stufen → Pfade), profitieren alle – Textur, Relief, Farbe, Schablone,
Plot. Deshalb: Algorithmen jetzt verstehen, als **gemeinsame Konvention**
festlegen, dann pro Tool die passende Auswahl anbieten.

---

## 7. Displacement im Texturing-Tool (Hauptauftrag – Konzept)

**Ziel (User):** „Auswahl für Displacement Mapping" im Texturing-Tool –
wirklich tiefer Geometrie-Eingriff: aus dem 10-cm-Zylinder wird der
Baumstamm, **Delta-Tiefe einstellbar** (Risse in der Rinde bis ~2 cm,
nicht nur mm wie Bump/Fuzzy).

**Modell (G-Code-Übersetzung des CG-Displacement):**
- Die Map (Musterformel ODER Bild) skaliert auf **Offset 0..Delta** je
  Konturpunkt (IN = rein, OUT = raus); der Versatz wirkt entlang der
  Flächennormale der Außenwand (Radialrichtung).
- **Z-kohärent (Standard):** dieselbe Map in jeder Schicht → die Struktur
  ist eine **vertikale Rippe/Rinne** – steht immer auf der Schicht darunter
  = **immer unterstützt**, kein schwebender Pfad, keine Überhang-Krise.
  (Für schräges Wachstum später: Z-Animation + Steigungsbegrenzung
  ΔOffset/Schicht ≤ Steigungslimit ≈ 45°-Regel.)
- **Falt-Schutz (XY):** große Offsets können Konturen faltig machen
  (Nachbarpunkte kreuzen sich), wenn der Offsetgradient entlang der
  Kontur > 1 wird. Gegenmittel: Offsetfeld entlang der Kontur begrenzen
  (|ΔOffset|/ΔWeg ≤ max ~0.8) + Musterfrequenz an die Punktedichte
  koppeln (Nyquist, §1). Ergebnis: geschlossene, nicht selbst-
  schneidende Außenwände – **keine Löcher, keine Risse**.
- **Stützwand-Prinzip:** Die Außenhaut bleibt eine geschlossene Kontur je
  Schicht; Schicht baut auf Schicht; tiefe Rinnen schneiden nur IN die
  Masse (das Objekt bleibt massiv genug), hohe Rippen wachsen NACH AUSSSEN
  vertikal (siehe Z-kohärent).
- **Flow-Neuberechnung (Pflicht, §8):** jedes verschobene Segment erhält
  E ∝ neue Länge/Breite – sonst reißt das Material bei cm-Versatz.

**Parameter (UMGESETZT 26.37):** `texture_mode=DISPLACE`,
`texture_delta` (Delta 0.5–25 mm, LCD-Reihe „Delta"), `texture_dir`
(IN/OUT), Muster/Map wie bisher. Prozedurale Muster laufen
**Z-kohärent** (vertikale Rippen = immer unterstützt, keine schwebenden
Pfade); MAP behält Z (Bildplatzierung). Flow: jede verschobene Sehne
bekommt E × new_len/old_len – **auf relativen UND absoluten E-Dateien**
(Flow-Konvention, §8). Steil-Flanken werden unterteilt, die Wand bleibt
geschlossen (Falt-Schutz der Kontur, keine Löcher/Risse). Offen (später):
Z-Animation mit 45°-Steigungslimiter, `texture_slope`, Nullpunkt/Midlevel.

---

## 8. FLOW-KONVENTION (verbindlich, alle Tools – User-Vorgabe)

> „Wenn sich die Länge der Pfade ändert, muss der Flow neu berechnet
> werden … als Grundregel und Konvention für aktuelle und zukünftige
> Generatoren, Modifikationen und Tools einführen und durchsetzen."

**Regel:** Jedes Tool/Modifikator, das Pfadgeometrie ändert, MUSS die
Extrusion (E/Flow) je betroffenem Segment neu berechnen. Modell:

| Werkzeug | Geometrieänderung | Flow-Modell | Status |
|---|---|---|---|
| Scale X/Y | affin, Flächenfaktor det = sx·sy | **E × sx·sy** (Volumen unter affiner Abbildung exakt; Taper/Middle: lokaler Faktor je move-eigenem Z) | vorhanden (Flächenmodell) – dokumentiert, beibehalten |
| Twist | Starrrotation je Schicht (Z-abhängiger Winkel) | **E × 1.0** (Längen bleiben gleich!) – Verifikation im Code | zu prüfen/zu dokumentieren |
| Mirror | starr (det = ±1) | E × 1.0 | ok |
| Range/Cake | Zuschnitt (Längen bleiben) | E × 1.0 | ok |
| Texture BUMPS/FUZZY | sub-mm-Versatz | E × Längenverhältnis (vernachlässigbar, dokumentiert) | ok |
| **Texture DISPLACE** | cm-Versatz, Längen ändern sich stark | **E × new_len/old_len** je Segment (Breite = Düsenbreite konstant) | NEU |
| Kette | jeder Schritt sein Modell | jeder Schritt wendet sein Modell auf EINGABE-E an | Konvention |

Physik dahinter: E = Volumen je Segment = Länge × Breite × Höhe. Bleiben
Breite/Höhe (Düse/Schicht), folgt E der Länge; bei Skalierung wächst die
Breite mit (das Objekt soll wie „skaliert gesliced" aussehen), daher der
Flächenfaktor. Kein „Global-Flow-Override" – **pro Modifikator**, in
dessen Verantwortung (wie bisher die E-Korrektur-Entscheidung), aber als
verbindliche Pflicht mit dokumentiertem Modell.

---

## 9. Quellen (Auszug, gelesen 2026-12)

- the3dai.com „Bump vs Normal vs Displacement Map" – Tabellen/Regeln §1.
- superrendersfarm.com „What Is a Displacement Map?" – Midlevel/Tessellation.
- normalmap.ai „Height Map Guide" – Kombination Displacement+Normal.
- geturna.com „Displacement in Blender" – Bump Only vs Displacement Only.
- Saxena et al., Cornell „3-D Depth Reconstruction from a Single Still
  Image" (IJCV) – Multi-Scale/MRF, §2.1-5.
- TU Delft „Depth Map Design and Depth-based Effects" – Diffusion,
  Gradienten-Barrieren, Schatten-Problem §2.1-3.
- KSII „2D-to-3D Conversion" – MST-Segmentierung §2.1-4.
- dev.to „Mapping Pixel Brightness to Lithophane Wall Thickness" +
  Creative3DP/PrintReady3D/Lithophane-Maker – Beer-Lambert, μ-Messung,
  Quantisierung/Druckrichtung §2.2/§4.
- dev.to „Malfoid AI Portrait → watertight STL (NumPy)" – Pale-Face-
  Messung (Haar/Gesicht ~eine Schicht), Levels 1–99 §4.
- vectosolve.com „Vectorizing a Painting" + potrace-Handbuch/Artikel –
  Tracing-Pipeline, Median vs. Gauss, turdsize/alphamax/opttolerance §3.
- GitHub patildhrup/contour + aleeha77/image-to-vector PR – Subpixel-
  Marching-Squares, Bézier-Fitting, 2×-Überabtastung §3.
- snapcam.app „AI Contour Detection in Manufacturing" – Canny/Suzuki-Abe/
  Douglas-Peucker für CAM §3.
- GitHub K-9Nine/artstencils + stoatworks-labs/stencil + freestencilmaker/
  stenciliq – k-means-Töne, Insel-Bridging (Jump Flood), Registermarken,
  Posterize, Kantenmodus, hell→dunkel §5.

## Adaptive Konturen: Flächenfilter und Maskenwachstum (R2-2026-12-12.46)

Für den adaptiven Bildstempel und den adaptiven Rasterplotter gibt es am
Display je einen Flächenfilter (Off / Auto mit drei Zellen / mm²) und eine
optionale Verbreiterung der Bildmaske je Seite. Der Filter entfernt kleine
zusammenhängende Bildregionen, nicht schmale Linien anhand ihrer Breite. Die
Verbreiterung rundet auf ganze Rasterzellen und bleibt im Bildfenster. Beim
Plot werden die Konturen der erweiterten Maske gezeichnet, nicht automatisch
dickere Stiftstriche; X/Y-Skalierung und Bettbegrenzung fließen in die mm²-
und mm-Umrechnung ein. Benachbarte Details können verschmelzen, kleine Löcher
verschwinden. Vorschau und praktische Prüfung bleiben sinnvoll.

Die Einstellungen werden mit jedem dauerhaften Bildjob eingefroren. Alte
Jobs ohne diese Einstellungen behalten den bisherigen automatischen
Drei-Zellen-Filter ohne Verbreiterung. LINEAR-Stempel, HATCH/DOTS und
SVG/PDF-Plot bleiben unverändert.
