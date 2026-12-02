# Verifikation 26.48

Umfang/Bedienung/Grenzen: `../BRICKS-TEXTUREN-26.48.md`.
U46-01 weiterhin teilweise, kein fertiges Original-/Botanicals-Komplettset.

- Neue Textur-Suite: **13/13 PASS**, inklusive optionalem unabhängigem
  lib3mf-2.5.0-Reader und Kontrolle der tatsächlich importierten UV-Koordinaten.
  CI ohne lib3mf überspringt nur diesen Zusatztest; Produktionspfad braucht es nicht.
- Vorige Bricks-Suite **14/14**, Tools-/Platten-Suite **15/15**, Katalogsuite
  **30/30 PASS**. Untexturierte .47/.48-3MF für drei unabhängige Fälle bytegleich,
  `untextured-byte-compatibility.json` (unbekanntes RGB, belegtes RGB, feste Farbe).
- Makro-/Laufzeit-Volltest: **2078/2078 PASS**.
- Generator/Host/Web-Sweep: **481/481 PASS**.
- **24 Programmläufe final Returncode 0**, einschließlich vollständigem
  Offline-Review, siehe `test-results.json` und benannte Logs. Logtexte nur
  am Zeilenende whitespace-normalisiert, keine Ergebnisse verändert.
- Beide Engines bytegleich, keine Engine-Logikänderung. R81 vor Releasebump:
  alle 23 vorhandenen MD5 UND Summaries reproduziert, anschließend eng
  begrenzter Stamp-Re-Freeze (`golden-before-stamp.json`).
- 28 PDF-Builder erfolgreich, alle 28 PDFs lesbar und mit 26.48-Stempel.
  Bricks-Heft ergänzt, Manual/Index nachgeführt. LCD/Web unverändert 2612
  Sektionen, Export SHA d8cec19276bcf674, Macroindex 445 Einträge.
- Echte gepinnte Mirror-Quelle **2431pc2**, ausdrücklich Unofficial_Part:
  196 Dreiecke, 1248x288-PNG mit Alpha/ICC, 1 Mesh/2 Build-Instanzen,
  1 eingebettetes Bild/1 UV-Gruppe, lib3mf **0 Warnungen**.
  Proof-Grund-RGB explizit schwarz, keine behauptete live-verifizierte
  Rebrickable-Farbzuordnung. Weiterhin 48 Randkanten/4 Komponenten;
  Paketlesbarkeit ist keine Druckbarkeit/Filamentseparation.
- Tatsächliche Quellen/Hashes/Lizenzen, Bildableitung und Readergebnis:
  `original-texture-proof.json`; Formatquellen in `format-references.json`.
  Fremdgeometrie und PNG/3MF bleiben im ignorierten releases/, nicht im ZIP.

Frühe Entwicklungsläufe meldeten korrekt einen unpassenden strikten
Gleitkomma-Gleichheitstest und das unbeabsichtigte Abfangen von CatalogError
als ValueError beim Bildladen. Float-Vergleich auf numerische Toleranz
begrenzt und konkrete CatalogError-Meldung erhalten; die oben benannten
Finaltests sind vollständig grün, kein fehlgeschlagener Lauf umetikettiert.

Workspace erneut alt vorgefunden, alle 71 Dateien vor Fast-Forward gesichert.
Alle Inhalte bereits in .47-Recovery oder Git-Historie erhalten; keine
weitere identische große Binärsicherung nötig (`../recovery-26.48/manifest.json`).
47 ältere ZIPs und 11 WAVs vor Paketbau inventarisiert. Unverändertheits-/CRC-/
Produktbytevergleich nach Paketbau separat in `zip-receipt.json`.
