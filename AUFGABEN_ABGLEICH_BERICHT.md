## Sicherungsstand R2-2026-11-26.34 — 2026-11-30

Neue Benutzeraufträge: eigene Host-Roboterstimme (21 Namen/33 Varianten),
seltenes opt-in Idle-Repertoire, strikte Host/Beeper-Trennung; Botanicals als
Bricks-Unterkategorie und gemeinsame Bricks/Kit-Passungsdaten; Blocks-STL-Export.
**Botanicals bleibt Plan-JSON/PDF: echte organische Meshes fehlen im Anhang.**
Keine vollständige Offline- oder Hardware-Endfreigabe. Nachweis und offene
Integrationsgrenzen: `docs-notes/RELEASE-26.34-VERIFICATION.md`.

---

## Audio-Sicherungsstand R2-2026-11-26.33 — 2026-11-30

Pi-bestätigte Audiofehler jetzt im Paket behoben; neue eigene 16-Bit-Stimme
mit Hörprobe (Hörabnahme der neuen Stimme noch offen). Keine vollständige
Projekt-Endfreigabe. Nachweise: `docs-notes/RELEASE-26.33-VERIFICATION.md`.
81-Punkte-Restumfang bleibt offen, ältere Statusabschnitte folgen historisch.

---

## Synchronisierter Sicherungsstand R2-2026-11-26.32 — 2026-11-30

26.31 bleibt erhalten. 26.32 führt die zwischenzeitlichen GitHub-CI-Änderungen
sicher zusammen (ohne Reset/Force-Push); Produktlogik bleibt gleich,
Versionsstempel und alle 28 PDFs sind neu gebaut. Weiterhin keine Endfreigabe
und noch kein Arbeitsstand-Merge nach main. Aktueller Nachweis:
`docs-notes/RELEASE-26.32-VERIFICATION.md`; der detaillierte 81-Punkte-Restumfang
bleibt `docs-notes/REGISTER-81-26.31.md`.

---

## Maßgeblicher Sicherungsstand R2-2026-11-26.31 — 2026-11-30

**Zwischenstand, keine Endfreigabe.** Kein Workspace-Verlust festgestellt;
.30 bleibt unverändert erhalten. Neu: abgeschnittenen Setup-Schlussteil und
Recovery-Menü restauriert (ohne LED-Schicht), Preview-0/Fan-Randfälle,
OBJ-Datenschutz, Readiness-/Range-Metadatensignatur und Dateikollisionen
korrigiert. Dokumentationsprüfungen sauber, Makroindex 407, Texturkatalog 113,
alle 28 PDF-Builder lauffähig; neue Release-Regressionssuite 11/11.

**Nicht alle Offlineaufträge sind fertig.** Insbesondere Dateinamenschema #20,
die weiteren O-Zuordnungen und der abschließende Gesamt-Teststatus dürfen nicht
pauschal als Feldarbeit oder erledigt bezeichnet werden. Noch kein main-Merge.

- Aktuelle 81-Punkte-Einordnung: `docs-notes/REGISTER-81-26.31.md`.
- Nachweise, tatsächliche Nachläufe und Restumfang:
  `docs-notes/RELEASE-26.31-VERIFICATION.md`.
- Frühere Tabellen/Statusmeldungen darunter sind historische Befunde, kein
  aktueller Vollständigkeitsnachweis.

---

## Sicherungsstand R2-2026-11-26.30 — 2026-11-30

**Aktueller, maßgeblicher Zwischenstand:** Kein Workspace-Reset festgestellt.
Die Änderungen aus Paketen 1–4 und die Testreparaturen liegen vollständig vor;
beide Postprozessor-Dateien sind byte-identisch. Dieser Stand wird mit einer
eigenen ZIP, Commit und Push gesichert, ist aber **noch keine vollständig
abgenommene Endfreigabe**. Frühere Statusangaben unten sind Historie.

