# 26.41: FLOW-Geometriegrundlage – noch kein steuerbarer Druckjob

## Geliefert

`tools/r2_flow_plan.py` ist eine reine Offline-Bibliothek. Sie erzeugt einen
unveränderlichen Parameter-/Hardware-Snapshot, einen begrenzten Bewegungsplan
und ein inhaltsadressiertes Prüfmanifest. Es gibt absichtlich keinen
Druckbefehl, Dateiwriter, Queue-Hook oder automatischen Start.

- Explizite Eingabe > gespeicherter FLOW-Wert > bisheriger FLOW-Default.
  Die Herkunft jedes Parameters wird gespeichert. Düsenbreite kommt sonst
  aus dem Hardware-Snapshot (Düse × 1,15). Das ist **noch keine neue
  Materialvererbungsregel**. Ungültige Eingaben werden nicht still repariert.
- Gleiches Messmuster: eine hohle, geschlossene Vierseitenkontur je Schicht;
  gleiche Koordinaten, E-Berechnung und doppelte E-Rundung wie .40. Der
  historische Nenner 2,405 ist ausdrücklich auf 1,75-mm-Filament begrenzt;
  2,85 mm wird abgewiesen, nicht falsch umgerechnet.
- Neue Geometrie: 2 mm anliegender Brim allein an Schicht 1. Konzentrische
  Außenringe mit Mittenabstand höchstens Raupenbreite berühren/überlappen
  sich und die eigentliche Wand. Kein globaler, abgesetzter Skirt.
- Extrusionsgeschwindigkeit von Wand **und** Brim der ersten Schicht = 50 %
  des gewählten Testwerts. Weitere Messkonturen bleiben unverändert schnell.
- Bettprüfung einschließlich äußerem Raupenradius, Brim und 2 mm Abstand zur
  Achsgrenze. Negative Achsminima erlaubt; keine stille Modellverschiebung.
  Begrenzung auf 400 Schichten; tatsächlich erreichte gerundete Höhe separat
  vom Wunschwert berichtet. Hardwaregrenzen nicht aus einem Standardbett geraten.
- Manifeststatus immer `BLOCKED_INTEGRATION`. Eine optionale Textvorschau
  besteht ausschließlich aus Kommentaren. Selbst nach Umbenennen in `.gcode`
  führt sie keine Bewegung aus. Nicht als Druckdatei anbieten!

Beispielmanifest: `verification-26.41/flow-example.json`.
Historisches Orakel: `tools/fixtures/calibration/flow-test-26.40.cfg.txt`
aus `cc29b6a25cb0d776ee2ffdf76f15285ef31211a5`.

## Was damit NICHT erledigt ist

Der aktive LCD-/Makroeinstieg `FLOW_TEST` ist unverändert ein langer direkter
Makroblock. Auch PA/Smooth/Temp/Retract und weitere Vorlagen sind NICHT migriert.
Keine Behauptung, Pause/Weiter, Babystepping, Lüfter oder Abbruch seien dadurch
bereits repariert. Die Geometrieprüfung ist kein Haftungs-/Hardwaretest.
Die neue Bibliothek wird noch von keiner der beiden aktiven Engines aufgerufen.

C39-09..13 bleiben aktive **Offline-Implementierungsaufträge**, nicht nur
Feldabnahmen. Nächster Schritt nach `KALIBRIERUNG-STREAMING-NAECHSTES-PAKET.md`:

1. Bestehende globale Idle-/RAM-FIFO mit eingefrorenem Snapshot anbinden,
   zweistufige Bestätigung und atomare, kollisionsfreie Veröffentlichung.
2. Gemeinsamen sicheren Start mit Heizlimits/-Wait, Homing und Mesh vorbereiten;
   vorbereitende Warte-/Meshmakros separat auf Abbruch prüfen. Nicht den ganzen
   Body wieder in einem einzigen Makro ausführen. Retraction/Prime/Travel vor
   der ersten Kontur ausdrücklich integrieren.
3. Override-Vertrag festlegen: M106/M204/M220/M221, LAYER_MARK und APPLY_TYPE
   können Werte ändern. Der Testsollwert muss tatsächlich wirksam und sichtbar
   sein, ohne Live-Z/Fan zu unterbinden. Nicht einfach PRINT_START verwenden
   und implizite Überschreibungen übersehen.
4. Tatsächliche Virtual-SD-/print_stats-Zustände und LCD-Steuerung integrieren;
   Start/Erfolg/Cancel/Fehler vollständig aufräumen. Erst dann ausführbare
   G-Code-Dateien als bereit veröffentlichen.
5. Integriertes Stream-Orakel mit Pause/Z/Fan/Resume/Cancel und alter direkter
   Negativmutation. Anschließend andere Muster mit ihren eigenen Orakeln.

## Prüfung und Quellen

`tools/test_release41_flow_plan.py`: 16 Testmethoden. Darunter 24
Parameterkombinationen gegen das wirklich gerenderte eingefrorene Altmakro,
Brim-Kontakt-/Extrusions-/Envelopeprüfung, strenge Grenzwertfälle,
Snapshot-Unveränderlichkeit, Herkunfts-/Hashnachweise und nicht ausführbare
Vorschau. Die kleinen L1-/Abstands-Negativmutationen sind **kein** Ersatz für
das noch offene integrierte Stream-Orakel.

Neue gepinnte Klipper-Referenzen unter `analyse/klipper-referenz/` dienen der
Vorbereitung. `virtual_sdcard.py` arbeitet zeilenweise und gibt externen
Befehlen Gelegenheit zwischen Dateizeilen; ein einziges riesiges Makro darin
wäre weiter falsch. Die aktuelle Upstream-Version verwendet `aio_executor`;
das ist keine Aussage über die installierte Druckerfirmware. Herkunft/Hashes:
`verification-26.41/upstream-sources.json`. Kein Drucker wurde angesprochen.

## Wiederherstellung gegen Workspace-Verlust

Zu Beginn lag lokal wieder ein alter .30-Stand vor. Änderungen zunächst als
Patch/Status und Stash `807cef6900db2d8b0825f69cc92cfc82e20bda5f` gesichert,
Historie nachgeladen, auf .40 und anschließend dessen Main-Merge fast-forwarded.
Kein Reset, Force-Push oder blindes Stash-Pop. Die nicht sauber historischen
Dateiinhalte werden nicht als neue Arbeit über .40 zurückgeschrieben.

Zusätzlich dauerhaft versioniert: `recovery-26.41/workspace-before-sync.tar.gz`
mit allen gefundenen schmutzigen getrackten/ungetrackten Dateien, außer den
bereits byte-identisch erhaltenen alten nummerierten ZIPs. Dateiliste/Hashes
und Archivhash stehen in `verification-26.41/workspace-recovery.json`.
Archiv nur gezielt vergleichen, **nie automatisch über den aktuellen Stand
entpacken**. Die ursprünglichen .29/.30-ZIPs sowie alle anderen bisherigen
nummerierten ZIPs bleiben unverändert erhalten. Plattform-Resets selbst kann
dieser Code nicht verhindern; Commit, Remote-Merge und dauerhafte Sicherung
machen den Stand jedoch wiederherstellbar. Auch die bisher gitignorierte,
fuer Offline-Review benoetigte gepinnte `analyse/klipper-referenz/gcode.py`
ist nach SHA-256-Pruefung nun dauerhaft versioniert, nicht nur lokal vorhanden.

Alle älteren Register-/Analyse-/Botanicals-/RC-/Audio-Aufträge bleiben erhalten.
