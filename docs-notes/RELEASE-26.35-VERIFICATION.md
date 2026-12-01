# R2-2026-11-26.35 — Botanicals-Meshes und ursprünglicher Rückstand

Datum: 2026-11-30. **Sicherungs-/Integrationsstand, kein Gesamtabschluss.**

## Rücksetzung erkannt und ohne Datenverlust geborgen

Vor Produktarbeit wurde erneut ein auf `9cc3896` zurückgesetzter Arbeitsbaum
mit alten lokalen Dateien gefunden. Die Branch-Remote enthielt korrekt .34
(`eab27d67f8542d7c588aaebbba102ca0531f3ca2`). Lokale Änderungen wurden als
Binärpatch und Stash gesichert, dann .34 ausschließlich per Fast-forward
wiederhergestellt. Der Patch ist bytegleich zur bereits getrackten
`recovery-26.33/workspace-before-sync.patch.gz` nach Dekompression:
SHA256 `3d879a28e81648d1322fa6544a5baaf4b445e6551f8893234ff6bb4e1ab7869d`.
Es war alter, bereits gesicherter Inhalt, keine verlorene neue .35-Arbeit.

Der erste Main-Abgleich scheiterte wegen des **flachen Klons**, nicht wegen
wirklich unabhängiger Historien. Nach `git fetch --unshallow origin` war die
Abstammung vorhanden; Main `1d15eaea44ca5f0c74aac27f70eac5bac2ed76f3` ließ sich
konfliktfrei mit `--no-ff --no-commit` integrieren. Kein Reset/Force-Push,
kein Branchwechsel und keine alten ZIPs gelöscht. Die drei früheren PRs
#38/#39/#40 waren bereits gemergt; sie enthielten nicht automatisch .34/.35.
Der neue Commit fasst die geprüfte Main-Integration und den .35-Stand zusammen.

## Tatsächlich implementiert

### Botanicals: echte eigene Modelle zusätzlich zum Originalkatalog

`tools/r2_botanical_mesh.py`, aufgerufen aus dem bestehenden Bricks-Export:

- 25 Pflanzen × gerade/geneigt/hängend, Menge 1..12. Eigene R2-Adaptionen,
  **keine exakten Nachbauten der importierten nummerierten Teile**.
- Geschlossene STL-Netze für Fuß mit blindem Sockel, kontinuierlich gebogenen
  Stängel mit echten planaren Schultern, zwei gelappte Blätter, Distanzhülse,
  mehrlappigen Blütenkopf und blinde Kappe. Keine bloßen Hüllboxen.
- Bar-/Zapfenreferenz 3.18 mm. Gleitbohrung = Bar + gemeinsames Düsenspiel;
  Presssockel = Bar - Spiel/2. Bei D0.6: 3.288 / 3.126 mm.
- Tatsächlicher Montagebezug: unterer Zapfen 4 mm in 4-mm-Fußsockel;
  oberer Zapfen 18 mm = zwei Blätter 3.2 + Distanzhülse + Blüte + Kappeneingriff 3.
  Distanzhülsenhöhe aus der jeweiligen Blütenhöhe berechnet; keine frei
  erfundene Schrittfolge ohne Größenbezug. PDF/Text und bemaßte SVG dabei.
- Eigene `native/kit.json`, sechs einzelne STL-Teiltypen und reale kombinierte
  `plate-NN.stl`-Platten. Stückzahlen erhalten, 6-mm-Bettrand, 8-mm-AABB-Abstand,
  variable Bettgröße/Ursprung, zusätzlicher Plattenwechsel statt Überfüllung.
  Plattenkoordinaten lokal zum im JSON dokumentierten Live-Bettursprung.
- Stängel für Platten seitlich gedreht und auf Bett normalisiert, andere Teile
  aufrecht. BY_LAYER only. Im Slicer Baumstützen vom Bett und 3-mm-Brim für
  Stängel erzeugen und Preview kontrollieren. STL enthält **keine Supports**.
