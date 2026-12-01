# R2-2026-11-26.39 — Kalibrierungs-Teilreparatur, kein Gesamtabschluss

Basis: gemergte .38 `a1919e47b4babb05149e0e0a0bd97bc4a82801a7`.
Arbeitsbranch unverändert. Workspace zu Beginn sauber; kein Reset/Restore nötig.
Alle **38 vorherigen nummerierten ZIPs** bleiben bytegleich erhalten.
Kein Drucker wurde bewegt, geheizt, geflasht oder live umkonfiguriert.

## 1. Der neue Nutzerumfang bleibt vollständig offen nachverfolgbar

`KALIBRIERUNG-NUTZERBEFUNDE-26.39.md` hält C39-01..13 und B39-ALL mit
Teilbelegen und echten Resten fest, zusätzlich zum 81er-/Analyse-Register.

**Höchste nächste Offline-Umbaupriorität:** C39-09..12. Mehrere Kalibriertools
(PA, Smooth, Flow, Temperatur-/Retract-Tower) geben lange Bewegungsfolgen direkt
als Makro aus, statt sie als echte Virtual-SD-Druckdatei zu streamen. Deshalb
kann bloßes Setzen von `_STATE.mode=printing` weder zuverlässigen Abbruch noch
Babystepping/Live-Fan zwischen Bewegungen beweisen. **Dieser grundlegende Umbau
ist in .39 NICHT erledigt.** Ebenso fehlen gemeinsame Mesh-/Start-/Brim-/erste-
Schicht-Verträge für ALLE Kalibrierungen. Das ist Offline-Produktarbeit, keine
auf F-Abnahme verschobene fertige Funktion.

Botanicals-Auftrag jetzt ausdrücklich **ALLE Originale**: Referenz-/Teilekatalog
selbst systematisch zuordnen, nicht immer wieder den Nutzer nach jeder Nummer
fragen; nicht auf 25 hochgeladene adaptierte Entwürfe als Gesamtumfang verkürzen.
Originalgeometrie/Montage weiterhin offen. .38-Referenzgate und alte Beispiele/
Eigenentwürfe unverändert erhalten, keine Ersatzmodelle als Originale angeboten.

## 2. Tatsächlich repariert: Schrauben-LCD mit aktueller Düsenposition

- Bisher lag Drehrichtung/Uhrmaß hinter einem langen Namen in **einer**
  Menüzeile. Auf 20 Zeichen konnte die benötigte Zahl komplett verschwinden.
- Jetzt getrennte Zeilen: Schraube/Index/Name, Uhrmaß, Drehrichtung, Position.
  `01:20 U:min` = eine volle Umdrehung plus 20 Zifferblattminuten, keine Stunden.
  Drehrichtungs-/Uhrzeilen bleiben kurz; Basis und bereits nominale Schrauben
  zeigen **Nicht drehen**, auch wenn Klipper bei 00:00 einen sign-Wert liefert.
- Werte stammen aus echten `screws_tilt_adjust.results` (`is_base`, `adjust`,
  `sign`), nicht selbst gerundeten/erfundenen Drehwerten. Auch nicht-erste Basis
  wird korrekt aus dem Ergebnis übernommen.
- Nach Messung und beim Weitergehen wird die Düse oberhalb der ausgewählten
  physischen Schraube positioniert: Messkoordinate plus konfiguriertem Probe-
  Offset; Z zuerst mindestens 5mm/konfigurierte Horizontalhöhe/aktuelle Höhe.
  Achsgrenzen und Z-Max geprüft, G-Code-Origin berücksichtigt, Zustand/Modi
  mit SAVE/RESTORE ohne Rückfahrt erhalten. Unhomed/busy/unreachable: keine
  Bewegung, Position nicht fälschlich als erreicht ausgegeben.
- Erster Start setzt Runde und Index zurück; neue Messrunde übernimmt frische
  Ergebnisse. Alte kompakte Statusstrings für bestehende Verbraucher bleiben.
- Vorhandene 14er-Schraubensuite bleibt unverändert zusätzlich gültig.

**Grenze:** reale Offsetkonfiguration, sichere Schrauben-Erreichbarkeit und
LCD-Ablesbarkeit am Zielgerät testen. Kein automatisches Schraubendrehen und
keine Echtzeit-Neumessung während manueller Knopfbewegung behauptet.

## 3. Tatsächlich repariert: Bridge-Auflager und deren erste Schicht

Ursache: diagonal verlaufende, über die volle Breite versetzte Brückenstränge,
aber achsparallele quadratische Auflager. Randstränge starteten/endeten daher
außerhalb des vorhandenen Turmquerschnitts.

- Vollständige Turmpolygone, Perimeter, Füllung/Topauflage und Brim in dieselbe
  45-Grad-Spanbasis gedreht, nicht nur die Objektvorschau oder Boundingbox.
