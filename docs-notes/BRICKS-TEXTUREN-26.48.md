# 26.48 – Planare Originaldekoration im Bricks-3MF

Teilfortschritt **U46-01**, aufbauend auf `BRICKS-3MF-26.47.md`.
Kein fertiger Original-/Botanicals-Komplettsatz, keine Druck-/Passungsfreigabe.

## Bedienung

Der bestehende Weg **Tools > Bricks > Katalog > Teileliste > 3MF Platten > 2x**
bleibt unverändert. Enthält die Originalquelle unterstützte Dekoration, wird
sie nun im 3MF eingebettet. Keine neue Liste, keine zweite Queue, kein
Auto-Start. FIFO, Bestätigung, eingefrorene Mengen/Farben und STOP bleiben.

**3MF-Materials-fähigen Importer verwenden** und die sichtbare Dekoration,
Ausrichtung und Teilemengen nach dem Import prüfen. Das Paket kennzeichnet die
Materials-Erweiterung als erforderlich, damit fehlende Unterstützung nicht
als absichtlich unbedrucktes Modell missverstanden wird.

Textur ist **Erscheinungsbild, keine physische Filament-/Werkzeugzuordnung**.
Sie erzeugt weder eine Farbseparation noch G-Code oder M600-Wechsel. Das muss
bewusst mit geeignetem Druck-/Farbverfahren im Slicer festgelegt werden.
OBJ bleibt ausdrücklich abgeflachter, farb- und texturloser Geometriefallback.

## Implementierter Umfang

- LDraw `!TEXMAP START/NEXT PLANAR`, geschützte `0 !:`-Primärgeometrie,
  `FALLBACK` und `END`. Primärflächen werden einmal übernommen, die alternative
  Fallback-Geometrie nicht zusätzlich exportiert.
- Planare UVs bleiben bei Typ-1-Unterteilen, affinen Quelltransformationen,
  Spiegelung und BFC-Flächenumkehr am richtigen Vertex. UV-Ursprung wird von
  LDraw oben links auf 3MF unten links umgerechnet. Quellpositionen/-maßstab
  bleiben unverändert; keine Form-/Solid-Reparatur.
- PNG wird begrenzt geladen und dekodiert. ICC-Profile werden vor der
  Alpha-Verrechnung nach sRGB konvertiert. Transparente Pixel werden nur über
  **belegtem, deckendem Grund-RGB** zusammengesetzt, nicht über geratenem Schwarz.
  Quell-PNG-SHA und abgeleiteter sRGB-PNG-SHA stehen getrennt im Manifest.
  Unbeteiligte EXIF-/XMP-Metadaten werden nicht ins 3MF kopiert.
- 3MF-Materials-Texturressourcen, UV-Gruppen, eingebettete Bilder und OPC-
  Beziehungen; identische Bilddaten gemeinsam nutzen, Mengen als einzelne
  Build-Instanzen erhalten. Kein extern nachzuladendes Bild im fertigen 3MF.
- Manifest/README benennen Bildquellen, Pixelmaße, Alpha-/ICC-Ableitung und die
  Grenze zur echten Materialzuordnung. Original-Lizenzen/Autoren bleiben bei
  den referenzierenden LDraw-Quellen dokumentiert.

## Bewusst blockiert

Zylindrische/sphärische Projektionen, Glossmaps, lokale Sonderpaletten,
Animationen, UVs außerhalb des Bildrechtecks, fehlende/kaputte Bilder,
unsichere Dateireferenzen und fehlerhafte/verschachtelte lokale TEXMAP-Blöcke.
Bei teiltransparentem PNG blockieren unbekanntes oder transparentes Grund-RGB.
**Kein Rückfall auf ein vermeintlich erfolgreiches unbedrucktes Ersatzteil.**

Budgets: maximal 16 Quellbilder, je/zusammen höchstens 8 MiB komprimierte
Quelle, höchstens 1 MiPixel je Bild und 4 MiPixel je Jobableitung, höchstens
8 MiB abgeleitete PNGs. Zusätzlich gelten alle bisherigen Mesh-/Mengenlimits.
Fehler/Cancel verwirft nur den neuen Ausgabeordner, alte Ausgaben bleiben.
Pillow wird nur für tatsächliche Texturen benötigt; ICC-Konvertierung zusätzlich
mit der ImageCms-Unterstützung des Pillow-Pakets. Fehlt diese, klarer Abbruch.

## Konkreter Quellenbeleg, keine offizielle Liveabnahme

Gepinnter öffentlicher Mirror `gkjohnson/ldraw-parts-library`, Commit
`1f24cac1821b9a86a5a84cd3a40291aad24679b3`, Teil **2431pc2**:

- Quelldatei bezeichnet sich selbst als **Unofficial_Part**. Daher kein Beweis
  einer aktuellen offiziellen Freigabe oder vollständigen Rebrickable-Zuordnung.
- Tatsächliche Primärdekoration: 1248 × 288 Pixel, Alpha und ICC-Profil.
  Explizit schwarzes Proof-Grund-RGB, **nicht aus einer RB-Farbnummer geraten**.
- 196 Quelldreiecke, zwei dekorierte Dreiecke statt doppelter Fallback-Fläche;
  3MF mit 1 Mesh, 2 Build-Instanzen, 1 eingebettetem Bild/1 UV-Gruppe.
- Unabhängiger lib3mf-2.5.0-Reader: **0 Warnungen**. Das prüft Paketlesbarkeit,
  nicht Filamentseparation oder Druckbarkeit. Weiterhin 48 Randkanten,
  4 Komponenten, `print_ready=false`.
- Nachweis: `verification-26.48/original-texture-proof.json`.
  Reproduktion optional: `python tools/verify_bricks_texture.py` mit `gh`,
  Pillow und lib3mf. Fremdgeometrie/Bild/3MF bleiben unter ignoriertem
  `releases/`, nicht im Update-ZIP. Nur Metadaten/Hashes werden versioniert.

Weitere Bricks-Originalmontagen, vollständige Botanicals-Abdeckung,
Supports/Slicing/Passung und alle übrigen REGISTER-/A38-/C39-/U46-Reste bleiben
offen. Insbesondere kein globaler Pflichtbrim- oder Hardware-Abschluss.