- Unveränderte Original-Uploads und originaler Katalogplan/BOM bleiben erhalten.
  Deren `missing_geometry` bezieht sich weiterhin auf die **Katalogteile**.
  `native_kit` verweist daneben eindeutig auf verfügbare Adaptionsgeometrie.
- Ein echtes Beispiel liegt in `examples-26.35/rose-gerade/` (ein Kit, D0.6).
  Platte enthält bereits zwei Blätter; nicht zusätzlich alle Einzelteile drucken.

**Weiter offen:** ursprüngliche Clip-/Kugelgelenkgeometrien, automatisch erzeugte
Finnenstützen, exakte organische Katalogformen, reale Slicer-/Druck-/Klemm-/
Standfestigkeitsabnahme. Modellgeschlossenheit ist keine Selbstschnittprüfung
aller denkbaren Slicerfälle und keine physische Fit-Garantie. Export bleibt
`print_ready=false`, kein G-Code, keine automatische Druckauswahl.

### Bricks UND unabhängige Kits: Röhren-Materialpfade

- Neun bestehende Außen-/Innenring-Paare über mehrere Familien und den
  Kit-Emitter durch gemeinsame nicht überlappende Ringmittelbahnen ersetzt.
  Bei alter Wand .657 und Linienbreite .648 ist es eine Linie statt zwei
  nahezu deckungsgleichen Linien. Skalierte Bricks verwenden skalierte Wand.
- Exakt doppelte Röhrenausgaben in erster und mittleren Dachsteinlagen entfernt.
- Kit-Erstlage emittiert Röhren und berücksichtigt deren Keepouts im Hatch;
  vorherige solide Bohrungsdeckel entfernt. 1×N-Kerne auch unter der Decklage
  hohl statt mit vollem Infill; eigentliche Decklage bleibt geschlossen.
- Ziel-/Nennmaße und alte Daten nicht gelöscht. Gezielte Regression prüft
  extrudierte Segmentabstände, nicht nur Kommentarworte im G-Code.
  Physische Klemmkraft/Materialschrumpfung bleiben Feldarbeit.

### Ursprünglicher Rückstand, nicht nur Botanicals

- **#36 erfüllt:** alle 113 bisherigen Texturpresets unverändert erhalten und
  für jedes Muster eine `sanft`-Variante mit anderer Skala/Z-Größe/Amplitude
  ergänzt: **226 Presets / 113 Muster / mindestens 2 je Muster**. Kein reiner
  Seed-/Namensalias. PDF liest den tatsächlichen CFG-Bestand; r286 prüft nun
  echte Presetabdeckung statt nur 13 V2-Patternnamen.
- **#75 entschieden:** `docs/DEPLOYMENT-STRATEGY.md` dokumentiert bewusst eine
  vollständige ZIP für Anwender und Entwickler, kein ungeprüfter Lite-Fork.
- **#74 begrenzt belegt:** aktueller Klipper-Abruf per `gh api`, fester Commit
  e6c3e65 vom 2026-11-28, Config_Changes-Auszug/SHA256 und Code-Suchmatrix.
  `KLIPPER-26.35-ABGLEICH.md` trennt Paketbefund von externen Benutzerprofilen
  und echter Upgrade-/Hardwareabnahme. Kein automatischer PID-/Firmwareeingriff.
- Alle übrigen O-Einträge bleiben ausdrücklich offen, insbesondere #20
  gesamtes Dateinamenschema und #67 vollständige projektweite Testhygiene.

### Optionaler Vorspann

Der vorhandene Original-Space-Intro wird mitgeliefert und jetzt separat
vorgeführt: `AUDIO-26.35-optional-intro.wav` (4.94 s inkl. Startdialog).
Nicht aus einem Filmsoundtrack. Default bleibt **OFF**, einschalten mit
`SET_SOUND_THEME ENABLE=1` oder System > Audio > Space intro, aus mit ENABLE=0.
Neue Regression prüft Default OFF, Opt-in-Weitergabe für Klinke/HDMI und
fehlenden Hosthelper ohne MCU-Beeperzugriff. Genehmigte .33-Klangfarbe und
.34-Repertoire bleiben unverändert; kein neues Dauer-Idle-Verhalten.

