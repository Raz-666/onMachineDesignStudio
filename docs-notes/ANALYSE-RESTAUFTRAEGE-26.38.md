> Aktueller konsolidierter Status nach .96: [AKTUELLE-AUFGABEN.md](AKTUELLE-AUFGABEN.md).
> Aeltere Staende unten sind Historie, keine erneute Offen-/Fertigmeldung.

# Analyse-Restaufträge — verbindliche Nachverfolgung ab 26.38

Stand 2026-11-30, Ausgangspunkt gemergte .37 `41ea002`. Nutzerauftrag: auch die
Dokumente unter `analyse/` berücksichtigen, nichts als „Lightversion“ abschließen.
Dies ist die **Ergänzung zum 81er-Register und MASTER-TODO**, keine Ablösung oder
Löschung älterer Forderungen. Die historischen Berichte bleiben unverändert.

## Was tatsächlich zusätzlich gefunden und gesichert wurde

- **158 Analyse-Dateien** inventarisiert (Dokumente/Indizes/Quellen sowie
  historische Proben, Logs und Assets; letztere sind nicht automatisch Aufgaben).
- **521** ältere Startbriefing-Zeilen: deren E/P/G-Disposition war ausdrücklich
  nur aus Abschnitten geerbt. **Keine** davon ist damit einzeln heute abgenommen.
- **93** Masterkonzept-Überschriften mit noch offener Einzelzuordnung.
- Die alte Backlog-Disposition erfasste nur **32** historische IDs. Das heutige
  MASTER-TODO enthält dagegen **101 Checkbox-Einträge**, darunter spätere J/K-
  Aufträge und I-Unterbausteine. Nicht als 101 neu gefundene/unfertige Aufgaben zählen.
- Die maßgebliche **GPT-Gesamtbriefing-Fassung** enthält **512 Textblöcke** bis
  Abschnitt 31, inklusive Ergänzungen 20–29. Sie wird jetzt direkt mit exakten
  Zeilenbereichen erfasst, nicht nur über den älteren Gemini-521er-Crosswalk.
  Überschriften, Kontexte und Regeln zählen als Quellenblöcke, nicht Einzeljobs.
- **194 historische Rest-/Lückenfundstellen** in den Analyse-Berichten zur
  Nachprüfung indiziert. Wörter wie „offen“ sind **kein Beweis eines aktuellen
  Produktbugs**; manche Berichte widersprechen späteren Nachträgen im selben Ordner.

Der reproduzierbare, rein lesende Index `tools/r2_task_source_index.py` sichert
**1259 überlappende Quellen-Datensätze**, keine 1259 unabhängigen Aufgaben.
Dateihashes, Zeilen, Quellentexte und alte Einschätzungen stehen in
`verification-26.38/task-source-index.json`. Kein Datensatz wird durch Import
auf erledigt gesetzt. Maschinenkonfigurationen, Log-/Binärinhalte werden nicht
in das Quellenregister kopiert; komplette `analyse/`-Quellen bleiben wie bisher
außerhalb der Update-ZIP, das abgeleitete Aufgabenregister ist enthalten.

## Arbeitsaufträge, Abnahmekriterien und Abgrenzung

**O** = Offline-Arbeit/Einzelabgleich offen · **V** = nur genannter Teil belegt ·
**Q** = Referenzmaterial fehlt · **F** = reale Hardware-/Druckabnahme ·
**D** = ausdrücklich zurückgestellt/anders entschieden. Nummern A38 sind stabile
Nachverfolgungs-IDs, keine neue Rangfolge gegenüber Originalschutz/Sicherheit.

