# R2-2026-11-26.40 — Quellkatalog-/Modellintegration, kein Backlog-Abschluss

Basis: .39 `fcda4bc56e736452f1c1312a9303eab3066fa67d`, gemergt in PR45.
Aktiver Branch bleibt unverändert, kein Reset/Forcepush/Stash-Pop. Alter
Recovery-Stash und alle **39** bisherigen nummerierten ZIPs bleiben erhalten.
Keine Verbindung zu einem Drucker, keine Bewegung/Heizung/Configinstallation.

## Tatsächliche Implementierung

- Gelieferte Skripte unverändert mit Hashbeleg archiviert; ausführbare Adapter
  importieren ohne Prompt/Netzwerk. Gemeinsame stdlib-/SQLite-Infrastruktur,
  kein zusätzlicher Python-Dependencybedarf auf dem Pi.
- Rebrickable Teile/Farben/Sets vollständig paginiert, Botanical-Theme inklusive
  Nachfahren und tatsächlich vorhandene Seed-Sets; Set-BOM mit Farben/Mengen,
  Reserveflag und Beiträgen je Originalset. Doppelte Inventarzeilen und gemeinsam
  genutzte Teile verlieren weder Menge noch Setzuordnung.
- Rekursive LDraw-Geometrie, Matrix-/Einheiten-/Unterdatei-/Primitivauflösung,
  Abhängigkeitshashes/URL/Quellhinweise; keine ähnlichen Ersatzteile bei Lücken.
- RC: alle sechs Nutzerquellen; tatsächliche Defaultbranch, unveränderliche
  Commit-/Tree-/Blobidentität, kompletter Tree-Fallback, Lizenzmetadaten. Keine
  25-Treffer-Abschneidung oder Dateibasename-Kollision. OBJ oder STL-Eingabe
  nach OBJ, nicht Wiederbelebung des zurückgestellten universellen STL-Exports.
- Persistente getrennte Bricks-/RC-Teilelisten, acht LCD-Zeilen pro Seite,
  Farbauswahl, Anzahl, letzte Zeile löschen/2x leeren. Export friert Inhalt ein,
  bindet Bestätigung an Snapshot und nutzt dieselbe globale Idle-/RAM-/Registry-
  und Cancel-Queue. Eine ausstehende UI-Anfrage kann nicht still überschrieben
  werden; Queue-Clear-Entsperrung nur bei leerer/inaktiver Queue.
- Führende Vnn-Modellordner, eine OBJ je eindeutiger ID/Farbe plus Mengenmanifest,
  keine alte Ausgabe überschrieben; Fehler/Cancel entfernt nur eigenen Neubau.
  MODEL ONLY, nie Auto-Select/Start oder Behauptung druckfertiger G-Code.
- Aktiver alter nativer Katalog/Figurenzweig deaktiviert, Code/Benutzerdaten/
  Consolekompatibilität erhalten. Botanicals separater Originalset-Einstieg,
  RC eigener Tools-Zweig. Bestehende BrickKit-Konvertierung aus G-Code bleibt
  erhalten und ausdrücklich von originalen Setinventaren unterschieden.
- Setup/update: optionaler verdeckter Terminal-Keydialog, privates 0600-JSON,
  unattended/check ohne Prompt; root speichert keinen Key für falschen Benutzer.
  System-Refresh/Force und opt-in Intervall/Watcher-Neustartrefresh, beide Auto-
  Optionen AUS. Kein Replay gespeicherter Modelljobs nach Neustart.
- **Älterer Rest A38-06 tatsächlich angefasst:** STOP/SKIP im Busy-Yield-Warten
  der globalen Queue bricht nun auch bei weiterhin beschäftigtem Drucker ab.
  Gegenprobe verlangt Abbruch bei dauerhaftem/mehrfach bestätigtem Busy statt
  nur das Vorhandensein des Kill-Strings zu prüfen.

## Was NICHT als erledigt bezeichnet wird

Siehe `KATALOGE-26.40.md` und verbindliche `GENERATOR-GRUNDREGELN.md`.
Alle Register-81-/Analyse-A38-/C39-Aufträge bleiben erhalten, keine neuen Anhänge
setzen alte Aufgaben zurück. Noch Offline-Produktarbeit, nicht „nur Hardware“:

- C39-09..12: echte steuerbare Kalibrierungs-SD-Jobs, Cancel/Pause/Babystepping/
  Live-Fan, Mesh-/Start-/Erstschicht-/Brimvertrag für alle Kalibrierungen.
- Exakte Originalmontage/Verbindungstransformationen aller Botanicals; fehlende
  Geometrien, Finnen-/Clip-/Gelenkstrategie, wasserdichte Körper, Plattenlayout/
  Slicing. Ein Original-BOM plus Originalteilflächen beweist noch keinen fertigen
  Originalnachbau. Keine starre Auswahl von 25 adaptierten Pflanzen als Umfang.
- Verifizierte RC-Kit-Stücklisten/Mengen/Alternativen und STEP-/3MF-/BOM-Adapter;
  Quellenkollektionen werden nicht als komplette, sichere Kits ausgegeben.
