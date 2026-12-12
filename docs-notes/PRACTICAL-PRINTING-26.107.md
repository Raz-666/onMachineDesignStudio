# .107 – Stücklisten erweitern, fehlende Geometrie ergänzen, Produktion fortsetzen

Grundbedienung, Minifig-Lizenzen und Sicherheitsgrenzen aus
[.106](PRACTICAL-PRINTING-26.106.md) bleiben. Dies ist eine **begrenzte
Praxisfortsetzung**, keine Freigabe aller Originalsets oder Systemaufgaben.

## Einrichtung ohne LCD-Download

```sh
python3 tools/r2_practical.py setup --sources
# optional: lokal bereits geladenes Originalarchiv statt Download
python3 tools/r2_practical_sources.py --archive /pfad/brickarchitect_ldraw.zip
```

`setup.sh` fragt ausdrücklich nach. `--check`/LCD installieren nichts.
Zusätzlich zum unverändert gepinnten Cura-WASM-Slicer wird das LDraw-Paket
`ressources/brickarchitect_ldraw.zip` aus `sdu07git/BrickLabo` verwendet,
Revision `41e660b9b8f09cba9a21b7a7611a6e702abb66d0`, SHA256
`0917f6d44b9c603fc7ede0b654223e87a4b15c87210a1bda2ab18a6aed6c487c`.
604 DAT-Dateien behalten ihre Autoren und CC-BY-Lizenztexte; dazu sieben
Lizenz-/Herkunftsdateien. Vor Installation werden Archivhash, Größen, Pfade
und Lizenzkopf geprüft. Keine Skriptausführung, keine allgemeine ZIP-Extraktion.
Jede genutzte lokale Datei wird erneut gehasht und ihre Herkunft im Manifest
vermerkt. Offizielle Bibliotheksquellen werden nicht überschrieben; die
zusätzlichen Dateien gelten weiterhin als **ergänzende/inoffizielle Quellen**.

## Tatsächliche Inventarerweiterung: 48 → 56 von 61

Die bisherigen 48 nichtleeren Stücklisten bleiben unverändert. Aus den
CSV-ZIPs derselben festgehaltenen Repository-Revision kommen acht hinzu:

| Eintrag | Teile ohne Ersatzteile | Grundlage |
|---|---:|---|
| 40916-1 | 310 | Inventar324902 |
| 11505-1 | 806 | Inventar334291 |
| 11506-1 | 253 | Inventar329450 |
| 11511-1 | 259 | Inventar334292 |
| 11514-1 | 171 | Inventar334293 |
| 5009239-1 | 1529 | 10309-1 + 10329-1, je1 |
| 5009240-1 | 1695 | 10280-1 + 10313-1, je1 |
| 66809-1 | 599 | 10343-1 + 10344-1, je1 |

Keine Ableitung aus beworbenen Produktteilzahlen. `inventory_parts` wird
streamend gelesen; Ersatzteile ausgeschlossen, echte Bundlebeziehungen aus
`inventory_sets` expandiert und Farbdaten übernommen. Enthaltene Minifiguren
werden nicht still weggelassen: ein solcher Import bleibt bis zur gesonderten
Expansion unvollständig. Eingefrorener Snapshot samt Eingabehashes:
`verification-26.107/botanicals-snapshot.json.xz`.

10371-1 hat zwar einen Metadateneintrag, aber keine veröffentlichten Teile.
11515-1, 11516-1, 11519-1 und 11522-1 fehlen. **Diese fünf bleiben offen.**
Der Live-Katalog expandiert jetzt ebenfalls leere Bundle-Inventare über die
API-Kindsetbeziehung, mit Tiefen-/Mengen-/Zyklusschutz und unverändert atomarer
Übernahme in den Warenkorb. Keine geratenen Ersatzsets.

## Geometrie: transparente praktische Alternativen

