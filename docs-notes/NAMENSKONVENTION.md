# Namenskonvention 26.37 – verbindlich für alles (User-Vorgabe)

> „Diese Namens Konvention kannst du generell als Grundregel für jede Art
> von modifikator Tool und Generator festlegen." Ziel: auch bei den
> längsten Verarbeitungs-Schritten und Kombinationen bleibt erkennbar,
> **was gemacht wurde und was ursprünglich die Ausgangsdatei war**.

## Die Regel (Wortlaut des Users, umgesetzt)

1. **Namen generell kurz; alle Unterstriche raus** – kein `_` in
   generierten Namen (Basis-Sanitizer ersetzt ihn durch `-`, Marker sind
   ohnehin unterstrichfrei).
2. **Textur-Marker = der Textur-/Preset-Name**, der zum Generieren benutzt
   wurde (nicht ein generisches Tool-Kürzel): `TexWellblech`,
   `TexSandsteinGrob`. **Keine fortlaufenden Versionsnummern** – der
   eindeutige Textur-Name macht den Dateinamen eindeutig. Bei Kollision
   wird **ein großes `B` an das Textur-Kürzel** gehängt
   (`TexWellblechB`, `TexWellblechBB`, …).
3. **ScaleXY extrem kurz**: nur die ersten Werte der verwendeten Punkte
   und Skalierungen, 3-stellig, aus `S100x100_165x165_85x85` wird
   **`S100165085`**. Einheitsfaktor `S110`, Taper `S120060`,
   Middle `S100165085` (Beispiel des Users). Weicht Y ab, hängt seine
   eigene 3-stellige Gruppe an (nichts geht verloren).
4. **Marker-Reihenfolge**: das Kürzel des gerade angewendeten Tools wird
   **nicht am Ende** angehängt, sondern **direkt nach dem Basisnamen, VOR
   der bisherigen Kürzel-Kette** eingefügt. Erstes Kürzel = zuletzt
   benutztes Tool; nach hinten (Dateiende) folgen die älteren; **am
   Dateiende steht das Kürzel des ERSTEN Modifikators**. Die Datei heißt
   die Werkzeug-Historie: `Vase-TexWellblech-S100165085-T45.gcode` = zuerst
   Twist 45°, dann Scale, zuletzt Textur „Wellblech".
5. **Keine fortlaufenden Versionsnummern** (überflüssig, seit die Marker
   eindeutig sind) – auch nicht „überall" bei anderen Tools.
6. **Grundregel für alle aktuellen und zukünftigen Generatoren, Tools und
   Modifikatoren**; Abläufe werden als einheitliche Konvention geführt
   (Konsistenz/Übersicht/Einfachheit).

## Implementierung (Kern: `tools/r2_output_names.py`)

Format: `<Basis>-<neuester Marker>-…-<ältester Marker>.gcode`

| Werkzeug | Marker | Beispiel |
|---|---|---|
| Scale (Einheit/Taper/Middle) | `S` + 3-stellige Gruppen | `S110`, `S120060`, `S100165085` |
| Twist | `T` + Grad, `Tm` bei negativen Grad | `T45`, `Tm45` |
| Mirror | `Mx` / `My` | `Mx` |
| Range | `R<from>to<to>` (+`F`/`K`) | `R2to8` |
| Cake-Cut | `CutU` / `CutL` | `CutU` |
| Textur | `Tex<PresetName>` (Camel) | `TexWellblech` |
| Blocks / Frames | `Blk…` / `Frm…` | `BlkX12Y34Z5N2` |

- `insert_marker(stem, mk)` setzt das neue Kürzel nach der Basis,
  `b_suffix(name)` hängt bei Kollision das große `B` an das NEUESTE
  Kürzel; `split_stem` liest Basis + Kette und migriert Altnamen
  (`V01_…`-Köpfe, `_TX`/`_S110-100`/`_TWR45`/`_MIRX`/`_CUT-U`/`_L2-8`-
  Endungen) in die Historie – alte Dateien hängen sauber an.
- Verdrahtet: Scale/Twist/Mirror (`r2_postproc`), Range, Texture
  (`name_hint` = gespeicherter Preset-Name, sonst Muster-Name), Cake
  (`r2_cake`), Blocks (`r2_blocks_print`), Frames (`r2_frame_plate`).
- Texture-Presets merken ihren Namen (`texture_preset_name`,
  SAVE_VARIABLE bei Load/Save) – der Marker ist also wirklich der
  Preset, mit dem generiert wurde.
