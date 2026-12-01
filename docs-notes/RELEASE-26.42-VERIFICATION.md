# R2-2026-11-26.42 – FLOW-Vorprüfung über echte Generatorqueue

## Gelieferter Teilumfang

`FLOW_PLAN_CREATE` friert Parameter **und Hardware** im Makro ein, bevor der
Auftrag in die vorhandene globale FIFO gelangt. Beide Engines gleich angebunden,
Boot-Priming/Busy-Freeze beider neuen Nonces, Registry/Idle-/RAM-/STOP-/SKIP-
Vertrag der vorhandenen Queue, atomare versionierte Ausgabe ohne Überschreiben.
Es gibt keinen zweiten Serviceworker und keinen Netzwerk-/Druckerzugriff im Writer.

**Nur ein nicht druckbares Prüfpaket**: Manifest + ausschließlich kommentierte
Geometrievorschau im eigenen FlowPlan-Ordner, Status BLOCKED_INTEGRATION.
Die fehlende echte Virtual-SD-Drucksteuerung bleibt Implementierungsauftrag.
Keine Behauptung, Pause/Weiter/Z/Fan/Cancel für Kalibrierdrucke seien fertig.

Bewusste LCD-Änderung: `Plan erstellen` ersetzt den alten unmittelbaren FLOW-
Makrostart. Zwei Betätigungen im 10s-Fenster bestätigen denselben Snapshot;
Änderung von Einstellungen oder Hardware entwertet die erste Betätigung.
Status/Resultat/Entsperren sichtbar. Flowmax nun echte 300 statt falsche 400 %.
Der unveränderte FLOW_TEST-Code bleibt per Konsole erhalten; kein Altbestand
oder altes Muster gelöscht. Alle anderen Wartungsmakros unverändert.

Neuer Capability-/ACK-Vertrag erkennt auch den echten Moonraker-Rückgabewert
False bei Sendefehlern. Reiner Klipper-Neustart kann den verlorenen RAM-Handshake
per eigenem hello-Nonce neu anfordern; keine Generierung dadurch. Ein beim
Watcher-Neustart konsumierter alter Auftrag wird nicht wiederholt, kann aber
nach Boot-ACK und leerer Queue manuell entsperrt werden. Validierungsfehler
zeigen feste verständliche Kategorien statt fremden Exception-/Pfadtexten.

Bedienung, technische Grenzen und genaue nächste Schritte:
`FLOW-QUEUE-26.42.md`. Alle C39-/A38-/REGISTER-81-/Botanicals-/RC-/Audio-
Restaufträge bleiben erhalten. Keine Hardware oder printer.cfg angefasst.

## Workspace und Erhaltungsnachweise

- Kein Reset zu Beginn: sauberer HEAD `a166134`, identisch mit Remote-Session-
  Branch. Dessen Main-Merge `0b8205d` auf demselben Branch fast-forwarded.
  Kein Reset, Force-Push, Branchwechsel oder altes Stash-Pop.
- `verification-26.42/workspace-preflight.json`: beobachteter Startstand und
  Hash der weiterhin erhaltenen .41-Recovery-Sicherung. Keine neue Altdatei-
  Wiederherstellung nötig, vorhandene Sicherung nicht ersetzt.
- `old-archives-preserved.json`: alle **41** bisherigen nummerierten ZIPs
  gegen ihre Git-Bytes verglichen und unabhängig gehasht, unverändert.
- `migration-scope.json`: **keine** vorhandene Wartungsmakro-Sektion verändert
  oder gelöscht; drei neue angehängt. Im LCD nur die drei expliziten Flow-
  Sektionen geändert und drei Flow-Zeilen ergänzt. Keine entfernten Menüpfade.
- Geometriealgorithmen `plan`, `bounds`, `freeze` AST-identisch zu .41;
  sämtliche bisherigen 24 Altmakro-Parameterkombinationen separat erhalten.
  Vorhandene elf Audio-WAVs byte-identisch.

## Prüfnachweise

Alle endgültigen Ergebnisse stehen unter `verification-26.42/`; initiale
Fehlerläufe werden getrennt erhalten, nicht als erfolgreicher Endlauf ausgegeben.

- `test_release42_flow_queue.py.final.txt`: **29 neue Testmethoden**, inklusive
  Original-Klipperparser -> Makro -> tatsächlicher SAVE_VARIABLE-Datei -> echte
  `_read_vars` -> Queue -> zurückgelesenem Prüfpaket. Eingabe/Herkunft/Hash,
  Doppelklick, Hardwareänderung, Update-Reihenfolge, Hello/ACK-Neustart ohne
  Replay, ACK-Sendefehler/False-Rückgabe und Entsperrschutz geprüft.
