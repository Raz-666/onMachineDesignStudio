# R2-2026-11-26.38 — Originaltreue, Analyse-Restaufträge, Meldungsgrenzen

Stand: 2026-11-30. Basis: gemergte .37 `41ea002366625f302b0f0dff1142da2d9cdac634`.
Dies ist ein **geprüfter Zwischenstand, kein Abschluss aller offenen Aufgaben**.
Keine Hardwarebewegung, kein Druck, kein Live-Update auf dem Pi ausgeführt.

## 1. Schutz vor erneutem Workspace-Rücksprung

Vor Änderungen lag erneut ein alter `9cc3896`-Workspace mit Altänderungen vor.
Alle lokalen Dateien wurden mit `git stash --include-untracked` gesichert,
die vollständige Remotehistorie nachgeladen und der bestehende Arbeitsbranch
sicher auf die gemergte .37 vorgezogen (Fast-forward). Kein Reset, Force-Push,
Branchwechsel, Datenlöschen oder blindes Stash-Pop.

`verification-26.38/workspace-recovery.json` belegt: der getrackte Altpatch ist
bytegleich zur bereits erhaltenen .33-Recovery-Sicherung, alle fünf ungetrackten
Altdateien sind bytegleich im .30-Commit vorhanden. Der zusätzliche Stash bleibt
als weitere Sicherung erhalten. **Alle 37 bisherigen nummerierten ZIPs** sind
bytegleich erhalten; Einzelhashes in `old-archives-preserved.json`.

## 2. Analyse-Aufträge tatsächlich quellenbezogen erfasst

`ANALYSE-RESTAUFTRAEGE-26.38.md` ergänzt das 81er-Register um **24 konkrete
Rest-/Prüfpakete** mit Quelle, Akzeptanz, Offline-/Referenz-/Hardware-/D-Grenze.
Originalregister, historische Berichte und zurückgestellte Entscheidungen
wurden nicht gelöscht oder durch pauschale Fertigmeldungen ersetzt.

`tools/r2_task_source_index.py` erstellt reproduzierbar:

| Quellenart | Erfasste Einheiten |
|---|---:|
| Älterer Startbriefing-Crosswalk (geerbte Disposition, **keine Einzelabnahme**) | 521 |
| Masterkonzept-Abschnittsüberschriften | 93 |
| Historische Backlog-IDs | 32 |
| Heutige MASTER-TODO-Checkboxen einschließlich späterer J/K-/I-Aufträge | 101 |
| Primäre GPT-Gesamtbriefing-Fassung bis §31, exakte Text-/Zeilenbereiche | 512 |
| **Überlappende Quelleneinheiten insgesamt, keine unabhängige Aufgabenzahl** | **1259** |

158 Analyse-Dateien inventarisiert, 194 historische Lückenfundstellen zur
Nachprüfung erfasst. Maschinenkonfigurations-, Log- oder Binärinhalte werden
nicht in den Aufgabenindex kopiert. Kein importiertes E-Flag/Häkchen wird als
aktueller Test- oder Hardwarebeweis gewertet. 0 Quellenzeilen wurden allein
aufgrund des Imports auf „fertig“ gesetzt. Der alte 521er-Index allein deckte
die spätere maßgebliche Briefingfassung nicht ab.

Wichtige Korrektur der Quellenlage: Markdown/TXT unter
`analyse/uebergabe-quellen/` sind bereits getrackt, darunter `slicer-families.md`,
Druckerkonfigurationsquelle und Masterkonzept. Historische „nicht im Repo“-Sätze
bezeichnen damalige Zustände. Sie beweisen kein heutiges Fehlen und rechtfertigen
kein erneutes Veröffentlichen aller Originalquellen. Ein genau so bezeichnetes
`GCode_Reverse_Engineering_Master_Spezifikation.md`, Original-Feldreports und
exakte Botanical-CAD-/Setreferenzen sind damit weiterhin nicht ersetzt.

## 3. Botanicals: gleiche Originalteile, kein vereinfachter Ersatz

Der Nutzer hat **dieselben Teile/Verbindungen und dasselbe Ergebnis** verlangt.
Die .35-eigenen Stängel-/Blüten-/Zapfenmodelle erfüllen das nicht. Der Upload
enthält selbst adaptierte Katalognamen, BOM/Designnummern und Hüllmaße, keine
eindeutig identifizierte originale Setmontage oder vollständige Teilgeometrie.

Deshalb wird regulär **kein nativer Ersatz-STL-Satz mehr automatisch erzeugt**.
Der alte Modulcode, alte Exporte und Beispiele bleiben vollständig erhalten,
zählen aber nicht als originalgetreue Fertigstellung.

- Bricks-Unterkategorie beibehalten: **Botanicals (Original)**.
- Bestätigter **Original-Check**, keine irreführende „Export STL“-Beschriftung.
- `plan.json` Schema `/2`, `assembly.pdf` als **unverifiziertes Teilekonto** und
  `reference-audit.json`. Status `BLOCKED_REFERENCE`, nie print-ready/selektiert.