- Ablage weiterhin überschreibsicher (atomarer `Output`-Hardlink,
  Kollision → B-Regel, nie Zähler, nie Überschreiben).

### Queue und Werkzeugketten (R2-2026-12-12.44)

Sichtbare Kettenergebnisse tragen die angewendeten Werkzeugmarker in der
üblichen Reihenfolge, auch nach Verzweigung und Neustart. Jede Mold-Platte
trägt ihre eigene Nummer; Cake-Hälften tragen `CutU` beziehungsweise `CutL`.
Der Textur-Presetname wird beim Hinzufügen zur Kette beziehungsweise bei der
Queue-Annahme eingefroren; ohne Preset dient der Mustername als Kennung.
Beim manuellen Wechsel des Musters wird ein alter Presetname gelöscht.

Dateisysteme begrenzen die Länge eines Dateinamens. Bei sehr langen Ketten
bleiben die neuesten Marker vollständig sichtbar; ältere Historie wird durch
`Hist` und einen deterministischen Kurzhash zusammengefasst. Damit sind auch
weitere Modifikationen möglich, ohne lange Namen oder vorhandene Dateien zu
überschreiben. Der Hash ist kein lesbarer Ersatz für die vollständige Historie.

### Direkt und Queue: Grundkörper und Funktionsteile (.63)

Formen, Dichtungen, Kabelbinder und Winkel/Verbinder schreiben jetzt auch
beim direkten Generatoraufruf kurze Namen mit Größenangaben und Marken
`Shape`, `Seal`, `Ties` beziehungsweise `Angle`. Queue und Direktaufruf
verwenden dieselben Namen; bei Kollision wird `B` am Marker ergänzt. Die
Ausgabe wird erst nach vollständigem Schreiben und Normalisieren atomar ohne
Überschreiben verlinkt. Abgebrochene oder fehlgeschlagene Zwischenstände
bleiben nicht als auswählbare G-Code-Datei zurück. Bereits vorhandene Dateien
und ältere gespeicherte Ausgabebelege werden nicht umbenannt.

Ein nachfolgender Modifikator behält die Generatormarke als ältere Historie,
z. B. `Cylinder40x40x3Vase-T15-Shape.gcode`. Bei Stromausfall können versteckte
Arbeitsdateien verbleiben; auf Dateisystemen ohne Hardlinks schlägt die
Veröffentlichung ausdrücklich fehl. Offline geprüft, kein Druckertest.

### StringArt direkt (.64)

Auch der direkte StringArt-Aufruf publiziert erst nach Fertigstellung atomar
und verwendet `Spiral-StringArt` oder den Bildnamen mit `-StringArt`; bei
Kollision steht `B` am Marker. Bei rechteckigen direkten Ausgaben bleiben die
Maße im Namen. Der Queuepfad behält seine etablierten Namen und die eigene
dauerhafte Publikation. Ein Stromausfall kann versteckte Arbeitsdateien
hinterlassen; bestehende Dateien werden nicht umbenannt.

### Bildgeneratoren direkt (.65)

Lithophane (flach/stehend), Stempel mit optionalem separatem Griff und
ColorPic veröffentlichen direkte Ergebnisse als `Bild-Litho`, `Bild-Stamp`,
`Bild-Handle` oder `Bild-ColorPic`, jeweils mit `B` am Marker bei Kollision.
Die Bildrevision wird beim Lesen und vor Veröffentlichung geprüft. Stempel
und Griff erhalten bei kollidierenden Paaren dieselbe B-Generation; bei
behandelten Fehlern werden eigene Links bestmöglich zurückgenommen. Ein
Stromausfall kann einen Teilsatz oder versteckte Arbeitsdateien hinterlassen.
Die dauerhafte Queue nutzt weiterhin ihre individuellen Platten und Belege.
Private Alt-Helfer sind nicht als öffentliche Namensmigration abgeschlossen.

### Kalibrierdateien direkt (.66)

Bridge, Resonanzdiagramme für Druck und Plot und Plot-Kalibrierung verwenden
`160mm30pct-Bridge`, `X-Resonance`, `X-ResonancePlot` und
`Calibration-Plot`. Kollisionen ergänzen `B` am Marker; spätere Modifier
behalten ihn. Dateien entstehen privat und werden nach der Nachbearbeitung
ohne Überschreiben veröffentlicht. Fehler melden sich statt eine halbfertige
Datei auszugeben. Versteckte Arbeitsdateien nach Stromausfall sind möglich.
Die bestehenden direkten Anfragen wurden nicht in eine dauerhafte Queue
umgebaut; Resonanz-CSV-Eingaben werden hier nicht revisionsgebunden eingefroren.