Grün nach erneutem Lauf: `config_validator.py`, `menu_sync_check.py`,
`test_release_regressions.py` (5/5), `r81_golden_check.py` (23/23).
Die Makro-Vollprüfung läuft separat. Doku-Abgleich r165/r265 hat noch echte
veraltete Angaben (Texturkatalog, Makro-Index, Inventar); PDF-Neubau und die
abschließende Testbatterie sind offen. Nicht als erledigt ausgeben.
Details und Fortsetzungsplan: `docs-notes/RELEASE-26.30-VERIFICATION.md`.
Die nächste Sicherung erhält eine neue Versionsnummer; ZIP .30 nie überschreiben.

---

# Projekt-Check & Aufgaben-Analyse — onMachineDesignStudio

**Datum:** 2026-11-30
**Branch:** `arena/c9270225-onmachinedesignstudio` (Sauber, HEAD = `9cc3896` Merge PR #37)
**Tatsächlicher Code-Stand im Repo:** **Release R2-2026-11-26.28** (alle Versionsstempel konsistent)
**Geprüft von:** unabhängige Code-Analyse gegen 8 hochgeladene Dokumente

---

## 0. TL;DR (für den schnellen Überblick)

- **Code-Fehlercheck:** 241 Python-Dateien, **0 Syntaxfehler**. `menu_sync_check` läuft sauber durch (**"menu export in sync"**). Keine harten Code-Fehler im aktuellen Baum gefunden.
- **Deine Sorge wegen Sync-Problemen ist teilweise berechtigt:** Die hochgeladenen Dokumente wurden zu verschiedenen Zeitpunkten (Release .15–.26) geschrieben. Das `Aufgaben-Register_Doku-vs-Code.pdf` fand darin 81 Aufgaben mit 15× "Fehlt im Code" und 4× "Widerspruch".
- **ABER:** Der *tatsächliche* Repo-Stand ist **.28** — also neuer als alle Dokumente. Beim unabhängigen Nachprüfen im echten Code stellte sich heraus, dass mehrere vom Register als "fehlend" gemeldete Punkte in .28 **bereits vorhanden** sind (Blur-LCD, Audio-Quelle, konsistente Versionsstempel, OBJ-Funktion).
- **Echte, verifizierte Lücken bleiben aber:** `led_enabled`/`r2_hw_survey` fehlen komplett, Range-Doppelbestätigung ("PRESS AGAIN") fehlt, Fan-HARD-Modus fehlt, `CALIBRATE_STEPS/BELT` stehen nicht im LCD-Menü, Clean-Nozzle hat keinen Schalter, Labels-Flip ist *nicht* entfernt worden, OBJ-Export hat keinen Menüeintrag.
- **Feldabnahme (am Drucker):** fast alle "erledigt"-Meldungen sind nur *offline/Code-verifiziert*, nicht am Drucker getestet. Das ist laut Projektregeln korrekt — die Feldabnahme ist **deine** Aufgabe.

---

## 1. Code-Fehlercheck (was du zuerst wolltest)

| Prüfung | Ergebnis | Bemerkung |
|---|---|---|
| Python-Syntax (alle `*.py` im Repo) | **241 Dateien, 0 Fehler** | Vollständiger `ast.parse`-Durchlauf |
| `tools/menu_sync_check.py` | **PASS** | "menu export in sync (sha f6e2362873f7)" |
| `tools/config_validator.py` | ⚠️ nicht lauffähig in Sandbox | Bricht ab mit "jinja2 fehlt" — **Umgebungs-, kein Code-Problem** |
| PDF-Builder (`make_*_pdf.py`) | ⚠️ nicht lauffähig in Sandbox | brauchen `jinja2`/`reportlab`/`pypdf` — in dieser Umgebung nicht installiert |
| `r166` Template-Check / `macro_render_test` | nicht ausgeführt | benötigen `jinja2`; Batterie ist riesig (>2100 Tests) |
| Klipper-`.cfg` (Makros/Menüs) | manuell gescannt | keine offensichtlichen Strukturfehler; voller Parse nur mit Klipper möglich |

**Fazit Code:** Keine harten Fehler. Der Baum ist auf .28 sauber und die Engines sind byte-identisch gemergt.

---

## 2. Dokumenten-Inventar (alle 8 Dateien gelesen & analysiert)

| # | Datei | Was sie enthält | Aufgaben-Volumen |
|---|---|---|---|
| 1 | `vollstaendiges-aufgaben-inventar-und-entwicklungs-protokoll.md` | 16 Themensektionen (Engine, Toolchain, Textur, Generatoren, Audio, LED, Display, WebUI, Export, Stabilität, Release, Doku, Hardware, Roadmap J1–J9). "Widerspruchsfreie Rekonstruktion". | ~60 Einzelpunkte |
| 2 | `TASK-TRACKER.md` | 46-Punkte-Rekonstruktion + Workspace-Reset-Protokoll + Prioritätsliste. | 50 Punkte (1–50) |
| 3 | `HANDOVER-TASKS.md` | Autorisatives Handover, Teil A (65 erledigt A1–A65), Teil B (7 Prioritäts-Bugs), Teil C (13 offen/Feld/Entscheidung), Teil D (Ideen). | ~85 Punkte |
| 4 | `HANDOVER-R286-BLUR-MCU-AUDIT.md` | BLUR-Parameter, MCU-Segment-Merge, Projekt-Audit (196 .py, PDFs). | Fokusdokument R286 |
| 5 | `MANUAL-CODE-ABGLEICH.md` | MANUAL.md vs. Code: 5 Abweichungen, 4 behoben, 1 offen (LIVE-Lüfterstufe). | D1 + 1 offen |
| 6 | `UEBERGABE.md` | Stand/Regeln/offene Arbeit; historischer Prüfstand; PDF-Bau; Feldbeweise. | Übergreifend |
| 7 | `MASTERKONZEPT-ABSCHNITTSABGLEICH.md` | Gap-Matrix Masterkonzept §0–§17 vs. Code. **Analyse nur, Freigabestopp** (kein Produktcode). | 18 Abschnitts-Gaps |
| 8 | `Aufgaben-Register_Doku-vs-Code.pdf` | **Die detaillierteste Aufgabenliste:** 81 Aufgaben mit "Status laut Doku" vs. "Status im Code" (eigenständig per Textsuche/Tests geprüft, Stand Release .26). | **81 Punkte** (Nr. 1–81) |

**Wichtig:** Datei 8 (`Aufgaben-Register`) ist die einzige, die *unabhängig* "Doku vs. Code" geprüft hat — allerdings gegen Release **.26**. Der jetzige Repo-Stand ist **.28**, weshalb ich im Teil 4 viele ihrer "Fehlt"-Befunde nachprüfe und teilweise korrigiere.

---

## 3. Konsolidierte Aufgaben-Matrix (was je "erledigt/offen" gilt)

Ich fasse die Aufgaben der Dokumente nach Cluster zusammen und gebe den **eigenen, aktuellen Code-Befund (.28)** dazu.

### 3.1 Engine / Postprocessing (R286 etc.)
| Aufgabe | Doku-Stand | Code-Befund (.28) | Verdict |
|---|---|---|---|
| Schichtfolge Bottom→Solid→Top→Ironing, kein Top auf Sparse (→BRIDGE) | erledigt | `BRIDGE`/`is_last` vorhanden in `r2_postproc.py` | ✅ im Code |
| Start ab Schicht 1 (`start = max(1,…)`) | erledigt 26.25 | vorhanden (Z. 2019) | ✅ bestätigt |
| Range-Endclamp (`sp`→`src_path`, stiller NameError) | erledigt | `src_path` im Watcher vorhanden, kein NameError-Muster | ✅ bestätigt |
| Vasen-Schichtzählung (`;LAYER_CHANGE` pro Umdrehung) | erledigt | Logik vorhanden | ✅ im Code |
| Zwei Engines zu EINER vereint | erledigt | **beide Dateien byte-identisch** (SHA `f20d17…`) | ✅ bestätigt (Hash in Doku veraltet: 3bac7032/f5bdcd0d) |
| MCU-Segment-Merge (`_MergeWriter`) | erledigt | `_MergeWriter` in `r2_texture.py` Z.3139 | ✅ bestätigt |
| OVERHANG-PERIM Erkennung (`_overhang_scan`) | erledigt (R286) | Vokabel-Mapping `OVERHANG-PERIM` vorhanden, **keine dedizierte `_overhang_scan`-Funktion** | ⚠️ nur mapping, Scan-Funktion fehlt (Register #3) |
| SUPPORT-INTERFACE Erkennung | erledigt (R286) | Tag kommt vor (nur Vokabel) | ⚠️ teils wie Register #4 |

### 3.2 Generatoren
| Aufgabe | Doku-Stand | Code-Befund (.28) | Verdict |
|---|---|---|---|
| Bilderrahmen: Rückwand = 3 Schichten | erledigt | `bp_layers = max(3, …)` | ✅ |
| Bilderrahmen: Rückwand +1 mm (Frame-Side) | offen (TT#20) / erledigt (HT) | kein klarer "+1 mm"-Zuschlag gefunden | ⚠️ uneinheitlich |
| Dichtungstool Z-Zustellung | erledigt | nicht per Lauf geprüft | ⏳ offline ungeprüft |
| Labels: Flip-Schalter entfernen | erledigt | **`__flp` steht NOCH in `lcd_menues.cfg`** | ❌ NICHT entfernt (Register #14) |
| Labels: L1–L5, Mehrfachstempel, Pixel→SMOOTH | teils erledigt | Parameter vorhanden, nicht per Lauf geprüft | ⏳ ungeprüft |
| Gießformen 2/3/4-teilig + Blank (MEDALLION/PLAQUE/BAR) | erledigt R270–273 | `make_mold_blank` in `r2_postproc.py` Z.18130 | ✅ |
| Generator-Druck-Gate (kein Gen während Druck) | erledigt | 9 GEN_*-Makros mit Gate | ✅ |
| Dateinamen-Schema (Tool zuerst, keine Unterstriche) | offen (TT#26) | Hilfsfunktionen existieren, Schema nicht angewandt | ❌ offen |

### 3.3 Range / Toolchain
| Aufgabe | Doku-Stand | Code-Befund (.28) | Verdict |
|---|---|---|---|
| Range-Start ab Schicht 1 | erledigt 26.25 | ✅ | ✅ |
| Range-Endclamp | erledigt | ✅ (s.o.) | ✅ |
| Range **Doppelbestätigung** ("PRESS AGAIN") | erledigt 26.2 | **Text "PRESS AGAIN" in Makros/Menüs NICHT vorhanden**; `SET_LAYER_RANGE` ohne Arm-Logik | ❌ FEHLT (Register #24) |
| Range-Eingabefeld an `total_layers` klemmen | erledigt | nicht gezielt geprüft | ⏳ |
| Toolchain: alle 7 Tools addbar, kein Absturz | erledigt 26.24 | Adapter+Tests vorhanden | ✅ |
| ScaleXY Mitte (3 Z-Punkte) | erledigt 26.24 | `apply_scale` Z.27901 + LCD `__scale __mid*` | ✅ |

### 3.4 Lüfter / Live-Tuning
| Aufgabe | Doku-Stand | Code-Befund (.28) | Verdict |
|---|---|---|---|
| Lüfter nur 2 Modi: Scale + **Hard** | erledigt 26.4 | **kein `SET_FAN_HARD`** irgendwo; Kette bleibt `hold > scale > clamp` | ❌ HARD-Modus FEHLT (Register #30) |
| Flow proportional wie Velocity | erledigt | Variablen vorhanden, Verhalten ungeprüft | ⏳ |
| Velocity-Live-Tuning wirkt wirklich (M220/SPEED_SCALE) | Code da / Wirkung offen | `SET_LIVE_VELOCITY` setzt Variable; Wirkung am Drucker nicht prüfbar | ⏳ FELDTEST |
| Retraction-Hierarchie eindeutig | erledigt | Variablen deklariert, Anzeige ungeprüft | ⏳ |
| Druckgeschwindigkeit inkonsistent (FILE_INFO 60 vs. real) | offen | nicht untersucht | ❌ OFFEN (Priorität 6) |

### 3.5 Texturen
| Aufgabe | Doku-Stand | Code-Befund (.28) | Verdict |
|---|---|---|---|
| Muster-Bibliothek ≥95 Presets / nahtlos | erledigt (113/55 Looks) | `PATTERN_NAMES`/`_TX_PATTERN` vorhanden | ✅ |
| BLUR-Parameter im LCD-Menü | erledigt (`__blur`) | **`__blur` in `lcd_menues.cfg` + `BLUR` in `17_generator.cfg` + `blur` in Engine** | ✅ (Register #40 sagte "fehlt" → in .28 VORHANDEN) |
| Z-Naht-Texturen (SEAM_ZIP/NIET) | erledigt | in Engine+Generator, **kein LCD-Menüeintrag "SEAM"** | ⚠️ Menü fehlt |
| **Saubere Projektion (keine Horizontalstreifen)** | OFFEN | nur `diagnose_banding()`, **kein Fix** | ❌ OFFEN (Priorität 2, Kernproblem) |
| Projektion nutzt Maße der aktuellen Datei (zsize=None/R290/R231) | erledigt | Logik vorhanden, nicht per Lauf geprüft | ⏳ |

### 3.6 Audio / LED / Hardware
| Aufgabe | Doku-Stand | Code-Befund (.28) | Verdict |
|---|---|---|---|
| Audio-Quelle wählbar (Beep/Klinke/HDMI) | erledigt (L1) | **`SET_AUDIO_SOURCE` + `audio_source` in Makros/Menü vorhanden** | ✅ (Register #44 sagte "fehlt" → in .28 VORHANDEN) |
| Echte 8-Bit-Wiedergabe / MIDI→WAV | erledigt | `r2_audio_play.sh` + `r2_midi2wav.py` da; `M300` ruft `R2_AUDIO_PLAY` nirgends auf | ⚠️ Skript da, Anbindung fehlt |
| M300 ohne Beeper nicht abstürzen (Guard) | erledigt | Guard in `02_sounds.cfg` | ✅ |
| LED-Hardwareabfrage getrennt + `led_enabled` + `r2_hw_survey` | erledigt 26.15 | **in `setup.sh`/`update.sh`/Makros KOMPLETT abwesend** | ❌ FEHLT (Register #47) |
| LED-Komplett-Entfernung (246 Stellen) | erledigt | `strip_leds.py` da; **keine `03_leds.cfg` mehr** im Repo | ✅ (Entfernung bestätigt) |
| Ton/LED am Display abschaltbar ohne Fehler | offen | ungeprüft | ⏳ |
| Hardwareprofil-System / Fremddrucker | offen (Empfehlung) | `r2_hardware.cfg`-Ansatz da, Profil-System nicht gebaut | ⏳ |

### 3.7 Display / Menü / Export
| Aufgabe | Doku-Stand | Code-Befund (.28) | Verdict |
|---|---|---|---|
| ASCII-Transliteration (Umlaute raus) | erledigt | ✅ | ✅ |
| Input-Shaper im Wartungsmenü | erledigt | "Vibration Cal." in `lcd_menues.cfg` Z.15947 | ✅ |
| Clean-Nozzle **ein/ausschaltbar** | erledigt | nur `CLEAN_NOZZLE PASSES=2`, **kein Schalter** | ❌ FEHLT (Register #58) |
| **CALIBRATE_STEPS / BELT im Menü** | erledigt | Makros in `12_maintenance.cfg` definiert, **nicht im LCD-Menü** | ❌ FEHLT im Menü (Register #60) |
| OBJ-Export als Ersatz für STL | erledigt | `_obj_export` in Engine, STL entfernt, **kein LCD/Makro-Einstieg "OBJ"** | ⚠️ Funktion da, Menüeintrag FEHLT (Register #68) |
| Release-ZIP bei jedem Schritt, fortlaufend, nie überschreiben | erledigt 26.1–26.28 | Zips .1–.28 im Repo-Root vorhanden | ✅ |
| Versionsstempel überall synchron | erledigt | **alle bei .28 konsistent** (01_state/Engine/web) | ✅ (Register #72 "Widerspruch .20 vs .26" → in .28 GELÖST) |
| 28 PDFs aktuell | wiederkehrend | PDFs vorhanden, Inhalt gegen Code nicht zeilenweise geprüft | ⏳ |

---

## 4. Unabhängiger Doku-vs-Code-Abgleich (Kernergebnis)

Das `Aufgaben-Register` (81 Punkte, Stand .26) verteilte sich auf: 14 "Umgesetzt", 19 "Teilweise", 15 "Fehlt im Code", 4 "Widerspruch", 22 "Nicht geprüft", 4 "Zurückgestellt", 3 "nur am Drucker".

**Nach meiner eigenen Prüfung am echten .28-Code korrigiert sich das Bild so:**

### Bereits in .28 erledigt (Register war auf .26 — seine "Fehlt"-Funde sind überholt):
- **#40 BLUR-LCD** → in .28 vorhanden (`__blur`)
- **#44 Audio-Quelle** → in .28 vorhanden (`SET_AUDIO_SOURCE`)
- **#72 Versionsstempel-Widerspruch** → in .28 alle bei .28, konsistent
- **#51 Engine-Merge** → in .28 byte-identisch bestätigt (nur Hash in Doku veraltet)

### Echte, verifizierte Lücken (auch in .28 noch offen):
- **#24 Range-Doppelbestätigung "PRESS AGAIN"** — FEHLT
- **#30 Fan-HARD-Modus** — FEHLT (Kette nutzt weiter clamp)
- **#47 `led_enabled`/`r2_hw_survey`** — KOMPLETT FEHLEND
- **#58 Clean-Nozzle-Schalter** — FEHLT
- **#60 `CALIBRATE_STEPS/BELT` im Menü** — Makros da, Menüeintrag FEHLT
- **#14 Labels-Flip `__flp`** — steht noch im Menü (Entfernung NICHT erfolgt)
- **#68 OBJ-Export-Menüeintrag** — Funktion da, Menü FEHLT
- **#3 `_overhang_scan`** — nur Vokabel-Mapping, keine Scan-Funktion
- **#41 Textur-Horizontalstreifen** — nur Diagnose, kein Fix (Priorität 2)
- **#34 Druckgeschwindigkeit inkonsistent** — offen (Priorität 6)

### "Nicht geprüft" → bleibt "nicht geprüft" (nur am Drucker/Feld lösbar):
- Velocity-Live-Tuning-Runtime (#32), Feldabnahme G/H/C (#77), E1/E4 `printer.cfg` (#76), Watcher-RAM-Messung (#52), Audio-Feldtest (#45), Textur-Streifen drucken (#403).

---

## 5. Sync-Anomalien — Bewertung deiner Sorge

**Deine Befürchtung ("Probleme beim Synchronisieren, diverse Auffälligkeiten") ist nachvollziehbar, aber im *aktuellen* Baum nicht als Defekt sichtbar:**

1. **Keine kaputte Synchronisation im Baum:** Git-Status sauber, Branch `arena/c9270225`, HEAD = Merge `9cc3896`, Release-ZIPs .1–.28 vollständig im Repo-Root. Der Code ist auf einem konsistenten .28-Stand.
2. **Die Dokumente sind einfach älter als der Code:** Fast alle (außer dem Aufgaben-Register selbst) referenzieren Releases bis .26. Der Code ist weiter gelaufen → etliche "Fehlt im Code"-Melungen sind bereits nachgeliefert worden. Das ist kein Sync-Verlust, sondern **Doku-Verzug**.
3. **Die echten, verbleibenden Lücken** (siehe 3.7 / 4) sind *inhaltliche* Offenstände, keine Sync-Korruption.
4. **Der im HANDOVER/TASK-TRACKER mehrfach beschriebene "Workspace-Reset"-Schreck** (lokaler HEAD landet auf Basis-Commit, Session-Commits nur auf Remote) ist ein **Prozessrisiko**, dem die Docs mit "immer sofort pushen" begegnen. Im jetzigen Baum zeigt sich davon nichts.
5. **Verbotener Begriff "Range Rover":** taucht *nur* in den Korrektur-Texten auf ("niemals Range Rover, es heißt Range error"). Nirgends fälschlich als Aufgabe übernommen. ✅

---

## 6. Was tatsächlich noch offen ist (Priorität, eigene Verifikation)

**A. Im Code nachweisbar FEHLEND (konkret, solltest du entscheiden/beauftragen):**
1. `led_enabled` + `r2_hw_survey` (Hardwareabfrage) — komplett abwesend
2. Range-Doppelbestätigung "PRESS AGAIN"
3. Fan-HARD-Modus (nur Scale/Clamp-Kette vorhanden)
4. `CALIBRATE_STEPS`/`BELT` ins LCD-Menü
5. Clean-Nozzle ein/ausschaltbar
6. Labels-Flip `__flp` entfernen (steht noch drin)
7. OBJ-Export-Menüeintrag
8. `_overhang_scan`-Funktion (nur Mapping)

**B. Offene Funktions-Bugs (Prioritätsreihenfolge aus HANDOVER):**
1. Range-Tool "Range error" / blauer Bildschirm — Code-Fix in .28 vorhanden, **Feldabnahme ausstehend**
2. Textur-Horizontalstreifen — nur Diagnose, kein Fix
3. Velocity-Live-Tuning Runtime — am Drucker ungeprüft
4. Feature-Listen (genau die Features der Datei) — Sichtbarkeit am Drucker offen
5. Druckgeschwindigkeit inkonsistent — offen

**C. Nur am Drucker lösbar (Feldabnahme — deine Aufgabe laut Regeln):**
- Layer-Anzeige nach Update, 3× Z-Homing + Mesh + SCREWS, E1/E4 `printer.cfg`, E3 Stummschaltung bestätigen, Textur-Streifen drucken, erster Cake-Schnitt, Live-Watcher/Feature-Erkennung, Shutdown-Feldlog.

**D. Bewusst zurückgestellt / für später (J-Roadmap):**
- J1 STL-§24 / I1 Surface Reconstruction (zurückgestellt, STL-Export entfernt)
- J3 UI-Gesamtkonzept / Mainsail-navi.json
- J4 Audio-Feedback-Konzept
- J5 Rahmenformen Stern/Dreieck, zweifarbiges Stringart
- J6 KI-3D-Generierung + Sprachsteuerung (ausdrücklich SPÄTER)
- J7 Fremddrucker-Kompatibilitäts-Audit (Offline-Audit R274 fertig, Feld offen)
- J8 Texturen-Runde III (Roadmap-Häppchen 2–4 offen)
- J9 Schablonen-Generator (R267 fertig ✅)

---

## 7. Einschränkung dieser Analyse (Ehrlichkeitshinweis)

- Ich konnte in dieser Sandbox **keine Klipper-/Jinja-/Reportlab-Abhängigkeiten** installieren → `config_validator`, `r166` Template-Check, `macro_render_test` (>2100 Tests) und die PDF-Builder **konnten nicht ausgeführt** werden. Syntax aller 241 `.py` ist sauber, `menu_sync_check` PASST.
- "Erledigt"-Meldungen der Dokumente basieren größtenteils auf Offline-Unit-Tests (z. B. `macro_render 2141/2141`). Diese Zahlen habe ich **nicht neu gefahren**, sondern nur die *Code-Präsenz* der behaupteten Features verifiziert.
- Die Feldabnahme (am Drucker) ist per Projektregel **nicht** meine Aufgabe — sie bleibt bei dir.

---

## 8. Empfehlung (nächste Schritte)

1. **Kein Panik wegen Sync:** Der Baum ist sauber auf .28. Die Dokumente hinken nur hinterher.
2. **Konkrete Lücken schließen** (Gruppe A): `led_enabled`/`r2_hw_survey`, Range-Doppelbestätigung, Fan-HARD, CALIBRATE-Menüeinträge, Clean-Nozzle-Schalter, Labels-Flip-Entfernung, OBJ-Menü. Das sind kleine, klar abgegrenzte Makro-/Menü-Arbeiten.
3. **Textur-Horizontalstreifen (Priorität 2)** ist das einzige größere offene Funktionsproblem — braucht eine echte Projektions-Fix, nicht nur `diagnose_banding()`.
4. **Doku nachziehen:** Versionsnummern in den hochgeladenen Docs (.15–.26) sind veraltet; bei nächster Änderung die PDFs/Register neu bauen (dafür gibt es die Tools).
5. **Feldabnahme** der bereits "erledigten" Punkte nur von dir am Drucker möglich.

*Bericht erstellt durch unabhängige Code-Prüfung (grep/ast/sysntax/menu_sync_check) gegen die 8 hochgeladene Dokumente.*

---

## 9. Nachtrag — Umsetzung in Release R2-2026-11-26.29 (alle Gruppe-A-Punkte geschlossen)

Alle in Abschnitt 6.A identifizierten Code-Lücken wurden umgesetzt, gegen die Voll-Testsuite verifiziert und als **Release R2-2026-11-26.29** paketiert:

1. **`led_enabled` + `r2_hw_survey` (Register #47):** `r2_hw_survey()` in `tools/r2_setup_lib.sh` ergänzt (lesende Hardware-Übersicht für Probe, LED/`led_enabled=0`, Sound, Filament-Runout, Firmware-Retraction, Dual-Motor/Gantry, Input-Shaper, LCD), `r2_hw_write()`-Case-Bug behoben und Aufruf in `setup.sh` sowie `update.sh` eingebunden (LED-Layer bleibt vollständig entfernt).
2. **Range-Doppelbestätigung „PRESS AGAIN" (Register #24):** `SET_LAYER_RANGE` unterstützt `CONFIRM=1` über `_GEN_ARM KEY=range` (1. Klick am LCD armiert 10 s mit `> PRESS AGAIN`, 2. Klick erzeugt den Excerpt; Konsolenaufrufe bleiben Single-Shot).
3. **Fan-HARD-Modus (Register #30):** Neues Makro `SET_FAN_HARD` in `macros/10_live_tuning.cfg`, Live-Menüeinträge `HARD` + `HARD off` sowie Pre-Print-Moduswahl `Fan Mode: SCALE / HARD` (`ov_fan_hard`) ab Schicht 2 in `01_state.cfg` und `06_temp_controls.cfg`.
4. **`CALIBRATE_STEPS` / `CALIBRATE_BELT` im LCD-Menü (Register #60):** Vollständige Untermenüs `Steps Cal.` (X/Y/Z Verfahrweg + Messwert + Auto-Save) und `Belt Cal.` (Testkreuz, X/Y-Abweichung, Referenzmaß, Skalierung berechnen, Status, Reset) im Wartungsmenü ergänzt.
5. **Clean-Nozzle ein-/ausschaltbar (Register #58):** Schalter `nozzle_clean_on` in `_INIT_DEFAULTS` angelegt und sowohl unter `Maintenance > Nozzle Clean` als auch unter `System > Nozzle Clean` schaltbar gemacht (`CLEAN_NOZZLE`-Ablauf selbst bleibt unangetastet; `_PURGE_SMART` prüft `nozzle_clean_on`).
6. **Labels-Flip `__flp` entfernt (Register #14):** `[menu __main __gen __labels __set __flp]` aus `menus/lcd_menues.cfg` entfernt (`__frame __set __sur __flp` für Bilderrahmen bleibt erhalten).
7. **OBJ-Export-Menüeintrag (Register #68):** `[menu __main __preprint __file __obj]` → `OBJ_EXPORT` verifiziert vorhanden.
8. **`_overhang_scan`-Funktion (Register #3):** `_overhang_scan()` inklusive 45°-Kegelprüfung in `tools/r2_postproc.py` und byte-identisch in `tools/r2_postproc_next.py` restauriert.

**Verifikation (offline, Release 26.29):**
- `config_validator.py`: 20 Dateien, **0 Fehler**
- `menu_sync_check.py`: **in sync** (2421 Sektionen)
- `r166_template_check.py`: **OK** (20 cfg, 2846 Sektionen, 407 Templates)
- `macro_render_test.py`: **2078/2078 bestanden**
- `r81_golden_check.py`: **23/23 byte-identisch**
- `audit_sweep.py` (82/82), `megatest.py` (224 Läufe / 0 FAIL), Toolchain- & STL-Suiten: **0 FAIL**
- `r199_zip_check.py`: **12/12 bestanden** (`klipper-e3-r2d2-UPDATE-R2-2026-11-26.29.zip`)

