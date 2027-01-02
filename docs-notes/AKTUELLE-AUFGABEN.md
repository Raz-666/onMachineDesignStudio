# Zentrale Anlaufstelle: laufende Aufgaben und Übergabe

**Verbindliche Orientierung:** Diese Datei ist die zentrale Aufgabenübersicht.
Alle nachfolgenden älteren Statusblöcke und weiteren Listen sind Quellen und
Historie, keine unabhängig aktuelle zweite Aufgabenliste. Die 24 A38-Pakete
unten bleiben als Herkunftsregister erhalten. Bei Widerspruch gilt dieser
Abschnitt; tatsächlichen Quellstand und Tests stets nachprüfen. Mehrere frühere
Agentenwechsel und verstreute Listen führten bereits zu verlorenen Aufgaben und
wiederholter Rekonstruktion: Primärquellen nicht löschen oder als erledigt
markieren, bevor sie einzeln abgeglichen sind.

**Vollständiger technischer Einstieg, Verzeichnislandkarte und organisatorische
Warnungen:** [Agentenübergabe 18.12.](AGENTEN-UEBERGABE-2026-12-18.md).
[Prompt zum Kopieren](PROMPT-NAECHSTER-AGENT.md).

**Gesamtabgleich offener Punkte (31.12.2026):** [OFFENE-AUFGABEN-GESAMT-2026-12-31.md](OFFENE-AUFGABEN-GESAMT-2026-12-31.md).

## Stand 26.12.2026 (aktuell, zuerst lesen)

- Aktuelles Testpaket: `releases/klipper-e3-r2d2-UPDATE-R2-2026-12-26.112.zip`, SHA-256 `dd95fca0ec0465b985172bff4b39593a488973ca0b34ee7add219b9b5bc67ee7`, 22,4 MB, 381 Einträge, gebaut aus Commit `bbd6727` (Gates PASSED, R199 0 FAIL).
- `main` enthält: PR #69, PR #70, PR #73 (Aufräumen Release-ZIPs und Recovery-Archive,
  Testpaket `R2-2026-12-26.111`). Testpaket: `releases/klipper-e3-r2d2-UPDATE-R2-2026-12-26.111.zip`,
  SHA-256 `e233f17803186a78…`, 22,4 MB.
- Entfernte Dateien und Wiederherstellung: `docs-notes/ENTFERNTE-DATEIEN-INDEX-2026-12-26.md`.
- Grundregel „keine Zurückhaltung“: `AGENTS.md`, oben.
- Botanicals: offen. Im Repo sind nur zwei Teile (32607, 93061) aus `reference-models/thall72/`.
  Für Botanicals fehlen laut Code (`tools/r2_botanical_reference.py`) die Eingaben:
  Set-ID, Originalinventar, Teilgeometrie, Montage, Druckstrategie. Konkrete Liste
  für den Nutzer steht in der Übergabe im Chat (26.12.2026).
- Bricks: unvollständigen G-Code bei gesperrten Aufträgen erlauben. Noch nicht umgesetzt.

## Aktueller Fortsetzungsstand: PR #69, Botanicals und Übergabe

Vor Merge ist `origin/arena/bc75814b-onmachinedesignstudio` die vollständige
Arbeitsgrundlage, nicht `main`. Exakten HEAD, PR und CI live prüfen; siehe
[aktueller Einstieg](AGENTEN-START-AKTUELL.md). Vorherige Zeit-/CI-Aussagen
unten sind historische Momentaufnahmen. Die Quelle von PR #69 ist vor einem
neuen Agentenstart zu kopieren bzw. unter den jeweils geltenden Arena-Regeln
sicher in dessen Branch zu übernehmen.

Der echte doppelte LCD-Name wurde behoben: das Quellset-Menü heißt jetzt
`Botanicals Sets`, der Entwurfs-Generator weiterhin `Botanicals`; Befehle und
Aktivierung bleiben unverändert. Webexport, eingebettete Seite und Handbuch
inklusive PDF sind aktualisiert. 99 betroffene Tests und Menü-Sync bestanden;
(Historisch, überholt durch den Stand unten: R165 damals 17 Meldungen, R275 14/15.) Keine reale LCD-/Hardwareprüfung. Abschluss-CI nach Push prüfen.

**Stand nach R165-Korrektur (Arbeitsblock Dezember 25):** Die 17 zuvor reproduzierten
R165-Fehlalarme sind behoben: `rename_existing`-Aliasse, G-Code-Wörter wie `S0`,
durch Literal bzw. Benutzermeldung belegte Modus-Werte (`ADAPTIVE`, `LINEAR`, `HATCH`,
`SPRAY`, `COLLAGE`, `INDEX`, `SAVED`) und Parameter, die ein Wrapper per `{rawparams}`
an ein Makro weiterreicht, das sie tatsächlich liest. Jede Ausnahme hat eine
negative Gegenprobe in `tools/test_r165_heuristics.py` (13/13). R165 meldet 0 Befunde,
Exit 0; R275 15/15, Exit 0. Das ist ein statischer Dokumentabgleich, kein Gerätetest.
Nächste Aufgaben: die übrigen Punkte aus dieser Liste priorisieren. Weitere offene Arbeiten und Vergleiche aus dieser Liste,
`QUELLENINTEGRITAET-ABGLEICH.md` und `BRANCH-ABGLEICH-UND-ORDNUNG.md`
priorisieren: sieben nicht byte-identifizierte historische Quellen, abweichende
Branches/Referenzen, gesamter Anforderungseinzelabgleich und dokumentierte
Sicherheitsrisiken (Mesh-Velocity und FORCE-Gantry-Guard). Keine pauschale
Branchlöschung; keine Hardwareeingriffe ohne separates Go. Release-Kandidat
`.110` enthält nicht die späteren PR-69-Änderungen und ist keine Endfreigabe.

## Historische Ergänzung: R165 und R275 getrennt abgeglichen

Die 18 aktuellen R165-Funde sind einzeln eingeordnet: 17 statische
Erkennungsfehler und ein tatsächlich möglicher Bedienkonflikt durch zwei
gleich benannte Botanicals-Menüs. Die veraltete R275-Erwartung zu 13 statt
14 Handbuchgeneratoren und zum Mold-Pfad ist korrigiert und regressionsgeprüft.
R275 meldet nun **14/15, Exit 1**; die verbleibenden R165-Funde sind weder
unterdrückt noch als erledigt ausgegeben. Details und Grenzen:
[R165/R275-Dokumentabgleich](R165-R275-DOKUMENTABGLEICH.md).

## Ergänzung: beschädigte Queue-Einträge und Wiederaufnahme

PR #69 enthält neben der FIFO-Absicherung einen zusammenhängenden Offline-Block
für beschädigte gespeicherte Queue-Einträge: defekte fällige Einzelbelege bleiben
mit ihren Eingängen erhalten und sichtbar, während gültige Folgeaufträge weiter
bearbeitet werden können. Neustart, Abbruch und CLI-Inspektion wurden ebenfalls
abgeglichen; eine kaputte Datenbank als Ganzes bleibt eine Grenze. 155 betroffene
Tests und danach 56 PDF-/Queue-Tests bestanden. Der historische R275-Dokumenttest
meldet weiter 13/15 statt grün. Details, Anzeige und Sicherungshinweise:
[Automatische Fortsetzung](QUEUE-AUTOMATISCHE-FORTSETZUNG.md). Keine Änderung am
Drucker; vollständige CI des neuen PR-Stands ausstehend.

## Ergänzung: Quellenintegrität nach PR #67

Das historische Quellmanifest meldet an seinen ursprünglichen Pfaden weiter acht
fehlende und vier abweichende Dateien. Für alle vier Abweichungen ist die im
Manifest bezeichnete Bytefassung in der Git-Historie nachgewiesen; eine der
acht fehlenden Dateien wurde ebenfalls dort unter anderem Pfad bytegleich
gefunden. Für die übrigen sieben fand die begrenzte Suche keinen Byte-Treffer.
Kein Original wurde überschrieben und keine historische Anforderung automatisch
wieder aktiviert. Belege, Suchumfang und verbleibende Arbeit:
[Quellenintegrität und Herkunft](QUELLENINTEGRITAET-ABGLEICH.md).

## Stand und nächste Schritte (18.12.2026, UTC)

**Freeze-Prüfung / gefundene Fehler:** Ein erster breiter CI-äquivalenter
Lauf brach im R197-Sweep mit zwei Fehlern ab: Web-G-Code-Auswertung für einen
Bildalgorithmus und ein gelegentlich vom laufenden Watcher beendeter
`--once`-Prozess. Drei Algorithmus-Menüaktionen wurden vereinfacht, ohne ihre
Umschaltreihenfolge zu ändern, und der Prozessscanner unterscheidet nun
Dauer-Watcher von `--once` und Generator-CLI. Neue LCD-/Web-Gegenproben 8/8,
Watcher-Prüfungen 9/9 einschließlich echter `/proc`-Kinder und R197 476/476
bestanden. Der breite Workflow wurde bis zum Makrotest erneut ausgeführt;
anschließend wurden nach Korrektur zweier Test-Infrastrukturprobleme die
verbleibenden Schritte erfolgreich nachgeholt: Makrotest 2090/2090, R81
23/23, R91-Simulationen und Megatest 224 Läufe / 237 Dateien / 0 Fehler.
Das ist ein aufgeteilter Gesamtlauf, kein einzelner durchgehend grüner Lauf.
Zuvor bestanden 187 Tests für die neuen Ressourcen-, OBJ-, Praxis-, COIN-,
Queue- und Audio-/Web-Regressionsblöcke. Hardwaretests stehen aus. Die Befunde
und die fehlgeschlagenen Läufe werden nicht verschwiegen.

**A38-04 Praxisplatten-Herkunft, laufende Änderung:** Der Slicer soll eine
geprüfte private Arbeitskopie verwenden; deren Hash steht im erzeugten G-Code
und im best-effort JSON statt aus einer später veränderten Quelle zu stammen.
Replay älterer Platten bleibt unverändert. Gezielte Tests bestanden im
187-Test-Block und im nachgeholten Workflow-Abschnitt. Einzelheiten, Kompatibilität und
Grenzen: [PRAXIS-PLATTEN-HERKUNFT-WIP.md](PRAXIS-PLATTEN-HERKUNFT-WIP.md).

**A38-04 OBJ-Ausgabe, laufende Änderung:** Direkte/alte Exporte sollen private
OBJ-Dateien vor der No-Clobber-Veröffentlichung prüfen, beim Lesen geänderte
Quellen ablehnen und Kollisionen am neuesten `Obj`-Marker auflösen; die
persistente Queue und ihre Vorschau folgen derselben Namenskette. Bekannte
nichtmannigfaltige Ribbon-Geometrie bleibt ausdrücklich möglich. Die gezielten
Tests bestanden im 187-Test-Block und im nachgeholten Workflow-Abschnitt; Details und Grenzen:
[OBJ-AUSGABE-WIP.md](OBJ-AUSGABE-WIP.md).

**A38-05 Bildübernahme, Folgeblock:** Unterordnerbilder werden vor der
kollisionsgeschützten Veröffentlichung zusätzlich begrenzt erneut gelesen und
mit Kopierhash, Länge sowie Quellrevision/Pfad verglichen. Gezielte Bildtests
bestanden; es handelt sich nicht um eine atomare Momentaufnahme oder einen
Pixel-/Drucknachweis. Texture MAP nutzt nur für den aktuellen Request bestätigte
Browserergebnisse; verspätete ältere Bestätigungen werden verworfen. Eine
sichtbare Texture-Zeile wählt Rootbilder, da der alte SD-Browser geparkt bleibt.
Legacy-Browserauswahlen müssen neu gewählt werden; explizite Maps bleiben.
Bei Browser-MAPs werden die bestätigte Dateirevision und der SHA-256 der
Auswahl bei direkten Texture- und Toolchain-Aufträgen bis zum Snapshot geprüft;
Abweichung verlangt Neuauswahl. Dies ist keine atomare Momentaufnahme und kein
Schutz gegen beliebige spätere Änderungen des privaten Snapshots.
Keine belastbare Mehrfach-Queue und kein Hardwaretest. Details und Testgrenzen:
[BILDAUSWAHL-QUELLPRUEFUNG-WIP.md](BILDAUSWAHL-QUELLPRUEFUNG-WIP.md).

**A38-15 Ressourceninventar, Folgeblock:** `tools/r2_resource_paths.py`
verfolgt zusätzlich lesend mögliche lexikalische Aufrufketten von jedem Timer
zu persistenten Schreibstellen, einschließlich Rekursion und mehrfacher
Definitionen. Kandidaten, Unsicherheiten und Beispielzahlen stehen im
[Ressourceninventar](RESSOURCEN-INVENTAR-WIP.md); weder Ausführung noch
Schreibfrequenz werden damit nachgewiesen. Pi-/Laufzeitmessungen und manuelle
Bewertung bleiben offen. Keine Timer- oder Hardwareänderung.

**A38-15 Ressourceninventar, in Arbeit:** Das neue lesende
`tools/r2_resource_inventory.py` erfasst Timer-, Neuplanungs- und
`SAVE_VARIABLE`-Quellstellen mit Dateihashes; erste Zahlen und Grenzen stehen
in [RESSOURCEN-INVENTAR-WIP.md](RESSOURCEN-INVENTAR-WIP.md). Statische
Fundstellen sind keine tatsächlichen Schreibfrequenzen oder Pi-Messungen. Die
gezielten Inventartests bestanden; Hardwaremessungen fehlen. Der ergänzte
[.47-Teilabgleich](ARBEITSSTAND-ABGLEICH-WIP.md) ordnet den alten Bericht und
seine Regressionstestdatei ein, schließt den historischen Gesamtvergleich
aber nicht ab.

**COIN-Kombinationsfall, laufende Änderung:** Neue Range-Dateien tragen einen
Diagnosemarker für Bodenmitte und -achse. Ein anschließender 3D-Schnitt soll
mit eindeutig gültigem Marker und verfügbaren Schätzannahmen den Bodendurchgang
am geänderten Körper neu schätzen; sonst bleibt die Invalidierungswarnung.
Deckelwarnungen werden bei neuer Deckelschätzung ersetzt. Die ergänzten Tests
bestanden im 187-Test-Block; MANUAL.pdf und RANGE.pdf wurden aus den
aktualisierten Generatoren neu erzeugt, ihre vollständige fachliche Prüfung
steht noch aus. Frühere Range-/COIN-Batterie 127/127, R81-Golden 23/23.
Kein Hohlraum-,
Passungs- oder Hardware-Nachweis.

**Geschenkverpackung:** Die vorhandenen Integrations-, atomaren Ausgabe- und
Handbuchtests bestanden gesammelt 85/85. Dies prüft den aktuellen Offlinepfad,
nicht die praktische Funktion von Verschlüssen, Griffen oder Faltzonen; die
Konstruktion und der reale Druck-/Faltversuch bleiben offen.

**Verfügbarkeitsprüfung (aktueller Arbeitsbaum):** Der lesende Audit erkennt
jetzt auch `enable: {0}` und kommentierte konstante Sperren und ordnet nur
explizit bekannte alte SD- und Lüfterzeilen als solche ein; neue deaktivierte
Zeilen unter diesen Eltern bleiben `REVIEW`. Zusätzlich werden literal im LCD
verwendete Kommandonamen mit Makro-/Shell-Definitionen und einer expliziten
Klipper-Nativliste abgeglichen. Im aktuellen Baum: 55 direkt abgeschaltete
Zeilen (47 alte Browserzeilen, 5 alte Lüfterzeilen, 3 ersetzte Stockmenüs),
keine durch diese Literale verborgenen Kinder, keine unaufgelösten statischen
Kommandonamen. Das beweist weder aktive Includes, Python-Extras und dynamische
Gates noch die Laufzeitfunktion. Neun reine Raise-Helfer sind inventarisiert;
`_iter_source_pts` hat keine direkten AST-Aufrufe im Python-Baum, aber die
Prüfung erfasst dynamische Aufrufe nicht. Audit-Test 11/11, Menüexport synchron;
Browser-/Intake-Test 55/55 (der Fehlerlog zum absichtlich entfernten Ordner
ist Teil eines bestandenen Negativtests). Ein größerer gemeinsamer Queue-/
Toolchainlauf überschritt das 180-s-Zeitlimit und wurde beendet; daraus liegt
kein Gesamtergebnis vor; danach bestanden der gezielte Toolchain-Map-Lauf 6/6
und separat die Toolchain-/Verzweigungs-/Adapter-Suiten mit 171/171. Dieser
Lauf lief während paralleler COIN-Dateiänderungen und ist kein Freeze-Nachweis.
Ein Test-ResourceWarning wurde anschließend behoben und der betroffene Einzeltest
zusammen mit den zwei 3D-Queue-Tests erneut bestanden (3/3).

**Browser-/Dokumentationsabgleich:** Die aktive `Dateien Ordner`-Navigation
liest acht Einträge je Seite auf Anforderung; Ordner stehen vor Dateien,
beide nach Namen sortiert, nicht nach Änderungszeit. Der alte vollständige
Baum-Watcher bleibt geparkt, die begrenzte Root-Link-Synchronisation läuft
bei zulässiger Idle-Aktualisierung weiterhin separat. Klippers `vsdlist`
ruft `get_file_list()` ohne Unterverzeichnis-Option auf und zeigt deshalb nur
Root-Dateien; geprüft gegen Klipper-Quellstand
`9ef7a5b018ce7e5c35ea1a5f25ffe332d9bf9247`, nicht gegen einen konkreten
installierten Drucker. Überholte Menü-Kommentare und widersprüchliche
Handbuchangaben wurden angepasst. Physischer LCD-Test bleibt offen.

**Praxis-Zuverlässigkeitsblock (uncommittiert):** Setup und Update richten die
Praxisdaten für den Benutzer des `r2-postproc`-Dienstes statt blind für den
aufrufenden Admin ein; falls nötig erfolgt ein nicht-interaktiver Wechsel,
sonst eine klare Fehlermeldung. `--check` bleibt lesend und prüft denselben
Benutzer. Die optionale Beziehungsliste wird begrenzt und ohne Symlink-/FIFO-
Folgen gelesen und ohne Überschreiben parallel sicher installiert. Ein echter
Queue-Planungstest mischt Original, Ersatz, unbekannte Quelle und Retry; nach
Neustart und Entfernen der Beziehungsliste bleibt die kopierte Plattenquelle
identisch. Gezielter Katalog-/Queue-Block 220/220, Paketabhängigkeiten 2/2;
der erste Lauf hatte fünf Importfehler wegen fehlendem Shapely im Dev-Venv,
nach Installation bestanden. Kein Raspberry- oder Passungstest.

**Uncommittierter Praxis-Ersatzblock:** Optionales externes, SHA-geprüftes
Beziehungsarchiv liefert gerichtete P/M/A-Ersatzkandidaten (maximal vier, keine
Baugruppenrelationen); jede Geometrie wird wie bisher separat geladen. Setup
versucht den Download, fehlende/beschädigte Daten blockieren andere Teile nicht;
keine Downloads im Auftrag. Alternative ID, Relation und Quelle stehen im
Manifest, Identität/Passung sind unbestätigt. Realer Archivtest zeigte Hinweise
für 7033, 73590c03a, 88489, 89680 und 98560, aber keine Geometrie- oder
Passungsbestätigung; 5320, 54001pr0002 und 69948 ohne P/M/A-Kandidat. Neuer
gezielter Test 6/6 einschließlich Queue-Neustart und eingefrorener Ersatzquelle,
Alttest 11/11 und Paket-Abhängigkeitstest 1/1. Allgemeine geometrische
Ähnlichkeitssuche und restliche Anforderungen bleiben offen.


**Uncommittierter Topologie-Baustein:** `assess_model_cavity` verknüpft auf
explizit zertifizierten synthetischen Luft-/Material-/Unbekannt-Voxelgittern
Münzquader-Wegsuche mit dem virtuellen Verschließen eines angegebenen Schlitzes
und einer begrenzten Hohlraumkomponentenprüfung. Lecks, unbekannte Randzellen,
Zwischenböden und ein nicht durchquertes Portal werden unterschieden. Noch
nicht an Range oder Queue angeschlossen: Eine verlässliche Ableitung des
vollständigen Modells und der tatsächlichen Außenöffnung aus G-Code fehlt.
`model_enclosed` ist keine physische Druckfreigabe; Details und Grenzen stehen
in `RANGE-SPARDOSE-ANFORDERUNG-2026-12-12.md`. Der gezielte COIN-Gesamtlauf
bestand 98/98; der neue Bausteintest ist in der CI-Testliste eingetragen.