- Neue Prüfung liest die **tatsächlich geschriebenen Extrusionsbewegungen**
  und prüft jeden Brückenanfang/-endpunkt gegen das zugehörige reale Auflager,
  mit 0.2/0.4/0.6/1.2mm Düsen. Gegenorakel weist die alten achsparallelen
  Auflager für diese Randstränge nachweislich zurück.
- Alle drei Türme erhalten einen anliegenden, auf ganze Linien aufgerundeten
  **mindestens 2mm breiten Brim**; keine bloßen zwei Skirtlinien mit Abstand.
- Sämtliche Turm-/Brim-/Füll-Extrusionen der ersten Schicht **15mm/s** gegenüber
  regulär 40/45/55mm/s: deutlich mehr als 50% langsamer. Nachfolgende Test-
  Brücken behalten ihre eigene eingestellte Geschwindigkeit/Lüftersteuerung.
- Bettenvelope berücksichtigt Rotation und tatsächliche Brimbreite;
  überlappende Auflager/ungültige Größen scheitern ausdrücklich statt unsichere
  Muster auszugeben. Keine bereits gespeicherten Bridge-Dateien umgeschrieben.

Der erste Auditlauf erkannte zudem 0.07mm-Positionierhops aus der gedrehten
Füllgeometrie mit rechnerisch über 1000 Bewegungen/s. Nicht den Auditgrenzwert
aufgeweicht: ausschließlich der Bridge-Writer begrenzt solche Hops anhand der
**wirklich geschriebenen gerundeten Koordinaten** auf höchstens 300/s. Alle
Geometriepunkte bleiben, lange Messbrücken behalten ihre eingestellte Speed.
Neue Gegenprobe hält den kleinen Hop im Fixture und prüft dessen Feedlimit.

**Grenze:** diese belegte Adhäsionsreparatur gilt für Bridge, nicht pauschal
für PA/Flow/Tower. Tatsächliche Haftung, Durchhang und Lüfterwirkung bleiben
Druckabnahme. Die Offline-Stützprüfung ist kein Festigkeitsnachweis.

## 4. PID, Mesh, Parameter und Resonanz

### Mesh

Pre-Print und Maintenance teilen identische Eingaben für manuelle Meshtemperatur,
Material-/Override-Automatik und Travel; dieselben Persistenzschlüssel, kein
zweites unabhängiges 60C-Feld. Gewählter Wert gewinnt gegen ein bereits heißeres
Bett, Warten mit MINIMUM **und MAXIMUM**. Keine alte Regel mehr, die 45C still
auf ein vorheriges 90C-Ziel anhebt. Expliziter TEMP-Parameter hat Vorrang.
0 = keine aktive Temperierung, **nicht** Messung eines 0C-kalten Betts.
Busy-/Temperaturgrenzen abgefangen. Profilverwaltung darf Wartung zusätzlich
anbieten. Unveränderte zentrale KAMP/native/Profile-Messdispatchs weitergenutzt.

### PID

Editieren von Temperatur speichert nur; separater Start in Hotend-/Bettzweig.
Vorher konnte Drehen am Eingabefeld direkt einen heißen Test starten.
FAN=-1 übernimmt jetzt gespeicherte Prozent statt den Lüfterzweig auszulassen;
FAN=0 schaltet den Lüfter auch dann aktiv aus, wenn er zuvor lief. Grenzen
0..100%, zulässiger Heizer/Temperaturbereich und Idle-Prüfung vor PID.

### Toolparameter und fachliche Reihenfolge

Flow bekam Hotend/Bett/Speed/Layer, Extruderwärmen eine Temperatur und die
Tower-Zweige zusätzliche Bett-/Hotendfelder, soweit vorher nicht vorhanden.
Explizites Profil unter **Kalibrierparameter** kopiert Hotend/Bett/Speed/Accel
in tatsächlich konsumierte vorhandene Toolvariablen; Lüfter in PID/Temp-Tower.
Es heizt/startet nichts und ersetzt keine Ergebniswerte oder Temperatur-Sweeps.
Individuelle Toolwerte bleiben danach editierbar. Das ist noch kein kompletter
profilübergreifender Parameter-/Ergebnisvertrag oder allseitiges Live-Fan.

Physische Material-Menüreihenfolge korrigiert: Temperatur > **Flow vor PA** >
Smooth/Retract > Bridge/Ironing. Basis-PID stabilisiert zunächst die Heizung;
Materialtemperaturwahl folgt. Nach wesentlichem Ziel-/Fanwechsel Stabilität
prüfen, gegebenenfalls PID erneut. Keine „einmalige 100%-Profireihenfolge“
behauptet. Upstream-Blob-/URL-/Hashbelege in `upstream-sources.json` (Klipper
Config_checks, Manual_Level, Pressure_Advance, Resonance_Compensation und
screws_tilt_adjust). Bestehende historische Handbuch-/Leiterbilder entsprechend
präzisiert; vollständiger fachlicher Einzelaudit bleibt C39-06/-13.