- Separate Minifiguren-Inventare, vollständige LCD-Suche, gesamte Altgenerator-
  Lifecycle-/Atomizitätsmatrix und die übrigen 24 Analyse-Restpakete.

## Externe/offline Belege sauber trennen

**Real öffentlich abgerufen:** sechs GitHub-Quellen mit **288 Asset-/BOM-
Kandidaten**, nicht 288 freigegebene Druckteile. Ein tatsächliches RC-Quellenmesh
als OBJ geschrieben und unabhängig mit **2360 Flächen** rückgelesen. Git-Blob-
Identität, Modellhash und Bounds protokolliert. Fremde Geometrie ausschließlich
in ignoriertem lokalen Cache; im Git/ZIP nur Metadatennachweise. NOASSERTION-
Lizenz, unbestätigte Einheiten/Tragfähigkeit werden nicht in Freigabe umgedeutet.

**Nicht live erreichbar:** Rebrickable/LDraw in dieser eingeschränkten Sandbox;
kein privater Nutzerkey verlangt/verwendet. Pagination, Keygrenze, Transaktionen,
Inventare und Geometrie mit deterministischen unabhängigen Fixtures geprüft.
Keine Behauptung, der gesamte Originalkatalog liege bereits heruntergeladen vor.

## Regressionsprüfung und Erstlaufbefunde

Neue Suite `test_release40_catalogues.py`: **30 Tests** für vollständige Seiten,
Theme-Nachfahren, Figurenbestandteile, SQL-Rollback, Farbmengen/Setbeiträge,
LDraw-Matrizen/Primitives/Zyklen/Fehler, RC-Tree/Blob/Format, unveränderliche
UI-/Exporttokens, Kollisionsschutz/Cancel-Cleanup, Queue/Boot/Autointervall,
Doppelbestätigung, ausstehende Anfragen, private Einrichtung und HTTP-Keyscope.

Historische Vollprüfer brauchten explizite Ergänzung ihrer Mock-Drucker um die
neu tatsächlich gelieferte `_CATALOG_UI` und ihres Nonce-Inventars um den einen
neuen Kanal. Referenz UND Minimalprinter bleiben geprüft; kein Ausschluss neuer
Menüs vom Rendering. Alle neuen Menüpfade einzeln im R135-Inventar eingeordnet,
alte Pfade nicht gelöscht. Web-Liveobjekte werden aus dem Menüexport abgeleitet;
kein Evaluator-Bypass für neue Namen. Ein Web-Install-Vergleich während parallel
noch geändertem Export wurde nach eingefrorenem Stand erfolgreich wiederholt.
Erstlaufbefunde werden nicht als ursprünglich grüner Lauf ausgegeben.

Vor dem Versionswechsel alle **23 .39-Goldenfälle byteidentisch** reproduziert;
R81 nur für den Release-Stempel aktualisiert. Neue Kataloge und Busy-Cancel-
Vertrag besitzen eigene Orakel; kein unkontrolliertes Golden-Refreeze.

Abschließende Gesamt-/Review-/PDF-/Paketwerte werden erst nach echten Läufen
mit den Receipts ergänzt. CI/Commit/PR/Merge separat in der Liefernachricht.

## Verifizierter Endstand vor Paketbau

- **54 Prüfprogramme Exit 0 am Endstand**, inklusive neuer **30/30**-Katalogsuite.
- Abschließend **seriell und ohne parallele Test-Watcher**: Makrorender
  **2078/2078**, Generator-Sweep **481/481**, neue Katalogsuite **30/30**,
  vollständiger `run_review_checks.sh` **Exit 0**. Die fehlgeschlagenen Anfangs- /
  Überlappungsläufe sind in `initial-and-overlap-failures.txt` und
  `test-results-initial.json` erhalten; neue Tests nicht ausgeblendet.
- R81 **23/23**, Audit **82 Dateien / 0 FAIL**; Konfiguration 20 Dateien,
  318 STATE-Variablen, 498 SAVE-Schlüssel; Templatecheck 3007 Sektionen,
  418 Templates. LCD-Export 2571 Menüzweige, vollständige Web-Auswertung im
  Generator-Sweep erneut grün. Dokumentindex R265 strikt ohne Abweichung.
- **28/28 PDF-Builder Exit 0**, alle aktuellen Titelseiten auf .40 geprüft;
  neue Katalog-/RC-/Legacy-Grenzen aus tatsächlich erzeugten PDFs rückgelesen.
  Historisches Assembly-PDF und alle geschützten Alt-Assets unverändert.
- Busy-Cancel-Gegenorakel: neue Funktion unterbricht STOP im Busy-Warten;
  gezielt entfernte innere Kill-Prüfung wird vom selben Orakel zurückgewiesen.
- Alle **39 alten nummerierten ZIPs** vor und nach Paketbau byteweise/hashbasiert
  prüfen; neues ZIP mit separatem CRC-/vollständigem Manifest-/Dateibytevergleich.
  Commit/Push/CI/Merge erst anschließend, Nachweis in Auslieferungsnachricht.

Kein Gesamtabschluss der Original-Botanicals-/RC-Kits-/Kalibrierungs- oder
Analyseaufträge. Kein Hardware-/Passungs-/Fahr-/Flugsicherheitsnachweis.
