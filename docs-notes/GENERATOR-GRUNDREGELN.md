## Verbindliche Teilauftragsregel (Nutzerentscheidung, aktuell)

Bei Bricks, Botanicals, RC und vergleichbaren Hobbygeneratoren ist ein
vollständiges Set keine Voraussetzung für Auswahl oder Ausgabe. So viele
verfügbare Teile wie möglich verarbeiten; fehlende Teile knapp benennen, nicht
als Gesamtfehler oder Grund für eine generelle Freigabesperre behandeln. Nutzer
entscheidet, ob eine Teilausgabe genügt. Auch vollständig leere Anfragen sollen
sichtbar bleiben; ein ausdrücklich angeforderter leerer Druck mit Start-/Purge-
und Endsequenz ist zu implementieren, soweit er die vorhandenen Maschinen- und
Startschutzregeln einhält. Nicht als bereits umgesetzt ausgeben.

Der Nutzer erlaubt geeignete Ersatzgeometrie für solche Hobbyteile, sofern
bekannt; Original und Ersatz müssen unterscheidbar sein und eine passende
Klemmverbindung darf nicht behauptet werden, wenn sie nicht belegt ist. Ein
fehlendes Teil allein ist kein Sicherheitsrisiko. Unabhängige Druckergrenzen,
Dateiintegrität, technische Ausführbarkeit und Abbruch bleiben geschützt.
Keine Funktion wegen fehlender Testdrucke/physischer Abnahme zurückhalten.
Ältere Aussagen unten über zwingende Vollständigkeit oder pauschales Verbot von
Ersatz sind überholt und nur historische Dokumentation.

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

## 26.64: ZIPs nach dem verbindlichen Update-Paketvertrag

Keine weiteren Bricks-Differenzcheckpoints als Ersatz für das Update-Paket.
Vollständiger committeter Produktstand unter `klipper-e3-r2d2/`, fortlaufender
normaler UPDATE-Dateiname, konsistente Stempel/PDFs, keine verschachtelten ZIPs,
kein `analyse/`/Cache/Geheimnisse, serielle Gates/r199/CRC, SHA256-Sidecar,
Commit/Push/PR und Merge nur grün, danach Neubau aus origin/main.
Bestehende ZIPs/Audio unverändert erhalten. Paket korrekt heißt nicht, dass alle
Botanicals fertig wären. Details: `RELEASE-PAKETREGELN.md`.

## 26.52: Ganze Originalteilelisten als atomarer G-Code-Auftrag

32 Exemplare sind nur noch interne Chargengrenze. Gesamte bestaetigte Liste
wird begrenzt abgearbeitet und Teil/Farbe/Kopienzahl gegen echte G-Code-Objekte
abgeglichen. Gemeinsame Freigabe aller Platten mit BOM/Druckplan; bei gesperrten
Positionen Diagnosebericht statt scheinbar fertigem Teilsatz. Quellenrevision
ueber Chargen gebunden. Geschlossene orientierte Schnittueberlagerungen werden
ohne erfundene Kontur vereinigt. Kein Druckstart. **Gesamtauftrag noch offen:**
allgemeine Supports/Geometrie, Dekor-Filamentseparation, alle Botanicals-Saetze
und physische Abnahme fehlen weiter. `BRICKS-GESAMTAUFTRAG-26.52.md`.

## 26.51: Zuschaltbare Bettstützen im direkten Original-G-Code

Bricks-Teileliste: Stuetzen Aus (Standard) / Nur vom Bett. Begrenzte dichte
PLA-Stuetzen mit freiem senkrechtem Korridor, echtem XY-Abstand und einer
Luftschicht; keine Stuetzen auf dem Modell. Eigene SUPPORT-Extrusionen,
Kontaktbrim/Erstlage, gemeinsame Budgets, FIFO/STOP und Zweifachbindung.
AUTO bevorzugt geeignete Lagen ohne Stuetzen. Originalgeometrie unveraendert;
3001 Z_NEG jetzt mit zwei Originalinstanzen direkt als G-Code. Allgemeine
Supports/Dekorfarbseparation/Komplettsaetze und physische Abnahme bleiben offen.
Bedienung/Grenzen: `BRICKS-BETTSTUETZEN-26.51.md`.

## 26.50: Direkter Original-G-Code mit wählbarer starrer Drucklage

