# Verifikation 26.47

Bedienung und Grenzen: `../BRICKS-3MF-26.47.md`. U46-01 bleibt teilweise,
keine Originalmontage-/Druck-/Passungs-/Hardware- oder Komplettsatzfreigabe.

- Neue Bricks-Suite: **14/14 PASS**, einschließlich optionalem unabhängigen
  lib3mf-2.5.0-Reader (lokal installiert; CI ohne das Paket überspringt nur
  diesen einen zusätzlichen Reader-Test).
- Vorige Tools-/Platten-Suite: **15/15 PASS**, Katalogsuite **30/30 PASS**.
- Makro-/Laufzeit-Volltest: **2078/2078 PASS**.
- Generator/Host/Web-Sweep: **481/481 PASS**.
- 23 Programmläufe im finalen Ergebnisindex: alle Returncode 0;
  `test-results.json` und benannte `*.final.txt`, Review unter `review-final.txt`.
- Offline-Review PASS, beide Engines bytegleich; Web/LCD-Export neu generiert,
  2612 Sektionen, SHA d8cec19276bcf674. Macroindex 445 Einträge.
- 28 PDF-Builder erfolgreich, alle 28 PDFs lesbar und mit 26.47-Stempel.
  MANUAL nach letzter Indexkorrektur nochmals gebaut und alle PDFs inspiziert.
- R81: alle 23 alten MD5 UND Summaries mit ausschließlich im Speicher auf
  26.46 zurückgesetztem Release-String reproduziert, anschließend eng begrenzter
  Stamp-Re-Freeze; keine Engine-Logikänderung. `golden-stamp-proof.json`.
- Konkrete Originalquelle 3001 am gepinnten öffentlichen Mirror geprüft:
  700 Dreiecke, 484 Vertices, nach BFC 0 inkonsistente Kanten, aber weiterhin
  272 Randkanten/12 Komponenten. 3MF 1 Mesh/2 Build-Instanzen, lib3mf 0 Warnungen.
  `original-3001-source-proof.json` nennt tatsächliche URLs/Hashes/Lizenzen.
  Fremdgeometrie und erzeugtes Original-3MF bleiben ausschließlich in releases/.

Der erste Config-Validator-Lauf meldete korrekt ein Semikolon im zitierten
LCD-RESPOND-Text. Punkt statt Semikolon eingesetzt, Export neu erzeugt,
Validator und Webprüfung anschließend erneut PASS. `config_validator.py.first.txt`
ist der erhaltene Fehlerlauf, nicht als Erfolg umetikettiert. Frühe lokale
Entwicklungstests hatten außerdem einen falschen Test-Token-Import und einen
falschen Mock-Item-Zugriff; beide vor dem finalen Gesamtlauf behoben.

Inventar vor Paketbau: 46 ältere ZIPs und 11 WAVs. Hash-/CRC-/Produktdateivergleich
nach Paketbau separat unter `zip-receipt.json`; keine alten Ausgaben überschreiben.