### Labels und Textstempel direkt (.67)

Auch direkte Labels, Textstempel und separate Griffe werden privat gebaut und
als `Text-Labels`, `Text-Stamp` oder `Text-Handle` ohne Überschreiben
veröffentlicht. Geteilte Platten tragen Marker `Labels1`, `Labels2` usw.;
bei Kollision erhält der gesamte direkt erzeugte Satz dieselbe B-Generation.
Aufgefangene Gruppenfehler rollen eigene Links bestmöglich zurück, Stromausfall
ist nicht gruppenatomar. Queue-Platten und -Griffe bleiben getrennte dauerhafte
Jobs und erhalten eigene Ausgabebelege. Altdateien werden nicht umbenannt.

### Plotter und Altanfragen (.68)

Gespeicherte Plot- und Textplot-Anfragen verwenden die Queue-Namen
`Bild-Plot.gcode`, die direkte Textkonvertierung ebenso; Kollision ergänzt `B`.
Der technische Bild-/Vektorkonverter gibt nur Zähler zurück und verlangt
daher ein ausdrücklich freies Ausgabeziel: eine Kollision wird gemeldet,
nicht automatisch an einem für den Aufrufer unbekannten Ort abgelegt.
Beide direkten Wege schreiben privat und überschreiben weder Quelle noch Ziel.
Alte Nonce-Anfragen werden nach Empfang wie neue Queuejobs eingefroren, sind
aber vor Empfang durch den Watcher weiterhin kein verlustfreier Kanal.

### Rahmen direkt (.69)

Direkte Rahmen verwenden nun wie die Queue `Rect50x60-Frame` oder
`Rect…-FrameP<Preset>`; Mehrplatten tragen die Nummer am Marker. Alle direkt
angeforderten Platten werden privat gebaut und gemeinsam ohne Überschreiben
publiziert. Eine Kollision gibt dem gesamten Satz dieselbe B-Generation.
Aufgefangene Fehler rollen eigene Links bestmöglich zurück; Stromausfall kann
einen Teilsatz oder versteckte Arbeitsdateien hinterlassen. Queueplatten
bleiben eigenständige dauerhafte Jobs. Der Hinweis am Ende einer direkt
erzeugten Platte nennt kein vorab geratenes Kollisionsziel mehr.

### Gussformen direkt (.70)

Direkte Formen behalten den Basisnamen und vorhandene Werkzeugmarker, z. B.
`Modell-Mold1-S110-Shape`; Blank Mold erzeugt seinen eigenen parametrischen
Grundkörper privat und verwendet z. B. `Medallion-Mold1`. Ein temporärer
Kontur-Grundkörper ist kein sichtbares Druckergebnis und wird entfernt; das
Metadatum `blank.file` ist deshalb `None`. Mehrere direkt erzeugte Platten
bekommen bei Kollision gemeinsam `B`, behandelte Fehler werden bestmöglich
zurückgerollt. Stromausfall ist nicht gruppenatomar. In der Queue bleiben die
Platten getrennte dauerhafte Jobs; alte Dateien werden nicht umbenannt.

### Schablonen, Collagen und Geschenkverpackungen direkt (.71)

Spray- und Collageplatten werden an die Bildrevision gebunden und nach
privater Fertigstellung als zusammenhängender Satz veröffentlicht: Kollision
an einer Platte ergänzt dieselbe B-Generation an allen Markern. Gefangene
Fehler rollen eigene Links bestmöglich zurück; bei Stromausfall können
Teilsätze oder versteckte Arbeitsdateien bleiben. Queueplatten behalten
eigene dauerhafte Jobs. Direkte Geschenkverpackungen verwenden nach
Normalisierung beschreibende Namen wie `Box30x30x30-Giftbox` und bei
Kollision `B`. Die mechanische Falt- und Verschlusspassung ist experimentell.

### Eingebaute Bausteine und Figuren direkt (.72)

Direkte parametrische Bausteine und Figuren nutzen beschreibende Marker
`Bricks` bzw. `Figures` mit Plattennummer. Alle angeforderten Platten werden
privat gebaut und ohne Überschreiben veröffentlicht; eine Kollision ergänzt
dieselbe B-Generation für den direkten Satz. Behandelte Fehler rollen eigene
Links bestmöglich zurück, Stromausfall kann Teilsätze und versteckte
Arbeitsdateien hinterlassen. Dauerhafte Queueplatten bleiben unabhängig.
Dies beweist weder Originalgeometrie noch mechanische Passung.

