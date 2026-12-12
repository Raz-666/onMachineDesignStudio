# .105 – Duesen, Display, Uploads und ehrlicher Botanicals-Stand

## Tatsaechliche Codeaenderungen

- Gemeinsamer numerischer Duese/Schicht-Vertrag fuer Bricks und Blocks:
  0.2..1.0 mm, einschliesslich gewuenschter0.2/0.4/0.6 und bisheriger0.3.
  Linienbreite1.08*Duese, keine kuenstliche0.4-mm-Untergrenze bei Blocks.
  0.08 <= Schicht <= min(0.32,0.8*Duese); Standard ohne gespeicherte Vorgabe
  bei0.2:0.12mm, sonst0.2mm. Zu hohe gespeicherte Schicht abweisen, nicht
  unbemerkt umdeuten. Kleindetails/Support/Originalbezug/Budgets weiter geprueft.
- Blocks: Zellbandhoehe in ganze Schichten teilen, tatsaechliche Schicht in
  Header UND Extrusion. Exakte Band-/Gesamthoehe statt ceil-Ueberschreitung.
  Wandbahnen um halbe Linienbreite EINRUECKEN, Raster durch gelochte Innenmaske,
  keine Fuellverbindung durch Loecher. Verschachtelte Inseln erhalten.
  Direktdruck benoetigt jetzt das bereits fuer Original-Bricks verwendete
  Shapely/GEOS (`python3-shapely` auf Debian/Pi); STL/OBJ-Export bleibt davon unabhaengig.
  Alle Pfade gegen Bewegungsbudget und Bettgrenze; Cancel vor Veroeffentlichung.
- Die reale Watcher-Konfigurationsduese erreicht jetzt auch Blocks in einer
  Werkzeugkette, nicht mehr der hartcodierte0.4-Default des Adapters.
  Fuer Blocks liest der Host auch begrenzte Konfig-Includes und verweigert
  fehlende/ungueltige Duese statt auf0.4/0.6 zurueckzufallen. Kein alter Cache.
- LCD: unter Tools/Bricks, Botanicals, Original-Teileliste und Pre-Print/Blocks
  stehen `Duese: ...mm (cfg)` und `Fein: 0.2mm empf.`. Druecken erklaert per
  PARTS_NOZZLE_INFO die physische Umruestung/Konfiguration/Kalibrierung.
  KEIN vorgetaeuschter Hardwarewechsel durch eine gespeicherte Menuezahl.
  Original-Bricks-Schichtgrenze dynamisch zur Konfigurationsduese.
- Offline-Intake `r2_part_uploads.py`: erkennt STL/ZIP trotz PNG-Endung,
  binaeres UND ASCII-STL, Hash/Topologie, ZIP-CRC, Pfad-/Symlink-/Duplikat-/
  Entpackbudgetkontrollen. Keine Extraktion/Ausfuehrung/Geometriereparatur.
- `botanicals_dependencies.py`: reproduzierbare Teileabhaengigkeiten aus dem
  vorhandenen Inventar-Snapshot, keine Druckfertigkeit daraus ableiten.

## Was die gelieferten Teile jetzt leisten – und was nicht

Beide einzeln hochgeladenen Dateien sind echte binaere STL und nun bytegleich
unter `reference-models/thall72/` mit richtiger Endung enthalten. Je ein
zusammenhaengender Koerper, keine offenen/nichtmanifold Kanten, keine doppelte
oder degenerierte Flaeche, konsistente Dreieckswindung. Gespeicherte Normalen
weichen von geometrischen Normalen ab; keine Koordinaten/Flaechen geaendert.
Selbstschnitte nicht geprueft. Nicht automatisch als LDraw-Original ausgeben.

Realer begrenzter AUTO-Versuch des direkten Planers mit0.2/0.12/PLA/MODEL:
32607: Schnitt-/Materialorientierung bzw. Kantenkollaps im vorhandenen Planer.
93061: zu kleine Querschnittskomponenten in zwei Lagen, in weiterer Lage
ungeloeste Abstuetzung. Achsensuchbudget unveraendert; restliche Lagen nicht
als vollstaendig untersucht ausgeben. Vollstaendige Versuchsdetails in
`upload-plan-probe.jsonl`. Keine Druckdatei, keine Behauptung die STL sei
unbrauchbar. Naechster Teileschritt: explizite lokale Quellenvariante samt
unabhaengigem Quellbezug und STL-Schnittpfad, nicht Toleranzen vergroessern.

Minifigur: echtes ZIP,15 STL-Dateien mit hp/lp/v2-Varianten plus1 PDF.
Die Varianten unterscheiden sich teilweise auch in Abmessungen/Volumen,
nicht nur der Dreieckszahl; daher nicht blind miteinander kombinieren.
Alle15 Topologieaudits ohne offene/nichtmanifold Kanten, Windungsfehler oder
Degenerationen. Keine Selbstschnitt-/Druck-/Montagefreigabe. Lokal erhalten,
nicht als automatisch fertige Figur eingetragen. Lizenz bewusst separat.

