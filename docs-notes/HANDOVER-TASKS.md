> Zentrale aktuelle Aufgaben und Übergabe: [AKTUELLE-AUFGABEN.md](AKTUELLE-AUFGABEN.md). Diese Datei ist historische Quelle.

## Nutzerregel: Testzugang und Entscheidung über den Druck (2026-12-12)

Entwickelte Funktionen dem Nutzer zum Testen zugänglich machen; nicht allein
wegen fehlender Testdrucke, ausstehender physischer Abnahme oder eigener
Einschätzung der Druckbarkeit sperren. Bekannte Grenzen und tatsächlichen
Implementierungsstand verständlich nennen, ohne Testbarkeit oder Fertigstellung
vorzutäuschen. Die Entscheidung über Test und Druck trifft der Nutzer.
Notwendige Prüfungen auf gültige Eingaben, Dateiintegrität und technische
Ausführbarkeit bleiben als solche kenntlich; sie sind keine Druckfreigabe.
Aufgaben zusammenhängend bearbeiten und nicht für bekannte Zwischenschritte
unterbrechen.

> Gesamtstatus: [AKTUELLE-AUFGABEN.md](AKTUELLE-AUFGABEN.md). Aeltere Staende sind Historie.

## Aktueller Teilschritt .105: Duesen und Display implementiert

Bricks/Blocks0.2/0.4/0.6-Vertrag, echte LCD-Konfigduese/Feinteileempfehlung,
Blocks-Z-/Wand-/Loch-/Kettenkorrekturen und sicherer Offline-STL/ZIP-Intake.
Nicht bloss neue Tests. Uploads analysiert;32607/93061 noch kein Druckjob.
Botanicals1 erzeugtes Komplettpaket/61 Katalogeintraege;20 bekannte Inventare
mit diesen Teilen,13 fehlende Inventare. Vollstaendige Profilvalidierung,
MASTER/A38/C39, restliche Botanicals und physische Feldabnahme bleiben offen.
Details/konkrete Restarbeit: [PARTS-NOZZLE-DISPLAY-26.105.md](PARTS-NOZZLE-DISPLAY-26.105.md).
Nachfolgende alte Staende sind Historie, nicht neu als abgeschlossen melden.

> Aktueller konsolidierter Status nach .96: [AKTUELLE-AUFGABEN.md](AKTUELLE-AUFGABEN.md).
> Aeltere Staende unten sind Historie, keine erneute Offen-/Fertigmeldung.

## .96: Retract-LIVE-Prioritaetsblock softwareseitig geschlossen

Vier native Schluessel, RAM-Pins nur fuer explizite LIVE-Eingaben; schlagen
Datei/gespeicherte Werte/Drive/Start auch AS_SLICED. Alle beteiligten Writer
und echte Startketten integriert. Explizite schreibfreie Freigabe per Feld/
ALL und fuenf LCD-/Webaktionen. Pins ueberleben normales Reset/Ende/Abbruch,
nicht Klipper-Neustart. Roh-Captures und gewuenschte Savewerte bleiben getrennt.
21 neue Methoden; Vertrag LIVE-PRIORITY-26.96.md. Kein nativer-/Save-Rollback.
Andere globale Parameter/Profilvalidierung, MASTER/A38/C39/Botanicals/
32607/93061 und physische Druck-/Pass-/Montagefreigaben bleiben offen.

## .95: Materialauswahl/Presets umgehen die SD-Sperren nicht mehr

SET_MATERIAL (auch APPLY_PRESET=0) und SAVE_MATERIAL_TEMPS vor allen Reads/
Saves/PACE/Sync/Erfolg gesperrt: active/abort/cleanup, native printing/paused-
Kalibrierprefixe inklusive pre-BEGIN. Alte entsperrte Inhalte/Reihenfolge und
Defaults bleiben unveraendert; 23/1/11 Saves, kein nativer Apply/Reset.
14 neue Methoden, Vertrag MATERIAL-PROFILES-26.95.md. .92/.93/.94 erhalten.
Andere Writer/Materialprofilvalidierung, dauerhafte LIVE-/globale AS_SLICED-
Prioritaet, MASTER/A38/C39/Botanicals/32607/93061 und Hardwarefreigaben offen.

## .94: CLEAR_OVERRIDES umgeht die SD-Sperren nicht mehr

Sperre vor allen 66 Saves/Feature-Sync/Erfolg, einschliesslich nativer
printing/paused-Prefixe, pre-BEGIN und abort/cleanup. Kein FORCE-Bypass.
Historische Zielliste/Reihenfolge unveraendert; falsche 1:1-Zusage entfernt.
Kein nativer Reset, keine heimliche Erweiterung auf travel/andere Writer.
14 neue Methoden, Vertrag CLEAR-OVERRIDES-26.94.md. .93/.92-Policies erhalten.
Dauerhafte LIVE-/globale AS_SLICED-Prioritaet, weitere Writer und MASTER/
A38/C39/Botanicals/32607/93061 sowie physische Freigaben bleiben offen.

## 26.93: Retract-Praeferenzschalter abgesichert

Drei TOGGLE_OVERRIDE-Namen: SD-/Fehler-/pre-BEGIN-Sperren vor jedem Save,
Einschalten nur mit gueltigem eigenen Wert/Flag, OFF kann defekte Werte
entschaerfen. Bleibt reine Praeferenz, keine native Wirkung oder falsche
Current-ON-Zusage. 15 neue Methoden, Vertrag RETRACT-TOGGLE-26.93.md.
.92-Werteditor Save-vor-Apply ist bereits behoben (RETRACT-PREFERENCES-26.92.md).
Dauerhafte LIVE-/globale AS_SLICED-Prioritaet, weitere Praeferenzwriter und
MASTER/A38/C39/Botanicals/32607/93061 sowie physische Freigaben bleiben offen.

## 26.91: Retractwerte erst nach Startentscheidung nativ anwenden

Kein gespeicherter Retract-Apply beim Dialogoeffnen/Abbruch. Gemeinsamer
_START_RETRACTION fuer markierten und Legacy-Start, explizites APPLY statt
altem Ignore-Flag, eigene konfigurierte Unretractgeschwindigkeit. Schreibfreier
Preflight vor Startwirkungen, native Annahme vor vier Spiegeln; keine erfundenen
Fallbacks oder synthetischen File-Captures. 20 native/SD-/Startkettenmethoden.
Vertrag RETRACTION-START-26.91.md. LIVE bleibt RAM/current-only, generischer
Save-vor-Apply und globale andere Parameterprioritaeten separat offen.
MASTER/A38/C39/Botanicals insgesamt offen, keine physische Freigabe.

## 26.90: Direct-/Bowden-Preset nativ und waehrend SD geschuetzt

SET_EXTRUDER_DRIVE: fruehe sechs SD-/Fehler-/Startfenstersperren, nur TYPE,
aktuelles Extra pruefen/erhalten, native Annahme vor RAM und Speicherung,
fehlendes Modul ohne falsche Zusage. Bestehende Konstanten/Z-Hop-Policy;
Caller-/AS_SLICED-/LIVE-Prioritaet offen, kein Geraete-/Save-Rollback.
15 native/SD- plus 3 semantische Exportproben. Nur generierter Menue-JSON-
Whitespace kompakt: alle Strukturen/Actions/Hashes/Quellen gleich, feste
Reviewlimits, historische Archive/Belege unveraendert. Vertrag DRIVE-PROFILE-26.90.md.
MASTER/A38/C39/Botanicals bleiben insgesamt offen, keine physische Freigabe.

## 26.89: gespeicherte Retract-Anwendung und verlustfreie Reviewreserve

_APPLY_OV_RETRACT: nur aktivierte gespeicherte Schluessel nativ, all-off echter
No-op, Gesamtvalidierung vor Writes, native Annahme vor vier RAM-Spiegeln,
SD-/Fehler-/Startfenster gesperrt. 18 neue native/SD-Methoden. Vorherige Saves
und native Wirkung sind kein Rollback; Caller-/AS_SLICED-/LIVE-Prioritaet offen.
Reviewmanifest nur whitespace-kompakt, selbes Schema/alle Dateien/Hashes,
128 MiB und 10000 Dateien unveraendert, alte Manifeste lesbar. Vier neue
Kapazitaetsproben, kein Beleg/Archiv geloescht. Vertrag APPLY-RETRACTION-26.89.md.
MASTER/A38/C39/Botanicals bleiben insgesamt offen, keine physische Freigabe.

## 26.88: SET_RETRACTION-Dateiinterceptor nativ repariert