| ID | Erhaltener Auftrag / bisher leicht übersehener Rest | Herkunft | Nächster prüfbarer Abschluss / aktueller Stand |
|---|---|---|---|
| A38-01 | Jede Briefing-Anforderung einzeln mit Code, Test, Grenze und Entscheidung verbinden; keine geerbten E-Flags als Fertigmeldung | RELEASE-GAP-MATRIX:32; STARTBRIEFING-CROSSWALK.md:10–26; MASTERKONZEPT-ABSCHNITTE.tsv | **V/O:** vollständiger Quellenindex jetzt reproduzierbar; Einzelverifikation weiter offen. Pro Datensatz muss die entsprechende Behauptung samt Test/Entscheidung belegt werden; Sammel-PASS genügt nicht. |
| A38-02 | Botanicals: dieselben Originalteile, Verbindungen und dasselbe Montageergebnis, kein vereinfachter Eigenentwurf | neuer Nutzerauftrag; U34-Anhang; Register U34/.35 | **Q/O/F:** Original-Set/Modell und Revision, maßgebliche Stückliste/Farben, echte Teilgeometrien und Montagebezüge beschaffen. .38 stellt automatische Ersatz-STLs ab, archivierte Alternativen bleiben. 75 Varianten/15 Katalog-Designnummern einzeln im Referenzbericht, 0 als originalgetreu freigegeben. |
| A38-03 | Echte Clips/Kugel + Socket, Finnenstützen und ablösbare Kontaktstellen; nicht bloß Wörter in JSON | U34-Anhang `HALTUNG_MODIFIKATOREN`, SlicerVorgaben; Register U34 | **Q/O/F:** Originaltopologie und Gelenke nach Referenz rekonstruieren, vollständige Paarungen/Bewegung/Halt nachweisen, Supportgeometrie/Abstände und reale Entfernung prüfen. Kein eigener Zapfenstapel als Ersatz. |
| A38-04 | Jeder aktive Datei-Einstieg: Originalschutz, Hash/Provenienz, Restore, Crash-/Abbruch- und Kollisionsfälle | DATEI-JOBS-HARDWARE-UND-DOKU.md:5–17; GB §21.2 | **V/O:** neue Range/Texture-Writer sind geschützt; übrige Generatoren/Cake/PIC/Toolchain-Enden nicht pauschal atomar. Bewusst bestehendes in-place Upload-Tagging nicht ungefragt entfernen. End-to-End-Matrix aller Einstiege fehlt. Register #20/#21/#68. |
| A38-05 | Bild-/PIC-Lebenszyklus: Unterordner, gleicher Name, Neuauswahl, Originalschutz, großer/defekter Decoderinput, Fehlerzustellung | ARCHITEKTUR-UMSETZUNG-BILDSCHUTZ-UND-SHADOW.md:7–19; DATEI-JOBS…:5–12 | **V/O/F:** alte Bildpick-Tests wiederholen und aktive Pfade zuordnen. Größenlimits/ressourcenbegrenzte Jobs, gültige Bildausgabe und Benachrichtigung separat abnehmen; Datei vorhanden ist kein Bild-/Printbeweis. |
| A38-06 | Queue/Registry für alle Jobfamilien: Cancel vor Start, während Arbeit, STOP/SKIP, Zombie, fehlgeschlagene Registrierung, Meldungsfehler, Neustart | DATEI-JOBS…:13–18; GB §22; RELEASE-GAP-MATRIX Job-Zeile | **V/O/F:** alter `key`-UnboundLocalError bereits korrigiert; nicht erneut behaupten. .38 behebt verbliebene literale `\\n` in Cancel-/Range-/Doctor-Meldungen mit echten Callback-Gegenproben. Gesamte Jobfamilien-/Moonraker-Matrix bleibt offen. |
| A38-07 | Gemeinsame Objektidentität, Instanzen, Helfer, Auswahl und pro Objekt transformieren; By-Layer/By-Object erhalten | STARTBRIEFING-ANFORDERUNGSABGLEICH.md:33–35; GB §23.1–23.7 | **O:** durchgängige IDs/Provenienz und Selektionsvertrag auch für Scale/Twist/Texture prüfen; Mirror-OBJ allein erfüllt das nicht. Tests mit mehreren Instanzen, Helfern, Reihenfolge und unklaren Rollen. |
| A38-08 | Toolchain-Verzweigung/Multi-Output, Parameter-Kompatibilität, Abbruch und Übernahme temporärer Resultate | TOOLCHAIN-KONZEPT.md:205–218; GB §§20/22 | **V/O/D:** Kern-Adapter/Readiness getestet, Multi-Output aktuell abgewiesen. Verzweigungssemantik nicht erfinden. **D:** kein interaktiver LCD-Ketteneditor gemäß K3; nicht als erneut beauftragten Bug behandeln. Unveränderte Auswahl darf keinen Druck starten. |
| A38-09 | Vollständige Modal-/Tool-/Offset-/Units- und unbekannte-Befehle-Verträge für jeden Parserpfad | MASTERKONZEPT-ABSCHNITTSABGLEICH.md §§3–5; GB §5.4–5.9/28.5 | **V/O:** Shadow/RE/Tagger/Modifikatoren haben unterschiedliche Grenzen. Zeilenorakel, G90/G91/M82/M83/G92, Tools/Offsets, Arcs und Fail-closed vergleichen; keine universelle Parsergleichheit allein aus Modulsichtbarkeit ableiten. |
| A38-10 | Feature-, Geometrie- und Patternrollen trennen; Supportunterrollen/Events, UNKNOWN/AMBIGUOUS und echte Slicer-Aliase | ALIASE-QUELLEN-CODE.tsv; FEATURE-UNION-ROLLEN.tsv; GB §§5.15–18/28.7–9 | **V/O/Q:** vorhandene Alias-/Geometriesuiten sind Teilbelege; nach Version referenzierte reale Slicerdateien mit Negativfällen und erwarteter Rolle notwendig. Register #5/#17/#38/#40. |
| A38-11 | Konfidenz kalibrieren, pro Feature Metriken, Ablation und Fehlerquote statt fixer 0.7-/100%-Semantikbehauptung | MASTERKONZEPT-ABSCHNITTSABGLEICH.md §§8/13/16; GB §28.10–11 | **O/Q:** Ground-Truth-Korpus, Rollen-/Patternmetriken, UNKNOWN-/Ambiguitätsquote und Fehlerbudgets versionieren. `calibrated:false` erhalten, bis tatsächlich gemessen. Synthetische Tests nicht als Marktgenauigkeit ausgeben. |
| A38-12 | Pass 0–11/Datenmodell: jede Bewegung, Linie, Layer/Objekt und Provenienz erhalten; Ressourcen begrenzen | MIGRATION-UND-ABNAHMEPLAN.md:17–37; GB §5.14/28.4 | **V/O/F:** RE-Sidecar vorhanden, keine komplette produktive Live-Pipeline-Abnahme. Pro Pass Erhaltungsorakel/Truncation-/Schema-Verträge; Ressourcen auf Host/Pi separat messen. Kein ästhetischer Gesamtumbau. |
| A38-13 | Kalibrierungsleiter × Vorbedingungen × Ergebnis × Material-/Dateiprofil × LCD/Web: Anzeige muss wirksamen Wert zeigen | KALIBRIERUNG-ABGLEICH.md; KALIBRIERUNG-ERGEBNISSE-UND-OVERRIDES.md; OVERRIDE-BEDIENPFADE-UND-IRONING.md | **V/O/F:** alte Semikolon-/ON-/mm/s→%- und sechs-Ironing-Kartenfehler nicht blind neu melden; neueste Settertests als Ausgangspunkt. Gesamte Ergebnis-/Persistenzmatrix und reale Proben weiter offen. Register #30/#31/#33/#60. |
| A38-14 | Realer Maschinenbereich, Probe-Erreichbarkeit, Wipe-/Park-Z, Sensorbezeichnungen, paralleles/unabhängiges Dual-Z und Kinematik getrennt | DATEI-JOBS…:41–54; GB §12; J7 | **V/O/F:** Profile offline vorhanden; pro Generator/innerem Helfer Bounds/Düse und Ausnahmen zuordnen. E1/E4 und reale printer.cfg nur mit separatem Test-Go. Keine Konfigurationswerte/Bewegungen eigenmächtig ändern. |
| A38-15 | SD-Schreiblast, SAVE_VARIABLE-Raten, Timer, Watcher-RAM und Druckpriorität bilanziert statt vermutet | ZEITGEBER-INVENTAR.tsv; STARTBRIEFING-ANFORDERUNGSABGLEICH.md:22–24; GB §§8/9/22.2 | **V/O/F:** #35 reduziert R2-Erfolgsechos, nicht native Stats oder Hardwarelast. Aktive Poll-/Write-/Decoder-/Queue-Pfade quantifizieren, Ressourcenbudget und reale Pi-Logs ergänzen. Keine MCU-Heilgarantie. |
| A38-16 | LCD/Web/alternative Displays als gemeinsames fachliches Konzept, gleiche Aktion/Flags, Verbindungsausfall/Neustart | DATEI-JOBS…:34–39; GB §10; J3 | **V/O/F:** Menüexport-/HTTP/WebSocket-Tests sind Teilbelege, kein Display-Gesamtkonzept. Kernaktionen/Fehler-/Bestätigungszustände gegen Oberflächen prüfen. Kein ungeprüfter Full-Support-Claim für beliebige Displays. |
| A38-17 | Fachliche PDF-/Code-/Bildparität Satz für Satz, nicht nur Stempel/Makroindex | DATEI-JOBS…:56–61; BACKLOG-DISPOSITION-ERLAEUTERUNG.md:5–10; D1/D6/D7 | **V/O:** 28 Builder und mechanische Docchecks existieren. Technische Aussagen/Diagramme aus echten Generatorresultaten belegen, alte Prosa/Quellenverweise nachziehen; r165/r265 beweisen keine volle inhaltliche Parität. |
| A38-18 | Erweiterungswünsche für Formen/StringArt/Schablonen und kreative Quellen vollständig disponieren | Giessformen generieren.md; GB §14; J2/J5/J8/J9; Register #80 | **V/O:** vorhandene Werkzeuge und 226 Presets sind nicht sämtliche Ideen. Jede explizite Erweiterung mit Rest/Entscheidung/Abnahmetest zuordnen; AI-Recherchetexte nur als zu verifizierende Hinweise behandeln. |
| A38-19 | Quality/Speed-Fix: Travel nicht nur nach Namen, sondern mit Oberflächen-/Wand-/Retract-/Hop-Orakel prüfen | BACKLOG-DISPOSITION.tsv A3; MASTER-TODO A3 | **V/O:** UI-Routing vorhanden; Testbeleg für tatsächlich gekreuzte Oberflächen, Infill und Ironing erstellen. Keine Erfolgsmeldung allein als Geometriebeweis. |
| A38-20 | Textur-Innenwandführung, Löcher/Kanäle, Wandstärke und Geometrie-/E-Konservation über Toolkombinationen | GB §§25/26; GESAMTBRIEFING-ABGLEICH-20-28.md:81–99 | **V/O/F:** Relief-/Vasen-/Scale-Suiten vorhanden, 113 Muster/226 Presets erfasst. Innenkanäle und konkrete Kombinationen samt Material-/Geometrieorakel zuordnen. Reale Haftung/Oberfläche bleibt Feld. |
| A38-21 | Ursprüngliche Shutdown-Klassen evidenzbasiert unterscheiden, reale Logs/Versionen und externe Shell-Erweiterung prüfen | STARTBRIEFING-ANFORDERUNGSABGLEICH.md:55–78; SHUTDOWN_REGISTER; E1/E4 | **V/O/Q/F:** 16 historische Klassen sind Hypothesen-/Quellenregister. Probe, Host-Stall, Strom/Transport und Konfiguration nicht pauschal gleichsetzen; nichts am Drucker starten. Fehlende Originalreports benennen. |
| A38-22 | Universelle STL-Modellrekonstruktion, Organik, wechselnde Konturen, unabhängiger Reimport | STL-EXPORT-AUDIT.md; I1/J1; Register #78 | **D:** ausdrücklich zurückgestellt, aktiven STL-Einstieg nicht wiederbeleben. Vorhandene Offline-Bausteine/OBJ und Quellen erhalten. Blocks-Occupancy-STL ist eigener begrenzter Auftrag, keine Erfüllung von J1. |
| A38-23 | Audio-Gesamtkonzept und sichere Quellenwahl getrennt von Beeper, seltenes Idle, Original-Intro optional | GB §11; J4; Register #44–49; spätere .33–.37-Entscheidungen | **V/O/F:** .33-Klangbasis und Host/Beeper-Trennung erhalten. Frühere J4-Notizen nicht als neue Freigabe für Klangwechsel interpretieren; echte Ausgänge/Probe-Fenster separat abnehmen. |
| A38-24 | KI-3D/Sprachsteuerung und Lern-/Profilideen nicht verlieren, aber keine ungefragte Umsetzung | KI in Klipper integrieren.md; J6; Register #81 | **D:** bleibt später; Quellen erhalten. Nicht alle Ideen aus einem AI-Text sind bereits Nutzerfreigaben oder Produktanforderungen. |

