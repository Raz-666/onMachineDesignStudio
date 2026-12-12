> Aktueller konsolidierter Status nach .96: [AKTUELLE-AUFGABEN.md](AKTUELLE-AUFGABEN.md).
> Aeltere Staende unten sind Historie, keine erneute Offen-/Fertigmeldung.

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

# Kalibrierung: konkrete Nutzerbefunde ab 26.39

Quelle: ausführlicher Nutzerauftrag nach .38. **Dies sind zusätzliche reale
Bedien-/Druckbefunde, keine bloßen Doku-Wünsche.** Ergänzt REGISTER-81 und die
Analyse-Restaufträge; nichts davon wird durch Menüexistenz pauschal erledigt.

V = eng begrenzt offline belegt, O = Offline-Umsetzung/Zuordnung offen,
F = reale Drucker-/Druckabnahme. Keine automatische Hardwarefreigabe.

| ID | Verbindlicher Auftrag | Stand .39 / nächster Abschluss |
|---|---|---|
| C39-01 | Schrauben: tatsächlich ausgewählte Schraube, Drehrichtung und Uhrmaß direkt am Display; Weiter positioniert Düse, neue Messrunde | **V/F:** getrennte kurze Richtungs-/Uhrzeilen, Name/Index/Position, frische Ergebnisübernahme; Düsenfahrt mit Probeoffset, sicherer Z-Anhebung, Achsgrenzen und Moduserhalt. Start setzt Runde zurück. Kein weiterer Webblick nötig für diese Ergebnisdaten; reale Bewegung/Anzeige prüfen. |
| C39-02 | Bridge-Stränge dürfen nicht im Leeren starten/enden; Turmausrichtung korrigieren | **V/F:** komplette Türme/Deckauflagen um 45 Grad gedreht, einzelne Start-/Endpunkte gegen reale Stützpolygone geprüft, alte achsparallele Variante fällt im Gegenorakel durch. Brim je Turm >=2mm, erste Schicht 15mm/s statt normal mindestens 40mm/s. Reale Haftung/Sag testen. |
| C39-03 | Bei allen Kalibrierungen konkrete Hotend-/Betttemperaturen, Geschwindigkeit/Beschleunigung und passende Fachparameter einstellen | **V/O:** zusätzliche tatsächlich konsumierte LCD-Felder für Flow, Extruderwärmen und Tower-Betttemperaturen; PA hat Slow/Fast/Accel bereits. Explizites gemeinsames Parameterprofil kopiert Werte an bestehende Toolvariablen. Vollständige Tool-x-Parameter-Matrix (auch Lüfter, Beschleunigung, Grenzen/Einheiten) bleibt offen. |
| C39-04 | PID-Zieltemperatur und Lüfter einstellen, erst anschließend starten | **V/F:** Editieren speichert nur, separater Start; FAN=-1 übernimmt gespeicherten Prozentwert statt Lüfter still auszulassen, explizit FAN=0 schaltet aus. Temperatur-/Busy-Guard. Heizerstabilität und reale Ausgänge bleiben Feld. |
| C39-05 | Mesh-Temperatur im Pre-Print- UND Wartungsmenü einstellbar; beide dieselben Werte | **V/F:** identische Temperatur-/Auto-/Travel-Bedienfelder mit denselben Persistenzschlüsseln. Ausgewählte Temperatur gewinnt auch gegen ein zuvor heißeres Bett; Warten auf Heiz- UND Kühlfenster. 0 bedeutet keine aktive Temperierung, nicht Messung bei 0C. Restliche Profilverwaltung darf Wartung zusätzlich behalten. |
| C39-06 | Kalibrierungsreihenfolge fachlich korrekt; warum PID vor Materialtemperatur? | **V/O:** Basis-PID für stabile Heizung von späterer Materialtemperaturwahl getrennt erklärt. Temperatur > Flow > PA/Smooth > Retract > Bridge/Ironing; Material-/Lüfterwechsel erfordern erneute Stabilitätsprüfung, ggf. PID. Materialreihenfolge im Menü korrigiert. Keine einzige universelle/"100%-Garantie" für jede Maschine; Gesamtleiter und Ergebnisabhängigkeiten weiter einzeln prüfen. |
| C39-07 | Resonanz-/Input-Shaper-Menü samt Diagrammen, Auswertung und Verbesserungen wiederherstellen | **V/O/F:** alter Menübaum war an input_shaper gebunden und konnte komplett verschwinden. Jetzt sichtbar, vorhandene CSV-Diagramme PRINT/PLOT, 5-Shaper-Tabelle und Übernahme erhalten. Messaktionen nur mit resonance_tester, manuelle Übernahme nur mit input_shaper. Kein erfundenes Sensorsignal ohne Sensor. Benutzerfreundlicher vollständiger sensorloser Mess-/Ergebnisweg bleibt weiterzuprüfen. |
| C39-08 | Riemenwerkzeug wirklich verständlich und wirksam: Quelle des Messwerts, idealerweise eine Eingabe/Zeilenauswahl, Rest berechnen | **O:** bisher nur Luftbewegung und ungenutzte Verhältniswerte, KEINE Spannungsmessung oder Bewegungskorrektur. .39 benennt es ehrlich und erklärt Messgerät/Referenz statt Daten zu erfinden. Tatsächliche geführte Riemen-/Spannungsprüfung nach Herstellerwert, freier Länge und ggf. Frequenz-/Sensormessung fehlt weiterhin. Ein schön beschriftetes Luftkreuz ist keine Erfüllung. |
| C39-09 | ALLE gedruckten Kalibrierobjekte: erste Schicht mindestens halb so schnell, an JEDEM Objekt wenigstens 1–2mm Brim | **V/O/F:** für Bridge jetzt >=2mm und 15mm/s mit Geometrie-/Feedorakel. **Für PA, Smooth, Flow, Temperatur-/Retract-/andere direkte Kalibrierungen NICHT insgesamt umgesetzt.** Gemeinsame geprüfte Basis-/Adhäsionsschicht nötig, ohne Testgeometrie/Parameterwerte zu verfälschen. |
| C39-10 | Kalibrierungsdruck muss echten Druckstatus und zuverlässiges Beenden/Abbrechen/Pause haben | **O — höchste nächste Umbaupriorität:** mehrere Makros (PA, Smooth, Flow, Temp-/Retract-Tower) geben lange Bewegungslisten direkt aus. Das sind keine normalen Virtual-SD-Jobs. Nicht mit bloßem _STATE.mode=printing kaschieren. Sichere Datei-/Streamingumstellung mit echten Abbruch-/Wiederaufnahme-/Fehlerorakeln nötig. |
| C39-11 | Babystepping/Z-Offset während JEDEM Kalibrierungsdruck am Display; Lüfter jederzeit veränderbar | **O — zusammen mit C39-10:** direkt gestartete Makro-Moveblöcke sind nicht zuverlässig interaktiv unterbrechbar. Ein sichtbarer Menüpunkt beweist keine wirksame Änderung zwischen Bewegungen. Echte SD-Streamingtests inkl. Pause/Cancel/Z/Fan und Schutz der getesteten Geschwindigkeit/Beschleunigung nötig. |
| C39-12 | Alle Kalibrierungsdrucke Bettmesh erstellen/nutzen; keine unbrauchbaren ersten Schichten | **V/O/F:** einige bestehende Pfade meshen bereits. Vollständige gemeinsame Startvorbereitung und Konsistenz aller Einstiege/Probevarianten/geladenen Profile fehlt; an C39-10 koppeln. Keine pauschale Fertigmeldung aus CALIBRATE_MESH-Existenz. |
| C39-13 | Vorherige Hardware-/Materialergebnisse in Folgewerkzeugen verfügbar; nur nötige Livewerte, aber volle LCD-Kontrolle/Feedback | **V/O:** explizites Parameterprofil ohne Heizen/Start und zusätzliche Eingabefelder vorhanden. Toolvariablen bleiben einzeln editierbar; Tower-Sweeps/Resultate nicht überschrieben. Kein vollständiger Ergebnis-/Profilvertrag für alle Kalibrierungen. Externe Weboberfläche darf für Kernabläufe nicht nötig sein. Eigene Weboberfläche später, LCD hat Vorrang. |
| B39-ALL | Botanicals: ALLE originalgetreu, nicht Auswahl nach vom Nutzer zu liefernden Teilenummern | **O:** Auftrag ist alle, nicht still auf die 25 hochgeladenen adaptierten Katalogeinträge beschränken. Originalkatalog/Set-/Teilereferenzen systematisch selbst recherchieren und zuordnen; keine erneute pauschale Rückfrage nach jeder Nummer als Voraussetzung für übrige Arbeit. Originalgeometrie, Verbindungen, Montage, Finnen/Clips/Gelenke bleiben ungelöst. .38-Referenzgate und alle alten Dateien erhalten. |

