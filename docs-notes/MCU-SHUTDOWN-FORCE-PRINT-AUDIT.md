# MCU-Shutdown bei Start ("force and print") – Code-Audit, kein Ursachennachweis

Stand: 2026-12-12 · Basis: `8631020` + A38-07 · **Keine Logs vorhanden.**
Dieses Dokument beschreibt ausschliesslich, was die Startpfade im Code tun
und welche Lastspitzen dort prinzipiell möglich wären. Es stellt **keine**
Ursache für den MCU-Shutdown fest, macht **keine** Hardwareaussage und
empfiehlt **nicht**, den Auslöser erneut zu testen.

## Was „force and print" im Code sein kann (unklar – ohne Logs nicht entscheidbar)

1. **`SYNC_GANTRY ... FORCE=1`** (macros/11_gantry_sync.cfg:24, aufgerufen aus
   08_print_start_stop.cfg:1146/1761/1822, nur bei Option `gantry_sync_print`):
   `FORCE=1` umgeht nur die Idle-Bremse (Startzustand `starting` erlaubt). Der
   Ablauf: G28 falls nötig → `G1 Z(zmax-5)` → `SET_TMC_CURRENT` auf
   Niedrigstrom (Default 0.35 A) → `SET_KINEMATIC_POSITION` → erzwungener
   Anschlag-Bump (Schrittmotoren springen absichtlich über) → G28 Z.
2. **Erzwungener Start** – `PRINT AS SLICED` bei unbekannter/alter Datei
   (07_start_confirm.cfg: `M24` + `_START_NET_PROBE`-Übernahme,
   `_LEGACY_PREP`/`_LEGACY_HOME` mit Heizen+Homing+Purge im Block).
3. **Direktstart ohne Dialog** – `start_confirm=0` → `M24` leitet an
   `M9924` (nativ) weiter, ohne Intercept/Homing-Vorplan.
4. Der Dialog selbst ist befehlsarm (M25-Halt, Peek, Preheat 182/60 C).

## Lastspitzen-Kandidaten (Rangfolge = Plausibilität im Code, NICHT bewiesen)

| # | Kandidat | Warum möglich | Was fehlt für einen Beleg |
|---|---|---|---|
| 1 | Gantry-Bump + Stromumstellung + G28 Z direkt vor/im Heizramp-Up | `SET_TMC_CURRENT`-Transienten + absichtlich überspringende Motoren + Heizer-Last auf derselben Versorgung | MCU-`STATS`-Zeilen (VCC/Current), PSU-Daten, exakte Nutzerabfolge |
| 2 | Heizer-Vollast (M190/M109) + Homing + Purge gleichzeitig | Inrush beim Start; Legacy-Übernahme bündelt alles | Spannungs-/Temperaturverlauf, klippy-Log |
| 3 | Unbekannte-Datei-Übernahme (`_START_NET_PROBE`) neben eigenem Datei-Start | parallele Befehlsströme (Datei + Makro) | Datei-Identifier, Zeitstempel im Log |
| 4 | Held-File-Wechsel-Churn (Reset+Reload während Preheat) | Leser-/Writer-Wechsel im Startfenster | genaue Menüfolge |

Der untersuchte Dialog erzeugt nur einen dünnen Befehlsstrom und die Queue
besitzt Nonce-Deduplizierung. Beim offline untersuchten Scale-Writer wurde keine
Inhaltsverdopplung beobachtet. Diese Codebefunde schließen weder andere
Befehlsfolgen noch Wiederholungen oder Ursachen des konkreten Feldvorfalls aus.

## Für später – Diagnose-Capture, sobald möglich (nicht jetzt erzwingen)

- `klippy.log` + `moonraker.log` des Vorfalls (inkl. der letzten `STATS`-Zeilen
  des MCU: VCC, Current, awake_ticks, print_time).
- Exakte LCD-/Konsolenabfolge (welche(n) Knopf(e), welcher Dateiname/Typ).
- `gantry_sync_print`-Option an/aus, `start_confirm`-Wert, Netzteilzustand.
- Kein Nachbau des Auslösers als „Test" – erst mit Capture-Möglichkeit planen.

## Offene Grenzen (unverändert)

Kein Incident-Log, keine Stichproben, keine Firmware-/Hardwareabnahme.
Keine dieser Zeilen ist ein Ursachenbeleg.