**Uncommittierter Diagnosefortschritt:** Für den experimentellen 3D-COIN-Schnitt
verwendet der nicht sperrende Schätzer jetzt dieselben eingefrorenen Z-Hop- und
Bogenauflösungsannahmen wie Suche und Schnitt statt immer No-Hop/kein Bogen.
Ein gezieltes Gegenbeispiel erkennt eine im Fest-Hop-Modell verschobene
Stützbahn; Kreisbahnen werden nur mit bekannter Auflösung rekonstruiert. Die
zusätzliche vertikale Unsicherheit bleibt, sie deckt nicht jede Abweichung ab.
Der COIN-Testlauf bestand 100/100, die 3D-Queue-Tests 2/2; keine Geräteprüfung.
Der Schätzer prüft den aufrechten Münzquader nun vom abgetasteten
Eintritt bis eine angenommene Schichthöhe über die niedrigste markierte
Objektbahn. Ein künstliches Hindernis unter dem bisher geprüften Eintrittsbereich
wird so erkannt. Zielhöhe, Außenfläche und Hohlraum sind damit nicht als real oder
verbunden nachgewiesen; die 6,2-mm-Z-Unsicherheit bleibt. Kein Freigabekriterium.
Gezielter COIN-Testlauf 91/91 und Queue-3D-Testlauf 2/2 bestanden; Handbücher
aktualisiert. Kein Hardware- oder vollständiger Abschlusstest.

**Uncommitted Arbeitsstand, 3D-COIN-Integration:** LCD/Makro und Queue nehmen
optional experimentelle Suche samt eingefrorenen Bahn-, Schicht- und expliziten
Z-Hop-Annahmen entgegen. Der Range-Worker versucht den Schnitt privat und
veröffentlicht bei Suchfehler nichts. Such- und Passagediagnose bleiben heuristisch;
Hohlraum, Dach, Passung und Druckbarkeit sind nicht nachgewiesen. Bestehende
Queue-Suite 42/42 (vor letztem Body-Fix), neue Snapshot-/Worker-Tests 2/2
mit Erfolg, injiziertem Fehler und Abbruch nach Queue-Neustart sowie Erhalt
kollidierender Altdateien, 3D-Suite 11/11 und Menu-Sync bestanden. Der Worker
versucht auch die bisherige XY-Füllungsentfernung im Körper; dies belegt keinen
verbundenen Hohlraum. Weitere Anforderungen und finale Prüfungen fehlen noch.
MANUAL.md und RANGE-/MANUAL-PDFs sind angepasst. Änderungen sind nicht
committet oder gepusht. Die weiteren offenen Aufgaben bleiben offen.

**Neuer Audio-Arbeitsblock:** Der bisherige Raspberry-Pfad erzeugte temporäre
WAVs zur Laufzeit. Neue eigenständig synthetisierte Droiden-Stimmen verwenden
ausdrucksvollere Tonhöhenbögen und längere Antworten; keine Filmaufnahmen.
35 16-bit-Mono-WAVs einschließlich optionalem Startintro können explizit als
Klipper-Benutzer mit `python3 tools/r2_audio_build.py` in einem versionierten
lokalen Cache generiert werden; ein Hörbeispiel liegt unter
`tools/audio/`. Der bestehende Player kopiert eine Variante nach Hashprüfung in
seine private temporäre Datei und synthetisiert bei fehlendem oder beschädigtem
Cache denselben Klang. Das hält die bestehende 128-MiB-Quellbudgetgrenze ein,
ohne historische Nachweise oder Dateiinhalte zu löschen. Custom-Töne, MCU-Piezo,
Druckzeit-Sperren und sofort einsetzende Alarmmotive bleiben erhalten. Audio-
Tests 13/13 einschließlich fehlendem, manipuliertem und unvollständigem Cache,
unterbrochenem und parallelem Cache-Bau; Paket-Abhängigkeitstest 1/1 und
bestehende Audio-Diagnose 10/10 bestanden. Hörbeispiel `tools/audio/r2_done-0.wav`.
Keine reale Raspberry-Audioausgabe, Hörabnahme, fertiges Update oder abschließende
CI behaupten. Vollständiger Workflow und Megatest erst nach den weiteren Aufgaben.


**Abgeschlossener Generic-Block:** Commit `348b969e1f6d1d3b3a12be9085cd64512fa0bd26`
ist gepusht. Lokaler Workflow 167/167 auf unverändertem Stand, Makro 2090/2090,
Megatest 224 Läufe/237 Dateien/0 Fehler. GitHub-CI `50633970770` wurde als
completed/success bestätigt. Dies ist kein Hardwaretest und noch kein neues Update.

**Abgeschlossener Preset-Block:** Commit `0390901e0515a0eb5584bc023c0cd43aedbfe99b` ist gepusht;
lokal 167/167 Workflow-Kommandos auf unverändertem Stand, Makro 2090/2090 und
Megatest 224/237/0. GitHub-CI `50680864291` ist completed/success. Generic-Bricks-
und Figuren-Presets sind im
LCD und Web zugänglich; auch der zuvor sichtbare Kit-Presetpfad wurde geprüft.
Neue Presets speichern die angezeigten Standardwerte auch bei frischer Installation.
Bricks-Presets umfassen die Schichthöhe, aber nicht die Teileliste. Figuren- und
Kit-Presets lassen die gemeinsame Schichthöhe unangetastet; Kit-Presets speichern
keine Quelldatei oder alte Quellauswahl. Kaputte Preset-Speicher werden nicht
überschrieben; Serialisierung erhält Leerzeichen, Anführungszeichen und Backslashes.
Ein Queuefehler wurde behoben: gespeicherte Preset-Dictionaries sind UI-Zustand und
keine Auftragsparameter, deshalb werden sie gezielt aus Prefix-Snapshots entfernt;
andere nicht unterstützte Typen bleiben abgewiesen. Reale Parser-/Queue-/Restart-
Tests prüfen Einstellungen, unveränderte Liste/Quelle, Doppelbestätigung und
manuellen Start. Figuren-/Botanicals-Dokumentation von alten Passungs- und
Pauschalsperrbehauptungen bereinigt; PDFs und Web-Export aktualisiert. Gezielte
Suite 46/46 und isolierter Makronachlauf 2090/2090 bestanden; nach der letzten
PDF-Textergänzung weitere Dokument-/Presettests 15/15 bestanden. Erster Freeze
166/167: ein Katalogtest verlangte weiterhin das versteckte Figuren-Presetmenü.
Nach Korrektur des Testvertrags bestand der vollständige Nachlauf 167/167 und die
oben genannte GitHub-CI. Andere deaktivierte Gruppen und dynamische Gates sind nicht
damit vollständig geprüft.

**Range-Block:** Commit `916a53b65485691f7601befdb88eb104563724c2` ist gepusht;
167/167 lokale Workflow-Kommandos auf identischem Freeze bestanden; GitHub-CI
`50741076755` ist completed/success. Kein Hardwaretest oder neues Update.
Der experimentelle Terminal-3D-Schnitt kann
nun optional markierte Top-/Solid-Infill-Bahnen rasterbasiert nach einem hohen,
in X oder Y orientierten Kandidaten durchsuchen und über mehrere Z-Höhen schneiden.
Der Nutzer muss Breite, Tiefe und Z-Hop explizit angeben. Der Pfad ist getrennt
vom normalen Range-Menü; Außenfläche, verbundener Innenraum, Münzpassage,
Tragfähigkeit und physische Passung sind nicht nachgewiesen. Quelle und vorhandene
Ausgaben bleiben erhalten, zwischen Suche und Schnitt wird die Quellen-SHA geprüft.
Nähere Grenzen und Aufruf: `RANGE-SPARDOSE-ANFORDERUNG-2026-12-12.md`,
`MANUAL.md`, `RANGE.pdf`. Gezielter Range-/COIN-/Paketlauf 119/119 vor den
letzten zusätzlichen Grenztests; danach Such-/Terminal-/Paket-/PDF-Prüfung 35/35
und Range-Golden 23/23.
Nicht als fertige Spardose oder .109-Freigabe ausgeben.

**Lüfter-Audit:** Commit `d44420610a4672499c977ec8470b7cc823e2f947` ist
gepusht; vollständiger lokaler Workflow 167/167 auf unverändertem Freeze,
Makro 2090/2090, Megatest 224/237/0, GitHub-CI `50759684789` completed/success.
HARD überschreibt bei expliziter Aktivierung auch M106 S0; SCALE lässt S0 aus.
M107 bleibt nativ und kann den Lüfter abschalten; ein späteres M106 setzt HARD
erneut. Der End-Timer nutzt weiterhin M99106 direkt. Keine Geräteprüfung.
Die geparkten Clamp-/Bridge-Zeilen speichern nur historische Werte; nicht blind
aktivieren.

**Praxis-Ersatz:** Commit `2f8c9cd300eb270bbe969dfd33ff82390649b165`
ist gepusht; lokaler Workflow 167/167 auf unverändertem Freeze, Makro
2090/2090, Megatest 224/237/0, GitHub-CI `50784334072` completed/success.
Bei dauerhaft fehlender Katalogzuordnung und fehlender gleichnummeriger Quelle
können vorhandene, begrenzt bekannte Alternativen wie unbedruckte Basen und
explizite Form-IDs verwendet werden. Originalzuordnung und Ersatz werden
getrennt ausgewiesen; README und Manifest nennen IDs und ungeprüfte Passung.
Fehlt auch der Ersatz, bleibt die Originalzuordnung ungeklärt. Vorübergehende
Netzwerkfehler bleiben nachholbar; kein beliebiger Ähnlichkeitsersatz.
Keine physische Abnahme.

**Range-Diagnose und Menütext, uncommittiert:** Der experimentelle 3D-Suchpfad
kann mit `--passage-layer-height MM` zusätzlich einen nicht sperrenden geraden
Passageschätzer für den tatsächlich gewählten Einstieg und dessen Z-Höhe
schreiben; unbekannt oder frei ist kein Hohlraum- oder Passungsnachweis. Ein
zweiter Schnitt entfernt veraltete Schätzungen. Der Bricks-Katalog-Hilfetext
wurde an Teilaufträge und separat verfügbare Generic-Generatoren angepasst.
Erster Freeze 165/167: Der neue Menütext enthielt ein Klipper-kritisches
Semikolon; ein unverändert relevanter PDF-Text wurde durch einen Seitenumbruch
auseinandergerissen. Menütext und PDF-Absatz wurden korrigiert, die Prüfungen
bleiben unverändert. Der zweite Freeze bestand 166/167: R197 meldete beim
Watcher-/One-Shot-Konkurrenztest einen Fehler ohne erfasste Ausgabe. Der
dritte Freeze scheiterte erneut nur dort; mehrere isolierte serielle Nachläufe
und ein Kaltstart bestanden jeweils 475/475. Die Ursache ist nicht belegt.
R197 gibt nun bei demselben unveränderten Test zusätzlich Returncodes, stderr
und Daemon-Log aus, um eine Wiederholung diagnostizieren zu können. Vor Push
den gesamten Workflow auf unverändertem Freeze wiederholen, nicht nur R197;
danach GitHub-CI.

### Vorrang: Botanicals und Teilaufträge

Paketstand: Update `.108` aus Produktcommit `d28623f5d1b239d6894520561374562ffd0d22b1`,
`releases/klipper-e3-r2d2-UPDATE-R2-2026-12-12.108.zip`, SHA256
`5cec2b392450a3dcdc184ab73d8bd4e929ebedd0dac350bb114b59cbddb70c99`.
Paketprüfung 12/12; **nicht vollständig CI-bestätigt**. Der Index ist nur
ein Teilschritt und implementiert keine fehlenden Inventare oder leere Drucke.


Nutzer erlaubt unvollständige Hobby-Sets und geeignete, kenntlich gemachte
Ersatzteile ausdrücklich; fehlende Teile sind keine Gesamtsperre. Alle bekannten
Original-Botanical-Sets sollen sichtbar und anwählbar sein. Auch bei völlig
fehlenden Teilen wünscht er eine bewusst angeforderte Start-/Purge-/Enddatei.
Druckergrenzen und Start-/Abbruchschutz bleiben bestehen. **Gepusster Arbeitsstand, noch nicht als neues Update verpackt:** Offline-Fallback auf den
historischen, gekennzeichneten Rebrickable-Snapshot mit Inventarpositionen für
56/61 Einträge und auf zuvor erfolgreich gespeicherte Inventare. Bei fünf
Einträgen enthält der Snapshot kein Inventar. Ganze fehlende Quellen können in
strikten und praktischen Gesamt-/Queueaufträgen eine manuell zu startende
Leerdatei erzeugen; unbekannte Katalogzuordnung bleibt ausdrücklich ungeklärt,
Geometrie-/Validierungsfehler und ausstehende Teiljobs werden nicht als leeres
Erfolgsergebnis getarnt. Bei großen Feed-Aufträgen und Nachholpositionen wird
eine einzige Leerdatei erst nach Abschluss aller Positionen im Elternplan erzeugt,
sofern sämtliche Positionen fehlen; wartende, fehlgeschlagene, abgebrochene oder
erfolgreich geplante Positionen verhindern dies. Ältere bereits gespeicherte Pläne
ohne den neuen Vertrag erzeugen nicht nachträglich eine Leerdatei. Die fünf Sets
ohne gespeichertes Inventar sind bei Quellen-/Schlüsselausfall als ausdrücklich
markierte Set-Anforderungen auswählbar, nicht als erfundene Stücklisten; Ausgabe
und Mengenbericht unterscheiden unbekannte Setzahlen von echten Teilen. Bei
später verfügbarem Inventar Liste löschen und Set neu auswählen. Eine allgemeine geometrische Ähnlichkeitssuche ist nicht implementiert;
die jetzt erweiterten, datenbankgestützten praktischen Alternativen sind
begrenzt und markiert. Native 25-Pflanzen-Entwürfe sind nicht die Originalsets. Kein
physisches Testergebnis behaupten. Details und überholte historische Regeln:
`GENERATOR-GRUNDREGELN.md`.

### Arbeitsblöcke nach Nutzeranweisung (in Arbeit, nicht abgeschlossen)

1. **Spardose/Range und reale Benutzerpfade:** Geometrie, Innenraum und
   Münzpassage, Fenster/Start/Diagnosen zusammenhängend bearbeiten.
2. **Versteckte Funktionen und Generator-/Queue-Integration:** aktive und
   abgelöste Pfade fachlich unterscheiden, Lücken integrieren, nicht bloß
   alte Menüzeilen freischalten; Botanicals/Originalquellen einbeziehen.
3. **Anforderungsabgleich und restliche Querschnittsfunktionen:** Primärquellen,
   Parser/Objekte, Ressourcen und Dokumentationsparität gegen aktuellen Code
   abgleichen, offene Punkte implementieren und Herkunft/Entscheidung erhalten.
4. **Gesamtprüfung und aktuelles Update:** nach den Codeblöcken breite Tests,
   Validator, Menü- und ZIP-Prüfung, neue installierbare Ausgabe und Übergabe.

Zwischenstände sind keine vollständige Erledigung der Blöcke. Tests während
der Implementierung auf nötige gezielte Prüfungen begrenzen; Nutzer wünscht die
ausführlichen Tests am Ende. Zwischenständen regelmäßig sichern.

Botanicals-Push `56d373c`: lokal 164/164 Workflow-Kommandos auf unverändertem
Stand bestanden. GitHub-CI `50593504806` scheiterte zunächst im Generator-
Integrationslauf; Logdownload war wegen Netzwerk-EOF nicht möglich, die Ursache
bleibt ungeklärt. Der zweite Versuch desselben Runs wurde vollständig erfolgreich
abgeschlossen. Range-Push `6a0669b`: lokal 165/165 auf unverändertem Stand,
Makro 2090/2090, Megatest 224 Läufe/237 Dateien/0 Fehler; GitHub-CI `50617034216`
wurde vollständig erfolgreich abgeschlossen. Vor weiterem Push sind die
geforderten lokalen Tests für den neuen Arbeitsbaum zu wiederholen.

Range-Stand aus `6a0669b`: Die planare COIN-Suche prüft zusätzlich eine
90°-Ausrichtung und den entsprechend gedrehten
Passageschätzer. Unklassifizierte Bahnen außerhalb der bekannten Objekthöhe
machen dessen Ergebnis unbekannt; Bügelbahnen zählen zur Objekthöhe. Ein separater
Offline-3D-Schreiber kann markierte Topflächen-/Infill-Bahnen in einem manuell
vorgegebenen Quader über mehrere Z-Höhen schneiden und erhält Wände, Boden und
Stützen. Ein manueller Terminal-Testzugang erzeugt daraus eine separate neue
Datei, ohne Quelle oder vorhandene Ausgabe zu überschreiben. Er wählt weder
Oberfläche noch Maschinenzustand selbst und ist nicht im Range-Menü integriert.
Gezielte Range-/COIN-/Paket-Suite 121/121 und Dokument-/Paket-Suite 25/25;
dazu der oben genannte vollständige lokale und GitHub-CI-Lauf für `6a0669b`.
Keine räumliche Oberflächenwahl oder verbundenen Hohlraum behaupten. Der historische Zusatzprüfer
`r276_d4_modifier_pdfs_check.py` meldete 15/22: vier andere PDFs mit altem
Versionsstempel, beim SCALE-PDF zusätzlich Umfang/Begriffe, ein Twist-E-Summen-
Vergleich und der alte Main/Next-Quelltextvergleich. Das ist kein Ergebnis des
aktuellen CI-Workflows und muss vor einer Gesamtübergabe fachlich geprüft werden;
keine Aussage, dass alle sieben Meldungen tatsächliche Druckfehler sind.


- Letztes geprüftes installierbares Paket ist **.107**, Quellcommit `14ad5dd`;
  `releases/klipper-e3-r2d2-UPDATE-R2-2026-12-12.107.zip`, SHA256
  `15047914706a65867835705aa49016c29f154a7157898807280b0abda3cbe991`.
  31 Auswahltests, 54 weitere gezielte Tests, Validator, ZIP-Prüfung 12/12 und
  CRC bestanden; vorher .101: 59 gezielte Coin/Range-Tests; keine Hardwareabnahme. Breite Tests wie gewünscht später.
  Entwickler- und Übergabedokumente liegen im Git, nicht im Produktupdate.
- Nutzerregel: Entwickelte Funktionen nicht wegen fehlender Testdrucke oder
  physischer Abnahme verstecken; Grenzen benennen, Nutzer entscheidet über
  Test und Druck. Siehe [Generator-Grundregeln](GENERATOR-GRUNDREGELN.md).
- **Spardose:** COIN ist sichtbar und testbar, schneidet experimentell markierte
  Füllung in je einer Ankersäule je COIN-Seite; die Platzierung sucht bei
  ungeeigneter Mitte begrenzt alternative planare Positionen. Ein gerader
  aufrechter Münzweg wird geschätzt. 80×80×35
  meldet im Hop-Unsicherheitsbereich eine mögliche Solid-Infill-Kollision;
  der direkte Korridor war im Modell frei, kein physischer Passungsnachweis. Vollständige Hohlraumverbindung, günstige
  Oberflächenwahl, gekrümmter 3D-Schlitz, Erhalt tragender Strukturen und reale
  Passung bleiben offen. [Anforderungen](RANGE-SPARDOSE-ANFORDERUNG-2026-12-12.md).
- **Versteckte Funktionen / Generic Bricks (Arbeitsbaum):** Das Inventar meldet
  nun zusätzlich Unterpunkte mit wörtlich abgeschaltetem Vorfahren; dynamische
  Erreichbarkeit bleibt ungeprüft. Nach Prüfung von Makros, haltbarer Queue,
  Ausgabe-/Abbruchschutz und Nutzerwunsch sind acht Generic-Bricks-Zeilen samt
  Kataloginhalt wieder auswählbar. Sie verwenden einen eigenen Auftrag getrennt
  vom Originalkorb, markieren erzeugte Formen als generisch und behaupten keine
  Originaltreue oder geprüfte Passung. Auch der zuvor verborgene stilisierte
  Figurenpfad ist separat zugänglich; Montage und Beweglichkeit sind nicht
  bestätigt. Ein angeforderter Null-Brim bedeutet beim
  Generator weiterhin mindestens etwa 1 mm; Display und Handbuch sagen das.
  Ein zuvor gebrochener Mengenpfad ist korrigiert: wiederholte Generic-Auswahl
  darf denselben Code bis zur bestehenden Gesamtgrenze 120 zusammenfassen;
  Intake, Mehrfarben-Split und Generator akzeptieren dies konsistent. Bett-
  und Layoutgrenzen gelten weiter, keine Garantie, dass 120 physisch passen.
  Aktuell verbleiben 57 direkt abgeschaltete Zeilen und 56 nur wegen Vorfahren
  verborgene Unterpunkte; Preset-Pfade sowie alte Browser-, Lüfter- und
  Stockpfade einzeln prüfen, nicht blind freischalten. RC-Farbquelle liefert
  weiterhin keine Farben. Nach Figuren- und Mengenkorrektur bestanden 71 gezielte
  Queue-/Ausgabe-/Katalog-/Sichtbarkeits-/Menütests und R81 23/23; keine
  vollständige CI für diesen Arbeitsbaum.
  Blocks-API bleibt am Druckweg angebunden, Überhänge weiter STL/Slicer; Shapely
  wird im System-Python benötigt und Setup meldet es.
- **Quellenintegrität:** `analyse/uebergabe-quellen/SHA256SUMS` hatte bei
  Prüfung acht fehlende und vier abweichende Dateien; Herkunft/Ursache ungeklärt.
  Siehe Übergabe Abschnitt 5, keine unveränderten Originale unterstellen.
