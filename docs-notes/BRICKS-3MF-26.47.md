# 26.47 – Originalmengen, Farbplatten und ehrliche Oberflächenprüfung

Teilfortschritt zu **U46-01**, kein Abschluss des Bricks-/Botanicals-Auftrags.
Alle übrigen REGISTER-/A38-/C39-/U46-Aufträge bleiben bestehen.

## Bedienung

1. Unter **Tools > Bricks > Katalog** Teile/Farbe/Anzahl wählen oder die
   Original-Setinventarliste übernehmen. Die dauerhafte Teileliste ist nicht
   die globale Arbeitsqueue.
2. **Teileliste > 3MF Platten > 2x** friert Liste und Bettgrenzen ein und
   verwendet dieselbe FIFO/Idle-/RAM-/STOP-Logik wie bisher. Kein Neustart-Replay.
3. Im neuen `Vnn_BricksPlates`-Ordner liegen pro Platte `Plate-NNN.3mf` und
   `Plate-NNN.obj`, außerdem `manifest.json` und `README.txt`.
4. 3MF als gemeinsame Platte **in Millimetern bei 100 %** importieren.
   Einzelteile nicht separat automatisch zentrieren/skalieren. Mengen,
   Abmessungen und Platzierung mit dem Manifest vergleichen.
5. Oberflächenbefunde prüfen; nötige Reparaturen nur an einer separaten Kopie.
   Orientierung, Material, Supports, passenden Drucker und Profil im Slicer
   festlegen. Kontaktierenden 1–2-mm-Brim und langsame erste Lage einstellen.
   Der reservierte Platz ist **kein extrudierter Brim**. Erst danach bewusst
   slicen und den normalen Druckpfad nutzen. Es wird kein Druck ausgewählt.

## Was tatsächlich erhalten wird

- Originalteil-ID, angeforderte Rebrickable-Farbe und jede Mengeninstanz;
  separate Platten je Zielfarbe, keine still verlorenen Teile.
- 3MF: ein geteiltes Mesh je Teil/Farbzeile und separate Build-Instanzen,
  starre Rotation/Verschiebung, unveränderte Quellmaße (0,4 mm/LDraw-Einheit).
- Vererbte LDraw-Farbe 16 erhält nur belegtes Rebrickable-RGB. Rebrickable-
  und LDraw-Farbnummern sind **verschiedene Namensräume**. Unbekanntes RGB
  und transparente RB-Farben ohne belegtes Alpha bleiben unzugewiesen.
- Feste LDraw-Flächenfarben bleiben über gehashte LDConfig-Farbdefinitionen
  bzw. explizites Direct-RGB erhalten. Das kann trotz nur einer RB-Zielfarbe
  mehrere Materialien erfordern. RGB ist keine Filamentzuordnung und bildet
  spezielle Oberflächeneffekte nicht physikalisch nach.
- BFC-CW/CCW, Spiegeltransformationen und INVERTNEXT werden ausgewertet;
  die Quad-Diagonale bleibt gleich. Nicht zertifizierte/doppelseitige
  Quellflächen werden gezählt. Das ist Quellauswertung, keine Solid-Reparatur.
- Quellen-URLs, SHA256, Autoren-/Lizenzhinweise und Farbprovenienz im Manifest.
  TEXMAP und lokale Sonderpaletten blockieren diesen Plattenpfad, statt
  Dekoration zu unterschlagen oder Farben zu raten.

**OBJ ist nur ein abgeflachter, farb-/texturloser Geometrie-Fallback.** Der
separate alte `OBJ + BOM`-Export bleibt erhalten und schreibt eine Datei je
Teil/Farbzeile, die Menge steht dort nur im BOM. Nicht mit 3MF-Platten verwechseln.

## Diagnose ist keine Druckfreigabe

Exakt gleiche Koordinaten werden für die Prüfung zusammengeführt, ohne
Epsilon-Snapping: Rand-/nichtmanifolde/falsch orientierte Kanten, doppelte/
entartete Dreiecke, Komponenten und signiertes Volumen. Quell-T-Verbindungen
können offene Kanten melden, obwohl die Flächen optisch schließen.
**Selbstüberschneidungen und Vertex-Manifoldness werden nicht geprüft.** Selbst
eine positive geschlossene Einzelhülle ergibt niemals `print_ready=true`.
Kein Skalieren zur vermeintlichen Passungsreparatur, kein Auto-Slicing,
keine Montage-/Clutch-/Support-/Hardwarezertifizierung.

Die bisherigen Mengen-, Dreiecks-, Quellen- und Plattenbudgets bleiben aktiv.
Fehler/Cancel entfernt nur den neu reservierten Ordner; alte Ausgaben bleiben.

## Konkreter Originalquellenbeleg

LDraw **3001** aus dem ausdrücklich gepinnten öffentlichen GitHub-Mirror
`gkjohnson/ldraw-parts-library`, Commit
`1f24cac1821b9a86a5a84cd3a40291aad24679b3`:

- 700 Dreiecke, 484 exakt zusammengeführte Vertices, Maße 32 × 16 × 11,2 mm.
- Nach BFC-Auswertung 0 inkonsistente Kanten; weiterhin 272 Randkanten und
  12 Komponenten: **kein geschlossenes druckfertiges Solid**.
- 3MF: 1 Mesh, 2 Build-Instanzen, mm, unabhängiger lib3mf-2.5.0-Reader:
  **0 Warnungen**. Das belegt Paketlesbarkeit, nicht Druckbarkeit.
- SHA, Quellen/Lizenzen und vollständige Diagnose:
  `verification-26.47/original-3001-source-proof.json`.
- Reproduzierbar optional mit `python tools/verify_bricks_original.py`;
  benötigt `gh` und das optionale Desktop-Prüfpaket `lib3mf`. Schreibt in
  einen neuen Ordner unter dem ignorierten `releases/`, nie in Nutzerausgaben.
  Fremdgeometrie wird nicht ins Update eingebaut.

Der Mirror ist **keine aktuelle offizielle LDraw-/Rebrickable-Liveabnahme**.
Keine botanischen Komplettsets oder Originalmontagen hiermit als erledigt
markieren. Weitere Kalibrier-SD-Muster, globale Pflichtbrims und die übrigen
Tools-/Frame-Reste sind in diesem Teilpaket nicht erledigt.