Extra wirklich weitergeben, ausgelassene native Werte erhalten, gespeicherte
Overrides nur pro aktiviertem Schluessel. Roh-/effektive Werte vor Writes
pruefen; native Annahme vor File-/RAM-Spiegeln, reine Abfrage ohne Reset.
Gleiche sechs SD-/Fehler-/Startfenstersperren; 18 neue native/SD-Methoden.
Vertrag `RETRACTION-INTERCEPTOR-26.88.md`. Live-/Profil-/Printstart-Prioritaet,
_APPLY_OV_RETRACT und Gesamt-MASTER/A38/C39/Botanicals bleiben offen.
Keine physische Freigabe. Logs verlustfrei gegen unveraendertes .87 komprimiert.

## 26.87: separater Live-Retraction-Setter jetzt nativ geprueft

SET_LIVE_RETRACTION: nur gelieferte Felder nativ, alle vier Werte vor Writes
validiert, native Annahme vor RAM, Abfrage ohne Reset, fehlendes Modul ohne
Ersatzwerte. Gleiche sechs SD-/Fehler-/Startfenster-Sperren wie beim .86-
Extra-Setter. 20 neue native/SD-Testmethoden einschliesslich aller vier
unveraenderten LCD-Eingaben und historischer Gegenbeispiele. Nur aktueller
Firmware-/RAM-Zustand, KEINE persistente oder Printstart-Prioritaet; alte
falsche Erfolgsaussage entfernt. Vertrag: `LIVE-RETRACTION-26.87.md`.
Andere Override-/Datei-/Profilwege und MASTER/A38/C39/Botanicals/32607/93061
bleiben offen; keine physische Freigabe.

## 26.86: alter Extra-Unretract-Setter wirkt jetzt im nativen Handler

SET_UNRETRACT_EXTRA nutzte den falschen nativen Parameternamen und meldete
Erfolg trotz unveraendertem Firmwarewert. Korrekt UNRETRACT_EXTRA_LENGTH,
endliche/atomare Eingabepruefung, fehlendes Modul klar abweisen, aktuelle
Statusabfrage statt alter Praeferenz, nativer Aufruf vor Speichern/Spiegeln.
SD-active/beide Fehlersperren/natives Startfenster blockieren den alten Setter.
Echte gepinnte SET_RETRACTION/G10/G11-Handler offline geprueft, kein physischer
Extrusionsbeweis. Anderer Live-Setter nicht pauschal abgenommen. Details:
`UNRETRACT-EXTRA-26.86.md`. MASTER/A38/C39/Botanicals/32607/93061 offen.

## 26.85: falsche Layer-Pause-/Ende-Vormerkungen im SD-Test sperren

SET_STOP_AT_LAYER, PAUSE_NEXT_LAYER, PAUSE_AT_LAYER und interner _END_AT_LAYER
pruefen active/beide Fehlersperren/natives versioniertes SD-Startfenster vor
allen Parametern/Seiteneffekten. Keine wirkungslose Zusage oder Vormerkung fuer
spaetere Drucke, kein nackter nativer Cancel am gemeinsamen Stopp vorbei.
Direkte SD Pause/Weiter/Abbruch bleiben bedienbar. Vorhandene Normalplaene
werden nicht geloescht; ausserhalb der Sperre alte Bodies unveraendert.
Details: `CALIBRATION-LAYER-PLANS-26.85.md`. Keine Hardwarefreigabe;
MASTER/A38/C39/Botanicals und 32607/93061 bleiben offen.

## 26.84: alte Tower-/Layer-Steuerung waehrend SD-Kalibrierung sperren

TEMP_TOWER_START/STOP und LAYER_MARK duerfen weder Heizziele noch fremde
Layer-/L2-/Pause-/Ende- oder Praeferenzwerte in die sechs SD-Kalibrierungen
schreiben. Sperre vor allen Seiteneffekten bei active/beiden Fehlersperren
und im nativen versionierten SD-Startfenster vor _BEGIN. Eigene SD-Stufen,
Layerzaehler und Z/Fan bleiben getrennt wirksam, Normaldruck-Bodies identisch.
Vorher eingeschaltetes altes tt_active bleibt bewusst fuer Normaldrucke
bestehen (bei Bedarf dort Stop waehlen). Details: `CALIBRATION-TOWER-HOOKS-26.84.md`.
Keine Hardwarefreigabe; MASTER/A38/C39/Botanicals und 32607/93061 offen.

## 26.67: Smooth als echter SD-Druck

Lokaler Abschluss: 42 Gates schließlich grün / 477 unittest, Makro 2078/2078,
Golden 23/23, Gen Sweep 481/481, Audit 82/0 FAIL, alle 28 PDFs .67.
20 neue Smooth-Tests plus Shapely1.8; echter Default19-Reader complete/331Moves.
Initialfehler und Nachläufe erhalten, kein erfundener fehlerfreier Erstlauf.
.66 nach PR61 bei zwei grünen CI-Läufen gemergt, main-Neubau bytegleich.
Inventar-Freeze: 25 BLOCKED, 23 NOT_VERIFIED, 13 MISSING_INVENTORY; 0 Freigaben.
Weitere Ergebnisse bis main-Vergleich getrennt sichern, ZIP nicht überschreiben.
C39-09..12 global und Register #67 bleiben offen. Details verification-26.67.


Smooth-LCD startet jetzt eine separat erzeugte, bestaetigte Virtual-SD-Datei:
Haftbasis mit 2mm Brim auf L1 (maximal halber Testfeed), unveraenderte Messlinien
auf L2. Echte Pause/Weiter/Abbruch sowie Z/Fan im Hauptmenue Kalib SD Steuerung.
Gemeinsamer Fehlerhook `_FLOW_SD_ERROR` im eigenen virtual_sdcard bleibt Pflicht.
Ergebnis rechnet mit dem erfolgreich abgeschlossenen Snapshot, nicht spaeteren
Menueaenderungen. Kein Autostart und keine Hardwareabnahme. Allgemeiner Umbau
von PA/Temperatur/Retract/weiteren Kalibriermustern und ALLE Botanicals offen.
Details: `docs-notes/SMOOTH-SD-26.67.md`. Vollstaendig freigegebene Originalsets: 0.

## 26.66 – konkreter PA-Smooth-Fehler behoben, Gesamtauftrag offen

Nach jeder Leerfahrt zur naechsten Smooth-Messlinie jetzt 2mm Rueckzug
wieder ausgleichen; erste Linie nicht doppelt primen. E-Bilanz mit bewusstem
Altfehler-Gegenversuch in 6 Regressionstests, CI ergaenzt. Kein fertiger
allgemeiner Kalibrierungs-SD-/Brim-/Live-Regler-Umbau; C39-09..12 offen.
ALLE Original-Botanicals weiter Auftrag, vollstaendig fertig/freigegeben 0.
Eingefrorene Inventarqueue laeuft weiter; eingefrorener Zwischenstand:
61 Eintraege, 18 BLOCKED, 30 NOT_VERIFIED, 13 MISSING_INVENTORY.
26.65-main-Neubau hat dieselben bisherigen Dateibytes/-modi, aber 9 spaetere
Belegdokumente zusaetzlich: NICHT bytegleich, historische ZIP unveraendert.
Ab jetzt erst alle Quelldokumente einfrieren, dann nur ZIP/Sidecar committen;
spaetere Inventarbelege bis zum main-Vergleich getrennt unter releases/ sichern.
Details: docs-notes/KALIBRIERUNG-26.66.md; keine Hardwareabnahme.

## 26.65 – Originalplatte 3031 und gesicherte Arbeitsstand-Kontinuität

Exakte native Schnitte vorhandener disjunkter Stützmasken-Komponenten, keine
Quellvereinfachung und unveränderte native Paar-/Gesamtbudgets. 3031 Farbe71 x1
wirklich als G-Code gebaut und unabhängig gegen Rohquell-Mittelpunkte geprüft.
Bambus jetzt 24 statt 25 gesperrte Positionen; vollständig fertige Sets weiter 0.
ALLE Botanicals und alle übrigen offenen MASTER-/A38-/C39-Pakete bleiben Auftrag.
R76-Testfixture von realer Runnerlast isoliert, echte Hostwarnungen unverändert:
Makronachlauf 2078/2078, 34 lokale Suiten/Gates, 345 unittest-Fälle. Initialfehler
bleiben dokumentiert; Register #67 nicht pauschal abgeschlossen. Alle 28 PDFs65.
Stand/Remote/Vorfahren geprüft; Inventarprüfer auf 317 Git-Blobs eingefroren.
Details: `BRICKS-PAKETSTAND-26.65.md`, keine Hardwareabnahme.