## Fachliche Grundlage der Reihenfolge

Gepinnte Upstream-Datei-/Blob-/Hashreferenzen: `verification-26.39/upstream-sources.json`.

- Klipper `Config_checks.md`: erst Sensor-/Heizer-/Bewegungsgrundprüfung, dann
  Basis-PID für stabile Temperaturregelung; 60C ist ein **Beispiel**, kein fest
  vorgeschriebener Bettwert für jedes Filament.
- Klipper `Pressure_Advance.md`: Extruderrotation und Düsentemperatur VOR PA;
  Temperatur und Extrusionsrate beeinflussen PA. Daraus folgt keine Pflicht,
  denselben fertigen Material-PID-Wert vor der Temperaturwahl schon zu kennen.
- `Manual_Level.md`: Uhrwerte sind volle Umdrehungen plus Zifferblattminuten,
  keine Stunden. Nach Änderung der Bettneigung Probeoffset erneut prüfen.
- `Resonance_Compensation.md`: sensorlose Ringingmessung ist möglich, aber kein
  Ersatz für erfundene CSV-/Beschleunigungssensordaten. Eine visuelle beste
  Linie allein misst keine beliebige Riemenspannung.

**Wichtig:** .39 ist das erste konkrete Reparaturpaket. Gerade C39-09 bis -12
sind essenziell und bleiben ausdrücklich offen, nicht auf Hardwaretests
abgeschoben. Diese Offline-Umbauten als Nächstes bearbeiten; danach echte
Druck-/Abbruch-/Babysteppingabnahme am Zielgerät.