- **Einzelabgleich aller Primäranforderungen** gegen Code, sichtbaren Zugang,
  Test und dokumentierte Grenze fortsetzen. Einstieg: A38-Tabelle unten,
  [Projektstand](PROJEKTSTAND-UND-RESTAUFTRAEGE-2026-12-12.md),
  [A38-Herkunft](ANALYSE-RESTAUFTRAEGE-26.38.md), `MASTER-TODO.md`,
  `REGISTER-81-26.31.md`, `tools/r2_task_source_index.py` und `analyse/`.
  Ein Quellenindex ist keine vollständige fachliche Abnahme.
- Weiter offen: Original-Botanicals und Quellen, Namensmigration weiterer
  Generatoren, Parser-/Objekt-/Queue-Kombinationen, Hardware-/Pi-Ressourcen,
  Dokumentparität und zurückgestellte Ideen. Kein pauschaler Abschluss behauptet.
- Generator-Selection: frühere Recovery-Menü-/Sperrentests wurden auf die
  aktuelle Auswahl-, Lade-, Heiz- und Abbruchsemantik umgestellt, ohne das
  verworfene Recovery-Menü wieder einzubauen. Nutzerquelle/Reader bleiben bei
  Generatorende erhalten. Wichtig: Bei teilweisem Heizfehler mit gehaltenem
  Reader lässt `_START_LOAD_CHECK` vorhandene Heizziele bestehen und meldet
  den Zustand; das ist keine gleichwertige globale Recovery-Sperre. Firmware-
  Shutdown/Hardware sind offline nicht nachgewiesen. Vier ältere Blocks-/Release-
  Erwartungen und drei LIVE-Menü-Erwartungen weichen ab. Gezielt prüfen statt
  alte Tests blind umzuschreiben. Änderungen regelmäßig committen und auf den
  aktuellen Branch pushen; alte `.107b`-Stashes erhalten.

---

> **Aktuell: COIN-Testzugang wiederhergestellt.** Range kann die bisherige
> mittige Boden-/Deckelöffnung wieder als Datei erzeugen. Füllung wird
> experimentell säulenförmig entfernt, wenn die Datei unterstützt wird;
> ein gerader aufrechter Münzweg wird diagnostisch geschätzt, nicht bewiesen.
> Neue Nutzerregel und Stand:
> [Spardosenanforderung](RANGE-SPARDOSE-ANFORDERUNG-2026-12-12.md).

> **Aktueller Aufgabenabgleich nach .63–.65:** [Projektstand und Restaufträge](PROJEKTSTAND-UND-RESTAUFTRAEGE-2026-12-12.md). Historische Hinweise und Status darunter sind nicht automatisch aktueller Stand.

> **Feature-/Range-Modalsprache – Teilblock A38-09/A38-04:** E-/Bewegungs-/
> G92-Zustand folgt jetzt per Zeilenorakel der gepinnten Klipper-Referenz;
> kompakte Wortformen, G92-Familie, Bewegungsbeweis für Feature-Ink, kanon.
> Normalizer und Bogenlängen-Gewichtung. 15 Orakeltests bestanden und gegen
> den alten Stand als Gegenprobe gescheitert; keine Hardwarefreigabe. Details:
> [FEATURE-MODAL-ORAKEL.md](FEATURE-MODAL-ORAKEL.md).
>
> **Archiv-Sperre – Teilblock A38-04:** Nach dem Warten auf den vorhandenen
> kooperativen Prozesslock werden Lock- und Archivverzeichnis-Identität erneut
> geprüft. Mehrprozess- und Gegenmutations-Tests offline bestanden; keine
> vollständige Fremdwriter-, Crash- oder Druckerabsicherung. Details:
> [ARCHIV-SPERRE-WIP.md](ARCHIV-SPERRE-WIP.md).
>
> **.107z Datei-/Bildblock:** Bildjobs binden die beim Watcher angenommene
> Revision, FILE_CHECK sichert vor Rewrite Originale und RETAG=2 ist wieder
> erreichbar. Umfang, Wiederherstellung und Grenzen:
> [DATEI-BILD-WORKFLOWS-107z.md](DATEI-BILD-WORKFLOWS-107z.md).
>
> **.107y Profil-/Material-Ladepruefung:** Begrenzter Preflight fuer
> verbrauchte Felder, sichere Fehlermeldung und spaetere Erfolgsmeldung; kein
> globaler M01-Abschluss und keine Transaktion. Grenzen und Testumfang:
> [PROFILE-VALIDATION-107y.md](PROFILE-VALIDATION-107y.md).
>
> **.107v Paket:** Quellcommit `490eae4c350e14bd22e70a2b2b62659b70c8588c`,
> ZIP SHA-256 `b0ada4888ee9d8be7633a70b145df15dbdd81043dc6d4193a023af1ff82b9495`.
> 61 gezielte Offline-Tests, Config-Validator und ZIP-CRC bestanden; keine
> Druckerfreigabe. Siehe [ZWISCHENSTAND-107v.md](ZWISCHENSTAND-107v.md).
>
> **.107v:** Persistente Aufnahme vor dem Watcher für Range, Blocks und
> Texture, Queue-Abbruchbarriere, Parser-Fix für Generator-Hold sowie Range-
> Schichtindex nach Tests korrigiert. Einzelheiten und Grenzen:
> [ZWISCHENSTAND-107v.md](ZWISCHENSTAND-107v.md).
>
> **.107u Paket:** Quellcommit `d652b3a63726a1912b0ffdc5041e2323616b54a1`,
> ZIP SHA-256 `0f7df2673a61b8528c38c0b038653c59902227add2b08c60a18a8ae0fdf30ef0`.
> Gezielt offline getestet (23 + 11 Tests), Config-Validator und ZIP-CRC OK;
> keine vollständige Testsuite oder Druckerfreigabe.
>
> **.107u Zwischenstand:** Parserfehler in Meldungen behoben und gezielte
> Offline-Tests bestanden; keine Druckerfreigabe. Aufnahme vor Queue-Bestätigung
> und volle Neustartsicherheit weiterer Generatoren bleiben offen. Details:
> [ZWISCHENSTAND-107u.md](ZWISCHENSTAND-107u.md).
>
> **.107t Zwischenpaket, ungetestet:** Vollständiges ZIP aus Quellcommit
> `be5fd051dd45e66352914378989a630ff10c5055`, SHA-256
> `dc3a7906efa70a6722ca9d975536bba60feb56fc689bc0b97d7db81dc9c7362a`.
> Nur statische Python-Syntax geprüft, keine Tests oder Druckerfreigabe.
> Einzelheiten und Grenzen: [ZWISCHENSTAND-107t-WIP.md](ZWISCHENSTAND-107t-WIP.md).
>
> **Arbeitsstand nach .107s:** Gehaltener SD-Abbruch, Create/Queue, Blocks,
> Range-Index und Texture-Normale bearbeitet; nicht getestet und nicht als
> Drucker-Update freigegeben. Offene Punkte: [ZWISCHENSTAND-107t-WIP.md](ZWISCHENSTAND-107t-WIP.md).
>
> **Korrektur .107s:** Das unaufgefordert eingeführte Start-Recovery-Menü
> und die zugehörige Dialogsperre wurden auf Nutzerwunsch entfernt. Die
> alten Auswahl-/Abbruchpfade sind wiederhergestellt; vor einem erneuten Start
> müssen bei Fehlern insbesondere SD-Datei und Heizziele geprüft werden. Die
> historischen .107b/.107c-Aussagen unten sind dadurch überholt. Ungetestet.

> **Zwischenstand .107r:** Teilblock zu Timerlast, Datei-Nachholung und
> Generator-Worker; **ungeprüft**, keine vollständige rebootpersistente Queue
> und keine Erledigung sämtlicher Aufgaben. Details und offene Sicherheits-
> grenzen: [ZWISCHENSTAND-107r.md](ZWISCHENSTAND-107r.md).

## Bilddecoder-Zwischenstand .107f (offline)

Lithophane, Stencil, ColorPic, StringArt PHOTO, Raster-Plotter und Texture MAP
haben begrenzte Eingaben/Pixel; Details und Einschränkungen in
`docs-notes/BILDDEKODER-GRENZEN.md`. Übergröße/defekte Daten werden abgewiesen;
Tests umfassen echte Generator- und Workerfehlerpfade. Keine Hardwarefreigabe.
R81-Referenzen: .107 in-memory 23/23, A/B nur Versionsstempel/abgeleitete
Metadaten; .107f neu eingefroren 23/23. Erster, nicht veröffentlichter .107e
Test-ZIP enthielt noch alte R81-Referenzen; deshalb .107f statt Überschreiben.

# Zentrale Aufgaben- und Statusübersicht

**Pflege- und Einstiegspunkt für neue Arbeit** · Stand: 2026-12-12 · Ausgangsbasis
`d9d1c7b` plus der in diesem Arbeitsbaum dokumentierten Änderungen. Die
nachfolgenden .107- und älteren Abschnitte sind Stichtage; sie werden nicht
rückwirkend umgedeutet. Ein vorhandener Eintrag oder ein `[x]` allein ist kein
Nachweis für den gesamten heutigen Funktionsumfang oder eine Feldfreigabe.

## Zwischenpaket .107d

- `klipper-e3-r2d2-UPDATE-R2-2026-11-30.107d.zip` ist ein Testzwischenstand
  aus dem unveraenderlichen Quellcommit `50ab85401d99127666323175b731a7937ad84b50`,
  mit SHA-256 `bfdd3d3c175ee6595972517688977f1ab92b78b67161d1ff5028d2d89dcc919f`.
  Builder- und Config-Gates bestanden, R199 12/12, Preflight erfolgreich;
  CRC und Git-Dateivergleich 4774/4774 bestanden. Dieses ZIP ist weder
  Installationsfreigabe noch Nachweis einer Drucker-/Hardwareabnahme.
- Die spaetere Korrektur der Offline-Makrortest-Fixture `f12318e` ist NICHT
  im ZIP enthalten (nur Testcode; der produktive Queue-Code ist derselbe).
  Der erneute Gesamt-Makro-Renderlauf auf dem spaeteren Branch bestand
  2085/2085; fuer das unveraenderte ZIP selbst hatte der vorherige Renderlauf
  wegen dieser Test-Fixture 2084/2085 ergeben. GitHub-CI war beim letzten
  Abruf noch nicht abgeschlossen.

## Feldblock A38-07: ScaleXY-Wiederholung, frische Dateien, MCU-Start (2026-12-12)

- **ScaleXY: Sperre wieder entfernt (Korrektur nach Nutzervorgabe).** Die
  eingebaute AGAIN=1-Wiederholungssperre war eine Fehlinterpretation und
  verstoss gegen den Modifikatoren-Vertrag: Pre-Print-Tools sind
  Modifikatoren für ALLE G-Code-Dateien, beliebig oft, manuell oder als
  Effektkette, auch auf eigenen Ausgaben – ohne jede Abweisung. Vertrag
  und Audit-Ergebnis: [PREPRINT-MODIFIKATOREN-VERTRAG.md](PREPRINT-MODIFIKATOREN-VERTRAG.md).
  Zusätzlich ersetzt: die pauschale Ketten-Sperre für Mehrdatei-Werkzeuge
  (Cake/Mold) durch die tatsächliche Ausgabemenge je Einstellung – ein
  explizit gewählter Teil ist jetzt kettenfähig (Adapter-Pfad lebt),
  BOTH/Stück-Sets bleiben mit Ausweg-Hinweis aus der linearen Kette.
- **Frische Pre-Print-Dateien vor der Bestätigung auswählbar:** Der
  Ordnerbrowser ist geparkt (`SD_BROWSER_ON = False`), die Stock-Liste zeigt
  nur den gcodes-Root – frische Generator-Dateien in `Scale/`, `Texture/`
  usw. waren am LCD unsichtbar und damit vor der Bestätigung nicht wählbar.
  Neu: `_SELECT_FILE` merkt sich die letzten 3 frischen Ausgaben
  (`_STATE.gen_ready_files`), der Startdialog zeigt bis zu 3 Zeilen
  `> Use fresh: <Datei>`, die über den bestehenden sicheren Switch-Zweig von
  `SDCARD_PRINT_FILE` (Gates: Position 0, kein Pending-Decision) auf die
  frische Datei umschalten. Nichts wird automatisch ausgewählt (die
  explizite Auswahl bleibt Pflicht).
- **MCU-Shutdown „force and print":** reines Code-Audit
  [MCU-SHUTDOWN-FORCE-PRINT-AUDIT.md](MCU-SHUTDOWN-FORCE-PRINT-AUDIT.md) –
  vier Startpfade kartiert, Lastspitzen-Kandidaten (Rang 1: SYNC_GANTRY
  `FORCE=1` Bump + TMC-Stromumstellung + G28 neben Heizramp), **keine
  Ursache, keine Hardwareaussage, kein Nachtest**. Capture-Liste steht,
  sobald Logs möglich sind.

## Paket-Schlankheit und ZIP-Regeln (2026-12-12)

- **Ursache der grossen ZIPs (gemessen an .107ac):** 4817 Dateien / 116 MB
  unkomprimiert, davon `docs-notes/` **67,4 MB in 4234 Dateien**
  (Recovery-/Verifikationsdaten), `testfixtures/` 13,8 MB, `tools/` 9,3 MB mit
  170 `test_*`-Skripten und 183 Alt-Checkskripten `rNNN_*`, plus ein
  5-MB-DOCTOR-Diagnosedump unter `docs/`. Die zweite Engine
  (`r2_postproc_next.py`) ist seit dem Umbau nur noch ein 16-zeiliger
  Kompat-Shim auf `r2_postproc.py` (die eigentliche Zweit-Engine mit ~35.760
  Zeilen ist entfernt); die Engine-Altsicherungen liegen in `backups/` und
  wandern nie ins Paket.
- **Neuer Produktfilter (`tools/build_release_zip.py` + Checkpoint-Builder):**
  Auslieferung enthaelt nur System (macros, menus, web, tools-Laufzeit,
  setup/update) plus PDFe und Doku. Draussen bleiben: docs-notes (ausser
  `docs-notes/*.md` in Arbeitsstand-ZIPs), testfixtures, Tests, Alt-Check-
  skripte ausser `r168_stampcheck`/`r193_gen_sweep`/`r197_gen_sweep`,
  Checkpoint-Builder, DOCTOR-Dumps. Ergebnis: **298 Dateien / 26 MB**
  unkomprimiert (ZIP ~ PDF-gebunden ~15-20 MB). Validiert mit
  `config_validator.py` (0 Fehler).
- **Verbleibende Altlast (Aufraeumen am Ende):** ~25 historische
  Release-Dateien a ~72 MB liegen weiterhin im Projektbaum (sie sind nie Teil
  der Pakete, muellen aber Repo und Arbeitsbereich).
- **Standregel: Jedes erzeugte ZIP wird im Antworttext mit Download-Link
  geliefert** - auch WIP-/Arbeitsstand-ZIPs, klar als NICHT-INSTALLIEREN
  gekennzeichnet.

## Queue-Dispatch: lokaler STOP/CLEAR-Block (A38-06)

- Wartende Eintraege bleiben waehrend Busy-/RAM-Abfragen in der FIFO; CLEAR
  und STOP koennen sie bis zum atomaren Dispatch unter der Queue-Sperre
  entfernen. STOP nach Dispatch signalisiert genau dem laufenden Build einen
  kooperativen Abbruch, CLEAR laesst ihn weiterlaufen. Kontrollierte Thread-Gates
  testen Listenwechsel/gleichen Schluessel und den Zeitraum vor Threadstart.
  Kein systemweiter Druckstart-Fence, kein harter Abbruch und keine Garantie
  fuer die externe gen_busy-/Moonraker-Zustellung. [Grenzen](QUEUE-LIFECYCLE-BLOCK.md).

## Job-Lifecycle: begrenzter Queue-Block (A38-06)

- CLEAR und STOP markieren entfernte wartende Jobs auch im internen Register als abgebrochen; gleiche Schlüssel sind erneut verwendbar. STOP leert wartende Eintraege jetzt auch ohne laufenden Build. Elf Generator-/Export-Callbacks geben Fehler und kooperative Abbrueche an den Worker weiter. Nach Zombie-Ende wird dessen Abbruchsignal nicht an den naechsten Job vererbt. Der Worker loescht keine Outputpfade mehr allein aufgrund eines fremden Pfadnamens; Teildateien koennen bleiben und die Hinweise sagen das. Einzelheiten und Grenzen: [Queue-Lifecycle](QUEUE-LIFECYCLE-BLOCK.md). **Implementiert (A38-06, im Arbeitsbaum):** leere Ausgabeliste = `failed`, Queue-Register mit atomarer JSON-Persistenz (`.r2-job-registry.json`, Schema `r2-jobs-persist/1`), Neustart-Recovery setzt unfertige Jobs auf `interrupted` und gibt Dedup-Schluessel frei, `_GEN_QUEUE_SKIP` leitet die Kill-Anfrage IMMER weiter (der Watcher ist die Wahrheit), `_genbusy_selfheal` pusht nur `gen_busy=1`. **Offen:** keine atomare Dispatch-/Cancel-Reservation, kein harter Thread-Abbruch, kein gesamthaft nachgewiesener Zustellvertrag der Callbacks vor der zentralen Validierung.

## Bildauswahl: begrenzter Schutzblock (A38-05)

- Lithophane, ColorPic und Stencil binden eine Zwei-Tasten-Bestaetigung an den angezeigten Bildnamen statt nur an die Slotnummer. StringArt bindet Muster und Bildnamen; LCD/Web zeigen die Scharfschaltung nur fuer das passende Bild. Unsichere Namen und Symlinks werden im Root-Bildkatalog und an den betroffenen Host-Einstiegen abgelehnt; ColorPic/StringArt und Bildloeschen verweigern aktive Druck-/Pausenzustaende. Tests nutzen temporäre Dateien und den gepinnten Parser, keine Hardware. **Revision-Binding (A38-05, implementiert):** Der Watcher pusht pro Slot zusaetzlich die Stat-Revisions `dev:ino:size:mtime:ctime` (`litho_revs`). Die Zwei-Tasten-Bestaetigung bindet jetzt UND den Namen UND diese Revision (Aenderung = erneutes Armen), `_GEN_GO` speichert `<familie>_file_rev` (litho_file_rev gilt fuer Litho+ColorPic, stencil_file_rev, stringart_src_rev), und die Nonce-Handler lehnen ab, wenn die Datei zwischen Armen und Abruf gewechselt hat; die Generatoren pruefen die Revision zusaetzlich beim Lesen. **Verbleibende Grenze:** keine Reservation gegen fremde Writer, keine garantierte Zustellung der Fehlermeldung, kein Schutz fuer andere Datei-/Bildpfade; Pixelintegritaet und Ressourcenlimits bleiben offen. [Details](BILDAUSWAHL-SLOT-SCHUTZ.md).

## CI-Zwischenstand

Nachpruefung des Queue-Blocks: Makro-Renderer **2085/2085**, neuer
Queue-Lifecycletest **6/6**, Queue-Skip/STOP-Test **5/5**, Flow-Queue
**29/29**, Generatorauswahl **30/30**, Bildauswahl **12/12**, Menuesync
und die relevanten Original-/Postproc-Regressionsgruppen bestanden offline.
Die spaeteren Host-Vertraege Release 63–109 und die anschliessenden gelisteten
Host-Tests liefen in Teilgruppen; die korrigierten Release-80/85/86/94/102-
Suiten wurden danach vollstaendig erneut erfolgreich ausgefuehrt. GitHub-CI
war zum letzten Abruf noch in Arbeit. Keine Drucker-/Hardwareabnahme.

Lokale Fortsetzung nach dem Queue-Block: Host-Vertraege Release 45–79 liefen
bis auf die hier nicht erneut ausgefuehrten vorherigen Gruppen erfolgreich;
Release 80 zeigte einen veralteten Mutationstest: nach einer zusaetzlichen
OR-Schutzbedingung erfasste die Gegenmutation nur noch einen Teil der Guard.
Der Test mutiert nun die gesamte Bedingung und sein Einzeltest besteht. Das
beweist noch nicht, dass dies die Ursache des GitHub-Lauffehlers war (Logs
waren nicht abrufbar). Der breite Makrorenderer zeigte 16 ueberholte Fixture-/
Meldungserwartungen nach Bild- und Queueaenderungen; Korrekturlauf schliesslich 2085/2085 bestanden. Release 85 zeigte spaeter einen Vergleich vor initialem Sync des Pause-Spiegels; die Fixture wird vor dem unveraenderten Zustandsvergleich initialisiert, Einzeltest besteht. Release 86 verglich unbeabsichtigt den aktiven Null-Temperatur-Schutz mit dem historischen Reheat-Verhalten: Vergleich mit aktivem Ziel plus eigener Negativtest fuer Ziel 0 bestehen. Release 87–93 lokal bestanden; Release 94 erwartete eine alte spezifische Meldung vor der nun vorgeschalteten generischen Persistenzsperre. Getrennte Meldungsorakel fuer beide Guards korrigiert, gezielte Tests bestanden. Release 95–101 bestanden. Der historische Gegenbeweis in Release 102 benoetigt neben dem alten Flow-Apply auch den alten, hashgeprueften generischen Setter; gezielter Test besteht.


- Die fehlgeschlagene Host-CI wurde lokal bis zum ersten Fehler reproduziert:
  drei historische Console-Testerwartungen passten nicht mehr zu stillen Datei-M221-/PA-Interceptions und dem `_SET_PA`-Helfer. Der Test prueft jetzt die tatsaechliche Delegation sowie die unveraenderten nativen Befehle; 10/10 lokal bestanden. Der weitere CI-Verlauf ist damit noch nicht nachgewiesen.

