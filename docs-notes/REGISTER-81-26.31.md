> Aktueller konsolidierter Status nach .96: [AKTUELLE-AUFGABEN.md](AKTUELLE-AUFGABEN.md).
> Aeltere Staende unten sind Historie, keine erneute Offen-/Fertigmeldung.

# Aufgabenregister – Abgleich zum Sicherungsstand 26.31

Stand: 2026-11-30. Referenznummern: `Aufgaben-Register.docx` (81 Positionen).
Dieses Blatt ersetzt keine Hardwareabnahme und erklärt **nicht** alle Offline-
Aufträge für abgeschlossen. Die alten Tabellen in HANDOVER/TASK-TRACKER sind
historische Befunde; maßgeblich sind diese Einordnung und der aktuelle
`RELEASE-26.31-VERIFICATION.md` mit den tatsächlich ausgeführten Prüfungen.

Legende: **O** = weiterer Offline-Auftrag/Abgleich offen; **V** = der genannte
Teil ist offline belegt (nicht automatisch die ganze Druckerfunktion);
**F** = echte Feldprüfung bleibt; **D** = bereits ausdrücklich zurückgestellte
Entscheidung. Kombinationen benennen bewusst den noch offenen Teil.

| Nr. | Thema | Stand / Beleg und verbleibende Arbeit |
|---|---|---|
| 1 | Schichtfolge | V/F: `r111_geom_test`, `test_r286_topbridge_logic`, `test_layer_evidence`; reale Oberflächen bleiben Feldtest. |
| 2 | Top über Sparse | V: spätere Nutzerkorrektur ist bereits in `test_r286_topbridge_logic.py` dokumentiert: eine letzte Top-Schicht ist nicht automatisch Bridge; keine pauschale Sparse→Bridge-Umschreibung. |
| 3 | Überhänge | V/F: r111 prüft OVERHANG-PERIM, nicht nur Textsuche nach altem Funktionsnamen. |
| 4 | Support-Interface | V/F: r111 inklusive Supportdach-Szenario erfolgreich. |
| 5 | Vokabeln/Erkennungsstufen | V/O: r216 Stage7 und Geometriesuiten; vollständige Register-zu-Vokabelliste noch konsolidieren. |
| 6 | Dateispezifische Feature-Menüs | V/F: Filter nach `file_types` ist gewollt, nicht pauschal `enable: True`; Sichtbarkeit auf echtem LCD prüfen. |
| 7 | APPLY_TYPE normalisieren | V: `|upper` bleibt vorhanden, Makrorender-Prüfung. |
| 8 | Rahmenrückwand 3 Schichten | V/F: Generator- und Rahmenprüfungen; reale Steifigkeit nicht offline messbar. |
| 9 | Rahmenfront/Textur zum Bett | V/F: Generator-/Makroprüfungen, reale Sichtseite abnehmen. |
| 10 | Rahmenpassung | V/F: frühere Geometriekorrekturen; Schnapp-/Presspassung braucht echten Probedruck. |
| 11 | Dichtungs-Z-Zustellung | V/F: tatsächlicher G0-Z-Befehl steht zwischen LAYER_MARK und Bottom-Tag; alter Test verlangte fälschlich unmittelbare Nachbarschaft. |
| 12 | Schrift in letzter Basisschicht | V/F: Label-Regressions-/Geometrieprüfungen; Druckprobe bleibt. |
| 13 | L1–L5 | V/F: Label-Paket und Mehrfachlabels offline geprüft; physische Ausgabe bleibt Feld. |
| 14 | Label-Flip entfernen | V: bisherige Paketkorrektur; historische Export-/Handbuchverweise nicht als aktuellen Menübeweis verwenden. |
| 15 | Mehrfachstempel/Spiegelung | V/F: zwei Labelobjekte mit Stempelmodus sind ausdrücklich erlaubt; veralteter Refusal-Test entfernt und durch Objektzählung ersetzt. |
| 16 | PIXEL entfernen | V: acht aktive Schriftarten; PIXEL-Eingabe liefert SMOOTH-Fallback. LCD-, Validator- und Ausgabetests entsprechend aktualisiert. |
| 17 | Einheitliche Generatoren | V/O/F: Audit Sweep, Generator-Matrix, neue Readiness-Gates; abschließende Registerparität und Druckproben bleiben. |
| 18 | Druck-Gate Generatoren | V/F: vorhandene Gates, Formtestfixture um echten `print_stats.state` ergänzt; Live-Hardware nicht simuliert behaupten. |
| 19 | Gießformen | V/F: r270/r271 plus Toolchain-Tests; Passungen und reale Teilung Feldtest. |
| 20 | Dateinamen ohne Unterstrich/Tool zuerst/a–b–c | **V/O ab 26.36:** direkte Range-/Texture-Writer auf Tool-Vnn[a..z,aa..]-Objekt--Parameter--Historie umgestellt; alte Namen weiter erkannt/gezählt, keine Umbenennung. Atomare kollisionssichere Veröffentlichung und 32 parallele Pläne getestet. **Offen:** übrige Generatoren, Cake, PIC/Previews und Toolchain-Endnamen. Keine Gesamt-Erledigt-Markierung. |
| 21 | PIC-Dateien | V/O: vorhandene Render-/Watcherpfade; Lebenszyklusfälle im finalen Register noch explizit zuordnen. |
| 22 | Range ab Schicht 1 | V/F: Goldenfälle, Release-/Rangeprüfungen; realen Start abnehmen. |
| 23 | Range-Endclamp | V: Range-/Goldenprüfungen ohne altes `sp`-NameError. |
| 24 | Range-Bestätigung | V/F: Makro-/Pause-Guards und `range_armed`; reale Menüfolge abnehmen. |
| 25 | Eingabefelder klemmen | V: `test_release_regressions`, numerische Darstellung und Clamp. |
| 26 | Vasen-Schichtzählung/Pipeline | V/F: Golden-Vasenfälle, r236 und Textur-/Objekttests; echte Druckdatei ebenfalls am Pi abnehmen. |
| 27 | Alle Toolchain-Adapter | V/F: `test_toolchain`, `test_toolchain_steps`; .31 stellt Metadaten vor Ready/Selektion fertig und blockiert Ready bei Fehler. |
| 28 | ScaleXY Toolchain | V: Adapter-/Toolchain-Tests. |
| 29 | ScaleXY-Mittelpunkt/Bezier | V: vorhandene Scale-/Pipelineprüfungen. |
| 30 | Lüfter SCALE/HARD | V/O/F: Clamp-/Bridge-Ausgabepfade entfernt; .31 repariert HARD 0, Priorität beim Ändern von SCALE, Rückgabe an L1-Regel und Tracking dynamischer Dateikurven. Veraltete Inline-Kommentare in versteckten enable-Werten entfernt. Legacy-HOLD bleibt als Kompatibilitätspfad, abschließende Zwei-Modi-Semantik aller Einstiege noch auditieren. |
| 31 | Flow global/pro Feature | V/F: Override-Flow-Regressionssuite; reale Extrusionswirkung Feld. |
| 32 | Velocity/Speed live | V/F: Prozentfaktor getrennt von mm/s-Grenze, Reset-Test prüft vollständige SET_VELOCITY_LIMIT-Form. Tatsächliche Bewegung Feld. |
| 33 | Retraction-Hierarchie | V/O/F: vorhandene Retraction-/Overridepfade; Anzeigeparität und Registerzuordnung abschließen. |
| 34 | Datei-Speed gegen reale Geschwindigkeit | V/F: längengewichtete Messwerte aus Paketkorrektur; physikalisch erreichbare Geschwindigkeit und Beschleunigungsgrenzen Feld. |
| 35 | Konsolenflut | **V/O/F ab 26.37:** automatische Hot-Path-Erfolgsechos opt-in, unveränderte Nicht-Konsolenbefehle in 792 Alt-/Neu-Renders. 1116 Makro-Quellstellen (699 RESPOND, 416 NOTIFY-Aufrufe, 1 action_respond_info) nach Quelle/Aufrufklasse bilanziert. 3060→0 wiederholte R2-Echos im Offline-Stromtest. Status/Warnungen/Fehler/Live-Rückmeldung bleiben sichtbar. **Offen:** dynamische Aufrufraten indirekter/weiterer Makros sowie reale Logs/MCU-Last. Klipper-Stats und Servicejournal nicht unterdrückt. |
| 36 | Texturbibliothek/Presets | **V ab 26.35:** 113 Muster / 226 Presets, jedes bisherige unverändert plus sanfte Variante mit anderer Skala/Amplitude. Tatsächliche CFG-Abdeckung in `verification-26.35/preset-coverage.json` und `test_release35_geometry.py`, keine bloße V2-Namenszählung. |
| 37 | Vorschauen im PDF | V: Textur-PDF aus allen 113 Konfigurationscodes statt alter 55er-Liste; dynamischer Presetumfang. |
| 38 | Z-Naht-Menü | V/O: vorhandenes Paket nachgezogen; finale Menü-zu-Registerzuordnung noch sichern. |
| 39 | Haftung/bump_amp | V/F: Wandstärkenklemme und Tests, reale Haftung braucht Druck. |
| 40 | Blur-Menü | V/O: vorhandene Blur-/Paketkorrekturen; finalen Menübeleg konsolidieren. |
| 41 | Streifen auf Vase | V/F: kontinuierlicher Vasenwinkel/Paketkorrektur, Skalierungs-/Texturtests. Reales Streifenbild kann offline nicht endgültig abgenommen werden. |
| 42 | Aktuelle Maße/variable Z/Objekte | V/F: Kontur-, Objekt- und Vasenprüfungen; reale Slicerdateien am Zielsystem prüfen. |
| 43 | Konkrete Achteck-Vasenpipeline | V/O/F: vorhandene Pipelineprüfungen; verlangtes echtes Renderbild und exakt bezeichneten Auftrag im Abschlussregister noch eindeutig zuordnen. |
| 44 | Audio-Auswahl Setup/Update/LCD | V/F: Wizard/Import/Quellenauswahl vorhanden, Mocktests; .31 repariert Installer-Testantworten wegen zusätzlicher Audioabfrage. |
| 45 | 8-Bit-Ausgabe/WAV | V/F: echte 8-Bit-PCM-Datei, mehrere Tonpaare, explizites ALSA-Gerät offline geprüft; hörbare Ausgabe nur am Pi. |
| 46 | M300 ohne Beeper | V/F: vorhandener Hardwareguard, kein ungeprüfter Zugriff behauptet. |
| 47 | Hardware-/LED-Abfrage | V/F: Hardware-Survey vorhanden; keine neue LED-Makroschicht. Historischen Widerspruch mit kompletter LED-Entfernung beachten. |
| 48 | LED vollständig entfernen | V/O: Produkt-LED-Schicht entfernt; .31 repariert dabei versehentlich verlorenen Setup-Schlussteil und Recovery-Schalter. Resttexte/Kompatibilität sauber von aktiver LED-Last unterscheiden. |
| 49 | Ton/LED abschalten | V/F: Tonwahl/-schalter; LED-Schicht entfernt. Konsolenfreiheit auf echter Hardware abnehmen. |
| 50 | Hardwareprofile/Fremddrucker | V/O/F: zehn simulierte Druckerprofile inkl. Setup/Update/EOF/check/idempotent erfolgreich; größeres Profil-/Auto-Detection-Konzept nicht vollständig umgesetzt nennen. |
| 51 | Eine Engine | V: beide Engine-Dateien byte-identisch; Inventar nennt die zweite korrekt als Kompatibilitätskopie. |
| 52 | Watcher-RAM | V/F: Struktur-/Speichertests vorhanden; RSS-Zielmessung auf Pi bleibt echt offen. |
| 53 | G1 zusammenfassen | V/F: Merge-/Geometrie-/Prozessprüfungen; MCU-Last am Drucker messen. |
| 54 | Shutdown bei Abbruch/Auswahl | V/F: Abbruch-/Klipperparser-/Modusguards; echte MCU-Abnahme bleibt. |
| 55 | Heizen→Homing/Meshing | V/F: Kalibrier-/Homingguards und LED-Lastentfernung; realer Shutdown muss mit Pi/MCU-Logs bewertet werden. |
| 56 | Generated/optimized am LCD | V/F: SD-Browser-/Watcherpfade, reale LCD-Navigation prüfen. |
| 57 | Crash-Ordner überspringen | V: vorhandene Watcher-/Crash-Guards; nicht mit normaler Gcodeverarbeitung verwechseln. |
| 58 | Düsenreinigungsschalter | V/O/F: bestehende Menü-/Paketkorrektur noch final im Register belegen; realen Ablauf nicht verändern. |
| 59 | Input-Shaper-LCD | V/F: Wartungsmenü und Kalibrierprüfungen; ADXL/Resonanzmessung braucht Hardware. |
| 60 | Steps/Belt-Menü | V/O/F: Kalibrierkorrekturen vorhanden; finale Menüzuordnung noch dokumentieren, Motor-/Riemenmessung Feld. |
| 61 | CALIBRATE_STEPS-Jinja | **26.45 V/O/F:** Syntax war kein Funktionsbeweis. Falsche Sektionen/steps_per_mm/M92 jetzt entfernt, read-only XYZ-Diagnose anhand echter stepper-Sektionen; keine XYZ-Messdruckkorrektur. LCD ohne Bewegung/Auto-Save. Laufzeit-/Negativtests und Restarbeit S45-01/02 in ACHSEN-UND-QUELLEN-26.45.md. |
| 62 | _INIT_DEFAULTS-Syntax | V: Konfigurations-/Templategates. |
| 63 | Shell-Command-Erweiterung auf Pi | V/F: Diagnose-/Parserregressionen offline; installierte fremde Datei auf Pi nur dort prüfen. |
| 64 | STATE-Variablen | V: 317 deklariert, Validator ohne Fehler; `range_armed` vorhanden. |
| 65 | Belt-Kalibrierung | V/F: Makro-Guards korrigiert/getestet; reales Bewegungsmodell bleibt Feld. |
| 66 | R111-Klassifizierer | V: aktuelle Suite erfolgreich; alter Befund vier Fehler ist nicht der aktuelle Stand. |
| 67 | Vollständige Testhygiene | **O**: .65 isoliert R76s gesunde Host-Fixture von echter Runner-Last/Swap, ohne die echte Überlastwarnung abzuschwächen; Makronachlauf 2078/2078, Initialfehler erhalten. Weiter offen: erste Gesamtbatterie und isolierte Nachprüfungen im Releasebericht; nicht aus einzelnen grünen Suiten einen grünen Gesamtstand ableiten. |
| 68 | OBJ-Einstieg/Datensicherheit | V/F: Exporttests; .31 repariert echten SD-Browser-Guard, der bisher nur `.stl.gcode`, nicht `.obj.gcode` blockierte. |
| 69 | Fortlaufende ZIP/Commit/Link | V: .30 bleibt unverändert; .31 wird separat gebaut, geprüft, committed und gepusht. Keine ZIPs in ZIPs. |
| 70 | Vollständiges Paket | V: 28 PDFs und Paketstruktur via ZIP-Gates; Abschlussgate im Releasebericht. |
| 71 | Setup/Update ZIP/GitHub | V/O/F: zehn Installersimulationen erfolgreich; historische Git-Migrationstestfixture musste ihren alten Commit wirklich laden. Netz/Serviceausführung am Pi bleibt Feld. |
| 72 | Versionsstempel | V: Makro/Engine/Web/PDF aus derselben .31-Version; Engine-Buildkennung bleibt getrennt von Releasekennung. |
| 73 | Doku aktuell/wahr | V/O: r165/r265 sauber, Makroindex 407, 28 PDF-Builder erfolgreich; nicht jede historische Prosa damit inhaltlich abgenommen. |
| 74 | Grenzen/Agenda/Config_Changes | V/F (begrenzter Abgleich): `KLIPPER-26.35-ABGLEICH.md` belegt Abruf vom 2026-11-30, festen Upstream-Commit und Paket-Suchbefunde für 2026/Koordinatenänderung. Externe Nutzerprofile, ältere Änderungen und Live-Upgrade nicht pauschal zertifiziert. |
| 75 | Anwender-/Entwicklerpaket | V ab 26.35: bewusste Ein-Paket-Strategie in `docs/DEPLOYMENT-STRATEGY.md`: vollständige ZIP für Anwender und Entwickler, kein ungetesteter Lite-Abzweig; Tests laufen nur auf Aufruf. Deployment auf echtem Pi bleibt Feld. |
| 76 | E1/E4 printer.cfg | F/D: Nutzerfreigabe und echte Sonden-/Positionstests nötig; keine Nutzerkonfiguration offline geändert. |
| 77 | Feldabnahme | F: Druckqualität, Passungen, Audio, RAM, MCU-Timing, Live-Wirkung. |
| 78 | STL/Rekonstruktion | D: ausdrücklich abgehakt/zurückgestellt; OBJ-Ersatz erhalten. |
| 79 | WebUI/Mainsail | V/O/F: WebSocket/HTTP-Fallback und Protokolltests; Gesamtkonzept/echte Integration noch getrennt bewerten. |
| 80 | Weitere Formen/StringArt/Texturen/Schablonen | O: vorhandene Werkzeuge sind kein Nachweis sämtlicher Erweiterungswünsche. Kein pauschales Hardwarehindernis. |
| 81 | KI-3D/Sprachsteuerung | D: ausdrücklich für später zurückgestellt. |