## Eingrenzter Implementierungsnachtrag 26.67 (kein globaler Abschluss)

Smooth hat jetzt einen separaten ausführbaren Virtual-SD-LCD-Weg über die
bestehende globale FIFO. Langsame geschlossene Haftbasis mit 2mm Kontaktbrim
auf L1, frühere Messlinien auf L2, frisches Bettmesh, echter SD-Status,
Pause/Weiter/bestätigter Abbruch sowie wirksames Z/Fan während der Messphase.
Ergebnisübernahme benutzt den erfolgreich abgeschlossenen Snapshot. Direkter
Konsolenaufruf bleibt Altpfad. Details und echte gepinnte Reader-/Canceltests:
`SMOOTH-SD-26.67.md`, `verification-26.67/`.

Damit haben C39-09..12 neben FLOW einen zweiten eng begrenzten implementierten
Pfad. **ALLE Kalibriermuster zusammen bleiben offen**, insbesondere PA,
Temperatur, Retract und andere direkte Muster. Keine Hardware-/Haftungsabnahme.
B39-ALL und übrige MASTER-Aufträge bleiben ebenfalls offen; 0 ganze Originalsets.


## Eingrenzter Implementierungsnachtrag 26.83 zu C39-08

Maintenance > Riemen / Diagnose > Spannung aus Hz hat einen separaten,
bewegungslosen LCD-Rechenweg: freie Laenge mm, bekannte lineare Masse g/m fuer
diese Breite, optionales Hersteller-Soll N und drei extern gemessene Grundtoene
Hz. Median und relative Spannweite statt erfundener Spannung aus Luftbewegung.
Nur ideale Saitenmodell-Naeherung, keine eingebauten Sensoren, keine pauschalen
Sollwerte/Toleranzen und keine automatische Verstellung. Alle Zahlen nur RAM;
frische Messreihen/Snapshotinvalidierung, explizites Rechnen, LCD-Ausgabe ohne
Webzwang. Bisheriges CALIBRATE_BELT unveraendert getrennt. C39-08 damit V/O/F
fuer diesen Rechner, nicht global abgeschlossen: echte Hersteller-/Riemendaten,
Frequenz-/Kraftmessvergleich und reale Bedienabnahme bleiben offen. Details:
`BELT-TENSION-26.83.md`, Belege `verification-26.83/`. Kein anderer C39-/MASTER-/
A38-/Botanicals-Auftrag geschlossen, keine physische Druck-/Montagefreigabe.

