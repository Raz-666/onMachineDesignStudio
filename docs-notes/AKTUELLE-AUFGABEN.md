# Zentrale Aufgaben- und Statusübersicht

**Pflege- und Einstiegspunkt für neue Arbeit** · Stand: 2026-12-12 · Ausgangsbasis
`d9d1c7b` plus der in diesem Arbeitsbaum dokumentierten Änderungen. Die
nachfolgenden .107- und älteren Abschnitte sind Stichtage; sie werden nicht
rückwirkend umgedeutet. Ein vorhandener Eintrag oder ein `[x]` allein ist kein
Nachweis für den gesamten heutigen Funktionsumfang oder eine Feldfreigabe.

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

## Aktuelle Übernahme: konkrete Arbeiten

| ID | Status | Forderung, Stand und Nachweis |
|---|---|---|
| TAKE-01 | T/O | Fehlgeschlagene GitHub-CI für `d9d1c7b`: Lauf 49000651740, Annotation `test_release92_drive_profile.py`. Lokal zwei Fehler reproduziert: veraltete Web-Menüexports und zu breiter historischer Gesamtmenü-Hash. Export aus LCD-Quelle synchronisiert; Drive-Menüabschnitt anhand des .90-Archivs geprüft und separat eingefroren. 18/18 Testmethoden lokal bestanden; die gesamte lokale CI-Schrittfolge „Host voice and imported generator contracts“ einschließlich des neuen Schutztests bestand danach. Vollständige CI für den neuen Stand steht aus; keine Hardwarefreigabe. |
| TAKE-02 | V/O | A38-04 Originalarchiv: fehlender/beschädigter Erst-Blob verweigert nun den nächsten Schutzlauf statt das aktuelle File zum Original zu erklären; vorhandene Blob-Dateien werden vor Wiederverwendung geprüft. Gezielt inkl. beider Engines und beider Rewrite-Wege getestet (`tools/test_job_safety_and_menu_sync.py`). Übrige Writer, paralleler Zugriff und Gesamt-Dateischutz bleiben offen. |
| TAKE-03 | V/O | Ausgabevalidator verweigert Ende ohne offenen Objektbereich sowie verschachtelte Starts; Negativ- und reguläre Folgen in `tools/test_job_safety_and_menu_sync.py`. Das ist keine vollständige G-Code-/Objektvalidierung für alle Parserpfade (A38-07/09). |
| TAKE-04 | V/O | `tools/menu_sync_check.py` schreibt jetzt nur in ein temporäres Verzeichnis; Tests prüfen Erfolg und Drift ohne Veränderung der Eingaben. Das gesamte LCD-/Web-Verhalten bleibt A38-16/F. |
| TAKE-05 | T/O | Diese vorhandene Übersicht ist der zentrale Einstieg. Neue Dokumente nach obiger Regel aufnehmen; alle historischen Quellen und Einzelanforderungen müssen noch nach A38-01 einzeln abgeglichen werden. |
| TAKE-06 | V/O/F | Datei-/Generatorauswahl: `tools/r2_root_links.py` verwaltet neue Aliase mit Manifest und Prozesssperre; fremde und historische unmarkierte Links bleiben erhalten. Stabile Kollisionsnamen, Scanfehler, Limits und Auswahl über beide Engines samt gepinnter Klipper-Referenz in `tools/test_root_file_links.py` offline geprüft (12 Tests). Weiterhin max. 200 verwaltete Aliase, drei Ebenen, weitere Listenlimits; keine vollständige Abdeckung oder Feldprüfung. Absturz vor Manifest-Speicherung kann unmarkierte Aliase hinterlassen; Sperre koordiniert nur teilnehmende Prozesse, keine vollständige Absicherung gegen externe Änderungen. Release-Builder verweigert bei bekanntem Import ein Git-Ref ohne das Modul; gezielter Pakettest 14/14. Das gilt nur für darüber gebaute Pakete, nicht für beliebige ZIPs/Teilupdates; tatsächliche Update- und Geräteintegration noch prüfen. Hierarchischen Browser wegen früherer Echtzeitprobleme nicht ungeprüft aktivieren. |
| TAKE-07 | V/O/F | Eine Implementierung liegt jetzt in `tools/r2_postproc.py`; `r2_postproc_next.py` ist ein regulärer Kompatibilitätseinstieg ohne zweite Quellkopie. Er lädt denselben Code in einen eigenen Modulnamespace (private Imports/Monkeypatches und bisher unabhängiger Modulzustand bleiben möglich), verwendet den Python-Bytecodecache und benötigt die kanonische Datei daneben. Alte `pp_engine`-Einstellungen, `--engine`-Optionen und Umgebungsvariablen führen nicht mehr zu einer Übergabe; es gibt keinen separaten Fallback. Offline-Derive hasht und nutzt die kanonische Datei; Makros/Handbuch erklären den Status. `test_unified_postproc.py` 4/4, Pakettest 15/15, C1–C5 je 8/8, golden 6 Fälle je Einstieg, R81 23/23, Makro-/LCD-Render 2085/2085 und Generator-Sweep 481/481 offline bestanden. Auslieferung aus vollständig passendem Paket nötig; beliebige Teilupdates, reale bestehende Installationen, Pi-Ressourcen und Geräteverhalten nicht abgenommen. `MANUAL.md` ist aktualisiert, die vorhandenen PDFs und deren Erzeuger enthalten aber teils noch falsche Zwei-Engine-/Fallback-Aussagen und müssen vor einer Auslieferung korrigiert und geprüft werden. Ältere Einzel-Audits (u. a. R276–R279/R286) erwarten noch Kopien-Parität. Die Host-Vertragsfolge lief einmal erfolgreich, aber während des Laufs wurden noch einzelne Dateien geändert; ein unveränderter Gesamt-CI-Nachlauf und weitere Altprüfungen stehen aus. |
| TAKE-08 | T/O/F | Druck-Grundsystem zuerst: Dateierfassung/Startpfade, Preprint, Live-Tuning, Feature-Tagging, Preprint-Tools, Toolchain und sämtliche Generator-Auswahlwege systematisch gegen Originalanforderungen und reale Grenzen nachweisen. Offline-Batterien für Jobs, Postprocessing, Toolchain, Queue und Generatorauswahl teilweise bestanden; Makro-/LCD-Renderlauf 2085/2085 nach Anpassung eines implementierungsgebundenen Root-Link-Tests. Vollständige CI und Drucker-/Firmware-Abnahme stehen aus. Danach übrige Analyse und Einzelzuordnung fortsetzen. |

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
| A38-02 | T/O/R/F | ALLE Original-Botanicals; Lily-Softwarepaket ist keine allgemeine Montagefreigabe. |
| A38-03 | T/O/R/F | Original-Clips/Gelenke/Finnen/Supportkontakte und reale Entfernung, keine Ersatzteile. |
| A38-04 | T/O | Alle Writer: Naming, Originalhash/Restore, atomare Ausgabe, Crash/Cancel/Kollision. |
| A38-05 | T/O/F | PIC-Wechsel/Unterordner/Namen, grosse/defekte Decoderinputs, Ausgabe/Fehlerzustellung. |
| A38-06 | T/O/F | Alle Jobfamilien: Cancel/STOP/SKIP/Zombie/Registrierung/Meldung/Neustart. Alte Fixes erhalten. |
| A38-07 | O | Objekt-/Instanz-/Helferidentitaet, Transformationen, By-Layer/By-Object ueber Kombinationen. |
| A38-08 | T/O/D | Multi-Output/Modellketten, Settings/Handoff/Cancel; kein neuer LCD-Ketteneditor. |
| A38-09 | T/O | Modal/Tools/Offsets/Units/Arcs/Unknown je Parserpfad mit Zeilenorakeln. |
| A38-10 | T/O/R | Rollen/Pattern/Support/Events/UNKNOWN mit realen versionierten Slicer-/Negativfaellen. |
| A38-11 | O/R | Ground-Truth, kalibrierte Konfidenz/Metriken/Ablation/Fehlerbudget statt 100%-Claim. |
| A38-12 | T/O/F | Pass-0..11-Erhalt/Schema/Truncation, Host/Pi-Ressourcen; Sidecar ist keine Live-Abnahme. |
| A38-13 | T/O/F | Ganze Kalibrierungs-/Ergebnis-/Persistenzmatrix; .96 Retract-Prioritaet, .97 Smooth-, .98 PA-, .99 Retract-Kontext. |
| A38-14 | T/O/F | Maschinenbereiche/Probe/Park/Z/Dual-Z je Helfer; E1/E4 nur mit Test-Go. |
| A38-15 | T/O/F | Poll/Save/Decoder/Queue-Raten, Pi-RAM/Timing/SD-Budget; keine MCU-Heilgarantie. |
| A38-16 | T/O/F | LCD/Web/Display: Aktionen/Fehler/Bestaetigung/Ausfall/Neustart. |
| A38-17 | T/O | Fachliche PDF-Satz-/Bild-/Codeparitaet, nicht nur Builder/Stempel. |
| A38-18 | T/O | Explizite Formen/StringArt/Schablonen/Texturideen einzeln disponieren. |
| A38-19 | T/O | Quality/Speed-Fix: echte Oberflaechen/Infill/Ironing-Kreuzungen, Retract/Hop-Orakel. |
| A38-20 | T/O/F | Innenwand/Kanaele/Loecher/Wandstaerke und Geometrie/E-Erhalt ueber Toolkombinationen. |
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
isolierte Evaluierung vor Produktionsintegration. Profilvalidierung/numerische
Grenzen bleiben nach den Writer-Sperren naechster M01-Schritt.