## Verifikation

**Finaler lokaler Stand: 45 Prüfprogramme erfolgreich**, aktuelle CI-Python-
Befehle einmal seriell ausgeführt, plus zusätzliche Release-Gates. Das ist kein
pauschaler Abschluss aller rund 120 historischen Projektsuiten (#67 bleibt offen).

- Makrorender: **2078/2078**.
- Neue Geometriesuite: **10/10**, inkl. aller 75 Pflanzen-/Haltungsvarianten,
  orientierter zweifach belegter Netzkanten, positivem Volumen, exakter
  Stängelschultern, gepackter Platten, unabhängigen Kit-Erstlagenabständen,
  nicht doppelter Dachsteinbahnen, Presetabdeckung und Intro-Opt-in.
- .34-Integrationssuite **13/13**, Audio **6/6**, Golden **23/23**.
- Megatest **224 Läufe / 237 Dateien / 0 Fehler**, Audit **82 Dateien / 0 Fehler**.
- R197 **481 Prüfungen / 0 Fehler**, r288 **6/6**, r289 **12/12**, r286 **16/16**.
- Konfiguration, Menüparität, strikte r165/r265-Dokumentationsprüfungen und
  Release-Regressionssuiten grün; alle weiteren Einzelaufrufe im JSON belegt.
- **28/28 PDF-Builder**, alle 28 Handbücher mit .35 auf Seite 1; zusätzliche
  Beispiel-Montage-PDF im Botanicals-Beispiel (nicht als 29. Handbuch gezählt).

Ein echter Testhygienefehler wurde nicht verschwiegen: der erste R197-Lauf
brach bei der sofort gestarteten R207-Rivalenfixture nach 20 s ab. Die Fixture
wartet nun per begrenztem Pipe-/Selector-Handshake auf das ausgeführte Kind
statt sich auf Popen-Timing zu verlassen. Der echte /proc-Scanner muss dessen
PID finden; der destruktive Sweep wird auf **dieses Testkind** eingegrenzt,
keine fremden Benutzerwatcher töten. Kind wird gewartet und Pipe geschlossen.
Danach R197 komplett erneut: 481/481. Erster Fehler bleibt als `initial_attempt`
im Ergebnis-JSON erhalten. CI führt diese Suite und die neue Geometriesuite nun
aus. Nach der Präzisierung planarer Stängelschultern wurden Geometrie- und
Integrationssuite am finalen Quellstand erneut vollständig grün ausgeführt.

Ergebnisse: `verification-26.35/test-results.json`, `pdf-builders.json`,
`pdf-inspection.json`; weiter unten der konkrete Abschlussstatus.

Die Golden-Aktualisierung ist für diese 23 Range/Process-Fixtures **nur ein
Versionsstempelwechsel**: mit ausschließlich auf .34 zurückgesetztem
POSTPROC_RELEASE sind sämtliche 23 Ausgaben und Summaries bytegleich zur alten
Referenz. Beleg `golden-stamp-proof.txt`. Die Bricks-/Kit-Änderungen sind nicht
Teil dieser Fixtures und haben die neue unabhängige Geometriesuite.

## Sicherung und Auslieferung

Eigene neue ZIP `klipper-e3-r2d2-UPDATE-R2-2026-11-26.35.zip`, alte nummerierte
ZIPs unverändert. ZIP-Inhalt gegen Arbeitsbaum, keine ZIP-Rekursion und
Versions-/Strukturgates vor Veröffentlichung. Der nach dem ZIP-Bau erzeugte
Paketprüfbeleg `verification-26.35-package.json` liegt bewusst außerhalb der ZIP
im Repository, da ein Archiv seinen eigenen SHA256 nicht enthalten kann. Commit/Push auf dem festen
Arbeitsbranch, anschließend neue PR und expliziter Merge nach den Checks.
PR-/Merge-ID und feste Downloadlinks werden im Abschluss im Chat genannt;
kein selbstreferenzieller Commit-Hash im eigenen Paketinhalt.