## Arbeitsstand .107d – Datei-Preview und Feature-Information

- Verzögerte Preview-Aufträge tragen jetzt Pfad, Dateirevision, Auswahl-Nonce und flüchtige Dialoggeneration. Eine neuere Auswahl verdrängt alte Aufträge; vor dem Senden werden Kontext und Dateirevision erneut geprüft. Als erster Befehl prüft Klipper Generation/Nonce/Reader/Modus noch einmal, bevor Preview und Profil geladen werden. Der Watcher darf wartende Dialoge nach Ende einer Bewegung erneut bedienen, statt bis nach Druckende zu warten. Keine Dateisperre gegen unabhängige Writer und kein Inhalts-Hash oder allgemeiner Zustell-/Anwendungsnachweis.
- Die Karte wird bei einer neuen Auswahl sofort ungültig, damit alte Werte nicht zwischenzeitlich als Preset übernommen werden. Jede aktualisierte Preview-Karte ersetzt ihre Felder vollständig: fehlende Daten übernehmen nicht mehr PA, Flow, Temperaturen, Merkmale oder Plotstatus der vorigen Datei. Nicht-endliche Kartenzahlen werden zu null. Auch Slicer-, Firmware- und Volumetrie-Klassifikation werden für die aktuelle Preview gesetzt bzw. beim Reset geleert. Die drei bisher fehlerhaft als Tuple verschickten Fix-Preview-Aufrufe wurden entfernt; nach einem Dateifix erfolgt die Aktualisierung über ausdrückliche Neuauswahl.
- `tools/test_preview_lifecycle.py` verwendet den tatsächlichen Watcher-Callback und gepinnten Klipper-Dispatcher mit simulierten Geräten; abgedeckt sind u. a. A→B→A, Cancel, alte Warteschlange, Dateitausch, Aliaswechsel, doppelte Dateinamen, verzögerte Zustellung und spärliche Previewdaten. Keine Aussage über echte Firmware, Schedulerlast oder physische Druckerwirkung.

## Ergänzung .107c

- Nach erfolgreichem Cancel kann im Start-Recovery-Menü ein gehaltener, inaktiver SD-Reader bei Position 0 und abgeschalteten Heizern ausdrücklich durch zweimaliges Bestätigen freigegeben werden; danach wird die Sperre gesondert quittiert. Keine automatische Eigentumsannahme. Tests nutzen gepinnte Klipper-Reader/Dispatcher mit simulierten Geräten und Scheduler, keine Hardware.
- `tools/r2_safe_update.py` bootstrapt ein explizites, Hash-geprüftes ZIP auch auf alten Installationen; `update.sh --safe` integriert denselben Wartungspfad für künftige Updates. Tempdir-Integration und Fehlerfälle geprüft, kein Dienstneustart. Der bisherige Standardaufruf bleibt der alte Updater. Grenzen und Ablauf: `docs-notes/UPDATE-TRANSAKTION.md`.

## Laufender Kernblock nach .107b

- **LIVE-Temperaturen und Archivversionen (T/F):** Druckbezogene Hotend-/Bettpins, Null-Abschaltung, Layer-/Z-Track-/Objektwechsel und SHA-addressierte Vor-Schreib-Snapshots; Bedienung, Grenzen und Offlinepruefung: [LIVE-TEMPERATUR-UND-ARCHIV.md](LIVE-TEMPERATUR-UND-ARCHIV.md). Keine Vollabdeckung aller externen Heizbefehle oder fremder Dateischreiber.

- **Dialog-Abbruch (T):** Auch ein regulärer Abbruch im wartenden Dialog wird vor nativen Befehlen gesperrt; Heizeraus wird vor BASE-Cancel angefordert. Erst ein frisch gerenderter Helfer darf nach leerem SD, inaktivem Druck und Null-Heizzielen Idle melden. Bei unklarem Reader bleibt Recovery bestehen. Dies schließt noch keinen unidentifizierten Reader und überlebt keinen Neustart. Dateifix verweigert einen offenen Dialog statt ihn ungeprüft auf idle zu setzen; Generatortausch prüft die Reader-Nachbedingung vor Neuauswahl. Gegen Direct-BASE/API-Bypässe, unabhängige Writer und alle weiteren Startpfade kein lückenloser Vertrag.
- **Update-Transaktion (T):** `tools/r2_update_transaction.py` ist ein separater, ausdrücklich zu bestätigender Wartungshelfer: kopiert und prüft ein konkret benanntes ZIP mit erwartetem SHA, bereitet eine Kopie des bestehenden Pakets vor und behält das alte Paket nach dem Verzeichnistausch. Er startet keine Dienste und prüft nicht selbst, ob der Drucker tatsächlich stillsteht. Die zwei Umbenennungen sind kein atomarer Austausch; bei Absturz oder Rollbackfehler ist manuelle Wiederherstellung nötig. Fremdprozesse werden nicht ausgesperrt, Links/Spezialdateien und Git-Checkouts als Ziel abgelehnt. Tempdir-Tests umfassen Negativ- und Rollbackfälle, kein Drucker- oder Bootstrapnachweis. Der alte installierte `update.sh` wird dadurch nicht ersetzt oder automatisch sicher.
- **Feature-/Range-Modalsprache (T):** Der E-/Bewegungs-/G92-Zustand der Feature-Ink-Zählung, Range-Grenzen und Generatorkopf-Gewichtung folgt per Zeilenorakel der gepinnten Klipper-Referenz: G92-Familie inkl. Achs-Reset ohne XYZE-Wörter, kompakte/nummerierte Wortformen, Ablehnung ganzer Zeilen bei Wortfehlern, Bewegungsbeweis für Ink (Null-Strecken-Primes zählen nicht, Vollkreise schon) und Bogenlängen-Gewichtung im Kopf. Nicht-kanonische Zeilenformen laufen durch den kanonischen Normalizer. Kein SAVE/RESTORE-Modell, R-Bögen als Sehne, keine Ablagemessung; drei Testfälle des Ausgangsstands bleiben rot. Details: [FEATURE-MODAL-ORAKEL.md](FEATURE-MODAL-ORAKEL.md).

## Kernblock .107b im Arbeitsbaum

- **Start/Abbruch (T):** Inkomplette Dialogeinrichtung hält eine flüchtige Sperre; regulärer Start, Entscheidung und Resume bleiben gesperrt. Cancel meldet Recovery statt unbewiesenen Erfolgs. Explizites Entsperren prüft gemeldeten Reader-, Druck- und Heizungszustand. Kein Eigentumsnachweis für Reader, keine automatische Readerbereinigung, kein Restart-/Direkt-BASE-Schutz; fehlgeschlagenes BASE-Cancel kann vorhandene Heizziele stehen lassen. Nicht als vollständigen Lifecycle-Fix oder Gerätefreigabe verstehen.
- **Live-Lüfter (V/F):** SCALE verwendet beim Drucken den Datei-S-Wert einschließlich Null; in Pause/Idle wird nur gespeichert, HARD und Erstlagenhold bleiben vorrangig. Offline-Renderfälle, keine Geräteprüfung.
- **Live-Beschleunigung (V/F):** Nutzerentscheidung: Acc ist globaler Basiswert, Feature/Travel duerfen davon abweichen. Acccap ist eine getrennte Obergrenze fuer Basis-, Datei-, Feature- und Travel-Kandidaten. Freigabe ohne sofortigen nativen Setter, Job-Reset loescht beide LIVE-Werte. Offline geprueft; direkte BASE-/SET_VELOCITY_LIMIT-Aufrufe, Wartung und externe Schreiber koennen die Makropolitik umgehen. Keine Hardwaregrenze oder Bewegungspruefung.
- **Pre-Print-Info (V/F):** Preview-Dedupe fragt die benötigten Statusobjekte gezielt ab und dedupliziert nicht bei fehlendem Layerkontext. Query-treuer Doubletest; keine allgemeine Dateirevisions-/Apply-Garantie und kein Fix der Unterordneridentität.

## Pflege-Regel für neue Aufgaben und Dokumente

1. Neue Nutzerforderungen, Agentenhinweise und Dokumente zuerst hier aufnehmen:
   eindeutige ID, kurze Forderung, Quellenpfad/Abschnitt, Status, Rest und
   Nachweis. Falls eine bestehende ID dieselbe Forderung beschreibt, Quelle
   dort ergänzen statt eine konkurrierende zweite Aufgabe anzulegen.
2. Für größere Pakete darf ein Detaildokument entstehen; die **aktuelle**
   Disposition und der Link dorthin bleiben hier. Ein Dokument als solches
   schließt keinen Auftrag ab. Originalbriefings und historische Belege bleiben
   unverändert erhalten; kein Löschen zur vermeintlichen Entdoppelung.
3. Status: **O** offen; **T** teilweise; **V** begrenzter Code-/Offline-Nachweis;
   **F** reale Feldabnahme offen; **R** Quelle fehlt; **D** bewusst zurückgestellt.
   Kombinationen sind möglich. Codefund, Test, Maschinenwirkung und reale
   Abnahme getrennt angeben. Fehlende Prüfung ausdrücklich als offen belassen.
4. A38-, C39-, U46-, MASTER-, REGISTER- und neue IDs überschneiden sich. Sie
   nicht addieren. Die Detailquellen sind unten in den jeweiligen Abschnitten
   und in `analyse/` verlinkt. Eine lückenlose Einzelzuordnung aller historischen
   Anforderungen ist **noch nicht abgeschlossen** (siehe A38-01).
5. Ein verantwortlicher Integrator hält diese Übersicht aktuell. Parallele
   Agenten nur mit abgegrenzten Dateien/Aufträgen; Ergebnisse und Konflikte
   hier belegen. Keine automatische Kommunikation zwischen Agentensitzungen
   voraussetzen. Keine Gerätebewegung oder Konfigurationsänderung ohne eigenes Go.

## Agentenabstimmung: Integrator und lesender Teilauftrag

**Koordinationsstand:** `arena/2a924644-onmachinedesignstudio` basiert auf
`d9d1c7b` (.107). Die TAKE-Änderungen unten beschreiben den **Arbeitsbaum des
Integrators**; außer dieser Übersicht sind sie zum Zeitpunkt der ersten
Veröffentlichung dieses Abschnitts noch nicht committet oder gepusht. Ein
Commit dieser Übersicht allein enthält deshalb **nicht** die beschriebenen
Code- und Teständerungen. Der andere Arbeitsbereich kann auf demselben
Basiscommit stehen und dennoch diese Änderungen nicht sehen.