## Botanicals: die zwei Teile waren NICHT der gesamte Restbestand

61 Eintraege im gespeicherten Katalog,48 Inventare,13 Inventare fehlen.
Vollstaendig erzeugtes Druckpaket bisher **1: Micro Peace Lily6614217-1**,
46 Exemplare/16 Teile-Farbpositionen/15 G-Codes, bestehendes0.3-mm-Paket .71.
Kein physisch gedruckter/montierter Satz nachgewiesen. Kein neuer Komplettlauf
aller61 in .105. Historische .67-Statusliste plus neuere Lily-Nachweise:
1 GENERATED,24 BLOCKED,23 NOT_VERIFIED,13 MISSING_INVENTORY; die aelteren
Einzelsperren sind keine frische Diagnose mit dem heutigen Code.

Micro Orchid6569161-1:15 Teile-Farbpositionen/39 Exemplare, davon32607 x8
und93061 x1. Dort waren diese zwei Teile zuletzt die verbliebenen Sperren;
13 andere Positionen sind NICHT gleichbedeutend mit13 fertigen Saetzen.

Im vorhandenen Inventar-Snapshot enthalten20 Sets mindestens eines der
beiden Teile:32607 in20 Sets/385 Exemplaren,93061 in3 Sets/31 Exemplaren.
Fuer die13 fehlenden Inventare ist die Abhaengigkeit unbekannt. Die Loesung
beider Teile ist hilfreich, schliesst aber andere Fehler/fehlende Geometrien
und nicht untersuchte Teile nicht mit ab.

| Set | Name | 32607 | 93061 |
|---|---|---:|---:|
| 10280-1 | Blumenstrauß | 43 | 0 |
| 10281-1 | Bonsai-Baum | 33 | 0 |
| 10309-1 | Sukkulenten | 4 | 0 |
| 10313-1 | Wildblumenstrauß | 41 | 0 |
| 10314-1 | Trockenblumengesteck | 31 | 0 |
| 10329-1 | Mini-Pflanzen | 4 | 0 |
| 10342-1 | Schöner rosafarbener Blumenstrauß | 6 | 24 |
| 10343-1 | Mini-Orchidee | 10 | 0 |
| 10345-1 | Blumenarrangement | 6 | 0 |
| 10347-1 | Kleiner Sommerstrauß | 32 | 0 |
| 10368-1 | Chrysantheme | 5 | 0 |
| 10373-1 | Mini Bonsai Trees | 36 | 0 |
| 11502-1 | Sonnenblumenstrauß | 10 | 0 |
| 11503-1 | Blumen an der Wand | 8 | 0 |
| 40524-1 | Sonnenblumen | 24 | 0 |
| 40725-1 | Kirschblüten | 32 | 0 |
| 5009934-1 | Dragonfly Garden | 24 | 6 |
| 6557637-1 | Flowercard | 10 | 0 |
| 6569161-1 | Micro Orchid | 8 | 1 |
| 40683-1 | Blumenrankgitter | 18 | 0 |

## Herkunft und Lizenz

Printables-Autorprofil und die drei konkreten Modellseiten gelesen, siehe
`verification-26.105/printables-provenance.json`. Die beiden Teile zeigen
CC0-1.0; das Minifigurmodell und sein mitgeliefertes PDF dagegen CC-BY-NC-SA4.0.
Keine pauschale freie Lizenz fuer alle Modelle des Profils angenommen.
Uploads NICHT unabhaengig mit Webdownload verglichen. Attribution/Links:
`reference-models/thall72/README.md`. Keine automatische Downloads im Drucker.

## Gezielte Tests statt jedes Mal derselben lokalen Vollqualifikation

Neue Tests erzeugen echte G-Code-Bytes fuer0.2/0.4/0.6, pruefen Linien/E,
Loecher/Inseln, Z-Hoehe, Schichtgrenze, Display, Duesenuebergabe in Ketten,
Cancel/Budget/keine Teilausgabe und Upload-Grenzen. Gezielter Nachlauf der
betroffenen Blocks-/Bricks-/Support-/Batchpfade in beiden Shapely-Umgebungen.
Makro-/Konfig-/Menueexport-/Goldenpruefung wegen geaenderter LCD-/Watcherpfade.
Die volle CI bleibt einmal auf GitHub aktiv; keine erneute lokale603x2-
Kalibrierungsbatterie als vermeintliche neue Featurearbeit. Konkrete Resultate
in `verification-26.105/`, laufende CI nicht als bestanden bezeichnen.

Die Software schreibt neue Pfade; Tests bestaetigen begrenzte Vertraege,
keine Hardware- oder Komplettabnahme. Blocks bleibt ein belegtes Occupancy-
Werkzeug, kein universeller CAD-/Support-Slicer. Profil-Schema-/Zahlenpruefung,
Gesamtkonzept/HW-Feldabnahme und restliche Botanicals bleiben offen.
