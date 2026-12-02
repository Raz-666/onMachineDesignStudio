# Verifikation 26.50 – Drucklage im direkten Original-G-Code-Pfad

Implementierung: `cd1080e`. Bedienung und harte Grenzen:
`../BRICKS-DRUCKLAGE-26.50.md`. U46-01 bleibt teilweise/offen;
keine Support-/Dekorfarbseparations- oder Komplettsatz-Fertigstellung behauptet.

## Finale Offline-Ergebnisse

- Neue Lage-Suite **14/14 PASS**, zusätzlich unter **Shapely 1.8.5.post1**.
  Normale Abschlussprüfung unter Shapely 2.x. Echte G0/G1/E-Bytes statt bloßer
  Header: reine Drehungen/Determinante +1, Originalkoordinaten unverändert,
  Quell-zu-Bett-Matrizen inklusive XY-Plattendrehung, umgedrehte Innenhohlräume
  in beiden Mengeninstanzen, keine automatische Auswahl/Heizung/Starts.
- Bett-/Z-/Brimprüfung vor Lageauswahl, keine heimliche Alternative bei
  ausdrücklicher Lage, Material-/Bahngrenzen, stabile Auswahl, begrenztes
  Suchbudget mit kenntlich unvollständiger Suche, STOP statt Weiterprobieren,
  klare fehlende Geometrieabhängigkeit und LCD-Zweifachbindung an Lage geprüft.
- Vorige direkte Bricks-Suite **21/21 PASS**; alle Katalog-/Textur-/Tools-/
  FLOW-/Queue-/Namens-/Quellenverträge weiterhin grün.
- **26 finale Programmläufe Returncode 0**, siehe `test-results.json` und
  die benannten Final-Logs. Alle seriell; PDFs waren vor dem Vollreview fertig.
  Keine Fehlerläufe umetikettiert; Logtexte nur am Zeilenende normalisiert.
- Makro-/Laufzeitvollprüfung **2078/2078 PASS**.
- Generator-/Host-/Web-Sweep **481/481 PASS**.
- Vollständige `run_review_checks.sh`-Batterie PASS, einschließlich
  Konfiguration, Templates, Dokumentation, Schreibweisen, Menüinventar,
  Source-Archiv-Reproduzierbarkeit und Crash-Guards.
- Engines weiterhin bytegleich; gegen .49 nur Release-Stempel verändert.
  R81 vor dem Bump **23/23 MD5 und Summaries reproduziert**, nach reinem
  Stamp-Re-Freeze ebenfalls 23/23 (`golden-before.txt`, `golden-after.txt`).
- Zusätzlich echte .49-G-Code-Bytes im Modus ORIGINAL unverändert für
  Testkörper und originales 3001 (je zwei Instanzen), bei identischem .49-
  Stempel verglichen: `original-mode-byte-compatibility.json`. Neue
  Manifestinformationen sind bewusst additiv und nicht Teil dieser Aussage.
- **28/28 PDF-Builder erfolgreich**, alle 28 PDFs lesbar/aktuell gestempelt;
  Bricks-Heft mit neuer Lagebedienung. LCD/Web/embedded Export konsistent:
  **2616 Sektionen**, SHA-Präfix `198d0afd4a5412cd`; Makroindex 446 Einträge.
- **49 ältere ZIPs und 11 WAVs unverändert**, keine Altdatei entfernt.

## Tatsächlicher Originalteil-Nachweis

`original-orientation-proof.json`: **3068b.dat (Tile 2 x 2 with Groove)**,
140 Dreiecke und acht rekursive Quellabhängigkeiten. Historischer Mirror
`gkjohnson/ldraw-parts-library`, Commit
`1f24cac1821b9a86a5a84cd3a40291aad24679b3`. Quell-Hashes,
Original-Urheberhinweise und tatsächliche Mirror-URLs vollständig im Proof.

Die reale Bahnprüfung verweigert die ursprüngliche Lage. AUTO wählt Z_NEG,
erzeugt **2 Instanzen, 16 Schichten bis 3,2 mm und 3.000 Extrusionssegmente**
mit Material ABS, ohne Brückenkühlbefehle, Erstlage höchstens 20 mm/s.
Je Instanz 144 tatsächliche Unterseiten-Extrusionssegmente im unabhängigen
Hohlraum-Prüffenster ohne eine Querung des leeren Fensters. Keine native
Ersatzform. Original-DAT-Dateien und erzeugte Druck-G-Codes verbleiben nur
unter ignoriertem `releases/`, nicht im Produktpaket.

Keine aktuelle Live-Rebrickable-/offizielle Bibliotheksabnahme, keine
physische ABS-/Haftungs-/Klemmabnahme. Kein Drucker wurde angesprochen.

## Absichtlich weiter offen

Keine allgemeinen Supports, keine Dekor-/TEXMAP-Filamentseparation, keine
kontinuierliche Winkeloptimierung, kein globales Pack-/Druckzeitoptimum,
keine vollständige 3D-Solid-Zertifizierung zwischen Abtastebenen, keine
vollständigen Original-/Botanicals-Sätze oder reale Druckfreigabe.

AUTO bewertet höchstens sechs starre Lagen im Budget. Ungeeignete Modelle
bleiben gesperrt. ORIGINAL bleibt der kompatible Standard. Andere
U46-/Analyse-/Register-/Kalibrieraufträge bleiben aktiv, nicht still erledigt.