- Adapter liefert genau diese vorhandenen Berichte zurück, keine nicht mehr
  erzeugten `native/kit.json`-/PDF-Dateien oder falsche native-STL-Meldung.
- 25 Pflanzen × 3 Haltungen = **75 Referenzprüfungen**, 15 Katalog-Designnummern,
  **0 als originalgetreu freigegebene Varianten**. Farben/Mengen bleiben getrennt;
  Doppel-IDs werden korrekt addiert. Hängende Haltung erfasst Kugel **und Socket**.
- Fünf explizite Referenzlücken: Originalidentität/Revision, autoritative
  Stückliste/Farben, echte Teilgeometrien, belegte Montagebezüge sowie
  teilspezifische Ausrichtung/Finnenstützen/Brim. Erfasste Rollengruppen sind
  **keine** verifizierten Montageschritte oder Verbindungstransformationen.
- Physische Klemmkraft, Clip-Elastizität, Gelenkhalt, Stabilität und ablösbare
  Stützfinnen bleiben zusätzliche Feldabnahme, nicht bloß Offline-Dateitests.
- Gemeinsame Bricks/Kitfit-Maße, bestehende Bricks, sichere Blocks-STL-Grenze,
  Audio .33/.34/.35 und Host-nie-MCU-Fallback bleiben unverändert.

LCD, eingebettetes Webmenü, MANUAL/INSTALL, beide betroffenen PDF-Builder,
Tools-Inventar und Übergabe-/Agentenhinweise entsprechend nachgezogen.

## 4. Konkrete verbleibende Fehler statt historische Bugs erneut behaupten

Bei der Prüfung des Analyse-Queue-Befunds wurde der alte `key`-UnboundLocalError
**nicht** erneut eingebaut oder als neu repariert behauptet: aktueller Worker
entnimmt die Queue bereits vor SKIP/STOP korrekt.

Tatsächlich noch defekt waren vier Benachrichtigungsausdrücke:

1. Queue-Abbruch vor Jobstart enthielt **literales** `\\nM117`.
2. Range-Endclamp ebenfalls literales `\\nM117`.
3. Ungültiges Rangefenster enthielt literales `\\nM117`/`\\n_SOUND_LIB`.
4. Doctor-Pack hatte `M117` zusätzlich **innerhalb** des RESPOND-Quotes.

Nun echte, sauber gequotete separate Befehlszeilen. Aktive/Next-Engine strikt
synchron. Tests führen den tatsächlichen Worker, `_doctor_tick` mit Stub-Collector
und den tatsächlichen Rangeguard isoliert aus. Gegenmutation mit altem literalem
Separator wird erkannt. Dies beweist den Befehlsvertrag offline, nicht einen
realen Moonraker-/LCD-/MCU-Durchlauf oder die Behebung aller Queue-/Shutdownfälle.

### Zusätzlich aufgefundene historische Review-Sperre

Der erste erweiterte Review-Lauf stoppte an der alten StringArt-Goldenreferenz.
Das ist keine neu eingeführte Bewegungsänderung: historische .30 (`f5a8e08`) und
.37 (`41ea002`) produzieren bereits bytegleich den aktuellen StringArt-Output.
Gegenüber dem gepinnten V1-Backup unterscheiden sich **nur** die damals
korrigierten dominanten Feed-Metadaten in `_FILE_INFO`: WALL_OUTER 25→35 und
BRIDGE 19.9→62.1. Dateilänge, sämtliche übrigen Bytes/Bewegungen und Summary
unverändert. Nachweis: `legacy-golden-metadata-proof.json`.

Die historische Basis/Backups bleiben unverändert. Der bestehende Mechanismus
für einzeln belegte Erwartungsdeltas wurde um **genau diesen Fall** ergänzt
(`analyse/golden_feature_feeds_expected.json`), mit Negativmutation gegen
falschen Fall, falsche Basis und Outputänderung. Kein tolerantes Hash-Ignorieren
und kein pauschales Refreeze. Golden-Harness jetzt 11 statt 10 Unitprüfungen.
Erster Fehlbefund als `review-checks-initial.txt` erhalten; Nachlauf separat.

## 5. Nachweise und Grenzen

- Neue Suite `test_release38_originals_and_sources.py`: **10 Prüfungen** für
  Referenzgate/75 Varianten, Gelenk-/Farb-/Mengenkonto, strikte Mengen,
  Altmodelle-Erhalt, Adapter-Ausgabedateien, Cancel STOP/SKIP, Doctor-Nonce,
  Range-Clamp/Refusal, Negativmutation und vollständige Briefing-Zeilendeckung.
- Golden-Stamp-Vorbeweis: alle **23** eingefrorenen .37-MD5s **und Summaries**
  mit allein auf .37 zurückgesetztem Release-String bytegleich reproduziert,
  bevor .38-Stempelreferenzen erneuert wurden. Kein Generatorinhalt weggetestet.
