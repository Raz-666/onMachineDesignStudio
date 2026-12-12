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
