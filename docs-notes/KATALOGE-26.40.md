# 26.40 — Bricks-Originalkatalog und RC-Modellbau: tatsächlicher Umfang

## Neue Skripte, alte Aufträge

Beide am Nutzerauftrag angehängten Originalskripte sind unverändert unter
`imported-26.40/*.original.py.txt` gesichert, mit SHA-256 im neuen Regressionstest.
Die ausführbaren Adapter liegen unter denselben Basisnamen in `tools/`.
Originalentwurf korrigiert: kein `input()` beim Import, kein Netzwerk auf Import,
keine 25-Treffer-Grenze, echte Pagination/Cache/Force-Semantik, tatsächliche
RC-Defaultbranches und unveränderliche Commit-/Blob-IDs.

**Das ersetzt nicht die alten Aufgabenlisten.** Verbindlich gemeinsam:
REGISTER-81, die 24 A38-Restpakete samt Analyse-Quellenindex, MASTER-TODO und
C39-01..13/B39-ALL. Die neue Arbeit trägt zu A38-02/-04/-06 und B39-ALL bei,
behauptet aber keine Vollabnahme dieser Gruppen. Besonders C39-09..12
(Kalibrierdruck-Steuerung/Mesh/Adhäsion) bleibt echte nächste Offline-Arbeit.
Zusätzlich tatsächlich behoben: STOP/SKIP wird jetzt auch innerhalb des
Busy-Yield-Wartens der globalen Generatorqueue geprüft (A38-06-Teilpfad).
Vorher wartete ein bereits pausierender Job trotz STOP bis der Drucker idle war.
Die neue Gegenprobe hält den Busy-Zustand dauerhaft und verlangt den Abbruch.

## Was Rebrickable und LDraw wirklich liefern

- Vollständig paginierter Abruf der **Teile-, Farb- und Set-Metadaten** in eine
  lokale SQLite-Datenbank; kein 10-/25-/1000-Zeilen-Snapshot als Gesamtkatalog.
- Botanicals: alle tatsächlich vorhandenen Setdatensätze aus dynamisch erkanntem
  Theme **inklusive Unterthemes**, ergänzt um im gelieferten Seed benannte IDs,
  sofern diese tatsächlich in der Quelle existieren. Keine erfundenen Zukunfts-
  Setdaten aus Namen in einer Pythonliste. Nicht auf 25 adaptierte Pflanzen begrenzt.
- Originalset-Stücklisten werden auf Anforderung vollständig paginiert geladen.
  Teile-ID, Farbe und Anzahl bleiben; Reservebauteile explizit erfasst, aber beim
  Kit-Hinzufügen nicht ungefragt als erforderliche Montagebauteile vervielfacht.
- Teileauswahl führt in die persistente interne Bricks-Teileliste (ID+Farbe),
  gleiche Kombinationen werden zusammengezählt. Figurenbestandteile sind
  reguläre Teile, der alte generische Figuren-Generator ist nicht mehr aktiv
  im Menü. Ein gesonderter kompletter Minifiguren-Inventaradapter fehlt noch.
- Geometrie kommt **nicht von Rebrickable**, sondern separat aus LDraw. Eindeutige
  externe LDraw-ID verwenden; sonst ausschließlich exakte Nummer versuchen.
  Bei mehreren möglichen Varianten keine zufällige erste auswählen.
- Rekursive Type-1-Transformationen, Type-3/4-Flächen, Unterteile und Primitives
  werden tatsächlich aufgelöst. 1 LDraw-Einheit = 0.4mm; Achse passend nach Z-oben.
  Abhängigkeiten mit Hash/URL/Lizenz-/Autorenzeilen im Modellmanifest.
- Nur tatsächlich vorhandene Flächen werden als OBJ ausgegeben. Kein generischer
  Brick oder Blütenersatz. Fehlende Geometrie/Dependency blockiert den gesamten
  Modelljob, teilweise neue Ausgaben werden entfernt; frühere Ausgaben bleiben.