Bricks-Teileliste bekommt Original/Auto-sechs-Lagen und explizite Achslagen.
Nur echte Drehung, keine Skalierung/Spiegelung/Ersatzformen. Jeder Kandidat
braucht tatsächliche Bahn-/Druckraum-/Materialprüfung; neue Lagen zusätzlich
belegte ebene Quell-Auflage. Matrix/Instanztransformation im Manifest,
Lage in FIFO-Snapshot und LCD-Zweifachbestätigung, kein Auto-Start.
Gepinntes Original 3068b: aus zuvor abgelehnter Quelllage direkt ausführbare
umgedrehte Mengen-G-Codes. Supports/Dekorfarbseparation/Komplettsätze bleiben
offen. Bedienung/Grenzen: `BRICKS-DRUCKLAGE-26.50.md`.

## 26.49: Direkter Original-Bricks-G-Code (begrenzt)

Original-ID/Menge/Farbe bleiben Eingabe; echte horizontale Quellschnitte,
Loch-/Wand-/Fuellbahnen und kontaktierender Brim statt synthetischer Formen.
LCD: Teileliste > G-Code erzeugen 2x; globale FIFO, eingefrorene Hardware/
Druckwerte, separate Farbplatten, atomare Veroeffentlichung, kein Start.
Keine allgemeinen Supports/Dekor-Farbseparation. Grenzen/Nachweise:
`BRICKS-GCODE-26.49.md`. Der Gesamtauftrag bleibt teilweise offen.

## Vorrangige Nutzerkorrektur – Bricks-Ausgabe

Bricks soll direkt G-Code erzeugen wie die anderen Generatoren. Der bisherige
Originalmesh-/OBJ-/3MF-Handoff ist nur eine optionale Nebenfunktion, kein Ersatz
für den beauftragten Druckgenerator. Die unten stehende Trennung zwischen
Modell- und Druckausgabe bleibt wahr; daraus darf aber NICHT abgeleitet werden,
dass ein Modell-Export den Bricks-Auftrag erfüllt oder der Nutzer selbst slicen
soll. Neuer Druckpfad: Originalteileliste bis zu echter G-Code-Extrusion inklusive
FIFO/Bestätigung/STOP/Brim/Erstlage und normalem Druckstart-/SD-Lifecycle prüfen.
Keine generischen Ersatzteile und keine bloße Dateiendungs-/Metadatenänderung.
Details: `BRICKS-GCODE-NUTZERKORREKTUR.md`.

# Verbindlicher gemeinsamer Generatorvertrag — ab 26.40

Gilt für neue Tools und Umbauten vorhandener Tools. **Regelwerk ist nicht
Behauptung, dass alle Altpfade bereits vollständig konform sind.** Insbesondere
C39-09..12 und A38-04..06 bleiben verbindliche Umbau-/Prüfaufträge.

1. **Kein Datenverlust:** Nutzerquellen/alte Ausgaben nie überschreiben. Alte
   Katalog-/Figurenimplementierungen archiviert/kompatibel halten, aber nicht
   als aktiven Originalkatalog präsentieren. Keine automatische Umdeutung
   synthetischer alter Codes in vermeintlich originale Teilenummern.
2. **Zwei getrennte Listen:** interne fachliche Teileliste (Bricks bzw. RC,
   ID+Farbe+Anzahl, editierbar/persistent) ist NICHT die globale Arbeitsqueue.
   Ein Modellbauauftrag nimmt einen unveränderlichen Snapshot der Teileliste
   und geht anschließend in dieselbe `_spawn_job`-Queue wie andere Generatoren.
3. **Bestätigung:** LCD-Erstellen und destruktives Leeren brauchen zwei
   Betätigungen mit bestehendem 10s-Arm-Fenster. Ein anderer Teilelisten-
   Snapshot entwertet die Erstellen-Bestätigung. Ein einfacher Teilepick ist
   noch kein Dateibau. Absichtliche Console-Aufträge ohne CONFIRM=1 bleiben
   wie bestehende Generator-APIs direkt möglich.
4. **Job-Lebenszyklus:** eine FIFO-Arbeitsqueue, bestehender RAM-/Idle-/Busy-
   Vorrang, Registry, Duplikatschutz, STOP/SKIP und Queuefeedback. Kein zweiter
   unkontrollierter Download-/Generator-Thread. CPU-/Netzwerk-Schleifen haben
   kooperative Cancel-Safepoints; blockierter HTTP-Read begrenzt auf 20s.