## 26.44: FLOW-Startfenster gegen Legacy-Eingriff reserviert

Zusaetzlicher Schutz vor dem ersten _FLOW_SD_BEGIN: der native SD-Reader setzt
print_stats bereits vor der ersten Dateizeile auf printing und gibt den Reactor
frei. _STATE_WATCHER reserviert nun auch dieses kurze Fenster fuer FLOW, ohne
Legacy-Dialog/Heiz-/Homepfad einzuschieben. Eigener Negativmutationsnachweis;
aktive FLOW-SD-Suite jetzt 20 Methoden. 26.43 bleibt unveraendert archiviert,
26.44 ist das empfohlene Paket. Alle Grenzen/offenen Aufgaben aus 26.43 bleiben.
Details: `docs-notes/FLOW-START-26.44.md` bzw. `FLOW-START-26.44.md`.

## Stand 26.43: erster echter FLOW-SD-Stream, Abnahme bleibt geteilt

FLOW_PRINT_CREATE baut ueber dieselbe globale FIFO eine ausfuehrbare, versiegelte
SD-Datei mit eingefrorenen Werten. Expliziter LCD-Start (2x), frisches Mesh,
kooperatives Heizen, normaler print_stats/Layer/SD-Fortschritt sowie echte
Pause/Weiter/Z/Fan/Cancel-Routen und Cleanup implementiert. Die .42-Vorpruefung
und alle alten Muster bleiben erhalten. Details: `docs-notes/FLOW-SD-26.43.md`
(bzw. `FLOW-SD-26.43.md` innerhalb docs-notes).
**Keine volle C39-09..13-/Hardwareabnahme:** Homing/Mesh nur an nativen
Befehlsgrenzen abbrechbar, kein sofortiger physischer MCU-Stopp. Stationaere
Pause ohne Parken, Haftung/Probe/MCU-Nachlauf am Zielgeraet noch zu pruefen.
Andere Kalibriermuster weiterhin mit eigenem Altgeometrieorakel zu migrieren;
Material-/Hardwarevererbung und Resultatgueltigkeit separat. Alle aelteren
Analyse-/REGISTER-/Botanicals-/RC-/Audio-Auftraege bleiben offen.

## Aktueller Sicherungsstand 26.42: FLOW-Vorpruefung in der globalen Queue

Workspace unveraendert .41 vorgefunden, sauber auf dessen Main-Merge gefast-forwarded.
Neue FLOW_PLAN_CREATE-Anbindung beider Engines an echte FIFO/Idle/RAM/STOP samt
atomarem, nicht druckbarem Pruefpaket. LCD: Plan erstellen + Status/Entsperren,
Doppelklick bindet Parameter UND Hardware. Alter FLOW_TEST unveraendert per
Konsole erhalten, nicht mehr versehentlich direkter LCD-Druckstart.
**Noch kein Virtual-SD-Druckjob!** C39-09..13, Start/Mesh/Overrides, Z/Fan/Pause/
Cancel/Cleanup und alle alten Register-/Analyse-/Botanicals-/RC-/Audio-Reste
bleiben Implementierungsauftraege, nicht still auf Feldtests verschoben.
Details: `docs-notes/FLOW-QUEUE-26.42.md` bzw. `FLOW-QUEUE-26.42.md` in docs-notes.

## Sicherungsstand 26.41: Wiederherstellung und FLOW-Geometriepilot

Workspace erneut alt vorgefunden; zuerst gesichert, dann sicher auf .40/Main-Merge
fast-forwarded. Originaldateien dauerhaft unter `docs-notes/recovery-26.41/` und
Hashinventar erhalten, nicht blind zurueckspielen. Kein Reset/Force-Push.

`tools/r2_flow_plan.py` liefert eingefrorenen Parametersnapshot, gleiches hohles
FLOW-Messmuster plus kontaktierenden 2mm-Brim/50%-Erstschicht und Grenzpruefung.
**Nur Offline-Bibliothek, BLOCKED_INTEGRATION, keine druckbare Datei.** Aktiver
FLOW_TEST und beide Engines rufen sie noch nicht auf. Queue, sicherer Start/Mesh,
LCD- und echte Virtual-SD-Pause/Z/Fan/Cancel samt Cleanup bleiben zu implementieren.
C39-09..13 und der gesamte alte Backlog bleiben offen. Keine Hardwareabnahme.
Details: `docs-notes/FLOW-PILOT-26.41.md` (von docs-notes aus `FLOW-PILOT-26.41.md`).

## Nutzerumfang 26.40: neue Kataloge OHNE Backlog-Reset

Neue Anhänge erweitern den Auftrag, sie ersetzen keine alten Aufgaben.
REGISTER-81, A38-01..24 samt Analyse-Quellenindex und C39-01..13/B39-ALL bleiben
verbindlich. Insbesondere echte steuerbare Kalibrierungs-SD-Jobs/Mesh/Brim sind
weiter Offline-Umbauarbeit, nicht auf Feldabnahme verschoben.

.40 integriert die gelieferten Rebrickable/LDraw- und RC-Quellenadapter,
SQLite-/Seitenkatalog, getrennte persistente Teilelisten, Originalmesh-OBJ/BOM-
Export und die bestehende globale Generatorqueue. Aktiver alter nativer
Bricks-Katalog/Figurenzweig deaktiviert, alte Daten/Consolefunktionen erhalten.
Quell-Setinventar ist NICHT Originalmontage oder druckfertiges Komplettkit;
RC-Quellenkollektionen noch ohne verifizierte Kit-BOM. Keine Vollerledigung.

Verbindlicher Vertrag: `docs-notes/GENERATOR-GRUNDREGELN.md`.
Umfang, Einrichtung, Bedienung, Limits und Reste: `docs-notes/KATALOGE-26.40.md`.
Zusätzlich A38-06-Teilbug repariert: globales STOP/SKIP auch im Busy-Yield-Warten.

## Vorrangiger Nutzerumfang ab 26.39

Konkrete Befunde/Abnahmen: `docs-notes/KALIBRIERUNG-NUTZERBEFUNDE-26.39.md`.
.39 repariert Schrauben-LCD/Positionierung, Bridge-Stuetzgeometrie/Adhaesion,
Mesh-/PID-/Parameterbedienung und versteckten Resonanzbaum. **Nicht fertig:**
C39-09..12: direkte Kalibrier-Makros in echte kontrollierbare Druckjobs umbauen,
Abbruch/Pause/Babystepping/Luefter, gemeinsame Mesh-/Erstschicht-/Brimregeln.
Das ist die hoechste naechste Offline-Umbauprioritaet, kein F-Abnahme-Vorwand.
Riemen: echte gefuehrte Messung noch offen, Luftrechteck ist nur Diagnose.
Botanicals: Nutzer will ALLE originalgetreu, Referenzen selbst zuordnen;
nicht immer erneut Teilenummern beim Nutzer zur Voraussetzung machen.

## Aktueller Ergänzungsstand 26.38 — 2026-11-30

Nutzerauftrag: auch unfertige/versteckte Aufträge unter `analyse/` nachverfolgen;
Botanicals **originalgetreu mit denselben Teilen und Montageergebnis**, keine
vereinfachte Ersatzversion. Der reguläre Export erzeugt deshalb nur explizite
BLOCKED_REFERENCE-Prüfberichte, solange Originalidentität/Teile/Montage fehlen.
Alte native Modelle und Daten bleiben erhalten, erfüllen diesen Auftrag nicht.

Aktive Aufgabenführung gemeinsam lesen:
`docs-notes/REGISTER-81-26.31.md` (ursprüngliche 81 Positionen),
`docs-notes/ANALYSE-RESTAUFTRAEGE-26.38.md` (24 Zusatz-/Restpakete),
`docs-notes/MASTER-TODO.md` (historische Detailforderungen/Entscheidungen).
Der neue Quellenindex erhält 1259 überlappende Belegdatensätze; das sind weder
1259 neue Aufgaben noch eine Einzelabnahme. Kein altes E/Checkbox-Häkchen
wird automatisch zum aktuellen Vollständigkeitsbeweis. Hardware-/D-Sperren
bleiben wirksam. ZIP/Commit/Push/Merge bleiben Pflicht bei jedem Sicherungsstand.
Nachweis: `docs-notes/RELEASE-26.38-VERIFICATION.md`.

---

## Sicherungsstand R2-2026-11-26.37 — 2026-11-30