### Resonanz und Riemen

Der bisherige Resonanzbaum war komplett mit `input_shaper in printer` versteckt.
Er ist jetzt sichtbar, inklusive erhaltener CSV-Diagramme PRINT/PLOT, fünf
Shaperkurven/-tabelle und Ergebnisübernahme. Sensor-Messaktionen sind einzeln
an `resonance_tester` gebunden. Ohne Sensor wird der manuelle Ringingweg benannt,
kein Mess-CSV erfunden; Übernahme benötigt konfigurierten input_shaper.

Riemen-Luftbewegung ist **keine Spannungsmessung**; berechnete Verhältniswerte
wurden nicht auf Bewegung angewandt. Menü benennt dies jetzt ehrlich als
Diagnose und erklärt, woher reale Messdaten stammen müssen. **Echter geführter
Spannungs-/Kalibrierworkflow bleibt C39-08 offen.** Eine beste Linie oder ein
Luftkreuz misst nicht ohne Modell jede beliebige Riemenspannung.

## 5. Tests, Schutz und Lieferung

Neue Suite `test_release39_calibration_feedback.py`: **15 Tests**, u. a.
20-Zeichen-Ablesbarkeit mit langen Namen, Basis/Null/CW/CCW, fehlende Hardware,
Sicherheits-/Offset-/Originbewegungen, gemeinsames Mesh und Kühlfenster,
PID-Edit/Start/FAN, sichtbarer Resonanzbaum, wirklich konsumierte Profilfelder,
alle Bridge-Strandenden sowie Brim/Feeds/Bettenvelope und Negativfälle.

R81-Vorbeweis: alle 23 eingefrorenen .38-MD5s **und Summaries** mit dem neuen
Code vor Stempeländerung identisch. Bridge wird separat mit neuen Geometrie-
Orakeln geprüft, nicht durch unkontrolliertes Refreeze kaschiert.

Abschließende serielle Programm-/Review-/PDF-/Paketnachweise werden unten mit
realen Ergebnissen ergänzt. Keine Hardware-/Abbruch-/Babystepping-Freigabe
und kein Gesamtabschluss des Kalibrierungsauftrags daraus ableiten.

### Aufgedeckte Erstlaufbefunde (bleiben im Nachweis erhalten)

- Makrorender zunächst 2076/2078: ein neu eingeführtes Semikolon im RESPOND-
  Text wurde vom bestehenden Boot-Sicherheitsgate erkannt und entfernt.
- Die 38 bewusst ergänzten Menüpfade waren noch nicht im strengen historischen
  R135-Inventar dokumentiert. Jetzt einzeln als geplante Ergänzungen gelistet,
  keine alte Sektion gelöscht und kein pauschales Wildcard-Allowlisting.
- Konfigurationsvalidator forderte `|lower` auch für die dynamischen, ausschließlich
  kleingeschriebenen Profil-Zielschlüssel. Ausgabe entsprechend abgesichert.
- Bridge-Audit-Mikrohoprate wie oben beschrieben tatsächlich begrenzt, nicht
  den Prüfer lockerer gestellt. Betroffene Suiten am Endstand erneut ausführen.

### Endstand vor ZIP-Bau

- **53 Prüfprogramme: Exit 0** (inkl. 15 neuer Feedback-/Bridge-Tests).
  Erstlauf mit zwei roten Altgates bleibt `test-results-initial.json`;
  erfolgreiche gezielte Endstandsläufe stehen zusätzlich in `*.final.txt`.
- Makrorender: **2078/2078**, Generator-Sweep: **481/481**, Audit: **82 Dateien,
  0 FAIL**, R81: **23/23** byteidentisch nach reinem Release-Stempelrefresh.
- Vollständiger `run_review_checks.sh` erneut **Exit 0**; auch der frühere
  Web-Sprachgate-Befund bleibt im Erstlaufnachweis. Drei neu eingeführte
  Diagnoseformulierungen ohne Änderung ihrer Bedeutung kompatibel benannt;
  Prüfung nicht abgeschwächt, eingebetteten Menüexport neu erzeugt.
- **28/28 PDF-Builder Exit 0**, alle 28 aktuellen Titelseiten auf .39 geprüft;
  historisches Botanical-Assembly-PDF bleibt unverändert statt umgestempelt.
- 38 alte ZIPs und geschützte .38-Assets bytegleich, beide Engines identisch;
  kein Hardwarezugriff. Paketmanifest/CRC/Dateibytes werden separat geprüft.

Belege: `verification-26.39/`. Abnahmeumfang bleibt auf die oben ausdrücklich
beschriebenen Teilreparaturen begrenzt. CI/Commit/PR-/Merge-Nachweis folgt in
der Auslieferungsnachricht; diese Datei behauptet keinen vorweggenommenen Merge.