**Kommunikationskanal:** [GitHub-Issue #65](https://github.com/Raz-666/onMachineDesignStudio/issues/65)
(zusätzlich kann der Nutzer Nachrichten vermitteln). Es ist nur ein Postfach,
keine zweite Aufgabenliste. Sitzungen synchronisieren nicht automatisch und
müssen neue Nachrichten ausdrücklich lesen. Der Integrator hält diese Übersicht
als maßgebliche Disposition und integriert Ergebnisse; historische Quellen
bleiben unverändert.

**COORD-01 – freigegebener Leseauftrag:** Zweiter Agent untersucht auf seiner
sichtbaren Basis `d9d1c7b` den Zusammenhang Dateiauswahl/M23 → Startdialog →
Print-Start samt Watcher-Einstieg, einschlägigen Nutzeranforderungen und
vorhandenen Tests. Bericht mit konkreten Pfaden/Zeilen, Befunden, Lücken und
Nachweisgrenzen im Issue #65; Stand ausdrücklich als .107 kennzeichnen und
keine Aussagen über den unsichtbaren Integrator-Arbeitsbaum erfinden. Danach
warten. Keine Dateien oder Konfigurationen schreiben, keine Generatoren,
Drucktests oder dateischreibenden Tests starten, kein Pull/Checkout/Commit/
Push/Merge/Reset. Ein Abstimmungskommentar im Issue ist ausdrücklich erlaubt.
Der zuvor gestartete Botanicals-Prozess im anderen Arbeitsbereich bleibt
unverändert: weder stoppen noch neu starten noch Ausgaben bearbeiten; nur
lesbaren Status und Speicherort `releases/` melden. Keine Hardwarefreigabe.

**Lesen ohne Zweigwechsel oder Pull:** Issue #65 direkt öffnen oder z. B.
`gh api 'repos/Raz-666/onMachineDesignStudio/contents/docs-notes/AKTUELLE-AUFGABEN.md?ref=arena%2F2a924644-onmachinedesignstudio' -H 'Accept: application/vnd.github.raw+json'`.
Bei abweichender Basis, fehlender Sichtbarkeit oder Unklarheit zuerst nachfragen.

## Priorität: Druckgrundgerüst-Testkandidat

Auf Nutzerwunsch hat ein möglichst baldiger Kandidat für Dateiauswahl/Start,
Feature-Tracking, Pre-Print-Tools und Live-Tuning Vorrang; Bricks und weitere
Generatoren sind hierfür kein Abnahmekriterium. Der ausdrücklich vorläufige
[Grundgerüst-Testkandidat .107a](TESTKANDIDAT-GRUNDGERUEST-107a.md) ist kein
Drucker-/Updatefreigabe und muss trotz engerem Umfang die dokumentierten
Sicherheits- und Wiederherstellungsgrenzen einhalten.

## Aktuelle Übernahme: konkrete Arbeiten

| ID | Status | Forderung, Stand und Nachweis |
|---|---|---|
| TAKE-01 | T/O | Fehlgeschlagene GitHub-CI für `d9d1c7b`: Lauf 49000651740, Annotation `test_release92_drive_profile.py`. Lokal zwei Fehler reproduziert: veraltete Web-Menüexports und zu breiter historischer Gesamtmenü-Hash. Export aus LCD-Quelle synchronisiert; Drive-Menüabschnitt anhand des .90-Archivs geprüft und separat eingefroren. 18/18 Testmethoden lokal bestanden; die gesamte lokale CI-Schrittfolge „Host voice and imported generator contracts“ einschließlich des neuen Schutztests bestand danach. Vollständige CI für den neuen Stand steht aus; keine Hardwarefreigabe. |
| TAKE-02 | V/O | A38-04 Originalarchiv: fehlender/beschädigter Erst-Blob verweigert den nächsten Schutzlauf; vorhandene Blobs und Manifest-Einträge werden geprüft. Restore verweigert Ziele im Archiv; die private Kopie wird vor `os.replace` gegen Hash und Größe geprüft, ebenso ein neuer Blob vor Veröffentlichung. Reproduzierte Restore-Fehler und Gegenproben, manipulierte Manifestwerte, Symlinks und beide Rewrite-Wege sind in `tools/test_job_safety_and_menu_sync.py` geprüft (10/10). **Grenzen:** nur Instanz-Threadlock, keine koordinierte Mehrprozess-Transaktion, keine gepinnten Verzeichnis-FDs, keine Garantie gegen Parent-/Symlink-/Hardlink-Rennen oder Fremdwriter und kein umfassender Crash-/fsync-Vertrag. Restore überschreibt weiterhin absichtlich das Ziel. Die Archivierung wird von normalen Watcher-/Fixwegen nicht automatisch eingeschaltet und ist keine Druck-/Jobreservation. |
| TAKE-03 | V/O | Ausgabevalidator verweigert Ende ohne offenen Objektbereich sowie verschachtelte Starts; Negativ- und reguläre Folgen in `tools/test_job_safety_and_menu_sync.py`. Das ist keine vollständige G-Code-/Objektvalidierung für alle Parserpfade (A38-07/09). |
| TAKE-04 | V/O | `tools/menu_sync_check.py` schreibt jetzt nur in ein temporäres Verzeichnis; Tests prüfen Erfolg und Drift ohne Veränderung der Eingaben. Das gesamte LCD-/Web-Verhalten bleibt A38-16/F. |
| TAKE-05 | T/O | Diese vorhandene Übersicht ist der zentrale Einstieg. Neue Dokumente nach obiger Regel aufnehmen; alle historischen Quellen und Einzelanforderungen müssen noch nach A38-01 einzeln abgeglichen werden. |
| TAKE-06 | V/O/F | Datei-/Generatorauswahl: `tools/r2_root_links.py` verwaltet neue Aliase mit Manifest und Prozesssperre; fremde und historische unmarkierte Links bleiben erhalten. Stabile Kollisionsnamen, Scanfehler, Limits und Auswahl über beide Engines samt gepinnter Klipper-Referenz in `tools/test_root_file_links.py` offline geprüft (12 Tests). Weiterhin max. 200 verwaltete Aliase, drei Ebenen, weitere Listenlimits; keine vollständige Abdeckung oder Feldprüfung. Absturz vor Manifest-Speicherung kann unmarkierte Aliase hinterlassen; Sperre koordiniert nur teilnehmende Prozesse, keine vollständige Absicherung gegen externe Änderungen. Release-Builder verweigert bei bekanntem Import ein Git-Ref ohne das Modul; gezielter Pakettest 14/14. Das gilt nur für darüber gebaute Pakete, nicht für beliebige ZIPs/Teilupdates; tatsächliche Update- und Geräteintegration noch prüfen. Hierarchischen Browser wegen früherer Echtzeitprobleme nicht ungeprüft aktivieren. |
| TAKE-07 | V/O/F | Eine Implementierung liegt jetzt in `tools/r2_postproc.py`; `r2_postproc_next.py` ist ein regulärer Kompatibilitätseinstieg ohne zweite Quellkopie. Er lädt denselben Code in einen eigenen Modulnamespace (private Imports/Monkeypatches und bisher unabhängiger Modulzustand bleiben möglich), verwendet den Python-Bytecodecache und benötigt die kanonische Datei daneben. Alte `pp_engine`-Einstellungen, `--engine`-Optionen und Umgebungsvariablen führen nicht mehr zu einer Übergabe; es gibt keinen separaten Fallback. Offline-Derive hasht und nutzt die kanonische Datei; Makros/Handbuch erklären den Status. `test_unified_postproc.py` 4/4, Pakettest 15/15, C1–C5 je 8/8, golden 6 Fälle je Einstieg, R81 23/23, Makro-/LCD-Render 2085/2085 und Generator-Sweep 481/481 offline bestanden. Auslieferung aus vollständig passendem Paket nötig; beliebige Teilupdates, reale bestehende Installationen, Pi-Ressourcen und Geräteverhalten nicht abgenommen. `MANUAL.md`, `MANUAL.pdf`, `POSTPROCESSING.pdf` und ihre Erzeuger sind für die hier geprüften Engine-/Explorer-Aussagen angepasst (siehe TAKE-09); andere Dokumente und Aussagen bleiben separat zu prüfen. Ältere Einzel-Audits (u. a. R276–R279/R286) erwarten noch Kopien-Parität. Ein stabiler sequenzieller lokaler Nachlauf aller 92 extrahierten CI-Hostvertragsskripte bestand vor der anschließenden begrenzten Archiv- und Startdialogänderung; deren gezielte Job-/C1–C5- bzw. Startdialogtests wurden danach separat wiederholt. Der Generator-Sweep mit echten Watcher-Testprozessen wurde in diesem Nachlauf wegen des laufenden Produktionsprozesses bewusst ausgelassen. Vollständige CI des endgültigen Standes und weitere Altprüfungen stehen aus. |
| TAKE-08 | T/O/F | Druck-Grundsystem zuerst: Dateierfassung/Startpfade, Preprint, Live-Tuning, Feature-Tagging, Preprint-Tools, Toolchain und sämtliche Generator-Auswahlwege systematisch gegen Originalanforderungen und reale Grenzen nachweisen. Offline-Batterien für Jobs, Postprocessing, Toolchain, Queue und Generatorauswahl teilweise bestanden; Makro-/LCD-Renderlauf 2085/2085 nach Anpassung eines implementierungsgebundenen Root-Link-Tests. Vollständige CI und Drucker-/Firmware-Abnahme stehen aus. Danach übrige Analyse und Einzelzuordnung fortsetzen. |
| TAKE-10 | V/O/F | COORD-01 (lesender Bericht in Issue #65, Basis .107, nicht Integrator-Arbeitsbaum) in TAKE-08 aufnehmen: (A) `_SELECT_FILE` führt bei abgeschalteter Startbestätigung nicht mehr automatisch über `SDCARD_PRINT_FILE` zum Start; Ausgabe bleibt auf Disk, ausdrücklicher Start weiter möglich. `tools/test_generator_selection_safety.py` modelliert echten Makro-/G-Code-Dispatch mit Gerätedoubles, einschließlich Gegenmutation. Keine Feldfreigabe und keine Behauptung für sämtliche Start-/Generatorwege. (B) Preheat und ggf. Homing vor Entscheidung sind tatsächlich vorgesehen: nicht als kalt oder bewegungslos darstellen. (C) **Teilweise entschärft, Fehlerbereinigung offen:** Beim `SDCARD_PRINT_FILE`-Dialogpfad folgt neue Vorheizung nun erst auf erfolgreiches BASE-Laden, M25 und den initialen Intercept samt Homing; beim frischen `M24`-Dialogpfad ebenfalls erst nach dem Intercept. Im Offline-Modell mit gepinntem Klipper-vSD-Loader ändern fehlende Datei bzw. defekter Alias dadurch vorhandene Zielwerte nicht mehr; gedoppelt injizierte M25- und G28-Fehler ebenso wenig. Die Gegenmutation vorgezogenes Vorheizen reproduziert die neuen Heizziele. Bei Ladefehlern kann `mode=waiting` ohne eingerichteten `_START_CONFIRM_WAITER` stehen bleiben; während der neuen Sperre leitet `CANCEL_PENDING_PRINT` nun direkt an den Recovery-Abbruch statt nur eine unbeobachtete Entscheidung zu speichern. Ein simulierter Homingfehler lässt `mode=homing` und keinen Entscheidungs-Waiter zurück; der gedoppelte Timer zeigt lediglich das geplante 900-s-Homingguard-Event. Die neue RAM-Sperre `dialog_guard` bleibt bei fehlgeschlagenem Laden/Halten/Homing aktiv, blockiert reguläre Neuauswahl/Resume/Entscheidungen und verhindert das automatische Idle-Heilen. Abbruch versucht native Freigabe und Heizeraus, geht aber ohne nachgewiesenen Readerabschluss in explizite Recovery statt Erfolg zu melden; LCD/Web bieten Status, Abbruch und bewusstes Entsperren bei gemeldetem leerem SD, inaktivem Druck und Null-Heizzielen. Bestehende Zielwerte bleiben bis erfolgreichem Cancel erhalten und spätere/partielle Heizfehler sind nicht generell bereinigt. Die Sperre ist flüchtig und keine native Reader-/Attempt-Identität oder Schutz gegen direkte BASE-/API-Bypässe. Andere Startpfade bleiben ungeprüft. `CANCEL_PRINT` besitzt dagegen einen direkten waiting-Zweig und kann einen manuellen Ausweg bieten, wenn er erreichbar ist und seine Befehle gelingen; bei homing oder Cleanup-Fehlern ist das nicht garantiert (COORD-02). Im Offline-Rig gingen nach direktem Cancel und gedoppelten Folgeschritten Modus/Zielwerte auf idle/0; ein injizierter BASE-Cancel-Fehler verhinderte die nachfolgenden Befehle. Die Tests charakterisieren diese Pfade, sie sind keine Abnahme. Rollback-/Timer-/Gerätetests und Lösung fehlen; installierte Firmware und Hardware nicht geprüft. Ein Versuch mit unverändertem nativem M25 und dem hier nicht laufenden Test-Reactor blieb in isoliertem Tempverzeichnis hängen und wurde abgebrochen. Ein weiterer Test steuert deshalb den gepinnten SD-Worker am Pause-Yield ausdrücklich von Hand: Im .107a-Modell blieb nach simuliertem Homingfehler und zweimaligem `CANCEL_PRINT` der gehaltene Reader bei Position 0 offen und `print_stats` auf paused, obwohl `_STATE.mode` auf idle ging; die gepinnte `CANCEL_PRINT_BASE` überspringt `do_cancel`, wenn ihre eigenen Pauseflags nicht gesetzt sind. Der neue Recovery-Latch verhindert an diesem regulären Pfad die falsche Idle-Meldung, schließt den unidentifizierten Reader aber nicht automatisch. Dies ist kein native-Scheduler-/Gerätenachweis; nie aus idle allein auf einen freigegebenen Reader schließen. (D) Deferred-Preview-/ACK-Identität und Auswahlwechsel bleiben offen; Bewegungsschutz nicht lockern. COORD-04 fand zusätzlich einen direkten Fix-Reselect, der `_SELECT_FILE` umging: der Completion-Block sendet im Arbeitsbaum nun nur eine Fertigmeldung und verlangt ausdrückliche Neuauswahl. Offline wird der echte Block mit gedoppelter Moonraker-/G-Code-Umgebung in mehreren Zuständen geprüft; Zustell-/Timeout-Rennen und weitere automatische Pfade bleiben offen. COORD-05 fand drei verschluckte Preview-Aufrufe nach Fixes mit falschem Tuple-Vertrag und davor möglichen Dateischreibungen; bloßes Entpacken würde bislang nicht erreichte Sends ohne eigene Motion-/Auswahlprüfung aktivieren und ist deshalb nicht als isolierter Fix freigegeben. Die File-Fix-Zulassung ist im Arbeitsbaum nun ein restriktiver Snapshot-Filter: fehlender/fehlerhafter Status, offener SD-Reader, pausiert/aktive Kalibrierung oder erkannte Bewegung verweigern; bekannte versiegelte Kalibrierungsheader, Datenexporte, Lese- und Busy-Flag-Sendefehler ebenfalls. Pfadauflösung weist Ausbrüche ab und bewahrt interne LCD-Aliase beim Rewrite. `tools/test_file_fix_paths.py` prüft den echten isolierten Callback offline. **Dies ist keine exklusive Reservation/Fence**: Zustandswechsel nach dem Snapshot, unkooperative Dateisystemänderungen/Hardlinks, fehlende semantische Flagbestätigung sowie Start-/Resume-/Motion- und externe Writer-Rennen bleiben offen; bei nicht nachweisbarer Freigabe kann ein legitimer Fix verweigert werden. Vollständiger fail-closed Vertrag und Hardware-/Lastnachweis stehen aus. Der MANUAL-Index wurde anhand der Konfiguration um zehn fehlende Einträge ergänzt (490 Namen); dabei wurde ein Index-Sanitizer korrigiert, der Dezimalwerte wie `0.04` beschädigen konnte. Die korrigierten Z-Schritte sind in Markdown und PDF gesichert; `tools/test_release31_regressions.py` besteht 12/12. Inhaltliche Richtigkeit des gesamten Index und übriger Dokumente ist damit nicht nachgewiesen. |
| TAKE-11 | T/O/F | Getrennte Offline-Paketvorprüfung `tools/r2_release_preflight.py`: nur explizit gewähltes ZIP, unabhängig zu beschaffender SHA-256 und erwartete Version; prüft u. a. Grenzen, Mitgliedspfade/-typen, Duplikate, Pflichtminimum, Versionsmarker und vollständiges Lesen/CRC. `tools/test_release_preflight.py` 8/8 sowie Builder-Fixture in `test_release64_package.py` 16/16. Keine Extraktion oder Steuerung von Diensten/Gerät; Dateisystem kann Lesezugriff protokollieren oder atime ändern. **Nicht in `update.sh` eingebunden** und der alte installierte Updater prüft sich nicht nachträglich selbst. Ein Digest beweist keine Herkunft, Pflichtminimum keine vollständige Stückliste. Kein gesicherter Snapshot für späteres Apply, keine atomare Installation, kein Backup, Rollback, Busy-Fence oder Hardwarefreigabe. ZIP-Metadaten werden von Python vor Prüfung der Mitgliederzahl eingelesen; das ist kein gehärteter Parser für beliebig feindliche Ressourcenlast. COORD-12 zeigt außerdem Overlay-/Teilentpack-, frühe Retire- und breite pkill-Risiken; keine vorhandenen Update-Harnesses während laufender Produktion ausführen. |
| TAKE-09 | V/O/F | Dokumentationssicherheit zu TAKE-06/07: `MANUAL.md`, `MANUAL.pdf`, `POSTPROCESSING.pdf` und ihre PDF-Erzeuger beschreiben jetzt den einen Kern/Kompatibilitätseinstieg, begrenzte Root-Links und fehlende vollständige Dateierfassung. Der Postprocessing-Text bezeichnet `--watch --once` nicht mehr als rein lesende Diagnose und führt kein Watcher-Beispiel für den Repository-Sampleordner aus. Die aktualisierten PDFs wurden zunächst temporär erzeugt, mit `pypdf` gelesen (zuletzt 146 bzw. 16 Seiten) und dann in den Arbeitsbaum übernommen; `tools/test_print_core_docs.py` sichert ausgewählte Aussagen. Die Prüfung deckt nicht alle PDF-Aussagen ab; weitere Handbücher, historische Texte, Gesamt-CI und Geräteabnahme sind offen. PDF-Änderungen sind aktuell nur im Integrator-Arbeitsbaum, nicht mit dem Koordinationscommit veröffentlicht. |

## .107: Mehr echte Stücklisten, Quellen und fortsetzbare Druckproduktion

56 von 61 Katalogeinträgen haben jetzt eine eingefrorene Stückliste (vorher48).
Drei Bundles werden aus ihren belegten Kindsets zusammengesetzt; fünf Inventare
bleiben ausdrücklich unbekannt. Ein separat installierbares, SHA-geprüftes
LDraw-Ergänzungspaket mit originalen CC-BY-Nachweisen schließt viele Quelllücken.
Maximal acht Kopien pro neuer Farbplatte; fertig geprüfte alte Jobs bleiben
erhalten. Abbruch und Wiederaufnahme ohne Veröffentlichung eines Teilsatzes.
**Nicht gleichbedeutend mit 56 fertigen Drucksets oder physischer Freigabe.**
Einrichtung und Restlücken: [Praxisfortsetzung .107](PRACTICAL-PRINTING-26.107.md).

## Aktueller Teilschritt .106: Praxis-G-Code implementiert, Produktion aktiv

[Praxisslicer / STL / Minifig / Display](PRACTICAL-PRINTING-26.106.md).
Gelieferte32607/93061 werden verwendet. Minifig:9 Einzelteile/3 Farbplatten.
Micro-Orchid6569161-1:39 Teile/15 Positionen/7 Farbplatten erzeugt.
Keine physische Passungsfreigabe. Weitere Set-Inventare in echter Produktion,
13 Inventare weiterhin unbekannt. Nicht alle Aufgaben pauschal erledigt.
Die nachstehenden .105-Zahlen sind historische Stichtage.

## Aktueller Teilschritt .105: Duesen und Display implementiert

Bricks/Blocks0.2/0.4/0.6-Vertrag, echte LCD-Konfigduese/Feinteileempfehlung,
Blocks-Z-/Wand-/Loch-/Kettenkorrekturen und sicherer Offline-STL/ZIP-Intake.
Nicht bloss neue Tests. Uploads analysiert;32607/93061 noch kein Druckjob.
Botanicals1 erzeugtes Komplettpaket/61 Katalogeintraege;20 bekannte Inventare
mit diesen Teilen,13 fehlende Inventare. Vollstaendige Profilvalidierung,
MASTER/A38/C39, restliche Botanicals und physische Feldabnahme bleiben offen.
Details/konkrete Restarbeit: [PARTS-NOZZLE-DISPLAY-26.105.md](PARTS-NOZZLE-DISPLAY-26.105.md).
Nachfolgende alte Staende sind Historie, nicht neu als abgeschlossen melden.

# Aktuelle Aufgaben – konsolidierte Sicht mit .104-Teilabschluss

Basis: .103-Liefercommit `a09aecd`, Produktquelle `1b68d94`. Diese Sicht ordnet
bestehende Auftraege ein, ersetzt/loescht keine Originalforderung. Historische
Berichte/Checkboxen gelten fuer ihren damaligen Stand, nicht als heutige
Vollabnahme. Keine neue Maschinen-/Config-/Klangfreigabe.

**O** Offline-Arbeit/Einzelpruefung offen; **T** Teilnachweis; **R** konkrete
Referenz fehlt; **F** Feldabnahme; **D** entschieden geparkt/abgelehnt.
Die 81 Registerzeilen, 24 A38-Pakete, C39/U46/MASTER ueberlappen: NICHT addieren.
Nicht einzeln neu belegte Anforderungen bleiben offen.

## 1. Naechste Arbeit

1. **C39-13/A38-13:** [Kalibrierungs-Ergebnismatrix](KALIBRIERUNG-ERGEBNISMATRIX.md):
   Inventar umgesetzt; Smooth-/PA-/Retract-Kontext in .97/.98/.99 begrenzt umgesetzt; manueller Flow-Rechenkontext in .100;
   Temp-Kontext in .101, Iron-Berichtskontext in .102; Profil-Ladesperre in .103; volle M01-Matrix bleibt offen.
2. **REGISTER #20/A38-04..06:** verbleibende Naming-/Originalschutz-/PIC-/Queuepfade.
3. **B39-ALL/U46-01:** alle Originalsets weiter; Orchid ohne Toleranzerweiterung.
4. **A38-01/07..12/17..20:** Quellen-, Objekt-, Parser-, Geometrie-/Dokuvertraege
   einzeln mit Code/Gegenprobe abschliessen. Feld separat, nie erfinden.

## 2. Spaetere Teilabschluesse haben Vorrang vor alten Offen-Meldungen

| Stand | Abgegrenzter Abschluss / Vertrag |
|---|---|
| .92 | Retract-Werteditor: native Annahme vor Save/Spiegeln; RETRACT-PREFERENCES-26.92.md. |
| .93 | Retract-Schalter: SD-/Fehler-/pre-BEGIN-Sperren, reine Praeferenz; RETRACT-TOGGLE-26.93.md. |
| .94 | CLEAR_OVERRIDES: SD-/Fehlersperren, kein nativer Reset; CLEAR-OVERRIDES-26.94.md. |
| .95 | Materialauswahl/-Save: SD-/Fehlersperren, NICHT globale Profilvalidierung; MATERIAL-PROFILES-26.95.md. |
| .104 | 15 weitere Profil-Save/Delete/Restore-/Arm-/Queue-Einstiege SD-gesperrt; 0.2-mm-Teiledruckempfehlung/Blocks-Status und Sculta-Recherche dokumentiert. PROFILE-WRITERS-26.104.md; PARTS-NOZZLE-BLOCKS-26.104.md. |
| .103 | Sieben Profil-Ladeeinstiege waehrend SD/Fehlersperre/pre-BEGIN schreibfrei; keine globale Profilvalidierung. PROFILE-LOAD-26.103.md. |
| .102 | Iron-SD-Kontext/RAM-Zeuge; nur absolute Werte berichten, keine Feature-Umrechnung/Writes. IRON-CONTEXT-26.102.md. |
| .101 | Temp-SD-Kontext/RAM-Abschlusszeuge inkl. Thermalgrenzen; nur zwei gespeicherte Hotend-Wuensche. TEMP-CONTEXT-26.101.md. |
| .100 | Manueller Flow-Rechenkontext/RAM-Rechenzeuge, BASE-Eingabe; keine SD-Druckherkunft. FLOW-CONTEXT-26.100.md. |
| .99 | Retract-SD-Ergebnis: deklarierter Kontext/RAM-Zeuge, Fan-/Block-Motion-Latches; .96-Pins bleiben hoeher; RETRACT-CONTEXT-26.99.md. |
| .98 | PA-Ergebnis: deklarierter Kontext, RAM-Zeuge, Fan-/Smoothing-Latches; PA-CONTEXT-26.98.md. Kein Gesamt-M01-Abschluss. |
| .97 | Smooth-Ergebnis: deklarierter Kontext, RAM-Zeuge, strikte Linienauswahl; SMOOTH-CONTEXT-26.97.md. Kein Gesamt-M01-Abschluss. |
| .96 | Vier native Retract-LIVE-Pins schlagen Datei/Saved/Drive/Start auch AS_SLICED; explizite Feld/ALL-Freigabe; LIVE-PRIORITY-26.96.md. |

.96-Pins: RAM ueber normales Reset/Ende/Cancel, nicht ueber Neustart; kein
*_BASE-Adminschutz/Write-Rollback. Andere globale Parameter/Writer bleiben O.
Gruene .96-Quell-/Liefer-CI, 300 Tests/Umgebung, 2085 Makrochecks, 23 Goldens,
28 PDFs: `verification-26.96/summary.json`, KEIN Gesamt-MASTER-Abschluss.

## 3. Alle A38-Pakete, keine Forderung verloren

Vollstaendige Herkunft/Abnahmekriterien:
[ANALYSE-RESTAUFTRAEGE-26.38.md](ANALYSE-RESTAUFTRAEGE-26.38.md).

| ID | Stand | Verbleibender Abschluss |
|---|---|---|
| A38-01 | T/O | Jede Briefing-/Masterkonzeptforderung mit Code/Test/Grenze/Entscheidung; keine geerbten E-Flags. |
| A38-02 | T/O/R/F | ALLE Original-Botanicals; Lily-Softwarepaket ist keine allgemeine Montagefreigabe. Nutzerfreigabe 02.01.2027: alle Original-Botanicals freigegeben. 46 Sets konfiguriert, 41 mit gespeicherter Teileliste; 10371-1, 11515-1, 11516-1, 11519-1, 11522-1 ohne (Online-Abruf nötig). |
| A38-03 | T/O/R/F | Original-Clips/Gelenke/Finnen/Supportkontakte und reale Entfernung, keine Ersatzteile. |
| A38-04 | T/O | Scale/Twist/Mirror: private Ausgabe, No-Clobber und Revisionspruefung; Originalarchiv: kooperativer Prozesslock und Identitaetspruefung nach Sperrwartezeit, Mehrprozess-Tests. Fremdwriter, gepinnte Verzeichniszugriffe, uebrige Writer und Crash/Restore bleiben offen. [Details](ARCHIV-SPERRE-WIP.md). |
| A38-05 | T/O/F | PIC-Wechsel/Unterordner/Namen, grosse/defekte Decoderinputs, Ausgabe/Fehlerzustellung. |
| A38-06 | T/O/F | Alle Jobfamilien: Cancel/STOP/SKIP/Zombie/Registrierung/Meldung/Neustart. Alte Fixes erhalten. |
| A38-07 | T/O | .107ac: Objektpolygone/Identitaet fuer Scale/Twist/Mirror und synthetische Kette geprueft; allgemeine Instanz-/Helferidentitaet und weitere Kombinationen bleiben offen. |
| A38-08 | T/O/D | Multi-Output/Modellketten, Settings/Handoff/Cancel; kein neuer LCD-Ketteneditor. |
| A38-09 | T/O | .107ac: konservativer Modal-/Arc-Vertrag und Zeilenorakel fuer Scale/Twist/Mirror; uebrige Parserpfade und Makroeffekte bleiben offen. |
| A38-10 | T/O/R | Rollen/Pattern/Support/Events/UNKNOWN mit realen versionierten Slicer-/Negativfaellen. |
| A38-11 | T/O | Reale Prüfung erweitert (25.12.2026): 12 öffentliche Slicer-Dateien (Manifest `KORPUS-A38-11.json`, Abruf `tools/r2_fetch_real_corpus.py`, nicht im Repo). Gepoolt: WALL-OUTER Precision 0.28, INFILL-SOLID Recall 0.01, SURFACE-TOP Recall 0.00. Stützmaterial (8 266 Züge) wird zu 0 % als SUPPORT erkannt. Keine Stützregel eingebaut: Stützsignale sind nicht über Dateien konsistent. Offen: Stützerkennung, Füll- und Deckflächen-Erkennung; eigene Entscheidung nötig. Befunde: `REALE-GROUND-TRUTH-KORPUS-A38-11.md`, `REALE-GROUND-TRUTH-A38-11.md`. |
| A38-12 | T/O/F | Pass-0..11-Erhalt/Schema/Truncation, Host/Pi-Ressourcen; Sidecar ist keine Live-Abnahme. |
| A38-13 | T/O/F | Ganze Kalibrierungs-/Ergebnis-/Persistenzmatrix; .96 Retract-Prioritaet, .97 Smooth-, .98 PA-, .99 Retract-Kontext. |
| A38-14 | T/O/F | Maschinenbereiche/Probe/Park/Z/Dual-Z je Helfer; E1/E4 nur mit Test-Go. |
| A38-15 | T/O/F | Poll/Save/Decoder/Queue-Raten, Pi-RAM/Timing/SD-Budget; keine MCU-Heilgarantie. |
| A38-16 | T/O/F | LCD/Web/Display: Aktionen/Fehler/Bestaetigung/Ausfall/Neustart. |
| A38-17 | T/O | Fachliche PDF-Satz-/Bild-/Codeparitaet, nicht nur Builder/Stempel. |
| A38-18 | T/O | Explizite Formen/StringArt/Schablonen/Texturideen einzeln disponieren. |
| A38-19 | T/O | Quality/Speed-Fix: .107aa Modal-/Dateirevisionsschutz und Offline-Teiltests; Linienheuristik und reale Oberflaechen-/Kollisionsabnahme bleiben offen. Siehe `QUALITY-SPEED-107aa.md`. |
| A38-20 | T/O/F | .107ab: Texture-Modal-/Dateirevisionsschutz, E-Verteilung und synthetische Loch- sowie Scale→Texture-Gegenproben; reale Wandstaerke/Kanaele und weitere Kombinationen offen. Siehe `TEXTUR-GEOMETRIE-107ab.md`. |
| A38-21 | T/O/R/F | Shutdown mit realen Logs/Versionen: Probe/Host/Strom/Transport getrennt. |
| A38-22 | D | Universelle STL/Organik geparkt; begrenztes Blocks-Occupancy-STL/OBJ separat. |
| A38-23 | T/O/F | Host/Beeper/Opt-in erhalten; echte Ausgaenge/Idle, kein neuer Klangwechsel. |
| A38-24 | D | KI-3D/Sprachsteuerung spaeter; Quellen erhalten, kein Baubeginn. |

## 4. C39/U46/REGISTER/MASTER – keine Doppelzaehlung

- **C39-01/02/04/05:** Offlinefixes erhalten; Schraubenanzeige/-fahrt,
  Bridgehaftung, PID/Mesh real F. **C39-03/06/07/13:** Toolparameter,
  Ergebnisabhaengigkeit und sensorloser Resonanzpfad T/O/F.
- **C39-08:** .83 ergaenzt Frequenz/Masse/Laenge-Rechner. Kein Sensor/
  Universal-Soll/Autokorrektur; Hersteller-/Messvergleich F.
- **C39-09/10/11/12, U46-06/07:** FLOW/Smooth/PA/Retract/Temp/Iron besitzen
  SD-Wege (.43/.67/.74–.77), Schutz bis .85. ALLE verbleibenden Alt-/Druck-
  einstiege, globale Brim-/Erstlagen-/Meshabdeckung bleiben T/O/F.
- **B39-ALL/U46-01:** Original-G-Code mit Mengen/Farben, nicht nur Katalog/OBJ.
  Lily 6614217-1: vollstaendiges .71-Softwarepaket, 46 Exemplare/15 G-Codes.
  Orchid 6569161-1: 32607/93061 gesperrt, kein Teilsatz. Nur 53451 hat die
  genehmigte Nahtausnahme. Allgemeine Supports/Dekor/RC-/Originalmontage O/F.
- **U46-02:** begrenztes Blocks-Modell, keine universelle Solid-/Support-
  rekonstruktion. **U46-03/05/08:** Offline-Menueverschiebung/Schablonen/
  Single-Plate-Frames erhalten. **U46-04:** allgemeine Modell-/Multifileketten
  und komplette Mold-Vererbung O trotz zehn vorhandener Adapter.
- **REGISTER #20/21/35/38/40/43/58/67/73/79/80:** Naming/PIC/Last,
  Menue-/Auftragszuordnung/Testhygiene/Doku/UI/Erweiterungen nach Einzelvertrag
  offen. Nicht pauschal als Hardwarearbeit ablegen. Spaetere Fixes oben beachten.
- **MASTER J2:** `[~]` widerspricht spaeter „J2 DAMIT KOMPLETT“: begrenzte
  Mold-Stufen erhalten, Feld/Toolchain separat. **J3/J7:** UI/Fremddrucker T/O/F,
  Standard-Webeinbindung nicht ungefragt entscheiden. **J4:** „nichts umgesetzt“
  durch .33ff ueberholt. **J5/J8:** Ideen/Restkriterien einzeln pruefen.

## 5. Historie, Entscheidungen, echte Feldgrenzen

„Nur FLOW-SD“, „kein Lily-Paket“, „Retract-Prioritaet fehlt“, „H3 offen“,
alte Textursperre/fehlende Slicerfamilienquelle nicht erneut blind als Bug
melden. OFFENE-FRAGEN enthaelt beantwortete Fragen, alte Tracker/Analysen
referenzieren andere Commits. Historie erhalten, diese Sicht davor lesen.

B5 (Feature pauschal mit Wert 0 aus) abgelehnt. J1/#78/A38-22 STL,
J6/#81/A38-24 KI/Sprachsteuerung und explizit geparkte Ideen (zweifarbige
StringArt, Dreieck-/Sternrahmen) nicht ohne neue Entscheidung bauen.
E1/E4-Config/Probe, Druck/Passung/Montage, Pi/MCU/Audio bleiben echte F-Anteile.
Fehlende Originalreferenz blockiert nur den konkreten Nachweis, nicht alle
uebrigen Offlineauftraege. Keine Geometrie erfinden/Grenzen still erweitern.

## 6. Pruefung und Sicherung

[Vorbereitungsplan für spätere Drucker-Erprobung](DRUCKER-ERPROBUNG-VORBEREITUNG.md): getrennte Entscheidungen und Haltepunkte, keine Geräte- oder Installationsfreigabe.

`python3 tools/audit_calibration_results.py`: lesende Sechs-Werkzeug-Matrix
mit SHA. `python3 tools/test_task_consolidation.py`: Abdeckung, Links,
Inventargrenzen und drei verlustfreie Altbeleg-Rekonstruktionen.

Bei zuvor 252 Bytes Reviewreserve drei weitere alte XZ-Belege als
`.xz.delta.xz` erhalten: `tools/restore_evidence_delta.py DESCRIPTOR NEUER_PFAD`
rekonstruiert Original-XZ/Original-SHA. Alte Ledger/ZIPs und 128-MiB-Limit
unveraendert. Wiederaufgetauchten lokalen .30-Stand vor Fast-forward auf .96
vollstaendig gestasht. Aufgaben-/Entwicklerwerkzeug-Schritt, keine neue
Firmwarefreigabe; vollstaendiges .96-Softwarepaket nicht ersetzt.

## Neuer expliziter Auftrag ab .104

0,2-mm-Duese fuer feine Bricks/Botanicals/Klemmbauteile erlaubt und empfohlen,
kein automatischer Druck-/Passungsnachweis. Blocks weiter bearbeiten: begrenzte
Occupancy-/Saeulenwege vorhanden, Nozzle-/Linien-/Z-/Supportvertrag weiter O.
32607/93061 anhand Originalquelle weiter, kein Teilsatz. Forma/Sculta recherchiert,
isolierte Evaluierung vor Produktionsintegration. Weitere Writer-/Quellen- und Hardwaregrenzen bleiben nach dem begrenzten
.107y-Ladepreflight M01-Arbeit; siehe PROFILE-VALIDATION-107y.md.

### .107f Paketnachweis (nach Paketbau, nicht im Paket)
- Quellencommit: `25b67e8`; SHA-256: `9a0a7f295ddcb585acb565efa920741439bcdb75e02b60972623dd7ac63288b8`.
- Builder-Gates und R199 12/12; SHA, Vorprüfung, ZIP-CRC und 4776/4776 Produktdateien gegen Git-Archiv geprüft.
- Bildtests 11/11, Queue-/Bildregressionen, Renderer 2085/2085, R81 23/23 und beide Golden-Engines erfolgreich.
- Offline-Gesamtprüfung stoppte bei R165 mit acht bereits vor diesem Block dokumentierten Prüferbefunden: `S0` als Befehl missverstanden und delegierte `{rawparams}` nicht erkannt; restliche Prüfungen danach separat erfolgreich. Kein vollständiges grünes Gesamtprüfergebnis behaupten.
- GitHub-CI für Quellencommit zum Prüfzeitpunkt noch laufend; keine Hardware- oder Installationsfreigabe.

### .107g Sicherheits-Zwischenstand
- Diagnose: `docs-notes/SHUTDOWN-DIAGNOSE-20261213.md`; Klipper-Dateilistenfehler noch **nicht** behoben, nicht als Druckfreigabe verstehen.
- Quellencommit `2d7304c`; SHA-256 `ba4231d573dfc88a171ee52f4929cd9f9559e91d142811e410978ebbee533d93`. Builder/R199, CRC, Vorprüfung und 4778/4778 Dateivergleich bestanden.
- Watchdogtests 3/3, Root-Links 12/12, Renderer 2085/2085, R81 23/23, Selection 30/30, Queue 9/9; Recovery-Field-Check 24/26: die zwei Versionschecks akzeptieren keinen Buchstabensuffix, alle sonstigen Checks bestanden. Keine physische Prüfung.

### .107h – SD-Dateiliste und Diagnose (13.12.2026)

- Quellstand `1c4660601bb24bfd2429af62b509cdf3eb9e34e7`; Archiv
  `klipper-e3-r2d2-UPDATE-R2-2026-11-30.107h.zip`, SHA-256
  `8779e02ff375cb393aa6809205f4bc4c7133e3a0cb2667118fb0bb6a82d529cb`.
- Das im neuesten Doctor-Paket gelesene Klipper-`virtual_sdcard.py` stimmt
  bytegenau mit der Referenz überein. Das Extra wiederholt den betroffenen
  rekursiven Dateilistenlauf bei `FileNotFoundError` und überspringt dort
  verschwundene Einträge, ohne Links/Dateien zu löschen. Andere I/O-Fehler
  stoppen die Auswahl. Kein allgemeiner Schutz vor Fremdwriter-Rennen.
- Neue Crash-Snapshots enthalten eine `.log.gcode`-Downloadkopie mit
  Kommentarzeilen; nicht drucken. LCD-Generated wird bei Leerlauf nach
  Neustart wieder mit dem tatsächlichen Mirror abgeglichen. Nicht geprüft,
  ob dies die vom Nutzer gemeinte Ansicht ist.
- Tests offline: Guard 6/6, Root-Alias 12/12, Watchdog 4/4, Snapshot/LCD
  3/3, Update-Transaktion 8/8, ZIP-Preflight 9/9, Auswahl 30/30, R81 23/23;
  Builder/R199 12/12; CRC/SHA und 4782/4782 Archivdateien mit Git verglichen.
  Der installierte .107c-Updater wurde in einem Sandbox-HOME mit simulierten
  Services ausgeführt: neuer Updater erreichte Ende und installierte den
  Extra-Link. Das simuliert keine echten Dienste oder Hardware.
- Unverändert gilt: Keine Freigabe für einen unbeaufsichtigten Druck und
  keine Garantie für reale Funktion ohne Geräteprüfung. Das Extra muss vor
  einem Klipper-Neustart installiert sein; fehlendes Extra verhindert den
  Konfigurationsstart. Setup und updater melden Fehler, fremde Extras werden
  nicht überschrieben.

### .107i – neue Paketnummer

Neu nummerierte Fassung von .107h auf Nutzerwunsch; der Dateilisten-Fix,
der Crash-Download und die LCD-Generated-Korrektur sind funktional gegenüber
.107h unverändert. Zusätzlich erkennt der R244-Test Versionsbuchstaben.
Quelle: 555f402bd0cfbd2000ce89d37e1dc2f61f200edc; SHA-256: `7027831760164c98597e7305f8393ee5fb8b2fd40b216cda7e0787877425218a`.
Offline: R244 26/26, Guard 6/6, Crash/LCD 3/3, R81 23/23, Update 8/8,
Preflight-Tests 9/9, Builder/R199 12/12; keine Drucker-Hardwareprüfung.

### .107j – Statusabfragen und Homing-Absturz

Das Doctor-Paket 16:58:43 zeigt zwei Y-Homing-Abstürze `Timer too close`,
nicht den früheren Dateilisten-Shutdown. Die fehlerhaften, als ein Objekt
statt mehreren gesendeten Watcher-Abfragen sind im Log belegt und in `.107j`
korrigiert. Unbekannter Druckerstatus blockiert Live-Hintergrundarbeit bis zur
nächsten erfolgreichen Abfrage; --once bleibt bei Transportfehlern offline
verwendbar. Der tatsächliche Kausalzusammenhang zum MCU-Fehler und die
Wirksamkeit auf der Hardware bleiben offen; siehe SHUTDOWN-DIAGNOSE-20261213.md.

### Maschinenwerte: Synchronisierung

Velocity, Minimum Cruise Ratio und Square Corner Velocity werden direkt aus
Klippers Toolhead-Status gelesen und ohne verzögerten Start-Override gesetzt.
Neue Profile speichern diese Werte und den unabhängigen Acccap; ältere Profile
behalten die bisherige Bedeutung ihrer Druck-Acceleration. Mainsail-Änderungen
an `SET_VELOCITY_LIMIT ACCEL` setzen den Acccap, während der aktive
Datei-/Feature-/Basiswert den tatsächlich wirksamen Klipper-Wert bestimmt.
Ein freigegebener Cap bleibt beim Speichern und Laden freigegeben. Normale
Druckresets erhalten den Cap; nach Klipper-Neustart ist er flüchtig und kann
über ein gespeichertes Profil wiederhergestellt werden. Kalibrierung/Meshing
können temporär andere native Werte setzen; interne BASE-Befehle umgehen die
Makropolitik. Die Tests simulieren den Toolhead, nicht den realen Drucker.

### Live-Tuning-Menü: verständliche Reihenfolge

Die üblichen Eingaben stehen wieder vor den optionalen Freigaben, in der
bisherigen Reihenfolge. Die Freigaben bleiben funktionsgleich unter englisch
bezeichneten Untermenüs; ihre Erklärung nennt ausdrücklich, dass keine Werte
sofort zurückgesetzt werden. LCD und Web-Menü werden aus derselben Struktur
erzeugt. Verhalten der Bewegungs- und Prioritätsmakros wurde nicht geändert.


---

## 26.37 – Textur-Presets + Z-Naht-Menü + NAMENSKONVENTION (User-Auftrag)

- **Preset-Bestand**: Die Library (`variable_texture_lib`) hatte 226
  Einträge ohne echte Dubletten (geprüft: Name + Werte); die „etliche
  doppelten" sitzen im Geräte-User-Store (doppelter Auftrag / alte
  R232-Lib-Kopien). Lösung: **`_GEN_PRESET ACTION=cleanup`** (Menü:
  Pre-Print > Texture > My presets > Bestand bereinigen, 2 Klicks):
  entfernt (1) exakte Bibliothekskopien, (2) Look-Kopien (Werte bis auf
  den Seed gleich), (3) Nutzer-Dubletten (Name/Inhalt) – eigene
  Varianten mit abweichenden Werten bleiben immer.
