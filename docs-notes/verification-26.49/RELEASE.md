# Verifikation 26.49 – Originalliste direkt zu G-Code

Implementierung: `c47b209`; Robustheit/Release-Vorbereitung: `b9a750a`.
Bedienung, Einrichtung und harte Grenzen: `../BRICKS-GCODE-26.49.md`.
Die Nutzerkorrektur ist als direkter, bewusst begrenzter Druckpfad umgesetzt;
U46-01/allgemeine Original-/Botanicals-Abnahme bleiben teilweise/offen.

## Finale Ergebnisse

- Neue Bricks-Suite **21/21 PASS**, aus tatsächlichen G0/G1/E-Bytes: echte
  Quellschnitte, Innenlöcher, Mengen, Farbplatten, E-Volumen, Brimkontakt,
  Erstlagenbremse, Retract bei kurzen Lochquerungen, gerade/verankerte Brücken,
  Parametergrenzen, fehlende horizontale Quellflächen, getrennte fastgleiche
  Schichtraster, FIFO/kein Reboot-Replay, Zweifach-LCD und atomarer Cancel auch
  unmittelbar vor der Veröffentlichung. Tests erzeugen eigene Testgeometrien,
  geben diese nicht als Originalteile aus.
- Dieselben **21/21 unter Shapely 1.8.5.post1**; normaler Finaltest unter
  Shapely 2.x. Fehlende Shapely-Abhängigkeit separat als klare Ablehnung geprüft.
- **25 Programmläufe final Returncode 0**, `test-results.json` und benannte
  Final-Logs. Vorige Textur-/Bricks-/Tools-/Katalogverträge unverändert grün.
- Makro-/Laufzeit-Volltest **2078/2078 PASS**.
- Generator-/Host-/Web-Sweep **481/481 PASS**.
- Vollständige serielle `run_review_checks.sh`-Batterie PASS; enthalten sind
  insbesondere Dokumentation, Templates, Schreibweisen, Menüinventar,
  Paket-Reproduzierbarkeit und Konfigurations-/Crash-Guards.
- Engines bytegleich und gegenüber 26.48 **nur Release-Stempel verändert**.
  R81 vor dem Bump 23/23 alte MD5 + Summaries reproduziert; nach dokumentiertem
  Stamp-Re-Freeze ebenfalls 23/23. Nachweise `golden-before.txt`, `golden-after.txt`.
- Alle **28 PDF-Builder erfolgreich**, alle 28 PDFs lesbar und aktuell gestempelt;
  Bricks-Heft mit direktem Original-G-Code, Menü/Manualindex regeneriert.
  LCD/Web/embedded Export konsistent: **2615 Sektionen**, SHA-Präfix
  `df77ce58ea928af6`. Makroindex jetzt 446 Einträge.
- **48 ältere ZIPs und 11 WAVs unverändert**; keine Quelle/Alt-Ausgabe entfernt.

## Tatsächliches Original, nicht nativer Ersatz

`original-gcode-proof.json`: historischer LDraw-Mirror, gepinnt auf
`1f24cac1821b9a86a5a84cd3a40291aad24679b3`, originales 3001.dat mit
rekursiven Abhängigkeiten und Quell-/Lizenzbelegen. **2 Instanzen, 56 Schichten,
30.730 Extrusionssegmente, 11,2 mm Höhe**, Erstlage höchstens 20 mm/s.
Bekanntes Hohlraumfenster auf beiden Unterseiten ohne Extrusionsquerung;
Dachbrücke 12,3998 mm in der kürzeren Richtung. Quellen, tatsächliche Dateihashes
und Messwerte im Proof. Fremde Originaldateien und erzeugter G-Code bleiben
nur im ignorierten `releases/`, nicht im Produkt-ZIP.

Dies ist keine aktuelle Live-Rebrickable-Abnahme, physische Passungsprüfung,
Druckfreigabe oder vollständige Set-Montage. Kein Drucker wurde angesprochen.

## Entwicklungsfehler nicht verschwiegen

Die ersten Vollprüfungen fanden einen Semikolonfehler in einem LCD-Hinweis,
eine zu breit ersetzte RC-Hilfe, drei noch nicht im erwarteten Menüinventar
registrierte neue Einstellungen und einen Konfigurationsprüfer, der eine
mehrzeilige, mit `[` beginnende Bett-Liste als Sektion las. Die Makroformatierung
wurde geändert, nicht der Prüfer aufgeweicht; RC-Hilfe restauriert,
Semikolon entfernt, exakt drei angeforderte neue Menüpfade registriert.
Auch der eingebettete Web-Export wurde neu erzeugt. Ein Review-Archivtest fiel
während parallel laufender PDF-Neuerzeugung korrekt wegen veränderlicher
Quellbytes durch; nach abgeschlossenen PDF-Builds seriell reproduziert PASS.
Ein früher Schichtraster-Test erwartete für eine minimal höhere Quelle fünf
statt mathematisch korrekter sechs Schichten; für den eigentlichen
Fastgleich-Raster-Regressionsfall wurde eine minimal niedrigere Quelle gewählt.

Frühe Ergebnisse stehen gesondert in `development-results.json` und
`*.development.txt`. Die Final-Logs zeigen die echten Wiederholungsläufe;
keine Fehler als Erfolge umetikettiert. Logtexte nur an Zeilenenden normalisiert.

## Nicht-Behauptungen / weiter offen

Keine allgemeinen Supports, keine Filamentseparation von Dekor/festen
Flächenfarben, keine automatische Orientierung, keine vollständige 3D-Solid-
Zertifizierung zwischen Abtastebenen, keine adaptiven Linienbreiten,
keine physische Haftungs-/Klemm-/Festigkeitsabnahme und kein komplettes
Botanicals-Set. Diese Punkte bleiben Implementierungsaufträge, nicht bloß
Feldtests. Alle übrigen U46-/Analyse-/Register-/Kalibrieraufträge bleiben aktiv.