- Aus der wirklichen Engine extrahierte `_spawn_job`/`_job_worker`: echte
  Threads, Registry und Validator; nur Printer-/RAM-/Uhr-/Ausgabeschnittstellen
  ersetzt. Busy-/RAM-Warten, erfolgreicher Lauf und STOP-Cancel bis zur echten
  Datei geprüft. Entfernte Idle-/RAM-Gates als Negativmutationen erkannt.
- Atomare Veröffentlichung, alte Dateibytes, vier konkurrierende Publisher
  mit unterschiedlichen Parametern -> vier eindeutige Versionen, Cancel an
  jedem Präpublikations-Safepoint, Symlink-/Hardlinkfehler und fehlende Temps.
  Kein automatischer Datei-/Druckstart, auch nicht bei gen_out=QUEUE.
- `test_release41_flow_plan.py.final.txt`: 16 Geometrie-/Snapshottests weiter
  unverändert erfolgreich, darunter die 24 historischen Musterkombinationen.
- Vollständige serielle Batterie: **56 Programme** plus vollständige
  `run_review_checks.sh` (endgültige Exitcodes in `test-results.json`).
  Macro- und r197-Läufe niemals gleichzeitig gestartet.
- Macro-Suite: 2078 Prüfungen. Erste Runde erkannte vier erwartungsgemäß
  veraltete Bestandsverträge (fehlende neue Nonces im expliziten Boot-Dict,
  57 statt 59 Kanäle, drei noch nicht inventarisierte neue Menüpfade, 59 statt
  60 Bestätigungszeilen). Erwartungen mit den konkreten neuen Einträgen
  ergänzt, **keine** Assertions entfernt oder zu flexiblen Minima abgeschwächt.
  Initialer 2074/2078-Lauf erhalten, vollständiger finaler Makrolauf separat.
- Der .31-Indexvollständigkeitstest fand zunächst die drei neuen FLOW-Makros
  noch nicht im Handbuchindex. Index aus dem Code regeneriert, vorhandenen
  Idle-Hook-Zwecktext erhalten, MANUAL.pdf erneut gebaut und alle elf .31-Tests
  unverändert erneut erfolgreich ausgeführt. Initialer Fehlerlauf erhalten.
- R197: 481 Prüfungen; echte neue UI-Defaults einschließlich Capability=false
  in beiden Renderfixtures ergänzt, keine Evaluator-Bypassausnahme.
- Alle 23 .41-Goldenfälle vor dem Stempelwechsel byte-identisch reproduziert
  (`golden-before-stamp.txt`), danach reiner Stempel-Re-Freeze, keine Änderung
  der process/make_range-Geometrie. Separate Queue-/Bundleorakel zusätzlich.
- LCD-/Webexport erneuert: 2574 Sektionen, 352 Listen, 1575 Befehle, 1 VSD-Liste,
  646 Eingaben, SHA-Präfix `221f4fc11b141fdb`. Neue Live-UI auch im Export.
- Alle 28 PDF-Builder werden ausgeführt und tatsächliche Texte zusätzlich
  extrahiert: aktueller Stempel überall, MANUAL/KALIBRIERUNG mit sichtbarem
  26.42-/FlowPlan-/BLOCKED_INTEGRATION-Hinweis. Endbelege `pdf-builders.json`
  und `pdf-inspection.json`, nicht nur Builder-Exitcodes.
- `config-initial.txt`: vier neue Semikolons in Meldungstexten vom strengen
  Gate gefunden und vor Freigabe ersetzt; Gate nicht abgeschwächt.
- `flow-queue-worker-initial.txt`: erste drei zusätzliche Testharnessfälle
  fehlten die im Watcher lokal importierte threading-Bindung; Harness korrigiert,
  echte Workerfunktionen unverändert. Alle 29 abschließend erfolgreich.

Textprotokolle enthalten alle Ergebniszeilen, nur nachgestellte Leerzeichen
wurden normalisiert. Kein Abnahmeprotokoll einer realen Maschine.
ZIP-Layout/CRC/Manifest/Dateibytes/Versionen separat in
`verification-26.42-package.json` nach dem unveränderlichen Paketbau dokumentiert.

## Was als Nächstes tatsächlich implementiert werden muss

Ausführbare Virtual-SD-Datei und sicherer Start mit Heaterlimits/-Wait, Homing,
Mesh, wirksamer Override-Isolation und sicherem Prime/Travel/Retraction;
normaler Printstatus/LCD-Fortschritt, Pause/Resume/Z/Fan/Cancel und verlässliches
Start-/Erfolgs-/Fehler-/Cancel-Cleanup. Dazu integriertes Stream-Orakel mit der
alten Direktmakro-Negativmutation. Danach weitere Muster jeweils mit eigenen
Altgeometrie-/Adhäsionsorakeln. Diese Arbeit bleibt vorrangige Offline-Umsetzung,
nicht pauschal an einen Feldtest delegiert und nicht durch weitere Kataloglisten
ersetzt. Reale Bewegung/Haftung anschließend im getrennten Hardware-Testfenster.
