# Verifikation 26.51 – Bettstützen im direkten Original-G-Code

Implementierung: `b957f34`. Bedienung/Grenzen:
`../BRICKS-BETTSTUETZEN-26.51.md`. U46-01 bleibt **teilweise/offen**;
allgemeine Supports, Dekor-Filamentseparation und vollständige Original-/
Botanicals-Sätze sind nicht fertig. Keine Hardwareabnahme behauptet.

## Offline-Nachweise

- Neue Bettstützen-Suite **13/13 PASS**, sowohl mit Shapely 2.x als auch
  **1.8.5.post1**. Ausgegebene G0/G1/E-Bytes statt nur Masken/Metadaten:
  Stützen ab Bett, nominaler Seitenabstand, exakt eine freie tatsächliche
  Schichthöhe, Mengen, Fußbrim, Erstlage und SUPPORT-/Brückentempo.
- Ursprüngliche Quellkonturen bleiben unverändert; keine frei erfundene
  Auflage. Leere tatsächliche Extrusions-Fußabdrücke werden abgewiesen.
  Auf dem Quellteil startende Säulen, fehlende Trennschicht, Flächen-/Update-/
  Bahnbudget, kleine Details, offene Quellflächen und nicht unterstütztes
  Material blockieren. Abbruch ohne teilweise veröffentlichte Dateien.
- Modus an FIFO-Snapshot und LCD-Zweifachbestätigung gebunden; Parameteredit
  startet nichts, Moduswechsel braucht neue Bestätigung. Service wählt und
  startet keinen Druck. AUTO bevorzugt geeignete Lagen ohne Stützen.
- Vorherige Lage-Suite **14/14**, ursprünglicher direkter Bricks-Pfad **21/21**
  weiterhin grün. OFF-G-Code bei identischem Stempel bytegleich zum .50-
  Adapter für generierten Testkörper und echtes Original 3001, je zwei
  Instanzen: `off-byte-compatibility.json`. Keine Quell-ID auf Testform gemappt.
- Finale serielle Gesamtläufe: `test-results.json`, alle Returncodes 0.
  Makro-/Laufzeitvollprüfung **2078/2078**, Generator-/Host-/Web-Sweep
  **481/481**, vollständige `run_review_checks.sh`-Batterie PASS.
- **28/28 PDF-Builder** erfolgreich, alle 28 PDFs lesbar/aktuell gestempelt;
  Bricks-Heft mit Bettstützenbedienung. LCD/Web/embedded Export konsistent:
  **2617 Sektionen**, SHA-Präfix `cf33e11f32c57d47`, Makroindex 446 Einträge.
- Engines weiterhin bytegleich und gegen .50 nur Stempel verändert;
  R81 **23/23 vor und nach** Stamp-Re-Freeze unverändert, siehe
  `golden-before.txt` und `golden-after.txt`. Keine Legacy-Bewegungsänderung.
- **50 ältere ZIPs und 11 WAVs unverändert**, keine Altdatei gelöscht.

## Tatsächlicher Originalteil-Nachweis

`original-support-proof.json`: Original **3001.dat (Brick 2 x 4)**, historischer
Mirror `gkjohnson/ldraw-parts-library`, Commit
`1f24cac1821b9a86a5a84cd3a40291aad24679b3`. Zehn rekursive Quellen mit
Hashes, tatsächlichen Mirror-URLs und Original-Urheber-/Lizenzhinweisen.

Explizite Lage **Z_NEG**, PLA, 0,4-mm-Düse/0,2-mm-Schichten, zwei Exemplare.
Ohne Stützen verweigert; mit BED tatsächlicher G-Code mit **56 Schichten**.
Je Instanz **14.392 SUPPORT-Extrusionssegmente**, sieben Stützschichten von
0,2 bis **1,4 mm**. Erste abgestützte Quellschicht extrudiert bei **1,8 mm**;
ihre nominale Unterseite liegt bei 1,6 mm: **0,2 mm freie Trennschicht**.

Unabhängiges Byteorakel transformiert beide Instanzen zurück und prüft
nominale Bead-Fußabdrücke gegen die exakten sechzehneckigen Originalnoppen
(Radius 6 LDU, Quellzentren). Keine Planner-Stützmaske/section-Funktion als
Kollisionsorakel verwendet. Je Instanz null Noppenkollisionen, kleinster
Abstand rund **0,43138 mm** nach 0,001-mm-G-Code-Rundung (nominal 0,432 mm),
Stützen innerhalb Quell-XY-Box, SUPPORT/Erstlage höchstens 20 mm/s.
Original-DAT und erzeugte Druckdateien bleiben unter ignoriertem `releases/`.

Keine aktuelle Live-Rebrickable-/offizielle Bibliotheksabnahme. Andere
geprüfte Quellen (u.a. 3068b ORIGINAL, 3665, 3039, 3040b, 2450) bleiben in
unpassenden Lagen wegen Quellkonturen/Kappen oder fehlendem Stützkorridor
verweigert. Keine Schutzprüfung für einen schönen Erfolgsbeleg entfernt.

## Weiter offen

Reale Haftung/Ablösbarkeit/Klemmmaß, Tragfähigkeit, alle Kontaktinseln,
allgemeine Supports/Modell-auf-Modell, Dekor-/TEXMAP-Separation, Botanicals-
Komplettsätze, kontinuierliche 3D-Solid-/Kollisionszertifizierung zwischen
Abtastebenen. Dichtes experimentelles PLA-Profil bleibt ausdrücklich opt-in;
OFF ist Standard. Andere U46-/REGISTER-/Analyse-/SD-Kalibrieraufträge aktiv.
Kein Drucker angesprochen und keine Druckerkonfiguration verändert.