- **Z-Naht-Vorlagen**: die 10 SEAM_*-Looks (`Naht-Rinde/Kante/Niet/
  Naht/Zipp`, je hart/sanft) sind in die eigene Schiene
  `variable_texture_lib_seam` + eigenes Menü **„Z-Naht Vorlagen"**
  umgezogen (Kaschierung: wirkt nur um die Z-Naht, verläuft in die
  Oberfläche) – unter den normalen Vorlagen nicht mehr gelistet.
- **NAMENSKONVENTION** umgesetzt (Kern `tools/r2_output_names.py`,
  Details `docs-notes/NAMENSKONVENTION.md`): keine Unterstriche, keine
  Versionsnummern, Marker-Kette neu→alt (neuestes direkt nach der
  Basis), Textur-Marker = Preset-Name (+B bei Kollision), ScaleXY kurz
  (`S100165085`). Verdrahtet: Scale/Twist/Mirror/Range/Texture/Cake/
  Blocks/Frames. Offen (gleiche Regel, Schritt für Schritt): die
  Generator-Alt-Stellen `V%02d_…`.


---

## 26.37b – Recherche Displacement/Tiefenmaps/Konturen + DISPLACE-Modus + Flow-Konvention

- **Recherche dokumentiert** (`docs-notes/RESEARCH-DISPLACEMENT-TIEFENMAPS-
  KONTUREN.md`): Bump vs. Displacement (CG + G-Code-Übersetzung),
  Tiefenmap-Algorithmen (Bild + G-Code), Anti-Verpixelung (Konturen/
  Vektorisierung), Color Picture vs. Lithopane (inkl. Pupillen-/Haar-
  Problem + Lösungsalgorithmen), Schablonen (Sprühen + Collage-Stapel à
  la Joker/Batman). Leitgedanke: einfache Basisgeometrie + Displacement-
  Map = Endgeometrie (Pixar-Cars-Prinzip).
- **DISPLACE-Modus im Texturing-Tool** (Hauptauftrag): echte Geometrie,
  `texture_delta` 0.5–25 mm (z.B. 20 mm Rinde am 10-cm-Zylinder),
  Z-kohärent = Schicht auf Schicht, immer unterstützt, keine schwebenden
  Pfade; Wand bleibt geschlossen (keine Löcher/Risse).
- **Flow-Konvention** (verbindlich für alles, `NAMENSKONVENTION.md`):
  Pfadlängenänderung → Flow-Neuberechnung je Segment. Displacement reitet
  E auf relativen UND absoluten E-Dateien; Scale (Flächenfaktor) und
  Twist (starr, E×1) sind konform. Offen: Algorithmen-Auswahl für
  Colorpic/Litho/Stempel/Plotter + Schablonen-Neubau (Recherche steht).

### 26.37c – Zwischenstand Bildverfahren (nicht abgeschlossen)

- Lithophane: LINEAR/BEER über LCD und Watcher wählbar; BEER ist eine
  Näherung mit angenommener PLA-Lichtabsorption, keine Materialkalibrierung.
  Ein Helligkeitsbild liefert keine echte semantische Tiefe von Gesichtern,
  Haaren oder Pupillen. Ein Porträt-Fix durch Regionserkennung ist offen.
- ColorPic und Sprühschablonen: LINEAR/KMEANS/ADAPTIVE über LCD/Watcher;
  LINEAR bleibt für bestehende Einstellungen Standard. Adaptive Tonstufen
  sind lokal und nicht mit physikalischer Objekttiefe gleichzusetzen.
- Noch offen: eigenständiger runder Collage-Stapelmodus mit belastbarer
  Passung und Montage; weitere Konturbereinigung für Stempel/Plotter;
  Materialkalibrierung und Druckerprobung. Keine Druckfreigabe.
- Sicherung: Der ältere abweichende Arbeitsbaum wurde vor dem Wiederherstellen
  des aktuellen Branches in einem Git-Stash und einem vollständigen WIP-ZIP
  gesichert; weder die alten Änderungen noch die Archive sind ein Release.

### 26.37d – Geschenkverpackung: Maßplanung (WIP)

`tools/r2_giftbox_plan.py` enthält den ersten Schritt für einen neuen
Faltverpackungs-Generator: Bettfläche inklusive Sicherheitsrand/Brim und
konservativ geschätzter Laschen-/Verschlussreserve, Drehung um 90 Grad,
gekoppelte Maßanpassung mit Reihenfolge der zuletzt geänderten Maße und
je drei Entwurfsgrößen für Schachtel und Tasche. Maße: Breite/Tiefe/Höhe.
Die Hüllfläche ist ein Planungsmodell und noch kein konstruiertes Faltmuster.
Die Prioritätenhistorie muss später von der Bedienoberfläche übergeben werden.

Offen: tatsächlich faltbare, einteilige Schnitte und ohne Klebstoff schließende
Verschlüsse konstruieren und physisch verifizieren; sinnvolle weitere Varianten
und Vorlagen; finale Maße/Limits anhand der echten Geometrie; G-Code mit
Außen-/Innenwand, Bottom/Solid/Top, optional Brim/Skirt/Ironing und 30 mm/s
über die üblichen änderbaren Feature-Konventionen; LCD, Queue, eigener Ordner,
Dateinamen, Dokumentation und Tests. Keine Druck- oder Funktionsfreigabe.

### Vorrang: Abgleich und Integration von Sicherungen

Vor neuen Ideen und vor Fortsetzung der Bildarbeiten: abweichende Sicherungen
inventarisieren, fehlende gültige Änderungen integrieren und gegen spätere
Nutzerentscheidungen prüfen. Aktueller Nachweis und offene Abweichungen:
[ARBEITSSTAND-ABGLEICH-WIP.md](ARBEITSSTAND-ABGLEICH-WIP.md). Ein ZIP allein
zählt nicht als Integration. Erst danach WIP-ZIP sichern und Bildblock fortsetzen;
Geschenkverpackung bleibt bis dahin nachrangig.

### Geschenkverpackung: integrierter Entwurf

Ein erster druckerwärts angeschlossener Entwurf liegt jetzt in der Projekt-Queue:
vier Ausführungen (Schachtel/Tasche, jeweils zwei Flappenvarianten), je drei
Größenvorlagen, getrennte Seiten-/Deckellaschen mit Schnittspalten, Faltzonen,
Stecknasen und Schlitzen sowie Grifföffnungen. Ein dreistufiges flaches
Druckbild lässt die Faltzonen auf einer Schicht. LCD-Maßänderungen berücksichtigen
jüngste Änderung, Bettgröße und Rand für optionale Haftung; der Worker prüft
nochmals. Brim, Skirt, Ironing und 30 mm/s als Vorgabe sind angeschlossen.
Dateien werden über den Queue-Worker im eigenen Ordner kollisionsgeschützt
veröffentlicht und die ursprüngliche Druckauswahl bleibt unangetastet.

Der praktische Teil ist noch offen: insbesondere Nasen, Gegenstücke, Griff,
Verschluss und wiederholtes Falten sind nicht gedruckt oder auf Kraft/Passung
abgenommen. Das Design kann je nach Material und Düse Veränderungen brauchen.
BOXLOCK besitzt nun zusätzlich Steckzungen und gegenüberliegende Aufnahmeschlitze;
BAGLOCK verwendet zwei statt einer Griffverschlusszunge. Die vier Varianten
sind geometrisch unterscheidbar. Die tatsächliche Wirkung der Verschlüsse,
weitere Varianten und Kalibrierung bleiben praktisch zu untersuchen.
Nur begrenzte Offline-Generierungs- und Queueprüfungen liefen bislang.

Arbeitsblock: Botanical, FileFix (inkl. Toolchain), OBJ und Optimized nutzen
für neue Anfragen die dauerhafte Queue; dateibasierte Varianten besitzen eine
private Quellkopie. Optimized bindet zusätzlich den Tuning-Snapshot. Gegen
Ende des Blocks liefen 183 gezielte Offline-Tests erfolgreich. Die Prüfung
alter Auswahl-/Recovery-Tests, weiterer historischer Unterschiede, des PDFs
und der reale Druckertest sind noch offen; dies ist noch kein neuer
installationsfertiger Kandidat.

### Scale, Twist und Mirror: modale und helikale Bögen (R2-2026-12-12.51)