## Priorität nach diesem Sicherungsstand

1. Noch rote/unterbrochene Suiten anhand der isolierten Nachläufe beheben.
2. Dateinamen-Grundschema (#20) vollständig implementieren, mit Migrations- und
   Kollisionsfällen sowie Golden-Referenzen; vorhandene Dateien nicht umbenennen.
3. Alle O-Zuordnungen oben in konkrete Test-/Code-Belege oder Implementierungen
   auflösen. Dies ist Offlinearbeit, kein Feldtest-Vorwand.
4. Erst danach abschließenden Releasebaum seriell prüfen und PR nach main mergen.

## Zusätzlicher Benutzerumfang ab 26.34 (nicht Teil der ursprünglichen 81 Zeilen)

- U34-Audio: neue eigenständige Hostdialoge, Idle-Schalter/Sperren und strikte
  Beeper-Trennung implementiert/offline geprüft; Hör-/Idle-Liveabnahme offen.
- U34-Botanicals: Katalog/Planer/Menü und Bricks/Kit-Passungsdaten integriert;
  **TEILWEISE/OFFEN:** echte Blatt-/Blüten-/Clip-/Gelenkgeometrie, druckbare
  Platten, Finnenstützen und geometrisch verifizierte Montageanleitung fehlen.
- U34-Blocks: sicherer STL-Modell-Export implementiert; bewusst kein direkter
  Druckexport des unsicheren Anhängercodes. Exakte CAD-Rekonstruktion und
  automatische neue Supporterzeugung sind nicht implementiert.
- U34-Fit: Nennmaße/Formeln übernommen, Röhrenprofil unverändert; physische
  Klemmkraft und Materialschrumpfung nicht abgenommen. Keine Fit-Garantie.

## Fortschritt 26.35 (neuer Beleg, ältere Releasebefunde bleiben Historie)

- U34-Botanicals: zusätzlich echte **native R2-Adaptionen** für 25 Pflanzen ×
  drei Haltungen, nicht exakte Katalogteile. Geschlossene Blatt-/Blüten-/Stängel-,
  Fuß-/Distanz-/Kappennetze, dimensionierter 18-mm-Steckstapel, Montage-PDF/SVG,
  reale angeordnete STL-Platten mit Bettgrenzen/Abständen. Offen bleiben die
  ursprünglichen Clip-/Kugelgelenkteile, erzeugte Finnenstützen, Slicer-/Druck-
  und Passungs-/Stabilitätsabnahme. Kein G-Code und keine Autodruckauswahl.
- U34-Fit: doppelte Dachstein-Röhrenpfade und nahezu deckungsgleiche
  Außen-/Innenringe entfernt. Independent Kits: Röhren ab Layer 1, kein
  verschließender Hatch in Bohrungen, 1×N-Kern unterhalb der Decklage offen.
  Gezielte Extrusionsabstandsregressionen; kein physischer Klemmsitzbeweis.
- Audio: vorhandener Original-Intro-Opt-in bestätigt, standardmäßig OFF;
  neue separate Hörprobe und Host-/Default-/Fehlerpfadregression.
- #36 und #75 offline konkret abgeschlossen; #74 begrenzt quellbelegt.
  #20 (gesamtes Dateinamenschema), #67 (komplette Testhygiene) und alle anderen
  verbleibenden O-Anteile sind **nicht** durch diesen Zwischenstand erledigt.
- Sicherung/Synchronisierung: ursprüngliche Workspace-Rücksetzung über Stash
  und Remote-Fast-forward gerettet; Patch identisch zur vorhandenen .33-Sicherung.
  Main-Historie nach Nachladen des flachen Klons ohne Konflikte integriert;
  PR-/Merge-Ergebnis im Releasebericht, nicht als komplette Projektabnahme.

## Fortschritt 26.36

- #20 erstmals aktive Pilotmigration für Range und Texture, nicht nur Namensplanung.
  Volle Quellnamen, Werkzeug zuerst, keine Unterstriche, explizite History-
  Trennzeichen, nummernübergreifende Alt-/Neuzählung und a/b/c/aa-Kollisionen.
  Originale unverändert; fertige Datei per atomarem Hardlink statt Check+Overwrite.
  Nicht unterstützte Dateisysteme verweigern sicher. Übrige Writer bleiben O.
- #73: falsche „keine Meshes“-Aussage in der aktuellen MANUAL-PDF-Sektion
  korrigiert; native Botanicals-Modelle klar von fehlenden Originalteilen getrennt.
  Neue Naming-Pilotgrenzen und 226 Presets im PDF; MANUAL.md-Versionskopf aktualisiert.
- #67: Source-Thumbnail-Dateihandle in gcode_meta geschlossen; neue Parallel-/
  Fehler-/Migrationssuite in CI. Kein pauschaler Abschluss aller historischen Tests.

## Fortschritt 26.37

- #35: Diagnose-Success-Echos in den Datei-/Feature-Hotpaths schaltbar und
  standardmäßig OFF, bestehende Feature-Signatur-Deduplizierung im Verbose-Modus
  erhalten. Neuer Laufzeitschalter strikt 0/1, SHOW_STATUS nennt aktuellen Wert.
- #67: eigene Klipper-Dialekt-Render-Suite mit 396 Konfigurationsfällen für
  Quiet/Verbose-Parität, 792 Vergleichen zum eingefrorenen .36-Stand,
  Fehler-/Warnungs-/Heater-off-/Shaper-Restore-/Mutationsfällen. Ältere
  Makro-Erwartungen prüfen Erfolgsechos jetzt ausdrücklich im Verbose-Modus.
- Wiederholte Workspace-Rücksetzung sicher abgefangen. Kein Reset/Force-Push,
  keine historische Korrektur blind erneut angewendet, keine alten ZIPs gelöscht.

## Vorrangige Fortschreibung 26.38

- U34-Botanicals präzisiert: **dieselben Originalteile/-verbindungen und dasselbe
  Ergebnis**, keine Light-/Eigenbauversion als Ersatz. .35-native Modelle zählen
  nicht als Erfüllung. Quellenlage: Katalog enthält selbst adaptierte Entwürfe,
  keine Original-Set-Identität, Teilmeshes oder belegte Montagebezüge. Regulärer
  Export nun Referenzberichte statt Ersatz-STLs; 75 Varianten/15 Designnummern
  mit vollständigem Teilekonto erfasst. Original-CAD-/Supportarbeit bleibt Q/O/F.
- Ergänzungsaufträge A38-01 bis A38-24 aus `analyse/` dauerhaft in
  `ANALYSE-RESTAUFTRAEGE-26.38.md`, alle Quellenzeilen separat indiziert. Das ist
  kein Gesamtabschluss der 81er-Liste. Historische Fehler-/D-/F-Aussagen nicht
  ungeprüft reaktivieren; vollständige Einzelzuordnungen bleiben Offline-Arbeit.
- Konkret alte Queue-Risikoquelle nachgeprüft: key-Unpack ist bereits repariert;
  echte Restfehler in vier Meldungs-Befehlsgrenzen (Cancel/Range/Doctor) behoben.

## Zusatzumfang 26.39 — vollstaendige LCD-Kalibrierung und ALLE Botanicals

Alle konkreten Nutzerbefunde in `KALIBRIERUNG-NUTZERBEFUNDE-26.39.md` (C39-01..13,
B39-ALL). Besonders C39-09..12 bleiben trotz .39-Menue-/Bridge-/Schraubenfixes
OFFENE Offline-Produktarbeit: echte Druckjobs, Z/Babystep/Fan/Abbruch, Mesh,
langsame erste Schicht und Brim ueber ALLE Kalibrierobjekte. Kein Gesamtabschluss.


### 26.40: Fortschritt ohne Verlust alter Restaufträge

Neue Kataloganhänge ergänzen, ersetzen aber keinen alten Auftrag. Verbindliche
Umfangs-/Restmatrix: `KATALOGE-26.40.md`, gemeinsame Regeln:
`GENERATOR-GRUNDREGELN.md`. A38-02/B39-ALL erhalten echte paginierte
Originalinventar-/LDraw-Beschaffung, aber NICHT automatisch Originalmontage,
alle geometrischen Varianten oder druckfertige Kits. A38-06-Teilpfad tatsächlich
repariert: STOP/SKIP auch im Busy-Yield-Warten; gezielte alte Verhaltensmutation
wird durch den Abbruch-Gegenbeweis zurückgewiesen. Restliche Queuefamilien und
C39-09..12 bleiben Offline-Umsetzung, nicht durch diesen Zusatz abgehakt.