Register #35: wiederholte automatische Override-/Feature-Erfolgsmeldungen
standardmäßig still. `SET_CONSOLE_VERBOSE ENABLE=1` aktiviert sie gezielt,
`ENABLE=0` beendet die Diagnose; nur RAM, nach Klipper-Neustart wieder OFF.
Status, NOTIFY, Warnungen/Fehler, Heiz-/Wartehinweise und explizite Live-Regler
bleiben sichtbar. Native Klipper-Echos/Stats und Watcher-Servicejournal werden
nicht gefiltert. 792 Alt-/Neu-Renders mit gleichen Nicht-Konsolenbefehlen;
1020 Lüfter-/PA-/Retraction-Zyklen: 3060 -> 0 R2-Erfolgsechos bei gleicher
Befehlsfolge. Quellstellenbilanz und Grenzen dokumentiert, kein MCU-Heilversprechen.
Erneut zurückgesetzten Workspace per Stash geborgen; identischen Altpatch und
frühere Dateien belegt, nach Historiennachladen sicher auf gemergte .36 gebracht.
Nachweis: `docs-notes/RELEASE-26.37-VERIFICATION.md`. Register weiter offen,
insbesondere Naming-Restmigration und Botanicals-Originalgelenke/Finnenstützen.

---

## Sicherungsstand R2-2026-11-26.36 — 2026-11-30

Register #20: aktive additive Naming-Pilotmigration für direkte Range/Texture-
Ausgaben (Tool zuerst, keine Unterstriche, Historie hinten, a/b/c/aa). Fertige
Dateien atomar ohne Überschreiben veröffentlicht; Altbestände nicht umbenannt.
**Weiter offen:** übrige Generatoren, Cake, Previews und Toolchain-Endnamen.
MANUAL-PDF-Native-Botanicals-Aussage und Versionskopf korrigiert; echte
Original-Clip-/Gelenkteile und Finnenstützen weiterhin offen. Nachweise/ZIP/PR:
`docs-notes/RELEASE-26.36-VERIFICATION.md`. Kein Gesamtabschluss des Registers.

---

## Sicherungsstand R2-2026-11-26.35 — 2026-11-30