**Grenzen:** Rebrickable-Set-BOM enthält keine originalen Montage-Transforms.
LDraw-Einzelteilflächen sind nicht automatisch wasserdichte Druckkörper und
beweisen weder elastischen Clutch noch Clips/Kugelgelenke oder Finnenstützen.
Der Export erzeugt **eine OBJ je eindeutiger Teil/Farbzeile plus Mengenmanifest**,
nicht automatisch 200 bereits platzierte/slicte Bauteile. Die Zahl bleibt im BOM
explizit erhalten. Automatisches Plattenpacken, Slice/Supports und komplette
Originalmontage bleiben Umsetzung/Abnahme, keine „alle Botanicals fertig“-Meldung.

## RC-Modellbau

Separates Tools-Menü **RC Modellbau**, eigener persistenter Teilekorb, dieselbe
Queue/Bestätigung/Versionierung wie Bricks. Alle sechs gelieferten öffentlichen
GitHub-Quellen werden live geprüft; Repositories/Defaultbranch, Commit/Tree/Blob,
Pfad und deklarierte Lizenz erfasst. Ein abgeschnittener rekursiver GitHub-Tree
wird über Untertrees vollständig nachgeladen oder der Refresh scheitert sichtbar.
Keine ersten 25 Dateien als vermeintlich gesamter Katalog.

Live-Quellenprüfung ohne Token: **288 Asset-/BOM-Kandidaten aus sechs Quellen**;
Commitbelege in `verification-26.40/rc-live-sources.json`. Das sind nicht 288
verifizierte druckbare Teile. CAD/BOM-Quellen bleiben referenzierbar, sind aber
nicht ohne passenden Adapter als Druckmesh auswählbar.

OBJ und tatsächliche ASCII-/Binär-STL-Eingaben können zu validiertem OBJ
übernommen werden (kein reaktivierter universeller STL-Export). Git-Blob-Hash
vor Nutzung geprüft; Dateinamenkollisionen über Quell-/Pfad-ID getrennt.
STEP/3MF und BOM-Tabellen sind noch keine universell verarbeiteten Modelle.
RC-Setansicht zeigt **Quellenkollektionen**; diese besitzen keine verifizierte
Kit-Stückliste/Mengen/Alternativen. Derzeit keine automatische Behauptung oder
Ausgabe eines vollständigen RC-Kits aus allen gefundenen Dateien.

## LCD-Bedienung und zwei Warteschlangen-Ebenen

- `Tools > Bricks > Katalog`: Teile, Sets, Farben öffnen, dann Seitenansicht.
  Acht Einträge pro Seite, beliebig weiterblättern. Farbe anklicken übernimmt
  deren Quell-ID; alternativ Farb-ID-Eingabe. Anzahl vor Teile-/Setpick einstellen.
- Teilepick fügt der internen Liste hinzu. Setpick zweimal fügt echte Stückliste
  hinzu. `Teileliste` zeigt Menge, blätterbare Einträge, Entfernen des letzten
  Eintrags und zweifach bestätigtes Leeren. Bricks und RC sind unabhängig.
- `Tools > Bricks > Botanicals`: Einstieg in **alle Quell-Sets**; die Auswahl
  erfolgt in derselben Katalog-Seitenansicht, keine zweite festgeschriebene Liste.
- `Tools > Bricks > Sets / Kits` oeffnet die originalen Quellinventare separat vom Teilekatalog.
- Bestehende Kits-G-Codekonvertierung bleibt separat erhalten; nicht mit den
  originalen Setinventaren verwechseln. Alter nativer Katalog, dessen Create-/
  Skalier-/Presetzweige und alte Figuren sind deaktiviert, nicht Daten gelöscht.
  Alte `brick_jobs`/Dateien/Console-APIs bleiben als Kompatibilität erhalten;
  synthetische B2x4-Codes werden nicht heimlich in Originalnummern umgeschrieben.
- `OBJ + BOM > 2x`: unveränderlicher Teilelisten-Snapshot wird in die **globale**
  `_spawn_job`-Queue eingereiht. Übliche Idle-/RAM-/STOP-/SKIP-/Registryregeln
  gelten. Fehlender Quellkey/Geometrie wird Fehler, nicht „fertig“.
- Ein bereits ausstehender LCD-Auftrag wird nicht von weiteren schnellen Klicks
  überschrieben; es gibt Wartefeedback. Nach absichtlichem globalem Queue-Clear
  kann `System > Kataloge > Anfrage entsperren` freigeben, nur bei leerer/inaktiver
  globaler Queue. Neustart führt gespeicherte Requests nicht erneut aus.