### Direkte G-Code-Bausteinsets (.73)

Direkte BrickKit-Platten werden privat vorbereitet und quellrevisionsgeprüft
mit `Kit`-Markern und einheitlicher B-Generation ohne Überschreiben
veröffentlicht. Bereits angenommene Queueplatten nutzen eigene eingefrorene
Quellen und bleiben unabhängig. Die Revisionsprüfung ist keine exklusive
Quellsperre; bei Stromausfall sind Teilsätze und versteckte Arbeitsdateien
möglich.

### Statusplot und Quellenprüfung (.74)

Statusplots liegen unter `Plot/R2-StatusPlot.gcode` und erhalten bei
Kollision B; die tatsächlich veröffentlichte Datei wird ausgewählt.
Direktes PHOTO-StringArt prüft die Bildrevision vor Veröffentlichung,
Resonanzdiagramme prüfen die CSV-Revision während des Einlesens. Diese
Prüfungen sind keine exklusive Sperre für Fremdprogramme.

## Offene Abarbeitung (Fein-Reinigung, gleiche Regel)

- Verbleibende direkte Generator-Alt-Stellen (`V%02d_…` + `_next_gen_version`):
  verbliebene Stellen einzeln auf die Konvention umstellen; Statusplot ist seit .74 umgestellt
  (keine V-Nummern, keine `_`, Marker-Kette). **Die Regel gilt ab
  jetzt auch für sie** – Schritt-folgt-Schritt, wie besprochen.
- Toolchain-Zwischennamen (`V%02d_`-Job-Arbeitsstände) sind intern
  (werden gelöscht); das ENDERGEBNIS trägt die volle Marker-Kette.
- Test-Pins der Alt-Formate (`test_release36_names` u. a.) im
  Test-Durchgang nachziehen (Testphase am Ende).


---

## Flow-Konvention 26.37 (zweite Grundregel, User-Vorgabe)

> „Wenn sich die Länge der Pfade ändert, muss der Flow neu berechnet
> werden – als Grundregel und Konvention für aktuelle und zukünftige
> Generatoren, Modifikationen und Tools einführen und durchsetzen."

**Regel:** Jedes Tool/jede Modifikation, die Pfadgeometrie ändert, MUSS
E/Flow je betroffenem Segment neu berechnen und sein Modell dokumentieren.

| Werkzeug | Flow-Modell | Status |
|---|---|---|
| Scale X/Y | E × sx·sy (Flächenfaktor = exaktes Volumen unter affiner Abbildung; Taper/Middle: lokaler Faktor) | vorhanden |
| Twist | Positive Materialextrusion folgt der Veränderung der XY-Pfadlänge; horizontale Starrrotation erhält die Länge, höhenveränderliche Pfade werden segmentiert | umgesetzt für unterstützte Bewegungen |
| Mirror | E × 1.0 (starr) | ok |
| Range/Cake | E × 1.0 (Zuschnitt, Längen bleiben) | ok |
| Texture BUMPS/FUZZY | Modell je nach Methode und Bewegung; keine pauschale Aussage über alle Texturpfade | siehe aktuelle Texturtests |
| **Texture DISPLACE** | **E × new_len/old_len je Sehne – relativ UND absolut (26.37)** | **umgesetzt** |
| Kette | jeder Schritt wendet sein Modell auf die Eingabe an | Konvention |

Physik: E = Länge × Breite × Höhe. Bleiben Breite/Höhe (Düse/Schicht),
folgt E der Länge; ScaleXY verwendet das dokumentierte lokale Flächenmodell.
Explizite Retracts und deren Wiederauffüllung werden separat bilanziert;
Firmware-Retracts lassen sich nicht aus E-Werten ableiten.
Kein Global-Override – pro Modifikator, in dessen Verantwortung.
Details + Quellen: `docs-notes/RESEARCH-DISPLACEMENT-TIEFENMAPS-KONTUREN.md` §8.

### Migration der 26.36-Pilotnamen

Bei alten `Texture-V…`, `Range-V…`, `Blocks-V…` und `Frames-V…`-Namen
wird nun auch das früher im Präfix stehende Werkzeug in die Markerkette
übernommen. Fehlende Parameter bleiben erkennbar unbekannt: `TexX`,
`Runknown`, `BlkX`, `FrmX`. Das sind keine rekonstruierten Werte. Ältere
lesbare Marker bleiben erhalten; bestehende Dateien werden nicht umbenannt.