Die ergänzende Quelle löst unter anderem7096,6331,5058,5151,5717,5489,
5532,7302,7613,7905 und40145 exakt per Nummer auf. Explizite LDraw-Schlüssel
belegen64567→64567a und75c20→76276. Bedruckte `pr`/`pat`-IDs dürfen auf ihre
unbedruckte Basis fallen; Requested- und Basis-ID bleiben im Manifest.
13591→30088 ist **keine exakte Aliasgeometrie**, sondern die explizite
Rebrickable-A-Alternative mit runder/dünner statt eckiger/dicker Abzug-/Basisform.
Sie ist als `practical-alternate-mold` markiert. Keine pauschale Umstellung aller
Mould-Varianten:7033/88489 und weitere echte Formunterschiede bleiben offen.

Der gegen den Snapshot ausgeführte Quelltest findet593 von601 verschiedenen
IDs, nicht593 druck-/montagegeprüfte Teile. Noch fehlend:5320,54001pr0002,
69948,7033,73590c03a,88489,89680,98560. Fehlende Quelle stoppt den ganzen
betroffenen Job; kein ähnliches Ersatzteil oder ausführbarer Teilsatz.
Unlizenzierte gefundene DATs werden nicht übernommen.

## Fortsetzen statt alles neu rechnen

- Neue Farbplatten enthalten höchstens **acht Instanzen**, statt32. Jede Kopie
  der angeforderten Stückliste bleibt genau einmal enthalten. Mehr Dateien,
  aber kleinere Einzelslices. Geometrie gleicher IDs wird pro Job einmal geladen.
- `r2_practical_batch.py` unterstützt JSON/XZ-Snapshots, eine exklusive
  Produktionssperre, `--stop-file`, SIGINT/SIGTERM und Wiederaufnahme.
- Vollständige ältere Jobs bleiben unverändert. Wiederverwendung prüft BOM,
  jede nummerierte Kopie, Farbe, G-Code-Hash, Engine-Paket und tatsächliches
  vollständiges Slicerprofil. Alte Jobs ohne Profilhash brauchen alle erhaltenen
  `.request.json`-Dateien. Ein bloßer früherer Producer-Hash genügt nicht.
- Privater Rohslice-Cache: SHA bindet STL-Bytes, vollständige Einstellungen,
  Engine-Paket und Node-Adapter. Max512MiB, Speicherreserve, Ausgabebytehash.
  Treffer werden erneut durch Bewegungs-/Extrusionsprüfung und Wrapper geführt.
  Kein direkt auswählbarer G-Code-Teilsatz. Bei Platzmangel wird nicht gecacht.
- Einzelne G-Codes werden erst veröffentlicht, wenn der **ganze Job** stimmt.
  Beispielbett220×220×250, PLA1.75, Düse0.2, Schicht0.12 sind keine automatisch
  aus einem verbundenen Drucker gewonnenen Werte. Kein Autostart.

## Abgegrenzter tatsächlicher Druckstand

Das neue Druckarchiv enthält **15 vollständige Jobs / 136 G-Code-Dateien**.
Die bisherigen elf .106-Jobs bleiben unverändert. Neu enthalten:

| Job | Teile | Farbplatten |
|---|---:|---:|
| 40461-1 | 111 | 11 |
| 6557637-1 | 30 | 9 |
| 40460-1 | 120 | 18 |
| 11514-1 Cosmos Flowers | 171 | 27 |

Cosmos:33 Stücklistenpositionen und2.466.561 tatsächliche Extrusionsbewegungen.
Dessen neu erschlossene Stückliste wurde also nicht nur importiert, sondern
als ganzer Praxis-Druckjob erzeugt. Der Archivcheck prüft die Bewegungen jedes
enthaltenen Jobs erneut; frühere veröffentlichte Bytes werden nicht verändert.

Aktuelle vollständige Druckjobs/Dateien sind ausschließlich durch
`verification-26.107/actual-production.json` bzw. den getrennten Druck-ZIP-Beleg
bestimmt. 56 verfügbare Stücklisten bedeuten ausdrücklich **nicht**56 fertige
Drucksets. Weitere Produktion läuft; physischer Druck, Stützenentfernung,
Passprobe und Montage bleiben unbestätigt.
