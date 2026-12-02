# Bricks-Gesamtauftrag – Verifikation 26.52

Implementierung: `40cde4a`, `1678b3a`, `be0a1c2`.
Bedienung und genaue Restarbeiten: `../BRICKS-GESAMTAUFTRAG-26.52.md`.

**Keine pauschale Fertigstellung des Bricks-Nutzerauftrags.** U46-01 bleibt
teilweise/offen. Diese Version schließt die 32-Exemplar-/Gesamtausgabe-Lücke,
nicht allgemeine Supports, Dekor-Filamentseparation oder alle Botanicals-Sätze.

## Tatsächlich implementierte Gesamtlistenverarbeitung

- Ein bestätigter Originalteilelisten-Auftrag über die bisherige globale FIFO,
  keine zweite Queue, kein Druckstart, keine unbestätigte Druckerkonfiguration.
- Mengen über 32 werden intern begrenzt aufgeteilt; adaptives Halbieren bei
  Chargen-Bahnbudget statt geometrischer Vereinfachung oder Weglassen.
- Gemischte Originaltypen gleicher Farbe und kompatiblen Schichtrasters
  werden innerhalb der Charge gemeinsam gepackt. Kein globales Packoptimum.
- Gesamte Ausgabe bleibt versteckt; eine atomare gemeinsame Freigabe erst nach
  Original-ID-/Farb-/Kopienabgleich und unabhängigem Lesen der tatsächlichen
  G-Code-Objektdefinitionen und Extrusionen. SHA-Prüfung jeder G-Code-Datei.
- Konstante Quellrevision über Chargen/Farben, eingefrorene Anfrage,
  `BOM.csv` und konkreter `DRUCKPLAN.md` samt Dokumenthashes im Manifest.
- Fehlende/ungeeignete Teile werden vollständig über weitere Listenpositionen
  diagnostiziert, statt beim ersten Fehler pauschal zu enden. Keine scheinbar
  fertige G-Code-Teilausgabe. Separat versionierter Prüfbericht, LCD-Status
  `Gesperrt: n`, keine ungeprüften Remote-Fehlertexte als Klipper-G-Code.
- Mengen-/Zeilen-/Platten-/Byte-/Plattenbudget und freier Speicher begrenzt,
  STOP auch beim Prüfen ausgegebener Objektmengen. Keine alten Dateien gelöscht.
- Geschlossene orientierte Schnittüberlagerungen und gleichorientierte
  verschachtelte Festkörper ohne erfundene XOR-Löcher. Nur vorhandene
  Quellkanten, keine offenen Pfade geschlossen und kein 3D-Mesh repariert.
  Negative/mehrdeutige Orientierung, Dangles/Kappenfehler bleiben gesperrt.

## Offline-Ergebnisse

- Neue Suite **21/21 PASS**, zusätzlich **Shapely 1.8.5.post1**.
  End-to-End-Testinventar mit 72 Exemplaren über tatsächlichen Satzimport,
  unveränderlichen Snapshot, Service und echte Extrusionen; Testdaten ausdrücklich
  generiert, kein behaupteter Original-Botanicals-Satz.
- Mengenidentität statt nur Gesamtzahl: falsche Farben, doppelte/fehlende
  Kopien, Quellenwechsel, geänderte spätere UI-Werte, manipulierte
  Objektmanifeste werden erkannt. Späte Fehler und STOP lassen keine
  veröffentlichte Teilausgabe zurück; alte Versionen bleiben bytegleich.
- Frühere Bricks-Suiten **21/21**, **14/14**, **13/13** weiterhin grün.
  Alter Negativtest auf nackten KeyError bewusst durch stärkeren vollständigen
  Fehlerberichts-/Atomaritätsnachweis ersetzt. Cancel-Test verfolgt nun die
  zusätzlich verschachtelten versteckten Chargen, keine Abschwächung.
- **30 finale serielle Prüfläufe**, alle Returncodes 0, siehe `test-results.json`.
  Makroprüfung **2078/2078**, Generator-/Host-/Web-Sweep **481/481**,
  vollständige Review-Batterie PASS. Keine Quell-/PDF-Änderungen parallel
  zum finalen Reproduzierbarkeitsreview.
- **28/28 PDF-Builder** erfolgreich und 28 PDFs mit aktuellem Versionsstempel
  lesbar; Bricks-PDF mit neuer Gesamtlistenbedienung und offenen Resten.
- Beide Legacy-Engines bytegleich; zur .51 nur Stempeländerung. R81 **23/23**
  vor und nach beabsichtigtem Stamp-Re-Freeze, keine Bewegungsänderung dieser
  Generatoren. LCD/Web/embedded Export **2617 Sektionen**, SHA-Präfix
  `756a4d7fc0e22c2f`; Makroindex 446 Einträge.
- **51 ältere ZIPs und 11 WAVs unverändert**.

## Echte Originale und echte Blocker

`original-whole-job-proof.json`: **53 Originalexemplare** aus drei echten
Teilenummern, nicht ein vollständiger Botanicals-Satz:

- 3001: 33 Exemplare, Original-Farb-ID 4;
- 3023: 17 Exemplare, Original-Farb-ID 14;
- 3068b: 3 Exemplare, Original-Farb-ID 28.

Historischer Mirror `gkjohnson/ldraw-parts-library`, Commit
`1f24cac1821b9a86a5a84cd3a40291aad24679b3`. Rekursive Quellen, tatsächliche
Mirror-URLs, Original-Lizenz-/Urheberhinweise und Hashes im Proof.
AUTO/BED, PLA, 0,4-mm-Düse und 0,2-mm-Schichten. **5 Platten, 542536 tatsächliche
Extrusionssegmente**; unabhängiges 3001-Hohlraumfenster mit **301950** geprüften
Segmenten und **null** Extrusionsquerungen.
Die erzeugten Druckdateien und Original-DAT bleiben nur im ignorierten
`releases/` und gehören nicht ins Updatepaket.

`original-blocked-job-proof.json`: gemischter realer Auftrag mit 3001,
3039, 3023 und 3040b. Beide ungeeigneten Quellenpositionen konkret gemeldet,
auch nach einem ersten Fehler weitere Positionen geprüft. Kein G-Code-
Teilsatz veröffentlicht. Keine Schutzprüfung für einen Erfolgsbeleg entfernt.

Keine aktuelle Live-Rebrickable-/offizielle Bibliotheksabnahme, kein
physischer Drucktest. Die noch fehlende allgemeine Druckbarkeit/Dekor-
Separation und End-to-End-Abnahme aller Original-/Botanicals-Sätze ist
**Implementierungsarbeit**, nicht allein eine Frage des Test-Go am Drucker.