## Konkrete Folgearbeiten statt nur einer weiteren Liste

1. **Diese Runde:** Originaltreue-Gate für Botanicals, keine automatischen
   Ersatzmodelle, prüfbarer Referenz-/Teilebericht und ehrliche LCD/Web/PDF-Texte.
2. **Diese Runde:** der in der Analyse benannte Queue-Abbruchpfad wurde am
   aktuellen Quellstand nachgeprüft. Key-Fehler ist alt/belegt repariert; vier
   verbliebene Nachrichtentrenner waren tatsächlich noch falsch. Cancel, Range
   und Doctor-Pack jetzt mit echten, gequoteten Befehlszeilen getestet.
3. Danach: A38-04/05/06/19 jeweils mit konkreter Einstiegsmatrix und Gegenprobe;
   A38-01 in einzeln belegten Paketen abbauen, nicht mittels Sammel-Häkchen.
4. Botanicals-Originalgeometrie erst anhand **eindeutiger Originalreferenzen**
   konstruieren. Ohne Originalidentität/Teile-/Montagereferenz kein Anspruch
   „gleiche Teile, gleiches Ergebnis“. Fehlende Referenzen verhindern nicht die
   Bearbeitung der übrigen Offline-Aufträge.

Die historischen Aussagen „H3 offen“, „Texturen gesperrt“ oder „fehlende
Slicerfamilien-Datei“ sind z. B. durch spätere Nachträge/Dateien überholt. Alte
Codezeilennummern sind Fundstellen in damaligen Commits, nicht aktuelle Beweise.
Originalregister und zurückgestellte Entscheidungen bleiben ausdrücklich erhalten.

