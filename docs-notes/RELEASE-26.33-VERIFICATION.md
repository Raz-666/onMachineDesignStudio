# R2-2026-11-26.33 — Audio-Hotfix und neue Roboterstimme

Datum: 2026-11-30. Sicherungsstand, keine vollständige Projekt-Endfreigabe.

## Livebefund vom Pi

Der Benutzer hat beide bisherigen Reparaturen erfolgreich getestet: direkter
Klipper-Aufruf und normale Soundfunktion hörbar. Das gilt für die reparierte
alte Stimme, **nicht** als Hörabnahme der hier neu synthetisierten Stimme.

- Die installierte `~/klipper/klippy/extras/gcode_shell_command.py` war eine
  gespeicherte HTML-Webseite (537034 Bytes, `<!DOCTYPE html>` in Zeile 9).
  Diese liegt außerhalb unseres Pakets; nur ein ZIP-Update repariert sie nicht.
  Der Benutzer erhielt einen separat syntaxgeprüften KIAUH-Raw-Download mit
  Sicherung der alten Datei. Keine Konfigurationsblöcke mussten entfernt werden.
- Klipper führt Settings-Abschnittsnamen kleingeschrieben. Die Prüfungen für
  `r2_audio_play` und `r2_persist` sind nun entsprechend korrigiert. Abschnitts-
  und CMD-Namen selbst bleiben unverändert.
- KIAUH zerlegt PARAMS mit shlex in argv. Das Skript las nur `$1`; nun liest
  es `$*`, unterstützt also sowohl ein quotiertes Gesamtargument als auch
  einzelne Argumente. Das ist der auf dem Pi bestätigte Wiedergabe-Hotfix.

## Neue Stimme (Hörabnahme offen)

- Eigene Synthese, keine Filmaufnahme und keine Zusage einer identischen
  Filmstimme: 16-Bit signed PCM / mono / 22050 Hz statt harter 8-Bit-Rechtecke.
- Weiche Attack-/Release-Hüllkurven, kontinuierliche Tonhöhenbögen, Vibrato,
  dezente Frequenzmodulation und abgerundete Obertöne; begrenzter Pegel.
- Bestehende Melodien und Pausen bleiben erhalten. Host spielt eine komplette
  Phrase in einer WAV statt einen Playerprozess je Ton. MCU-Beeper unverändert.
- Kurze Hörprobe: `AUDIO-26.33-preview.wav` (Frage, Freude, Traurigkeit).
- Klinke-/HDMI-Auswahl bleibt aus Kompatibilitätsgründen erhalten. Es wird
  nicht stillschweigend auf einen anderen physikalischen Ausgang gewechselt.
- Private temporäre WAV pro Aufruf verhindert Dateikollisionen. Aufräumen bei
  Ende, Wiedergabefehler nicht mehr als Erfolg ausgegeben. KIAUH selbst wertet
  nicht jeden Kindprozess-Exit als Konsolenfehler; bei `verbose: False` bleiben
  Ausgaben gegebenenfalls unsichtbar. Daher keine Zusage lückenloser UI-Diagnose.
- Wiedergabe bleibt synchron. Bestehende Ruhe-beim-Druck-Regeln unverändert.
  Grenzen pro Synthese: 0..8000 Hz, 0..5000 ms je Segment, maximal 8 s pro Phrase.

## Diagnose/Setup

`diag_shell_command.py` prüft jetzt ausschließlich lesend die Modulsyntax,
meldet HTML ausdrücklich und endet bei Modulfehlern mit Exit 1. Shell-Kommandos
werden nicht länger fälschlich als Python kompiliert. Eine erfolgreiche Syntax-
prüfung ist keine Runtime- oder Audioabnahme. Der historische destruktive
`fix_gcode_shell_command.py` wurde NICHT auf dem Pi ausgeführt und wird für den
HTML-Fall nicht empfohlen. Setup aktiviert unsere Shell-Abschnitte nur, wenn
die vorhandene Erweiterung syntaktisch gültiges Python ist (keine volle
Klipper-Kompatibilitätsprüfung, kein automatischer Modulersatz).

## Verifikation

- Neue hermetische Audioregression: 6/6. Prüft PCM/Pegel/Stille, Grenzen,
  KIAUH-argv und quotierte Argumente, Fehlerrückgabe, HTML-Diagnose ohne
  Dateiveränderung, kleingeschriebene Statuskeys, Host-Phrase/Beeper-Renderpfad.
- Audio-Audit r286: 10/10; Audioquellen-Audit erfolgreich.
- Release-Regressionssuiten: 5/5 und 11/11.
- Vollständiger Makrotest: 2078/2078, Exit 0.
- Goldenprüfung nach bewusster Release-Umstempelung: 23/23.
- Konfigurationsvalidator: 317 STATE-Variablen, keine Fehler; Menüs synchron.
- r165 Dokumentationsprüfung sauber; r265 streng ohne Abweichung.
- Alle 28 PDF-Builder erfolgreich; MANUAL nach Textkorrektur erneut gebaut.
  Alle 28 PDF-Erstseiten tragen .33; finale SHA256/Seitenbelege gespeichert.
- Beide Engines byte-identisch. ZIP-Gates beim Bau separat ausgeführt.

Die komplette Generator-/Megatest-Batterie wurde für diesen Audioeingriff
nicht erneut ausgeführt. Keine erfundene vollständige Offline-Abnahme.

## Sichere Synchronisierung

Die wiederhergestellte Arbeitskopie stand anfangs noch auf 9cc3896 mit lokalen
Zwischenstandsänderungen. Vor dem Fast-forward wurde der gesamte Zustand per
Git-Stash einschließlich ungetrackter Dateien gesichert. Ein zusätzlicher
komprimierter binärer Git-Patch der getrackten lokalen Änderungen liegt unter
`recovery-26.33/workspace-before-sync.patch.gz` (Basis 9cc3896). Nicht blind auf
den aktuellen Stand anwenden! Ungetrackte .29/.30-ZIPs und .30-Dokumente sind
bereits in der nachgeladenen Historie erhalten. Anschließend ausschließlich
Fast-forward auf Remote 73083fb; kein Reset, Force-Push oder Branchwechsel.
Remote-CI-Änderungen bleiben erhalten. Alte ZIPs .30/.31/.32 bleiben unverändert.

Offene Gesamtaufgaben (u.a. Dateinamenschema und zwei Presets je Muster) bleiben
im 81-Punkte-Register offen. Kein Merge nach main und keine Hardware-Endabnahme.