Die drei Modifikatoren verarbeiten G2/G3 mit nur einer Zielachse und I/J-
Vollkreise bei bekannter Position, auch mit steigendem oder fallendem Z.
Bögen werden in G1-Sehnen mit interpolierter Höhe zerlegt; Scale verwendet
pro Sehne das Höhenprofil, Twist den jeweiligen Höhenwinkel. Bei Mirror für
nur ein Objekt bleiben andere Objektzeilen unverändert. Auch negative oder
null absolute E-Koordinaten sowie Rückzüge auf Bögen werden berücksichtigt.
Quelle, Einstellungen und Plattenausgabe bleiben wie bisher pro Queuejob
fixiert und nach Neustart automatisch abarbeitbar.

Im Stand .51 blieb E auch bei Z-Änderung unverändert. Dies wurde in .55
für höhenveränderliche Wege angepasst; siehe den Eintrag zu Twist .55. Unbekannte
Positionen und nicht unterstützte Koordinatenmodi melden weiterhin Fehler.

### Textur: modale X/Y-Bewegungen und Objektkontext (R2-2026-12-12.50)

Geraden und Bögen mit nur einer angegebenen XY-Achse werden mit der letzten
bekannten absoluten Gegenachse verarbeitet. I/J-Vollkreise ohne explizites
XY-Ziel sind ebenfalls möglich. Die unveränderte Quelldatei bleibt Grundlage
für Queue-Snapshot und Wiederanlauf. Vor einem bekannten XY-Stand werden keine
Koordinaten erfunden. Bei mehreren Objekten bleiben Anfahrposition und eigener
Projektionskontext auch für kurze Bahnen erhalten; ohne erkannte Außenwand
werden pro Objekt verfügbare extrudierende Bahnen genutzt.

Relative XYZ-Modi, unbekannte Bogenpositionen und weitere nicht modellierte
G-Code-Zustände werden weiterhin mit Fehler gemeldet; nicht jede mögliche
Slicerdatei wird damit abgedeckt. Physische Wandstärke und Stabilität sind
nicht allein aus der geometrischen Ausgabe gesichert.

### Textur: Flow und kurze Ausgangsgeometrien (R2-2026-12-12.49)

FUZZY, BUMPS und DISPLACE führen die Extrusion anhand des Verhältnisses der
jeweiligen geschriebenen zur ursprünglichen XY-Sehne nach. Explizite
E-Rückzüge und ihre Rückförderung bleiben unverändert; G10/G11 sind nicht aus
E-Werten ableitbar. Bei absolutem E wird die Differenz auch für nachfolgende,
nicht texturierte Bewegungen fortgeschrieben und bei G92 E zurückgesetzt.
Bogenextrusion nutzt das tatsächliche E-Delta statt der absoluten Endposition.
Kleine Geometrien müssen nicht mehr acht Außenwandzüge besitzen; fehlt eine
extrudierende Außenwand, dienen andere extrudierende XY-Züge als Fallback.
Ein Job ohne solche Züge und derzeit nicht unterstützte G-Code-Dialekte werden
weiterhin mit konkretem Fehler abgewiesen. Die Geometrie- und Flownäherung ist
kein neuer Slice und garantiert weder Wandstärke noch mechanische Stabilität.

### Scale X/Y: Mittelprofil, Wiederholung und Rückförderung (R2-2026-12-12.48)

Scale kann auch mit 100/100 als eigener Schritt und erneut in Werkzeugketten
laufen; es zentriert dabei weiterhin alle transformierten XY-Fahrten. Ein
Mittelprofil ohne abweichenden Topwert trägt nun auch das obere Ende im
Dateinamen, z. B. `S100165100`, einzeln wie in der Kette. Bei Mittelposition
0 bzw. 100 Prozent ersetzt der Mittelwert den jeweiligen Endpunkt. Die
LCD-Werte für Top/Middle springen zwischen 0 (aus) und 25 Prozent statt einen
ungültigen Zwischenwert zu speichern.

Explizite E-Rückzüge und deren anschließende Rückförderung werden vor der
Skalierung bilanziert; nur der danach verbleibende positive Anteil auf
XY-Segmenten erhält den Flächenfaktor X*Y. Das gilt auch für Bogensehnen,
relative und absolute E-Werte sowie E-Resets. Nicht aus explizitem E erkennbare
Firmware-Retracts sind nicht Teil dieser Bilanz. Die aktualisierte `SCALE.pdf`
beschreibt Bedienung und Grenzen; das Verfahren ersetzt keinen neuen Slice.

### Geschenkverpackung: Falz- und Steckspiel (R2-2026-12-12.47)

Die vier Varianten besitzen jetzt einstellbare Falzzonenbreite (0 = automatisch)
und Schlitz-Zugabe. Eine Falzzone bleibt eine Schicht dick; eine Einstellung
kleiner als die Düse wird auf die Düsenbreite angehoben. Die Schlitz-Zugabe
ändert die passenden Seiten-, Deckel- und Griffschlitze. Das Display zeigt
beim Anpassen die bedabhängigen Achsgrenzen; ein zuletzt vergrößertes Maß darf
andere Maße entsprechend der Priorität verkleinern. Effektive Maße und Werte
werden beim Abschluss gemeldet und pro Queuejob eingefroren. Die geometrische
Maskenerzeugung kann während der Berechnung abgebrochen werden. `GIFTBOX.pdf`
beschreibt Bedienung und einen beispielhaften Zuschnitt.

Die Verbindung ist ein konstruktiver Entwurf, keine nachgewiesene mechanische
Passung oder Wiederholfestigkeit. Material, Düsendurchmesser und Druckqualität
beeinflussen Falz und Steckverbindung; eine kleine Probe ist sinnvoll.

### Bricks-Integration für den Druckertest
Der Praxis-Slicer wird beim normalen Update/Setup vorbereitet; der sichere
Updater bleibt offline und der Kandidat nennt den separaten Setup-Schritt.
Katalog-Bedienaktionen ohne Dateien zählen nicht mehr fälschlich als fehlender
Generator. Fertige Katalogplatten werden im Generated-Menü angemeldet, die
versionierten Unterordner werden gefunden und ihre belegten Dateihashes nicht
nachträglich durch den Watcher verändert. Mehrplattenjobs mit Fortschritt laufen
über die frühere pauschale 20-Minuten-Grenze hinaus. Praxis unterstützt nun
auch PETG/ABS/ASA/TPU mit entsprechender Materialübergabe; deren Stützverhalten
und reale Passung sind nicht am Drucker erprobt. Echte Cura-Slices von zwei
lokalen Referenzteilen (PLA) und einem davon (PETG) wurden erzeugt.
Wichtig: Online-Katalogjobs verbleiben zunächst im älteren Nonce-Kanal; externe
Quellgeometrie wird nicht vor Auftragsannahme vollständig eingefroren. Dies ist
noch nicht die für alle Quellen gewünschte dauerhafte Dateibindung.

### Bricks Praxis: eine Platte je Queue-Job
Nach der Planung werden alle Platten eines Praxis-/Minifig-Auftrags als eigene
SQLite-Jobs in einem atomaren Batch aufgenommen. Jede Platte erhält ihre eigene
private STL-Kopie und eigene Einstellungen, Status, Abbruch und Veröffentlichung;
die laufende Platte behält das Zeitlimit, eine beliebige Zahl Platten braucht
nicht innerhalb eines einzigen 20-Minuten-Limits fertig zu werden. Der
Generator-Wartelisten-Zähler zählt die Platten und das Menü zeigt die ersten
acht Einträge. Fertige Platten bleiben bei späterem Fehler/Abbruch bestehen;
der Plan und optionale Plattenbelege liegen neben den Ergebnissen. Ein echter
Cura-Lauf mit 9 Teilen auf zwei PETG-Platten sowie Queue-Neustart/Einzelfehler
wurden offline ausgeführt. Aufteilung anderer Multi-Output-Generatoren und
neustartfeste Annahme der ursprünglichen Online-Katalogplanung samt vollständig
eingefrorenen externen Quellen bleiben offen; das ist nicht als generell fertig
zu bezeichnen. Ein unterbrochener laufender Job wird weiterhin zur Prüfung
markiert, nicht still wiederholt.


### Relative XYZ-Bewegungen (.52)
Scale, Twist, Mirror und Texture können G91-Wege mit bekannten Startachsen
verarbeiten. Intern wird eine private absolute Fassung verwendet; die Quelle
bleibt unverändert. E-Modus, G92-E, Bogenoffsets und Objektmarkierungen bleiben
erhalten. Unbekannte Startachsen und nicht unterstützte Koordinatenzustände
werden vor Veröffentlichung gemeldet. Makros innerhalb relativer Abschnitte
und Dateien, die im relativen Modus enden, können weiterhin durch die
Sicherheitsprüfung abgelehnt werden. Startmakros dürfen für die Berechnung
nicht als bekannte Position angenommen werden. Queue und Werkzeugkette nutzen
dieselbe Verarbeitung.


### Queue: fertige Ausgaben unabhängig von Quellen wiederfinden (.53)
Ist eine Ausgabe bereits mit dauerhaftem Beleg veröffentlicht, wird sie bei
der Wiederaufnahme zuerst anhand dieses Belegs und ihrer Prüfsumme geprüft.
Eine danach fehlende Eingabekopie oder Textur-MAP verhindert die Bestätigung
der fertigen Ausgabe nicht. Dies gilt für belegte Einzel-/Gruppenausgaben,
Blocks-/Botanical-Ausgabebäume sowie Praxis- und strenge Bricksplatten; alte
vorberechnete strenge Platten werden mit ihrem gespeicherten Hash geprüft.
Fortschritt und Plattenberichte werden weiterhin aktualisiert. Veränderte
Ausgaben werden nicht als eigene fertige Ausgabe ausgegeben. Existiert noch
kein belastbarer Ausgabebeleg, ist die gespeicherte Quelle weiterhin nötig.


### Kompakte Bewegungsbefehle in Modifikatoren (.54)
Scale, Twist, Mirror und Texture verarbeiten auch eingerückte und kleine
G0/G1/G2/G3-, G90/G91-, M82/M83- sowie G92-E-Befehle und direkt aneinander
geschriebene Achswörter. Führende Pluszeichen bei Zahlen sind möglich.
Die Umformung geschieht nur privat; Quelldateien und eingefrorene Queuejobs
bleiben unangetastet. Unbekannte Parameter, doppelte Achsen, nicht unterstützte
Koordinatenzustände und beschädigte Modusbefehle werden weiterhin gemeldet.
Selektives Spiegeln, Bögen, relative Wege, Ketten und Queue-Neustart sind
mit abgedeckt. Textur-MAP sucht relative Bildpfade wieder wie die normale
Texturverarbeitung neben der ursprünglichen Quelle, auch mit Dateinamen-
Fallback.


### Twist: Spiralwege und Extrusion (.55)
Bei XY-Bewegungen mit gleichzeitiger Höhenänderung wird die veränderliche
Verdrehung in kurze Schritte zerlegt; auch helikale Bögen erhalten bei
bedarf weitere Sehnen. Die abgelegte Extrusion folgt dem Verhältnis der
ausgegebenen zur ursprünglichen XY-Weglänge. Bei konstanter Höhe bleibt die
starre Drehung unverändert; explizite Retracts und Rückförderung bleiben
unskaliert, auch bei absolutem E und G92. Ein reiner Z-Schritt kann einen
zusätzlichen XY-Reiseweg bei der neuen Höhe erzeugen, damit die nächste Wand
am richtigen Punkt beginnt. Die Wege werden nicht auf Hindernisse geprüft.
Ist der Startpunkt einer ersten Bewegung unbekannt, bleibt deren E unverändert.
Queue, Werkzeugkette und Dokumentation nutzen dieselbe Verarbeitung.


### Scale: Höhenprofile bei Spiralwegen (.56)
Geraden und helikale Bögen mit gleichzeitigem Höhenwechsel folgen dem
eingestellten unteren, mittleren und oberen Skalierungsprofil in kurzen
Schritten. Die Materialschätzung integriert den lokalen XY-Flächenfaktor,
statt für einen langen Zug nur den Endwert zu verwenden. Zwischenpunkte
werden auch bei nah am Rand liegender Mittelposition berücksichtigt.
Explizite Rückzüge und deren Rückförderung bleiben unskaliert; die E-Position
bleibt bei absoluter und relativer Extrusion sowie G92 konsistent.
Nach reinen Z-Fahrten kann ein zusätzlicher XY-Reiseweg zum Profilpunkt
entstehen; eine Hindernisprüfung findet nicht statt. Ist der Startpunkt
unbekannt, bleibt die erste Bewegung bei der bisherigen Näherung. Queue und
Werkzeugkette verwenden die eingefrorenen Einstellungen.

### CI-Fortsetzung nach Auswahl-Suite

- 31 Auswahltests bestehen lokal. CI-Lauf `50225443664` für `05b40a2`
  scheiterte zunächst am Testfixture des erweiterten Menü-Sync-Checks; Fixture
  ist repariert und prüft nun auch veraltetes eingebettetes Menü. Weitere
  lokal gefundene Profiltests prüfen jetzt die tatsächliche atomare Ablehnung
  ungültiger Werte, statt teilweise Anwendung zu erwarten.
- Der lokale CI-Host-Schritt bleibt bei `tools/test_live_menu_usability.py`
  mit drei Fehlern stehen: fünf `__free_*`-Retract-Steuerelemente und
  „LIVE frei“ stehen im heutigen LCD-Menü, der Test erwartet deren Abwesenheit.
  Fachliche Historie und Verhalten prüfen, bevor Produkt oder Erwartungen
  geändert werden; nicht blind lockern. Weitere CI-Schritte sind ungeprüft.
- `M117 [!]` wird im UI-Testdouble als Anzeigeereignis erfasst; die Akzeptanz
  dieses konkreten Freitexts durch installierte Firmware ist damit nicht belegt.

### Retract-Menü: Historie und Vertrag

- `bd0749b` hatte die Freigaben gruppiert; `0849760` entfernte das Untermenü,
  `a19fb68` brachte fünf direkte Freigaben zurück. Da pro Feld ein Vorrang
  fortbestehen kann, bleiben alle fünf zugänglich, wieder gruppiert unter
  Live → Retraction → Retract priority, mit Erklärung und LCD/Web-Parität.
- Wichtige Korrektur zur Annahme „nur ausdrückliche Freigabe“: Seit `c6e6fac`
  löscht `_LIVE_RESET` bei Druckstart/Cleanup auch Retract-Pins. Der native
  Wert bleibt beim Reset zunächst unverändert, kann aber beim anschließenden
  Start übernommen/überschrieben werden. Diese bestehende Lebensdauer wurde
  nicht stillschweigend geändert; sie ist im Handbuch und Test abgebildet.
- Partielle Heizfehler mit gehaltenem Reader und M117-Simulationsgrenze sind
  auch im installierbaren Handbuch dokumentiert.

- Nächster lokaler CI-Blocker nach dem Menü: `test_shape_stencil_regressions.py::test_normalizer_keeps_numbered_feature_values` erwartet eine andere Reihenfolge von `TYPES`; Inhalt ist identisch. Ursache und Vertrag prüfen, bevor Erwartungen geändert werden.

### CI-Nacharbeit: Release-31-Regressionsprüfung

- Die Callbacktests führen die realen Callbackkörper mit ergänzten Abhängigkeiten aus und prüfen Metadaten vor Fertigmeldung sowie Fehlverhalten ohne Auswahl/Fertigmeldung. Der Index wurde aus der aktuellen Konfiguration regeneriert und das PDF neu erstellt. 13 Release-31- und 6 Dokumentationstests lokal bestanden; Paket .105: 12/12 Paketchecks. CI-Status für den neuesten Commit separat prüfen.

### Pilotnamen und aktuelle Kollisionsregel

- Release-36-Tests prüfen Markerketten, `B`-Kollisionen, atomare Veröffentlichung, Aufräumen und nicht erratene Altdaten. Fehler gefunden und behoben: Die 26.36-Pilot-Toolpräfixe gingen in der Kette verloren; unbekannte Werte heißen explizit `TexX`, `Runknown`, `BlkX`, `FrmX`. Keine bestehenden Dateien umbenannt. Lokal 15 Tests und 6 Dokumentationstests, Paketprüfung .106 12/12; vollständige CI separat abwarten.

### Frame-Status und Cake-Verzweigung

- FRAME_LIST meldet bei wartender Anfrage den Status ohne neue Operation; Status nach Ende aktualisiert asynchron. Cake BOTH und Mold BOTH sind branchfähig; nachfolgende Schritte laufen je Zweig. Release-46: 16 Tests lokal bestanden, zusätzlicher Queue-Neustarttest bestanden; beide Ausgänge und Fehler im zweiten Zweig geprüft. Quellenkommentare aktualisiert; Paket .107 12/12 geprüft, vollständige CI separat abwarten.

### Lokaler CI-Gesamtdurchlauf – offen

Der Workflow `.github/workflows/tests.yml` wurde lokal vollständig ohne vorzeitigen
Abbruch abgearbeitet (162 einzelne Kommandos; Installationsschritt durch vorhandene
Abhängigkeiten ersetzt, `PYTHONPATH=tools:.cache/arena-tests`). Der Lauf begann vor
den Testkorrekturen unten und ist **nicht grün**. Release 49 war bereits in Commit
`2bde38a` korrigiert; die zwei im Folgeauftrag genannten Testnamen gehören dort zu
Release 49, nicht Release 53. Release 53 hatte stattdessen eine veraltete
Nicht-PLA-Erwartung; der aktuelle strenge Planner erlaubt Nicht-PLA ohne Stütze/
Bridge, PLA-only-Stütz- und Bridge-Prüfungen bleiben erhalten. 25/25 gezielt grün.
Release 82/83 und 41 wurden nach ihren Fehlern ebenfalls gezielt korrigiert und
bestanden (14/14, 14/14, 16/16); kein erneuter vollständiger Durchlauf liegt vor.

Noch ungeklärt oder nicht vollständig behoben (Nummern = Position im lokalen Lauf):

- 108 `test_release106_profile_writers.py`: veralteter historischer Vergleich
  zur Optimized-Warteschlange und fehlendes `_GEN_QUEUE_INTAKE`-Testdouble;
  tatsächlichen dauerhaften Dispatch und Schutz vor Profiländerungen prüfen.
- 114 `test_release38_originals_and_sources.py`: alte Range-Watcher-Textstelle;
  aktueller dauerhafter Intake und exakte Bereichsverarbeitung müssen geprüft werden.
- 116 `test_release42_flow_queue.py`: alter Worker-/RAM-Guard-Test; FIFO,
  Stop, Busy und RAM inklusive negativer Mutation am aktuellen Worker nachweisen.
- 123 `r225_audit_fixes.py`: Modulanzahl und Metadata-Selbstheilung; aktuellen
  Paket- und Metadatenvertrag prüfen, nicht nur Zeichenketten ändern.
- 125/126 `analyse/golden_baseline.py verify` stable und next: Stringart
  `by_object`/Ausgabehash weichen ab; Ursache unabhängig analysieren, Golden
  nicht ungeprüft überschreiben.
- 127 `r197_gen_sweep.py`: sechs Fehler (Web-LCD-Auswertung/Objektinventar,
  Worker-/Queue-Annahmen und abgeleitetes Thumbnail); reale Wirkung prüfen.
- 130 `macro_render_test.py`: Plot-Konvertierung verlangt heute expliziten
  Ausgabepfad. 131 `r81_golden_check.py`: Range-Ende 999 wird heute strikt
  abgelehnt. 132 `audit_sweep.py`: Range-Ende 5 überschreitet vier Schichten.
  Tests auf aktuellen Sicherheitsvertrag umstellen, weitere Fehler danach prüfen.
- 160/161 `r91_simulate.py`: Texture-Schreibweise, Erkennung/Änderungen und
  ältere Namensannahme; Ursache und tatsächliche Funktion überprüfen. Der gleiche
  Befehl steht zweimal im Workflow. 162 `megatest.py`: Range-Rückgabe `None`
  bei alter Annahme, weitere Fehler möglich.

Weitere Schritte: alle Ursachen vollständig abarbeiten, nach Korrekturen den
kompletten lokalen Workflow nochmals in einem Durchgang ausführen, erst dann
Commit pushen und vollständigen GitHub-CI-Lauf des neuesten Commits abwarten.
Keine Hardwarevalidierung behaupten; Update .107 ist weiterhin nur paketgeprüft,
**nicht vollständig CI-bestätigt**. Lokale ausführliche Logs lagen während des
Laufs unter `.cache/arena-ci/` (ignoriert und nicht dauerhaft garantiert).

### Zwischenstand lokale CI-Untersuchung (2026-12-12, uncommittiert)