- Parserreferenz: exakter .37-gepinnter Klipper-Commit/Quellhash erneut geladen;
  Provenienz in `parser-reference.json`, Fremdquellcode bleibt ignored/unverpackt.
- Ausführliche Programmnachweise und PDF-Ergebnisse stehen unter
  `verification-26.38/`. Abschließende Ergebnisse unten.

**Weiter offen:** Einzelprüfung der 1259 überlappenden Quellenbelege,
Original-Botanicals-CAD/Verbindungen/Finnen/Montage, übrige atomare Writer und
Dateibenennung, vollständige Parser-/Objekt-/Profil-/UI-/Kalibrierungszuordnung,
reale Slicerkorpus-/Konfidenzbelege und Hardwaremessungen. §24/J1 und KI-/Sprache
bleiben ausdrücklich zurückgestellt; keine Wiederfreigabe durch diesen Release.

## 6. Abschließende Paket-/Testprüfung

- **51 lokale Programme**, alle Exit 0; ausführliche Ergebnisse in
  `test-results.json`. Nach den rein testseitigen Alt-Harness-Korrekturen neue
  Original-/Quellensuite erneut 10/10; betroffene Legacy-Gegenproben separat
  und im **vollständigen Review-Nachlauf** erfolgreich.
- **Komplette `run_review_checks.sh`-Suite Exit 0**: aktive/Next-Engine, Queue,
  Bildauswahl, Prozess-/Z-/Objekt-/STL-Zustände, Shadow/RE/Offline/Machine,
  Cake/Override, Reviewbundle, historische Goldens, Dialekte/Tags, Templates,
  Web-/Homing-/Crashguards. Kein Erfolg nur durch Auslassen des vorher roten
  Checks; beide anfänglichen vollständigen Läufe und der Restlauf erhalten.
- Makrorender **2078/2078**, Generator **481/481**, R81 **23/23**;
  Megatest **224 Läufe / 237 Dateien / 0 FAIL**, Audit-Sweep Exit 0.
- Override/Flow **17/17 ohne Skips**, Kalibrierungs-/Pauseguards **9/9**;
  Legacy-Golden-Unit **11/11**, V1-Range **8/8**, R225 **25/25**.
- Alle **28 PDF-Builder Exit 0**; alle 28 PDFs unabhängig eingelesen und mit
  .38-Stempel auf Seite 1, MANUAL/BRICKS zusätzlich auf die neuen
  Originaltreue-/BLOCKED_REFERENCE-Texte geprüft. `pdf-inspection.json` und
  `manual-content.json`; keine physische Bau-/Druckabnahme dadurch behauptet.
- Quellenindex und 75-Varianten-Referenzaudit unabhängig exakt reproduziert;
  35 erhaltene Audio-/Original-/Alternativassets hash-/bytegeprüft unverändert.
- Konfigurationsvalidator 20 Dateien / 318 Zustandsvariablen / 486 SAVE-Keys
  ohne Fehler, Shellsyntax/Compile/Diff sauber; aktiver und Next-Code identisch.
- CI umfasst nun auch die neue Originaltreue-/Quellensuite sowie die gezielten
  historischen Range-/Metadaten-/Golden-Gegenproben, damit sie nicht erneut
  unbemerkt veralten. Hardware/Feld und alle offenen A38-/81er-Aufträge bleiben
  ausdrücklich offen.

Die ZIP wird aus dem gestagten getrackten Manifest gebaut und separat auf
Manifest, alle Dateibytes, Version, PDFs und verbotene/nestende Artefakte geprüft.
Paketgröße und SHA256 stehen im separaten `verification-26.38-package.json`
(dieser Außenbeleg wird absichtlich nicht rekursiv in die eigene ZIP aufgenommen).

### Weitere alte Review-Gegenproben richtiggestellt

Der zweite Lauf legte einen **invertierten** historischen Range-Mutationstest
offen: er verlangte einen Fehler auch **nach** Entfernen der zu prüfenden
Sperre und wertete sogar beliebige andere Exceptions als Erfolg. Jetzt muss die
exakte Guard-Mutation genau einmal greifen und tatsächlich eine Ausgabedatei
erzeugen, während die unveränderte Engine weiterhin mit Ursachenmeldung
ablehnt. Unveränderter Produktcode; V1-Rangeprobe 8/8.

Die ergänzende R225-Prüfung erwartete den Metadaten-Signaturkommentar als letzte
Zeile. Seit .31 sind `M107`/`PRINT_END` absichtlich **danach**, damit der letzte
Druckbefehl erhalten bleibt und erneutes Finalisieren nichts umschreibt. Test
jetzt auf exakt diesen Endvertrag angepasst, zusätzliche Bewegungszeile nach
Signatur als Negativmutation abgewiesen (25 statt 24 Checks). Kein Zulassen
beliebiger Suffixe und keine Änderung des Metadaten-/Range-Produktpfads.
Zwischenbefunde/Restlauf im Nachweisordner erhalten, kompletter Review-Nachlauf
nach allen drei gezielt diagnostizierten Harness-Korrekturen.