Echte native Botanicals-STL-Kits/Platten für 25 Pflanzen × drei Haltungen,
bemaßte Montage-PDF/SVG; Originalkatalog bleibt separat erhalten. Keine exakten
Clip-/Kugelgelenknachbauten, keine erzeugten Finnenstützen, kein direkter Druck.
Bricks/Kit-Röhrenpfade und erste Kit-Lage korrigiert; physischer Fit bleibt offen.
Register #36: 226 Presets / 113 Muster (zwei je Muster). #75: Ein-Paket-Strategie
entschieden. #74: aktueller begrenzter Klipper-Quellenabgleich belegt. Optionaler
Space-Intro-Opt-in bleibt default OFF; neue Hörprobe und Regression vorhanden.
Workspace-Rücksetzung sicher geborgen; ZIP/Commit/PR-Merge siehe
`docs-notes/RELEASE-26.35-VERIFICATION.md`. **Kein Gesamtabschluss:** ursprüngliche
O-Aufträge (u.a. Dateinamenschema #20 und Gesamttesthygiene #67) bleiben offen.

---

## Sicherungsstand R2-2026-11-26.34 — 2026-11-30

Neue Benutzeraufträge: eigene Host-Roboterstimme (21 Namen/33 Varianten),
seltenes opt-in Idle-Repertoire, strikte Host/Beeper-Trennung; Botanicals als
Bricks-Unterkategorie und gemeinsame Bricks/Kit-Passungsdaten; Blocks-STL-Export.
**Botanicals bleibt Plan-JSON/PDF: echte organische Meshes fehlen im Anhang.**
Keine vollständige Offline- oder Hardware-Endfreigabe. Nachweis und offene
Integrationsgrenzen: `docs-notes/RELEASE-26.34-VERIFICATION.md`.

---

## Audio-Sicherungsstand R2-2026-11-26.33 — 2026-11-30

Pi-bestätigte Audiofehler jetzt im Paket behoben; neue eigene 16-Bit-Stimme
mit Hörprobe (Hörabnahme der neuen Stimme noch offen). Keine vollständige
Projekt-Endfreigabe. Nachweise: `docs-notes/RELEASE-26.33-VERIFICATION.md`.
81-Punkte-Restumfang bleibt offen, ältere Statusabschnitte folgen historisch.

---

## Synchronisierter Sicherungsstand R2-2026-11-26.32 — 2026-11-30

26.31 bleibt erhalten. 26.32 führt die zwischenzeitlichen GitHub-CI-Änderungen
sicher zusammen (ohne Reset/Force-Push); Produktlogik bleibt gleich,
Versionsstempel und alle 28 PDFs sind neu gebaut. Weiterhin keine Endfreigabe
und noch kein Arbeitsstand-Merge nach main. Aktueller Nachweis:
`docs-notes/RELEASE-26.32-VERIFICATION.md`; der detaillierte 81-Punkte-Restumfang
bleibt `docs-notes/REGISTER-81-26.31.md`.

---

## Maßgeblicher Sicherungsstand R2-2026-11-26.31 — 2026-11-30

**Zwischenstand, keine Endfreigabe.** Kein Workspace-Verlust festgestellt;
.30 bleibt unverändert erhalten. Neu: abgeschnittenen Setup-Schlussteil und
Recovery-Menü restauriert (ohne LED-Schicht), Preview-0/Fan-Randfälle,
OBJ-Datenschutz, Readiness-/Range-Metadatensignatur und Dateikollisionen
korrigiert. Dokumentationsprüfungen sauber, Makroindex 407, Texturkatalog 113,
alle 28 PDF-Builder lauffähig; neue Release-Regressionssuite 11/11.

**Nicht alle Offlineaufträge sind fertig.** Insbesondere Dateinamenschema #20,
die weiteren O-Zuordnungen und der abschließende Gesamt-Teststatus dürfen nicht
pauschal als Feldarbeit oder erledigt bezeichnet werden. Noch kein main-Merge.

- Aktuelle 81-Punkte-Einordnung: `docs-notes/REGISTER-81-26.31.md`.
- Nachweise, tatsächliche Nachläufe und Restumfang:
  `docs-notes/RELEASE-26.31-VERIFICATION.md`.
- Frühere Tabellen/Statusmeldungen darunter sind historische Befunde, kein
  aktueller Vollständigkeitsnachweis.

---

## Sicherungsstand R2-2026-11-26.30 — 2026-11-30

**Aktueller, maßgeblicher Zwischenstand:** Kein Workspace-Reset festgestellt.
Die Änderungen aus Paketen 1–4 und die Testreparaturen liegen vollständig vor;
beide Postprozessor-Dateien sind byte-identisch. Dieser Stand wird mit einer
eigenen ZIP, Commit und Push gesichert, ist aber **noch keine vollständig
abgenommene Endfreigabe**. Frühere Statusangaben unten sind Historie.

Grün nach erneutem Lauf: `config_validator.py`, `menu_sync_check.py`,
`test_release_regressions.py` (5/5), `r81_golden_check.py` (23/23).
Die Makro-Vollprüfung läuft separat. Doku-Abgleich r165/r265 hat noch echte
veraltete Angaben (Texturkatalog, Makro-Index, Inventar); PDF-Neubau und die
abschließende Testbatterie sind offen. Nicht als erledigt ausgeben.
Details und Fortsetzungsplan: `docs-notes/RELEASE-26.30-VERIFICATION.md`.
Die nächste Sicherung erhält eine neue Versionsnummer; ZIP .30 nie überschreiben.

---

# HANDOVER-TASKS — Komplette, kommentierte Aufgabenliste (Handover für den nächsten Agenten)

**Status:** **AUTORISATIVER HANDOVER-DOKUMENT** — créé für den Wechsel auf einen neuen Agenten / neuen Zweig.
**Quelle:** Vollständige Chat-Kommunikation (`/tmp/arena-coding-uploads/unsere_vollständige_Arena_Kommunikation.txt`, **9001 Zeilen, vollständig ohne Auslassung durchgearbeitet**) + direkter Code-Abgleich.
**Stand:** Release **R2-2026-11-26.24** (Branch `arena/6ce4402e-onmachinedesignstudio`).
**Vergleich:** Diese Liste wurde gegen `docs-notes/TASK-TRACKER.md` abgeglichen (siehe Abschnitt **VERGLEICH**).

> **WICHTIGE KORREKTUR:** Es gibt **kein „Range Rover"**. Das war ein **Versprecher** des Nutzers — es geht um den **Range-Tool-„Range error"**. Niemals „Range Rover" in irgendeine Liste übernehmen.

---

## GRUNDREGELN (verbindlich, vom Nutzer wiederholt formuliert)

1. **Alle Aufgaben kommentiert / geschrieben / vermerkt** — der ganze Chat bleibt im Auge, nicht nur der letzte Prompt. Nichts geht mehr verloren.
2. **Jede Aufgabe systematisch erfassen und nacheinander abarbeiten** — kein reaktives Verhalten auf den jeweils letzten Prompt.
3. **Bei jedem Schritt / jeder Pause eine fortlaufend nummerierte Release-ZIP bauen — OHNE AUSNAHME**, egal wie sinnvoll sie erscheint. **ZIPs werden nie überschrieben** — jede neue Aufgabe/Pause bekommt eine neue fortlaufende Versionsnummer.
4. **Immer kommentieren, immer committen, immer pushen** — Arbeit wird sofort gesichert (mehrfach kam es zu Reset/Rebase-Verlusten).
5. **Nichts löschen** — bei Unterschieden/Konflikten **mergen**; Engine/Daten behalten, in der alle Änderungen drin sind.
6. **Nur vollständige, saubere Lösungen** — kein halbes Entfernen, keine „Blendung": offen sagen, was im Code ist.
7. **Keine Zahlen/Features erfunden** — Status gilt nur mit Code-Beleg; sonst „offen / zu verifizieren".
8. **Alle Werkzeuge / Diagnose-Tools in der Release-ZIP enthalten** — nie per SCP/Hand lösen.
9. **Sich selbst prüfen** — den Nutzer nicht mit technischen Arbeitsschritten nötigen; maximal das finale Update liefern.
10. **Versionsnummern nur fortlaufend** — bestehende nie überschreiben; jede ZIP im Repo **trackt** (Download-Links existieren).

**Legende:** `[ERLEDIGT]` = im Code & verifiziert · `[TEILWEISE]` = teilweise, Rest offen · `[OFFEN]` = nicht umgesetzt / zu prüfen · `[BELEG]` = Code-Beleg verzeichnet · `[FELD]` = nur am Drucker lösbar.

---

## TEIL A — ERLEDIGT (im Code, mit Commit-Beleg)

### A1. Engine / Postprocessing
| # | Aufgabe | Status | Beleg / Commit |
|---|---------|--------|----------------|
| 1 | R286 Top/Bottom-Grundregel (kein Top auf Top, kein Bottom auf Bottom, kein Top direkt auf Sparse-Infill → Bridge) | `[ERLEDIGT]` | `318531e`; R111 grün. **Wichtige Korrektur:** Bottom ist **nicht verboten** — Layer 1 = bottom, danach solid infill → top → ironing (Standard-Schichtreihenfolge). |
| 2 | R283 Range-Endclamp (`sp` → `src_path`, silent NameError behoben; Duplizierung in `_next` entfernt) | `[ERLEDIGT]` | `8db94b8` |
| 3 | Range-Start ab Schicht 1 (`start = max(1, …)`, Menü `input_min: 1`, Toolchain-Schema `start min=1`) | `[ERLEDIGT]` | `531f101` |
| 4 | Vasen-Schichtzählung (`;LAYER_CHANGE` pro Revolution; Vasen zeigen korrekte Schichtzahl) | `[ERLEDIGT]` | 26.2-Zyklus |
| 5 | Vasenmodus-Pipeline (Achteck-Vase → ScaleXy → Twist → Range 112..320 → Texture TILES läuft durch; `make_range` Spirale-Synthese via Pre-Pass) | `[ERLEDIGT]` | 26.6-Zyklus |
| 6 | `zsize=None` → Engine nutzt **Maße der aktuellen Datei** (nicht Ursprungsgröße) | `[ERLEDIGT]` | 26.6-Zyklus |
| 7 | R290 Textur-Projektion **pro Objekt** (Mehrfachobjekte, `EXCLUDE_OBJECT_START/END`, byte-identical Solo-vs-Combined) | `[ERLEDIGT]` | `666b51d`, `af293f9` |
| 8 | R231 ARC-ANCHORED Mapping (bogenlängenbasierte Verankerung; automatisch, **kein printer.cfg-Eintrag nötig**) | `[ERLEDIGT]` | intact, verifiziert |
| 9 | R236 Spiral-Vase-Z-Zählung (Loop-Pre-Pass MEDIAN) | `[ERLEDIGT]` | intact, verifiziert |
| 10 | Texture-Watcher SyntaxError-Fix (`_tpar91`-Korruption, orphaned Fragment) | `[ERLEDIGT]` | `90ebcf7` |
| 11 | BLUR-Parameter (Engine, Toolchain, Preset-Speicherung, LCD-Menü `__blur`) | `[ERLEDIGT]` | `14f4b80` |
| 12 | MCU-Last-Optimierung: Segment-Merge (kollineare G1-Moves verschmelzen; `_MergeWriter`, `_GenE.line()`) | `[ERLEDIGT]` | `14f4b80` |
| 13 | CONF dynamisch (Ziel 1.0, nicht fest 0.7) + Ironing/Prime-Tower-Ableitung per Sequenzregeln | `[ERLEDIGT]` | `8938ec8`, `ca726a1` |
| 14 | R111-Geometrieprüfer (4 Failures = stale Tests gegenüber bewusster `.137`- + CONF-1.0-Änderung) | `[ERLEDIGT]` | `18d3e6e` |
| 15 | macro_render R94-GAPS-Crash (Body-Feature-Scan in `make_range` implementiert; `body_types/body_applies` waren nur Deklarationen) | `[ERLEDIGT]` | 26.12-Zyklus |
| 16 | r81 Golden-Check Re-Freeze (Stamp-Drift + ehrlicher Body-Scan; 23/23) | `[ERLEDIGT]` | `9674abd`, 26.12/26.13/26.14 Re-Freezes |
| 17 | Feature-Tagging-Audit (217 Vokabeln, 17 Canon-Features, Cross-Level-Verifikation) + 3 Bugs (BRIDGE-on-last-layer, APPLY_TYPE-Kanonisierung an 6 Stellen, stale CONF-Expectation) | `[ERLEDIGT]` | `441d699` |
| 18 | Intensivtest 26/26 Druckermodelle (4 Bettgrößen, Core X2/Standard/Large/Clipper) | `[ERLEDIGT]` | `441d699` |
| 19 | Ganzheitliches Projekt-Audit (196 .py Syntax, Abhängigkeiten, CJK/Kyrillica, PDFs) | `[ERLEDIGT]` | PR #28 (`e44d2c7`) |
| 20 | Handover-Dokument `docs-notes/HANDOVER-R286-BLUR-MCU-AUDIT.md` | `[ERLEDIGT]` | PR #28 |
| 21 | M300-Template-Fix (`{{ }}` → `{ }`, Klipper nutzt einfache Klammern) | `[ERLEDIGT]` | `6b95e8d`, PR #29 |
| 22 | SET_LED_STATE `{# #}`-Kommentar-Fix | `[ERLEDIGT]` | `0a52132`, PR #30 |
| 23 | MCU-Shutdown-Analyse (Twist-Toolchain → LED-Überlastung; Heilung = PR #30 + LED-Komplett-Entfernung) | `[ERLEDIGT]` | PR #30 + `e6f5585` |
| 24 | ScaleXY-Relocation (ScaleXY aus Texture-Tool → **Scale XY Tool**; Blur bleibt im Texture-Tool) | `[ERLEDIGT]` | `4710ae6` |
| 25 | RAM-Hygiene (`del` + `gc.collect()` nach Verarbeitung; `_LABEL_FONT_CACHE` bounded; Delta 0.0 MB) | `[ERLEDIGT]` | 26.6-Zyklus |
| 26 | gzip-lazy (Top-Level-Import entfernt, nur in Generator-Pfaden) | `[ERLEDIGT]` | 26.6-Zyklus |
| 27 | MIDI→WAV-Aufsamplung (`tools/r2_midi2wav.py`, offline, keine Live-Synthese) | `[ERLEDIGT]` | 26.6-Zyklus |

### A2. Audio / Sound
| # | Aufgabe | Status | Beleg |
|---|---------|--------|-------|
| 28 | L1 Audio-Quellen-Auswahl (`SET_AUDIO_SOURCE`: beep / klinke / hdmi; M300-Guard entlastet MCU bei Host-Pfad) | `[ERLEDIGT]` | `6a8aed8`, `c66f66a` |
| 29 | Echte 8-Bit-Audio (`tools/r2_audio_play.sh`, `R2_AUDIO_PLAY` via `gcode_shell_command`, WAV-Playback) | `[ERLEDIGT]` | `b3f9c74` |

### A3. Toolchain / Scale / Lüfter / Live-Tuning
| # | Aufgabe | Status | Beleg |
|---|---------|--------|-------|
| 30 | Toolchain-System (R259/R285: Jobliste als LCD-State, ADD/OP/SAVE/LOAD, Guards) | `[ERLEDIGT]` | R285-Zyklus |
| 31 | `TOOLCHAIN_ADD` erlaubt **alle 7 Registry-Tools** (range/scale/texture/twist/mirror/mold/mold_blank) + breite `except Exception`-Guards in allen Dispatchs (ADD/OP/LOAD/SAVE/R259) | `[ERLEDIGT]` | 26.2-Zyklus |
| 32 | Range-Doppelbestätigung (`SET_LAYER_RANGE` 2-Schritt: arm → PRES AGAIN → erstellen) | `[ERLEDIGT]` | 26.2-Zyklus |
| 33 | Lüfter-System **nur zwei Modi** (Scale = proportional / Hard = knallhart-Override), Pre-Print **und** Live-Tuning; kein Clamp/Bridge/Layer-2 | `[ERLEDIGT]` | 26.4-Zyklus |
| 34 | Flow-System wie Velocity (global + per-Feature, proportional, nachvollziehbar; `SET_FLOW_RATE` persistent) | `[ERLEDIGT]` | 26.4-Zyklus |
| 35 | Velocity Live-Tuning (SPEED_SCALE, Prozent, persistiert, `_LIVE_RESET` stellt wieder her) | `[ERLEDIGT, CODE]` | `5a61253`; **Runtime-Wirkung = offen (TEIL B 4)** |
| 36 | Retraction-Klarheit (Live > Pre-Print > Clipper; eindeutiger Wert, persistiert) | `[ERLEDIGT]` | 26.2-Zyklus |
| 37 | **ScaleXY-Middle (R285-Fix)**: `apply_scale` auf 3 Z-Punkte (Bottom→Middle→Top), bezier/linear, Middle X/Y + Position + Curve im LCD-Menü, Registry/TOOL_VAR_MAP/Adapter; ohne Middle byte-identisch | `[ERLEDIGT]` | **26.24** (`edb1b69`) |
| 38 | **Toolchain-Absturz (R271)**: Wurzel `TypeError: apply_scale() got an unexpected keyword argument 'scale_xy_mid'`; Chain-Läufe verifiziert, valides G-Code | `[ERLEDIGT]` | **26.24** (`edb1b69`) |

### A4. Export / Setup / Hardware
| # | Aufgabe | Status | Beleg |
|---|---------|--------|-------|
| 39 | OBJ-Export (Wavefront-OBJ, vertex-deduped, identische Triangle-Pipeline, Makro/Menü/Watcher/CLI) | `[ERLEDIGT]` | `d8ae9d6` |
| 40 | **STL-Export komplett entfernt** (Nutzer-Entscheidung: OBJ zuverlässig genug; `_stl_export`→`_obj_export`, `STL_EXPORT`/`__stl` entfernt, `--stl`→`--obj`) | `[ERLEDIGT 26.15, 26.26 WIEDERHERGESTELLT]` | **26.20-Regression durch `442e17d` (STL-Export war wieder da) → 26.26 vollständig restauriert** (Engine/Makro/Menü/CLI/Tests); `9ed0f08` → `e1c4606` |
| 41 | LED-Hardwareabfrage **separat in Setup UND Update** + `led_enabled`-Flag (alle LED-Makros No-Op bei 0) + allgemeine Hardware-Abfrage `r2_hw_survey()` | `[ERLEDIGT]` | `9ed0f08` (26.15) |
| 42 | **LED-Komplett-Entfernung** (alle LED-Verte entfernt; Inventar `docs/LED_LEGACY_INVENTORY.txt`; WebUI-Fake-Farbeffekte ebenfalls entfernt) | `[ERLEDIGT]` | `e6f5585`, `44609f6` |
| 43 | CALIBRATE_BELT neu gebaut (P1-02; `_R2_CONFIG`-Limits, kein `HOMING_VECTOR`, Scale-Modell, `belt_comp_x/y` in `_STATE` deklariert; Doppeldefinition behoben, LCD-Menü auf `MODE=`) | `[ERLEDIGT]` | `e192fd1` (26.14), `18959a7` |
| 44 | Generator-Druck-Gate (9 GEN_*-Makros refusieren Generation während Druck) | `[ERLEDIGT]` | `2eaef42` |
| 45 | gcode_shell_command: `command: bash <path>` **ist korrekt** (KIAUH/Klipper-native führt Shell-String via `subprocess.Popen` aus); Moduldatei-Validitäts-Check; Diagnose-Tool `tools/diag_shell_command.py` | `[ERLEDIGT]` | `5f3e1f0`, `5e4d05b`, `8493600` |

### A5. Menü / WebUI / Doku / Tooling
| # | Aufgabe | Status | Beleg |
|---|---------|--------|-------|
| 46 | Feature-Anzeige: **alle** Feature-Rows immer sichtbar & einstellbar (156 `enable:`-Zeilen → `enable: True`), inkl. Custom | `[ERLEDIGT]` | 26.4-Zyklus |
| 47 | Wartungsmenü: Clean Nozzle mit Aktiv/Deaktiv-Switch (Makro bleibt; falscher 11b-Block entfernt; bestehende `_PURGE_SMART`-Integration gesteuert) | `[ERLEDIGT]` | 26.5-Zyklus |
| 48 | Input-Shaper im Wartungsmenü (Vibration Cal.: Calibrate X/Y + Manual-Override + Resonanz-Scan) | `[ERLEDIGT]` | verifiziert, korrekt platziert |
| 49 | Kalibrierungsleiter erweitert (`CALIBRATE_STEPS`, `CALIBRATE_BELT`; Messwert-Eingabe + Makro-Berechnung) | `[ERLEDIGT]` | 26.4-Zyklus |
| 50 | WebUI: WebSocket-Subscription (Push nur bei Änderung) + G-Code-Batch-Dispatch + Mainsail-Integration (Custom-Button) | `[ERLEDIGT]` | `8550445` |
| 51 | LCD/WebUI-Menü-Sync (automatischer Export-Refresh in `install_web.sh`; Versions-Drift JS-`ver`-String im Build-Bump) | `[ERLEDIGT]` | `d399f8d` |
| 52 | Menu-Sync-Guard `tools/menu_sync_check.py` | `[ERLEDIGT]` | `54d4fd3` |
| 53 | Textur-Horizontalstreifen-Diagnose (`diagnose_banding()` in `r2_texture.py`: FREQ_ALIASING / SAMPLE_DRIFT / EXCESS_DISPLACEMENT) | `[ERLEDIGT, DIAGNOS]` | 26.5-Zyklus; **der eigentliche Fix = offen (TEIL B 2)** |
| 54 | Range-Eingabe-Feld-Clamp (Anzeige an `total_layers` geklappt) | `[ERLEDIGT]` | 26.5-Zyklus |
| 55 | PIC-Render-Script (`tools/r287_pic_render.py`: Vorschau als `.gcode` mit `_PIC`, Watcher-Skip, Auto-Render, Auto-Cleanup) | `[ERLEDIGT]` | 26.6-Zyklus |
| 56 | Doku-Wahrheits-Check (stale Muster-/Vorlagen-Zahlen dynamisiert; 28 PDFs neu; TOOLS_INVENTORY; README-Historie) | `[ERLEDIGT]` | `69cbbfe`, `e79b76e`, `3d279f0` |
| 57 | Release-Gates in `build_release_zip.py` (pre-build: config_validator, Jinja-Syntax, Menü-Drift, Postproc-Stamp; `--skip-gates`-Bypass) | `[ERLEDIGT]` | `9520102` |
| 58 | Versions-Sync (`variable_version` + `POSTPROC_RELEASE` + Web-Badge konsistent) | `[ERLEDIGT]` | 26.1-Zyklus |
| 59 | Release-ZIP-Build-Exklusion (`fnmatch`, Alt-ZIPs nicht einpacken) | `[ERLEDIGT]` | `61fffad` |
| 60 | Release-ZIP-Vollständigkeit (alle 28 Root-PDFs, `tools/fonts_src`, `tools/samples`, `r2_setup_lib.sh`, 4 Dokus + `printer.cfg.example` im ZIP) | `[ERLEDIGT]` | 26.3/26.13-Zyklus |
| 61 | ZIPs trackt (`.gitignore`-Zeile entfernt; 26.1–26.24 alle im Repo mit Links) | `[ERLEDIGT]` | `1906af5` |
| 62 | Zwei Engines vereint (`r2_postproc.py` == `r2_postproc_next.py`, SHA256 `3bac7032…`); PP-Switch-Makros truthful (No-Op) | `[ERLEDIGT]` | `eca5be1`, `c6da80e` |
| 63 | Live-Tuning-Variablen in `_STATE` deklariert (310 Vars) | `[ERLEDIGT]` | `5091b89` |
| 64 | LCD-Umlaute transliteriert (non-ASCII → ASCII) | `[ERLEDIGT]` | `a6ae70f` |
| 65 | TASK-TRACKER.md (46-Punkte-Rekonstruktion) + diese HANDOVER-TASKS.md | `[ERLEDIGT]` | `203c0e9`, dieser Commit |

---

## TEIL B — OFFENE FUNKTIONSBUGS (Prioritätsreihenfolge — aktuelle Abarbeitungsreihenfolge)

| Pri | Bug | Status | Detail / Code-Beleg |
|-----|-----|--------|---------------------|
| **1** | **Range-Tool: „Range error" / blauer Bildschirm** | `[ERLEDIGT 26.25, CODE]` | **NIEMALS „Range Rover" schreiben** — das war ein Versprecher. **BEHEBEN 26.25:** Wurzel = **Regression durch Commit `442e17d` (26.20, LED-Entfernung)**, die drei R286-Fixes revertierte: Engine `start = max(2, …)` → `max(1, …)`; Watcher R283-Pre-Scan-`sp` (NameError, stillschweigend gefangen → Endclamp funktionierte nie, ValueError nur im Poll-Log = der „Range error"-Blauschirm) → `src_path` + Duplizierung entfernt; Makro `start < 2` → `< 1`; LCD `__from` min 2→1 + total_layers-Clamp, `__to` min 3→2 + Clamp, RESPOND-Text From 1../To 2... **Verifiziert** (Chain-Tests, config_validator, menu-sync, test_toolchain). **Feld-Abnahme am Drucker = TEIL C 1.** |
| **2** | **Texturing-Verzerrung (Horizontalstreifen)** | `[OFFEN]` | Diagnose-Funktion (`diagnose_banding`) existiert, aber die **saubere Projektion** (Mapping zu Z-Höhe/Schichten, variable Schichthöhe, Mehrfachobjekte — R290 ist da) muss noch **tatsächlich umgesetzt und am Drucker verifiziert** werden. |
| **3** | **Velocity-Live-Tuning: zeigt 100%, Drehungen tun nichts** | `[OFFEN]` | Code da (`SPEED_SCALE`, persistiert), aber **Runtime-Wirkung am Drucker nicht verifiziert**. |
| **4** | **Feature-Listen falsch / nicht steuerbar** | `[OFFEN]` | Menü zeigt alle Features; Nutzer will **genau die Features der jeweiligen Druckdatei** (incl. Custom) sichtbar/kontrollierbar — keine Feature, das später unerwartet auftaucht. |
| **5** | **Druckgeschwindigkeit inkonsistent** | `[OFFEN]` | FILE_INFO-Werte (z. B. 60 mm/s) werden nicht eingehalten; Ursache im Code suchen. |
| **6** | ~~ScaleXY-Middle~~ | `[ERLEDIGT 26.24]` | Beispiel für die Prioritätsreihenfolge — **behoben** (TEIL A 37). |
| **7** | ~~Toolchain-Absturz~~ | `[ERLEDIGT 26.24]` | **behoben** (TEIL A 38). |

**Hinweis:** Die Prioritäten 6/7 sind erledigt; die Reihenfolge 1–5 gilt für die verbleibenden offenen Funktionsbugs.

---

## TEIL C — OFFENE AUFGABEN / FELD-CHECKS / ENTSCHEIDUNGEN

| # | Aufgabe | Status | Hinweis |
|---|---------|--------|---------|
| 1 | **Feldabnahme am Drucker** (inkl. **Range-Error-Fix 26.25**) | `[FELD]` | Alle Generatoren, Feature-Tagging, Postprocessing, Textur-Streifen, Cake-Schnitt, Watcher-RAM, Vasenmodus-Pipeline + **Range-Tool mit Schicht-1-Start und hohen Schichten** — offline-Gates können das nicht ersetzen. Nur der Nutzer kann das abnehmen. |
| 2 | **E1/E4 printer.cfg-Anpassungen** (position_min, Probe-Trigger) | `[OFFEN, ENTSCHEIDUNG]` | Benötigt Nutzer-Go + Feldtest. |
| 3 | **J1 (STL §24)** | `[ABGEHAKAT]` | STL-Export wurde **nach Nutzer-Entscheidung entfernt** (OBJ ist zuverlässig). J1 ist damit erledigt/abgehakt. |
| 4 | **J2 (Gießformen)** | `[ERLEDIGT]` | R270–R273 implementiert. |
| 5 | **J6 (KI-3D-Generierung + Sprachsteuerung)** | `[OFFEN, ZURÜCKGESTELLT]` | Großes Konzept, ausdrücklich für später; braucht Nutzer-Go. |
| 6 | **L8-RAM-Messung am Drucker** | `[FELD]` | Befehl: `ps -o rss= -p $(pgrep -f "[r]2_postproc.py --watch" \| head -1)` → Wert sollte nahe ~22–25 MB liegen (Basislast). |
| 7 | **MCU-Stats-Flut** | `[OFFEN, OPTIONAL]` | `Stats …`-Ausgabe ist **Klipper-intern** (nicht unser Code). Optional in `printer.cfg` über `stats_command` drosseln. |
| 8 | **macro_render 55–56 FAILs** | `[OFFEN, NICHT-ENGINE-BUG]` | Vorbestehende **Test-Harness-Artefakte** (Temp-Dir-Rennen), **keine Engine-Regression** (A/B-Baseline 26.12 == 26.13, Engine byte-identisch). LOW-Priorität, dokumentarisch. |
| 9 | **Hardwareprofile-System** | `[OFFEN, EMPFEHLUNG]` | Vollständiges Profil-System (Machine/Hardware Profile + Auto-Detection) — Architektur-Erweiterung. Teilweise vorhanden (`r2_hardware.cfg`, `r2_hw_survey`, LED-Wizard). |
| 10 | **WebUI-3-s-Polling-Fallback** | `[OFFEN, MITTEL]** | Kleiner Punkt, auf Wunsch abarbeitbar. |
| 11 | **CALIBRATE_BELT-Template-Prüfung** | `[OFFEN, MITTEL-HOCH]** | Template-Robustheit des neuen Makros prüfen. |
| 12 | **Travel-Move-Optimierung (G0)** | `[OFFEN, OPTIONAL]** | Niedrige Priorität. |
| 13 | **Doku/PDFs aktuell halten** | `[OFFEN, WIEDERKÄHRIG]** | Nach jeder Änderung: PDFs neu bauen, TOOLS_INVENTORY, README-Historie. |

---

## TEIL D — IDeen / AGENDA (für später)

- **J6:** KI-3D-Generierung + Sprachsteuerung (HF-Spaces-API, Mainsail-navi.json) — ausdrücklich zurückgestellt.
- **Frame-Oberflächenstrukturen, zweifarbig Stringart, Browser-Sound** — Backlog, Nutzer-Entscheidung.
- **Texture-Wunsch-Familien** — weitere plastische dekorative Muster (Deep-Relief + 55 Muster sind erledigt).
- **Hardwareprofile-System** (TEIL C 9).
- **Große Vision:** KI-Brücke + Spracheingabe (J6).

---

## VERGLEICH MIT `docs-notes/TASK-TRACKER.md`

Diese HANDOVER-TASKS.md ist die **detaillierte, kommentierte Fassung** der 46-Punkte-Rekonstruktion. Abgleich:

| Punkt | TASK-TRACKER | HANDOVER-TASKS | Unterschied |
|-------|--------------|----------------|------------|
| 30 | „Range-Rover" | **„Range error"** (TEIL B 1) | **KORREKTUR:** „Range Rover" war ein Versprecher — **nie übernehmen**. |
| 34/50 | ScaleXY-Middle | TEIL A 37 | Beide erledigt (26.24) — konsistent. |
| 44 | Toolchain-Absturz | TEIL A 38 | Beide erledigt (26.24) — konsistent. |
| B-Punkte | 18 Punkte | TEIL C + TEIL B | HANDOVER-TASKS fasst offene Punkte **priorisiert** zusammen und fügt Feld-Checks/Entscheidungen explizit hinzu. |
| C-Punkte | 14 Punkte | TEIL A/B/C | HANDOVER-TASKS hat **mehr Commit-Beleg** pro Punkt (aus dem vollständigen Chat-Log). |
| **Fazit** | — | — | **Keine Aufgabe verloren.** Der einzige Korrekturpunkt ist die „Range-Rover"→„Range error"-Korrektur; der TASK-TRACKER wurde entsprechend aktualisiert. |

---

## DER EINDEUTIGKE PROMPT FÜR DEN NEUEN AGENTEN

> **Du übernimmst ein komplexes, laufendes Coding-Projekt: das R2-D2 Ender-3 Klipper-Makrosystem** (Klipper-G-Code-Postprocessor + LCD/WebUI-Menüsystem + Generatoren/Modifikatoren für einen modifizierten Ender-3 mit SKR Mini E3 V3.0, Mainsail, 12864-LCD). Das Repository ist `Raz-666/onMachineDesignStudio`, Branch `arena/6ce4402e-onmachinedesignstudio` (aktueller Stand: Release **R2-2026-11-26.24**).
>
> **ERSTE SCHRITT — sofort, bevor du irgendwas änderst:**
> 1. **Lies zuerst `docs-notes/HANDOVER-TASKS.md`** — das ist die **autorisative Aufgabenliste** mit Status, Code-Beleg und den **bindenden Grundregeln**.
> 2. Dann `docs-notes/TASK-TRACKER.md` (46-Punkte-Rekonstruktion + Änderungsprotokoll).
> 3. Dann `git status --short --branch` + `git log --oneline -5`, um den aktuellen Stand zu prüfen.
> 4. **Wichtig:** `AGENTS.md` wurde auf den aktuellen Stand gebracht — lies auch dort die Regeln.
>
> **REGELN, die du strikt beachten musst ( vom Nutzer verbindlich gesetzt ):**
> - **Alle Aufgaben kommentiert/vermerkt — nichts geht verloren.** Arbeite **systematisch die ganze offene Aufgabenliste** ab, nicht nur den letzten Prompt.
> - **Bei jedem Schritt / jeder Pause eine fortlaufend nummerierte Release-ZIP bauen** (ohne Ausnahme, auch wenn sie dir sinnlos erscheint). **ZIPs nie überschreiben** — immer eine **neue** fortlaufende Versionsnummer (aktuell: nächste = **26.25**).
> - **Immer committen und immer pushen** — Arbeit sofort sichern (es kam mehrfach zu Reset/Rebase-Verlusten; bei einem nicht-synchronisierten Stand: `git fetch` + `git reset --hard origin/<branch>`).
> - **Nichts löschen** — bei Unterschieden **mergen**; Engine/Daten behalten, in der alle Änderungen drin sind.
> - **Nur vollständige, saubere Lösungen** — keine halbe Arbeit, offen sagen, was im Code ist.
> - **Evidenz vor Behauptungen** — jede Aussage mit Code-/Test-Beleg; ungeprüfte Texte sind kein Beleg.
> - **Keine Hardware-Aktionen** — offline arbeiten; Feldabnahmen am Drucker sind **Nutzer-Aufgabe**, nicht deine.
> - **Keine Fantasie-Regeln** — halte dich an übliche 3D-Druck-Abläufe (Schichtreihenfolge: bottom → solid infill → top → ironing). Bei Unsicherheit **nachfragen oder recherchieren**, statt selbst Regeln zu erfinden.
> - **„Range error"** — es gibt **kein „Range Rover"** (Versprecher). Niemals diesen Begriff verwenden.
>
> **OFFENE FUNKTIONSBUGS (Prioritätsreihenfolge):** (1) Range-Tool „Range error"/blauer Bildschirm → (2) Texturing-Verzerrung → (3) Velocity-Live-Tuning-Runtime → (4) Feature-Listen → (5) Druckgeschwindigkeit. (ScaleXY-Middle und Toolchain-Absturz sind **bereits behoben** — 26.24.)
>
> **ANFANG:** Starte mit **Priorität 1 (Range error)**, diagnostiziere im Code, behebe vollständig, verifiziere mit Tests, baue dann **ZIP 26.25**, committe und pushe.

---

## WORKSPACE-RESET-PROTOKOLL (wichtig — es kam wiederholt vor)

**Problem:** Lokale Arbeitsbereiche wurden mehrfach extern zurückgesetzt / neu ge-cloned — lokale HEAD landet auf einem Basis-Commit, während die Session-Commits nur noch auf dem Remote existieren.

**Bewiesene Wiederherstellung:** `git fetch origin` → Remote-Branch trug alle Commits → `git reset --hard origin/arena/6ce4402e-onmachinedesignstudio` → vollständige Wiederherstellung (untracked Dateien bleiben erhalten).

**Verbindliche Regel:** **Jeder Commit wird sofort gepusht.** Vor jedem Build prüfen, ob lokal und Remote synchron sind.

---

## AKTUALISIERUNGSPROTOKOLL (jeder Schritt wird hier vermerkt)

| Version | Änderung | Status |
|---------|-----------|--------|
| 2026-11-26.24 | Toolchain-Absturz behoben + ScaleXY-Middle implementiert. | `[ERLEDIGT]` |
| 2026-11-26.25 | **HANDOVER-TASKS.md angelegt** (komplette, kommentierte Aufgabenliste + Prompt); TASK-TRACKER korrigiert (Range-Rover → Range error); AGENTS.md auf aktuellen Stand gebracht. |
| 2026-11-26.25 | **RANGE-ERROR-FIX:** R286-Regression (`442e17d`) restauriert (Engine/Makro/LCD/Watcher); Release 26.25 gebaut+trackt. | `[ERLEDIGT]` |
| 2026-11-26.27 | **Release 26.27 + PR #35 MERGED**: Stamps 26.27; LCD-safe Texture-Keys; ZIP 26.27 trackt; R81 re-frozen 26.27; PR #35 **MERGED** (dd0a8d3, CI 13/13 green). |
| 2026-11-26.26-CI | **PR #34 CI-`suite` COMPLETE GREEN (CI-Fix-2)**: macro_render **2074/2074**, R81 golden **23/23**, CI **13/13 Steps**. 31 stale Tests modernisiert (Texture/Flow/Generator-Guard/R224/R98/R104.2/R106/R111/R120/R135/Watcher); `drift-ci`-Step entfernt (kein Provider/suite); R81-Referenzen 26.26-Stamp re-frozen. **PR #34 merge-fähig.** |
| 2026-11-26.26 | **STL-ENTFERNUNG WIEDERHERGESTELLT** (R2.14-Entscheidung, Regression `442e17d`) + **Range-Excerpt-PRINT_END als letzte Zeile**; Release 26.26 gebaut+trackt. | `[ERLEDIGT]` |
| 2026-11-26.28 | **Fix-Phase (BLUR, SET_AUDIO_SOURCE/R2_AUDIO_PLAY, LCD-Menüs, Stamp-Sync)** + Release-ZIP 26.28 trackt; PR #36 & #37 MERGED. | `[ERLEDIGT]` |
| 2026-11-26.29 | **Gruppe-A Lücken vollständig geschlossen (alle 8 Punkte verifiziert/umgesetzt):** (1) `r2_hw_survey()` + `led_enabled=0` in `tools/r2_setup_lib.sh`, `setup.sh`, `update.sh` (+ `r2_hw_write` case-Fix); (2) `SET_LAYER_RANGE CONFIRM=1` Doppelbestätigung (`> PRESS AGAIN`, 10s-Fenster); (3) `SET_FAN_HARD` + LCD Live (`HARD` / `HARD off`) + Pre-Print (`Fan Mode: SCALE / HARD` ab Schicht 2); (4) `CALIBRATE_STEPS` (`Steps Cal.`) + `CALIBRATE_BELT` (`Belt Cal.`) im Wartungsmenü; (5) `nozzle_clean_on` Ein-/Ausschalter in Wartungs- & Systemmenü (`CLEAN_NOZZLE` selbst unangetastet); (6) Labels-Flip `__labels __set __flp` aus Menü entfernt (Frame-Surface-Flip bleibt); (7) OBJ-Export-Menüeintrag `__preprint __file __obj` verifiziert; (8) `_overhang_scan()` in beiden Engines (`r2_postproc.py` == `r2_postproc_next.py`) restauriert. Suite 2078/2078, R81 23/23, Megatest 224/224 grün; Release-ZIP 26.29 gebaut+trackt. | `[ERLEDIGT]` |

**Regel:** Bei jeder abgeschlossenen/veränderten Aufgabe → Status hier aktualisieren, committen, pushen.