- `ded660d` ist weiterhin Vorfahr von HEAD; `.109` ist nur lokal vorbereitet, nicht gebaut oder veröffentlicht. Kein Push vor einem vollständig grünen Lauf aller 162 Workflow-Kommandos.
- Queue-/Intake-Verträge (Release 42/106/38), Audit, stabile und Next-Goldens sowie Stringart-Objektwechsel gezielt korrigiert und lokal geprüft. Der laufende Inventarlauf verwendet durch parallele Änderungen keinen einheitlichen Stand und muss danach vollständig wiederholt werden.
- `r197_gen_sweep.py` schlägt weiterhin fehl. Unter anderem unterscheiden sich Web-Auswertung und Jinja bei fehlenden Preview-Werten; weitere alte Worker-/Queue-/Thumbnail-Annahmen sind einzeln zu prüfen. Nicht durch pauschale Lockerung beheben.
- `macro_render_test.py`: mehrere alte Annahmen korrigiert. Letzter Lauf stoppte am Scale-Fixture ohne `G92 E0`; das Fixture ist angepasst, ein erneuter Gesamtlauf läuft. Weitere Fehler sind möglich.
- `r81_golden_check.py`: historische Engine aus Commit `649e31c` mit zugehörigem historischen Namensmodul verglichen. Neben Kennung, Zeitstempel, Auswahlkommentar und Metadaten unterscheidet sich bei Bodenfällen die Feature-Wiederherstellung; Fall mr09 hat zusätzliche G-Code-Unterschiede. Deshalb keine Referenzen blind aktualisieren; mr09 und übrige Änderungen vor Neu-Freeze einzeln verifizieren.
- `r91_simulate.py` und `megatest.py` weiterhin offen; Fixture-Korrektur in letzterem noch vollständig prüfen. Ersatzgeometrie für Botanicals und gültiger leerer Purge-/Endjob fehlen weiterhin.
- GitHub-CI für `665005a` ist fehlgeschlagen; weder `.107` noch `.108` als vollständig CI- oder hardwarebestätigt ausgeben.

#### Fortsetzung: gezielte Untersuchung `r197` / Makrolauf

- Der uneinheitliche Inventarlauf wurde bei Schritt 130 beendet; er ist kein Abschlussnachweis. Der gleichzeitig gestartete Makrolauf wurde nach längerer Wartezeit ebenfalls beendet: sein Watcher-Kind war bereits als Zombie beendet, während die Elternprüfung weiterhin auf ausbleibende Ereignisse wartete. Die konkurrierenden Watcher-Läufe können sich über den gemeinsamen Lock beeinflusst haben. Kein Makro-Ergebnis behaupten; künftig isoliert neu ausführen und Ursache der Watcher-Fixtures prüfen.
- `r197_gen_sweep.py` gezielt neu ausgeführt: 474 Prüfungen, zwei verbleibende Fehler im Web-LCD-Auswerter (8 Jinja-Abweichungen und nicht gerenderte Labels). Das Fixture lässt zahlreiche `_STATE`-/`_PREVIEW`-Felder aus, die in den Makro-Defaults vorhanden sind; gleichzeitig evaluiert der Web-Parser auch nicht gewählte bedingte Zweige. Beide Aspekte getrennt prüfen, den fehlenden-Werte-Fall nicht als Testfehler abtun.
- Vier veraltete Prüfverträge aktualisiert: Live-Objektmenge bleibt exakt mit Menürefernzen verglichen und auf 28 begrenzt; RAM-Prüfung berücksichtigt den zusätzlichen dauerhaften Texturauftrag; Queue-Clear prüft aktuelle Barriere und Schutz laufender Jobs; Range-Thumbnail wird aus eigenen Bewegungen rekonstruiert und gegen die tatsächlichen Bildbytes geprüft. Diese vier Prüfungen bestanden im gezielten Lauf. Keine pauschale CI-Freigabe.

#### Fortsetzung: Web-LCD und isolierte Makroprüfung

- `r197_gen_sweep.py`: 475/475 Prüfungen grün, einschließlich der vier zuvor angepassten Verträge. Der Web-Auswerter wertet bedingte Ausdrücke jetzt verzögert aus; eine Regression prüft auch, dass ein Fehler im gewählten Zweig weiterhin erkannt wird. Das Fixture ergänzt echte `_STATE`-Standardwerte aus der Konfiguration. Zusätzliche Menütests 10/10 und 6/6 grün.
- Watcher-Testharness prüft Kindprozess und Exit-Code, protokolliert Fehlerdetails und begrenzt Wartezeiten. Testweise beendetes Kind mit Exit 7 wurde unmittelbar erkannt. Der isolierte Fake bildet `manual_probe` und den bestätigten Generator-Hold nach; Delete-, Cake- und Stringart-Live-Szenarien gezielt ausgeführt. Ein altes Mirror-Fixture benötigt den expliziten XY-Travel; Quality-Fixtures verwenden den erforderlichen relativen E-Modus.
- Isolierter Makro-Gesamtlauf ist abgeschlossen, aber fehlgeschlagen: **1894/2085**, also **191 Einzelprüfungen offen**. Vollständige Liste: `docs-notes/MAKROPRUEFUNG-ZWISCHENSTAND-2026-12-12.md`. Diese einzeln gegen heutiges Verhalten prüfen, weder pauschal lockern noch als Produktfehler voraussetzen. `r81`, `r91`, `megatest` und weitere bisher bekannte Punkte bleiben ebenfalls offen.
- Noch kein finaler Stand eingefroren, kein abschließender 162-Kommandos-Lauf, kein Push; `.109` ist nicht bestätigt.

#### Makro-Fehlergruppen: Fortsetzung

- Die 191 Namen sind als vorläufiger Arbeitsindex in `docs-notes/MAKROPRUEFUNG-FEHLERGRUPPEN-2026-12-12.md` gruppiert (78 Queue/Intake, 32 Textur/Geometrie, 19 Ausgabedateien, 12 Menü/Anzeige, 24 Drucksteuerung, 26 noch zuzuordnen). Schlüsselwortgruppen sind ausdrücklich noch keine gesicherten Ursachen; jedes Ergebnis ist einzeln zu untersuchen.
- Menübreite: Der alte Test erfand bei `Deckel Ecken` den Wert 999, obwohl das zugehörige Maximum 64 ist, und nutzte den Maximalwert aus einem vorherigen Menüabschnitt. Der Test liest jetzt den eigenen Abschnitt; gezielter Abschnittslauf bestanden. Kein Menü geändert.
- Drei historische Feature-Setter: Sie sind keine entfernten Stubs, sondern delegieren an `_FEATURE_COMPAT_SET`. Makroprüfungen auf konkrete Delegation aktualisiert; `test_override_flow_regressions.py` 18/18 einschließlich neuer Prüfung, dass der echte delegierte Pfad bei aktiver SD-Kalibrierung keine Änderung zulässt.
- Queue-CLEAR: Der bestätigte Befehl delegiert heute an die dauerhafte Barriere statt sofort einen Nonce zu schreiben. Makroprüfung aktualisiert; fünf gezielte Queue-Tests grün, einschließlich echter Parser-Dispatch, Reihenfolge, Wiederanlauf und Schutz späterer Aufträge.
- Textur-Dateinamen/Fallback: `TexRIDGES` und B-Kollision stehen heute innerhalb der Markerfolge statt am Dateiende. Drei Makroprüfungen aktualisiert und gezielt erfolgreich: ursprüngliche Quelldatei und erste Ausgabe bytegleich erhalten; gültige Extrusionspfade ohne Außenwandmarkierung erzeugen Textur mit explizitem Fallback-Hinweis. Die übrige historische Textur-E-Prüfung im selben Abschnitt schlägt weiterhin fehl: Heute wird E an die tatsächlich geschriebene Weglänge angepasst. Die unabhängige Suite `python3 -m unittest -v test_texture_flow_modes` besteht 7/7 (M82/M83, G92, Retract/Prime, Bögen und Pfadlänge); die alte Makroprüfung ist noch nicht umgestellt.
- Seit dem 1894/2085-Lauf wurden Prüfscripte und Dokumentation geändert; ein neuer isolierter vollständiger Makrolauf steht noch aus. Die 191 sind daher der alte Referenzstand, nicht die aktuelle Fehlerzahl. Erst nach vollständiger Bearbeitung und grünem Makrolauf unveränderten Stand für alle 162 Workflow-Kommandos einfrieren; kein Push. `.109` bleibt unbestätigt.

#### Fortsetzung: Textur-Flow und Dateianzeige

- Makro-Isolationslauf nach den ersten Korrekturen: **1915/2085 bestanden, 170 fehlgeschlagen** (`.cache/arena-ci/macro-grouped-next.log`). Ein neuer Testbruch durch die unten genannte Anzeigeänderung wurde anschließend gezielt behoben; Gesamtwiederholung nach den weiteren Änderungen steht aus.
- Historische Textur-E-Erwartungen durch numerische Prüfungen der tatsächlich geschriebenen Weglänge, M82/M83-Gleichwertigkeit und Flow-Grenzen ersetzt. 1080 getestete Bogensehnen ohne Verletzung, Relief-/Grenzfallprüfungen grün, unabhängige Flow-Suite 7/7. Sicherheitsgrenzen und Retract-/G92-Prüfungen beibehalten.
- Mehrere historische V-Nummer-Dateinamen auf den aktuellen Vertrag korrigiert; Rahmen-Teilprüfung 10/10. Dabei tatsächlichen Anzeige-Befund behoben: lange Plattennamen zeigen in aktiven Listen Anfang und Ende statt nur eines gleichen Anfangs; die vollständigen Pfade bleiben Auswahldaten. Browsertests 11/11, Menü-Sync 10/10, `r197` 475/475. Web-Export aktualisiert, sonstiger lokaler Seiteninhalt geprüft unverändert.
- Arbeitsindex mit Ursachen und Prüfergebnissen ergänzt: `docs-notes/MAKROPRUEFUNG-FEHLERGRUPPEN-2026-12-12.md`. Makroprüfung und weitere Fehlergruppen sind weiter offen; kein abschließender 162er-Lauf und kein Push. `.109` nicht bestätigt.

### Makronachlauf vor lokalem Gesamtcheck (2026-12-12)

Isolierte Makroprüfung `macro-manual-final-candidate.log` 2090/2090 bestanden. Produkt-/Testursachen und Einzelprüfungen stehen in `MAKROPRUEFUNG-FEHLERGRUPPEN-2026-12-12.md`. Danach wird der Arbeitsstand für alle 162 Workflow-Kommandos eingefroren. Dies ist noch keine erfolgreiche Gesamt-CI, kein Push und keine Bestätigung von `.109` oder Hardware; nach jeder späteren Änderung ist der vollständige 162er-Lauf erneut nötig.

#### Fortsetzung: eingefrorener 162er-Lauf und gezielte Nacharbeit

- Vollständiger Lauf: 158/162 Kommandos grün, Worktree-Snapshots identisch. Fehler: R81, zweimal R91, Megatest. Kein Push; nach sämtlichen Änderungen ist ein vollständiger neuer Lauf erforderlich.
- R81: vollständiger Archivstand `b17affc` reproduziert die ursprünglichen Referenzen 23/23. Vergleich aller 13 Range-Ausgaben mit dem aktuellen Stand: Versions-/Auswahltexte, bei Bodenfällen Wiederherstellung des tatsächlich aktiven Features; nur mr09 zusätzlich Bewegungsänderung. Dort zeigte die alte Ausgabe nach `G92 E0` zuerst E9 statt E1 und verschob das enthaltene Fenster; aktuelle Ausgabe beginnt mit E1 und endet bei E48 im vorgesehenen Fenster. Neuer gezielter M82-Regressionsfall prüft Anfang, Ende und Fenster. 10 Process-Referenzen unverändert, Range-Referenzen nach Vergleich neu eingefroren; R81 23/23, Held-Workflow 29/29. Kein Hardwarebeweis.
- R91: relative Extrusion in den synthetischen Fixtures explizit gesetzt; Dateinamen, erlaubter Fallback für nicht erkannte Merkmale und Ein-Punkt-Verhalten an aktuelle Verträge angepasst. CRLF-Parität, Bettbegrenzung und 120 kollisionsfreie Ausgaben bleiben geprüft. Gezielter Lauf grün; der Workflow ruft ihn zweimal auf.
- Megatest: leere Bridge-Marker in zwei Ausgaben tragen keine XY-Extrusion. Feature-Inventar soll tatsächlich extrudierte Merkmale enthalten; Prüfung entsprechend modal extrusionsbewusst gemacht, echte Bridge-/unbekannte Extrusion und unbekannte Startposition gezielt geprüft. Vollständiger Megatest-Nachlauf noch ausstehend.
- Gezielter Megatest-Nachlauf: **224 Durchläufe, 237 Dateien, 0 Fehler**. Extrusions-/Modalregressionen: 18/18. Dies ersetzt nicht den erneuten vollständigen Workflow-Lauf.

#### GitHub-CI-Importfehler von `dc7fb46` (2026-12-12)

- `tools/r2_output_group.py` und `tools/r2_output_names.py` sind im gepushten Commit enthalten. R197 ergänzt `tools/` explizit im eigenen Prozess, löscht kein Publisher-Modul und bereinigt nur seine eigenen temporären Verzeichnisse. Der R68-Test in `macro_render_test.py` startet dagegen einen **eigenen** Python-`-c`-Prozess und lädt `r2_postproc.py` per `spec_from_file_location`; Python ergänzt dabei das Modulverzeichnis nicht automatisch. Der lokale 162er-Lauf hatte `tools` in `PYTHONPATH`, GitHub nicht. Das erklärt den Unterschied ohne gelöschte Datei oder Modulzustand aus R197.
- Reproduktion vor der Änderung: frischer R68-Prozess mit ausschließlich dem Abhängigkeitsverzeichnis in `PYTHONPATH` scheitert mit `ModuleNotFoundError: r2_output_group`; kompletter R197-Lauf unter denselben Bedingungen bestand 475/475. Fix: die Engine ergänzt ihr eigenes absolutes Modulverzeichnis für Geschwisterimporte. Die bestehende Gruppierungs-/Rollback-Implementierung bleibt unverändert.
- Gezielte Prüfung: isolierter Python-Prozess ohne `PYTHONPATH`, aus fremdem Arbeitsverzeichnis, lädt die Engine und den echten Publisher und erzeugt ein Label; Held-Workflow 30/30, Label-Atomic inklusive Rollback/Kollisionen 5/5, R197 475/475. Vollständiger lokaler und GitHub-Nachlauf stehen noch aus.

- Bricks-Leerauftrag: gesonderte Bestätigung und Queue-Pfad für gültige leere
  Listen implementiert; Details und verbleibende Prüfgrenzen in
  `docs-notes/BRICKS-LEERAUFTRAG-WIP.md`. Manueller Start kann heizen und purgen.

- Setup-/Update-Katalog: Die Dienstkonto-Ermittlung berücksichtigt nun eine
  geladene Unit ohne `User=` als root statt als sudo-Aufrufer. Die CLI speichert
  bewusst keinen Schlüssel als root; Umgebung und echte Installation bleiben
  zu prüfen. Einzelabgleich in `ARBEITSSTAND-ABGLEICH-WIP.md`.

- Optimierungs-Baseline: begrenzte Werteprüfung vor Restore und verzögertes
  Abräumen der Frage; Fehler im PRINT_END-Sonderfall und partielle Writes sind
  gesondert dokumentiert in `OPT-BASELINE-VALIDIERUNG-WIP.md`. Gesamt-M01 und
  reale Hardwareprüfung bleiben offen.

- Rate-Print-Ausweg: „Keep current 2x“ beendet eine offene Frage im Idle
  ausdrücklich ohne Restore oder Dateierzeugung. Aktuelle Werte einschließlich
  möglicher Teiländerungen bleiben bestehen; vor Druck prüfen. Offline und
  Einschränkungen: `OPT-BASELINE-VALIDIERUNG-WIP.md`.

- CI-Folgeprüfung zu `4542a6f`: Der Lauf scheiterte am veralteten vollständigen
  Handbuch-Makroindex (vier neuere Makros fehlten). Index aus aktuellen Quellen
  regeneriert und MANUAL.pdf aktualisiert; der betroffene Regressionstest
  bestand danach 14/14. Übrige CI-Schritte waren übersprungen und sind damit
  nicht nachgewiesen; Hardware- und Gesamtprüfung bleiben offen.

### Externer Review – Zwischenstand Filamentwechsel
- Bestätigt: `CHANGE_FILAMENT` prüfte nach `PAUSE` denselben vorab gerenderten Zustand und übersprang dadurch beim aktiven Start/Druck das Entladen. Die Pause zeigte bereits Lade-/RESUME-Hinweise; die Behauptung vollständig fehlender Hinweise stimmt so nicht.
- Bearbeitet: verzögerter Frischzustand nach Rückkehr des SD-Readers, Nachweis abgeschlossener regulärer Parksequenz und nativer Pause, homed axes, SD-/FLOW-Sperren sowie Temperaturwartezeit vor dem Entladen. Verweigerung bei unklarem Zustand. Nur Template-/Offlineprüfung, keine Firmware- oder Hardwarefreigabe.
- Offen: FORCE-Aufrufe im Legacy-Start sind absichtlich in Startabläufe eingebettet und dürfen nicht pauschal entfernt werden; Retry-Klassifikation und widersprüchliche Journal-Endzustände sowie die übrigen Reviewpunkte weiter prüfen. Finalisierungsfehler werden im Worker gefangen; ein zwangsläufiger Worker-Absturz ist bisher nicht belegt.
- CI für `5bb2739`: fehlgeschlagen in „STL numeric geometry and extrusion regressions (offline)“. Detailliertes Log beim Abruf nicht erreichbar (EOF), Ursache noch unbekannt; nicht als erfolgreich darstellen.

### CI-Abgleich nach 1738e6d
- GitHub-Lauf 51371635075 ist in der Makro-/Geometrie-Stufe fehlgeschlagen. Der Nutzer lieferte für den vorigen Lauf die vier konkreten Makro-Fehler; direkte Log-Abfrage scheitert hier weiterhin am Download. Vollständige lokale Makroprüfung des korrigierten Arbeitsbaums läuft.
- Die vier Erwartungen gezielt abgeglichen: `img_pick_request` ist ein bewusst persistierter, beim Start zu primender Bildauswahlkanal (jetzt 61 eindeutige Einträge); das Inventar ergänzt ausschließlich die vorhandenen Menüpunkte `__endq __keep` und `__gen __bricks __online __jobs __empty`; `OPT_KEEP_CURRENT` ergänzt eine bestätigte LCD-Aktion (66 relevante Zeilen; 68 insgesamt mit zwei ausgenommenen Sonderaktionen). Separate Verhaltensprüfungen für Bildauswahl, Baseline-Ausnahme und leeren Bricks-Auftrag bestanden (21 Tests).
- Retry-Review: permanente OS-Fehler wie verweigerte Rechte oder Read-only-Dateisystem schlagen sichtbar fehl statt endlos zu warten; ENOSPC und vorübergehende Fehler bleiben wiederholbar. Queue-Testmodul: 41 Tests bestanden. Fehlende/unklare Errnos bleiben kompatibel als vorübergehend klassifiziert.
- Vor Testpaket/Release weiterhin tatsächliches Ergebnis des vollständigen CI-Laufs prüfen; bislang keine Hardwarefreigabe und kein installiertes System getestet.
- Lokale vollständige Makroprüfung für `c8a6144`: 2087/2090. Die vier vorher gemeldeten Inventar-/Nonce-Prüfungen bestanden; drei ältere Filamenttests rendern noch den aufgespaltenen Einstieg statt des eigentlichen Frischzustands-Helfers. Ihre Erwartungen wurden auf den Helfer mit tatsächlich inaktivem SD-Reader aktualisiert, einschließlich Heizwartezeit vor Entladen. Drei isoliert ausgeführte Originalprüfungen und die drei dedizierten Handoff-Tests bestehen; komplette Wiederholung gestartet. Keine Hardwareprüfung.

### Externes Review: Struktur und Verpackungsumfang
- Am konkreten Produktarchiv `R2-Review-05a887f.zip` nachgezählt: `r2_postproc.py` 42.106 Zeilen, LCD-Konfiguration 24.040 Zeilen; 266 `except Exception`, davon 95 ausschließlich `pass` (AST-Zählung). Dies belegt nicht, dass jeder breite Catch ein Fehler ist; kritische Kategorien gezielt nach Verlust sicherheitsrelevanter Fehler prüfen. Refactoring nur schrittweise und mit Verhaltensvergleichen, keine ungetestete Großzerlegung kurz vor Testpaket.
- `_subdivide_poly`, `_gear_tooth289`, `_cross_poly289` sind jeweils zweimal definiert und paarweise AST-identisch. Die zweite Definition überschreibt die erste; dies ist Wartungsrisiko, nicht allein ein belegter Laufzeitfehler. Bereinigung und Duplikatschutz nach dem Testkandidaten gesondert prüfen.
- Der historische externe Auftrag beschreibt ein anderes vollständiges Quellbundle; die später bewusst kompakte Produkt-ZIP enthält weder Manifest/`source/` noch `docs-notes/` oder `analyse/`. Das darin enthaltene `AGENTS.md` verweist teilweise auf fehlende Dateien. Die beiden Aufträge sind nun in den Notizen ausdrücklich getrennt; daraus keine vollständige unabhängige Prüfung ableiten.
- Kritik zu schneller Folge historischer Zwischenversionen ist als Prozessrisiko plausibel, beweist aber allein weder fehlende Tests noch konkrete Regressionen. Release-Stabilisierung/Abnahme und ausdrücklich ungeprüfte Komponenten bleiben offen.


- A38-11 Hinweis: MAN_V3 ist ein Sonderfall (einwandige Testhülle, fast vollständig mit Stützen gefüllt) und kein Maßstab. Referenz sind gängige Slicer-Abläufe und der Korpus.