## 26.84: alte Tower-/Layer-Steuerung waehrend SD-Kalibrierung sperren

TEMP_TOWER_START/STOP und LAYER_MARK duerfen weder Heizziele noch fremde
Layer-/L2-/Pause-/Ende- oder Praeferenzwerte in die sechs SD-Kalibrierungen
schreiben. Sperre vor allen Seiteneffekten bei active/beiden Fehlersperren
und im nativen versionierten SD-Startfenster vor _BEGIN. Eigene SD-Stufen,
Layerzaehler und Z/Fan bleiben getrennt wirksam, Normaldruck-Bodies identisch.
Vorher eingeschaltetes altes tt_active bleibt bewusst fuer Normaldrucke
bestehen (bei Bedarf dort Stop waehlen). Details: `CALIBRATION-TOWER-HOOKS-26.84.md`.
Keine Hardwarefreigabe; MASTER/A38/C39/Botanicals und 32607/93061 offen.

## 26.85: falsche Layer-Pause-/Ende-Vormerkungen im SD-Test sperren

SET_STOP_AT_LAYER, PAUSE_NEXT_LAYER, PAUSE_AT_LAYER und interner _END_AT_LAYER
pruefen active/beide Fehlersperren/natives versioniertes SD-Startfenster vor
allen Parametern/Seiteneffekten. Keine wirkungslose Zusage oder Vormerkung fuer
spaetere Drucke, kein nackter nativer Cancel am gemeinsamen Stopp vorbei.
Direkte SD Pause/Weiter/Abbruch bleiben bedienbar. Vorhandene Normalplaene
werden nicht geloescht; ausserhalb der Sperre alte Bodies unveraendert.
Details: `CALIBRATION-LAYER-PLANS-26.85.md`. Keine Hardwarefreigabe;
MASTER/A38/C39/Botanicals und 32607/93061 bleiben offen.

## 26.86: alter Extra-Unretract-Setter wirkt jetzt im nativen Handler

SET_UNRETRACT_EXTRA nutzte den falschen nativen Parameternamen und meldete
Erfolg trotz unveraendertem Firmwarewert. Korrekt UNRETRACT_EXTRA_LENGTH,
endliche/atomare Eingabepruefung, fehlendes Modul klar abweisen, aktuelle
Statusabfrage statt alter Praeferenz, nativer Aufruf vor Speichern/Spiegeln.
SD-active/beide Fehlersperren/natives Startfenster blockieren den alten Setter.
Echte gepinnte SET_RETRACTION/G10/G11-Handler offline geprueft, kein physischer
Extrusionsbeweis. Anderer Live-Setter nicht pauschal abgenommen. Details:
`UNRETRACT-EXTRA-26.86.md`. MASTER/A38/C39/Botanicals/32607/93061 offen.