5. **Benennung:** führende fortlaufende Version, getrennte Toolordner, niemals
   Wiederverwendung einer vorhandenen Ausgabe. Katalogmodelle: Ordner
   `BricksCatalog/Vnn_BricksCatalog/` bzw. `RCModels/Vnn_RCModels/`, darin
   eindeutig nummerierte OBJ-Dateien plus maschinenlesbares Manifest/BOM.
   Normale G-Code-Generatoren behalten ihre bisherigen Vnn-Dateinamen.
6. **Wahrheit über Ausgaben:** OBJ/CAD/BOM ist kein druckfertiger G-Code.
   Kein Auto-Start, kein M23/Dateiauswahl für Modell-/Berichtsjobs. Orientierung,
   Supports, Slice, Profil und reale Passung müssen getrennt geprüft werden.
   Assembly-BOM ohne Verbindungstransformationen ist keine Montageanleitung.
7. **Originaltreue:** Original-ID, tatsächliche Quelle, SHA/Revision, Farbe und
   Anzahl erhalten. LDraw-Unterdateien/Primitives und Transformationen wirklich
   auflösen. Fehlende/mehrdeutige Geometrie blockiert den Modellbau, kein
   generischer Ersatzbrick/Blumenstapel. Rohflächen nicht als garantiert
   geschlossenen oder elastisch passenden Druckkörper bezeichnen.
8. **Atomare Freigabe:** Katalog-Refresh erst vollständig transaktional
   veröffentlichen; fehlgeschlagene API-Seite erhält alten Stand. Modelljob
   entfernt bei Fehler/Cancel nur seinen neu reservierten Teilordner. Keine
   alten Modelle oder Katalogcache-Dateien zur vermeintlichen Reparatur löschen.
9. **Quellenhygiene:** API-Schlüssel nur im privaten lokalen Configpfad oder
   Prozessumgebung. Keine Chat-/Git-/G-Code-Ausgabe von Geheimnissen. Keine
   fremden URLs aus API-Pagination akzeptieren oder Authorization weiterreichen.
   Versionsgebundene Quell-/Lizenzhinweise im Manifest; keine heruntergeladenen
   fremden CAD-Bibliotheken ins Release aufnehmen.
10. **Ressourcen:** SQLite-Seiten statt kompletter Kataloglisten im RAM,
    API-Ratebegrenzung, lokale Caches, keine 25-Treffer-Abschneidung. Explizite
    harte Sicherheitsgrenzen sind Fehler, keine still gekürzten Erfolgsausgaben.
    Neue Modellpfade begrenzen Antwortgröße auf 32MiB und Mesh auf 50000
    Dreiecke; größere Originalteile benötigen einen späteren Streaming-/Desktopweg.
11. **LCD:** aktive Quelle/Seite/Einträge, Teilelistenanzahl, Bestätigung,
    Warteschlange/Fehler sichtbar. Asynchron ausstehende Anfrage wird nicht
    durch einen schnellen zweiten Teilepick überschrieben. Nach bewusstem
    globalem Queue-Clear kann die Anfrage im Systemmenü entsperrt werden,
    aber nur ohne laufende/wartende Jobs.
12. **Kein Neustart-Replay:** gespeicherte Nonces beim Start übernehmen. Auto-
    Katalogrefresh standardmäßig AUS, nur ausdrücklich aktiviert, frühestens
    täglich und über dieselbe Idle-Queue. Keine automatische Modellgenerierung
    durch Reboot/Update.
13. **Nachweise:** Eingabe bis reale Ausgabe/Fehlerfall prüfen, nicht nur
    Menünamen. Gegenorakel für verlorene Seiten/Teile/Farben, Cancel-Reste,
    stale Auswahl, Dateikollision, falsche Einheit und unvollständige Geometrie.
    Beide Engines gleich; Handbuch/Export/PDF/CI zusammen nachführen.

## Noch nicht durch dieses Paket erledigt

- Direkte Kalibrier-Makros sind weiterhin nicht alle echte steuerbare SD-Jobs.
- Altgeneratoren haben noch keine vollständige gemeinsame atomare Start-/End- /
  Mesh-/Adhäsionsmatrix. C39-09..12 und A38-04..06 nicht abhaken.
- Exakte Botanical-Montage, Anschluss-/Support-/Passungsabnahme und gesamte
  Originalabdeckung sind nicht allein durch API-/LDraw-Zugriff bewiesen.
- RC-Repositories sind Quellenkollektionen, keine automatisch geprüften
  vollständigen Kits; STEP/3MF/BOM brauchen weitere Adapter/echte Mengenbezüge.