- Führende Vnn-Ordner verhindern Überschreiben. OBJ/BOM ist **MODEL ONLY**, kein
  Auto-Select, kein Druckstart. Danach eigenständiger Slice-/Supportschritt nötig.

## Einrichtung, Datenschutz, Aktualisierung

`setup.sh` und `update.sh` bieten im interaktiven Terminal die optionale
Rebrickable-Einrichtung an; unattended/`--check` melden nur den Status und
blockieren nicht auf einem `input()`. Schlüssel wird **verdeckt** eingegeben,
privat 0600 in `~/.config/r2-catalog/settings.json` gespeichert. Als Watcher-Servicebenutzer ausfuehren, nicht root; ein sudo/root-Aufruf speichert keinen Schluessel fuer den falschen Benutzer. Kein Schlüssel
in Chat/Git/G-Code; vorhandene GitHub-Anmeldung wird nicht kopiert oder verlangt.
Öffentliche RC-Daten sind ohne Token erreichbar, unterliegen aber GitHub-Limits.

```sh
python3 tools/r2_catalog_cli.py setup
python3 tools/r2_catalog_cli.py setup --check
python3 tools/r2_catalog_cli.py browse --domain bricks --kind parts --query frog
python3 tools/r2_catalog_cli.py refresh --domain bricks --force
```

CLI-Refresh ist reine Datenverwaltung, keine Modellgenerierung. Am Drucker
Kataloge bevorzugt über `System > Kataloge` erneuern: normale Generatorqueue
respektiert Druckpriorität. Intervall 0=AUS oder 24..720h, Neustartrefresh separat
standardmäßig AUS. Updateversuche dauerhaft zeitlich begrenzt, keine wiederholte
Netzwerkflut bei jeder Pollrunde. Normales Erneuern nutzt Seiten-Cache; FORCE
holt tatsächlich neu. Fehlgeschlagener Gesamtrefresh erhält alten DB-Stand,
bereits geladene Seiten können einen späteren Versuch beschleunigen.

Cache/DB/Snapshots: `~/.local/share/r2-catalog/`; alternativ `R2_CATALOG_HOME`.
Configpfad alternativ `R2_CATALOG_CONFIG`, Key auch `REBRICKABLE_API_KEY`.
`.cache/`, lokale `.env*`/Settings sind ignoriert. Keine Bibliotheks-/Assetbatches
im ZIP. HTTP-Timeout 20s, maximal 32MiB pro Antwort und 50000 Dreiecke pro Mesh,
keine still gekürzte Erfolgsausgabe bei Limits.

## Offen und nicht ausgelagert

Live-Rebrickable-/LDraw-Abnahme hier mangels erlaubtem Netzzugriff/privatem
Nutzerkey nicht möglich. API-Pagination/Cache/Inventar und Geometrie sind mit
unabhängigen Fixtures getestet; das ist keine Behauptung eines bereits komplett
heruntergeladenen Originalkatalogs. Original-Montage, Minifigureninventare,
RC-Kit-BOM-Adapter, automatisches druckfähiges Layout/Slicing, LCD-Volltextsuche
(statt CLI/Console QUERY), Druckpassung und Lizenzfreigaben pro Quelle bleiben
explizite Restarbeit. Bestehende Analyse-/Kalibrieraufträge bleiben parallel
verbindlich; neue Anhänge setzen sie nicht zurück.


Zusätzlicher realer Geometriebeleg: ein unverändertes Quellenmodell (XT30-Mount)
via Git-Blob geladen und als OBJ mit **2360 Flächen** unabhängig wieder eingelesen;
Bounds und Hash in `verification-26.40/rc-live-model-proof.json`. Fremdes Asset
bleibt ausschließlich im ignorierten lokalen Testcache, nicht im ZIP/Git.
Das beweist weder Einheiten/Tragfähigkeit noch Flug-/Fahrbetriebssicherheit.
Carbonplatten/CNC-/Strukturdateien aus RC-Repositories sind insbesondere nicht
allein wegen einer STL-Endung als sicher druckbare Ersatzbauteile anzusehen.