### Nachprüfung der alten Golden-Review-Sperre

Die erweiterte Review-Suite deckte zusätzlich eine seit .30 veraltete
`stringart.output_sha256`-Erwartung auf: die damals korrigierten dominanten
Feature-Feeds stehen in `_FILE_INFO` auf WALL_OUTER=35 statt 25 und BRIDGE=62.1
statt 19.9. Unabhängige Läufe der historischen .30 und .37 reproduzieren bereits
den heutigen Output; alle Bewegungszeilen, Dateigröße und Summary unverändert.
Die alte Referenz/Backups bleiben erhalten. Ein eng auf diesen einen Fall
begrenztes, gegen Mutationen getestetes Erwartungsdelta ist jetzt dokumentiert;
kein globales Rebaseline oder Abschalten der Byteprüfung.

Zwei weitere Review-Altprüfungen korrigiert, **ohne Produktänderung**:
V1-Range-Gegenprobe war invertiert (und ließ beliebige Exceptions als Erfolg
gelten); jetzt muss die gezielte Guard-Entfernung wirklich einen Export erlauben.
R225 verlangte eine Signatur als letzte Zeile, obwohl .31 danach bewusst nur
`M107`/`PRINT_END` erhält. Der Test fordert nun exakt diese Folge und lehnt
zusätzliche nachgeschaltete Bewegung als Mutation ab. Alte fehlgeschlagene
Läufe sind erhalten, keine Fehler nachträglich verschwiegen.


### 26.40: Fortschritt ohne Verlust alter Restaufträge

Neue Kataloganhänge ergänzen, ersetzen aber keinen alten Auftrag. Verbindliche
Umfangs-/Restmatrix: `KATALOGE-26.40.md`, gemeinsame Regeln:
`GENERATOR-GRUNDREGELN.md`. A38-02/B39-ALL erhalten echte paginierte
Originalinventar-/LDraw-Beschaffung, aber NICHT automatisch Originalmontage,
alle geometrischen Varianten oder druckfertige Kits. A38-06-Teilpfad tatsächlich
repariert: STOP/SKIP auch im Busy-Yield-Warten; gezielte alte Verhaltensmutation
wird durch den Abbruch-Gegenbeweis zurückgewiesen. Restliche Queuefamilien und
C39-09..12 bleiben Offline-Umsetzung, nicht durch diesen Zusatz abgehakt.
