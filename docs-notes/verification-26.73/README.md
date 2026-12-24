# .73 – abgeschlossene lokale Softwareprüfung und vollständiges UPDATE

## Fehlerbeleg, Korrektur und unveränderte Grenze

- .72-Archiv-CI47231499494: FAIL im Host-/Generatorblock. Exakter lokaler
  Checkout d0db95a scheitert ebenfalls in test_review_bundle.py. Originalausgabe
  `initial-ci-local-failure.txt`, keine nachträgliche PASS-Umetikettierung.
-134680889 Quellbytes überstiegen bereits ohne Manifest die unveränderten
  128MiB(134217728 Bytes). Die bisherigen lokalen Checks zählten neue
  unvorgemerkte docs-notes/-Belege noch nicht, der spätere CI-Checkout schon.
  Zusätzlich muss das Manifest selbst gegen dieselbe Grenze zählen.
- Fix0bfa733: neue Belege/Docs/Fixtures zählen vor Staging; exakte Größe mit
  Manifest+Warnhinweis; fail-closed vor Archivschreibzugriff. Release-Bauer
  prüft den tatsächlich angeforderten committeten Ref, nicht den Arbeitsbaum.
  Keine Grenzerhöhung, kein Ausnehmen von Quellen/Backups/Fixtures/Belegen.
- b296531: manueller workflow_dispatch zusätzlich zu push/pull_request,
  damit die aktuelle Branch-Freigabe explizit ausgelöst werden kann.

Vier große .72-Belege verlustfrei komprimiert. `gzip -dc DATEI.json.gz` ergibt
exakt die ursprünglichen Bytes. `lossless-evidence-compression.json` bindet
beide Längen/Hashes; Original-SHA256SUMS aus .72 ist separat erhalten. Alle
vier dekomprimierten Dateien wurden zusätzlich direkt gegen tatsächliche
Git-Blobs aus d0db95a verglichen: identisch. Bestehende Release-ZIPs bleiben
unverändert. Keine Löschung von Beleginhalt/JSON-Feldern oder historischen ZIPs.

## Tests

- Neue Suite7/7 PASS, Release-Paketsuite jetzt11/11 PASS (zwei neue Ref-/Dirty-
  Worktree-Regressionen). Expliziter alter .72-Ref wird erwartbar vom neuen
  Budgetwächter abgewiesen: `capacity74-oldref-countercheck.txt`.
- Neuer Grenzwerttest prüft sogar den Fall, dass die Nutzdaten passen, das
  Manifest das Limit aber um genau1 Byte überschreitet: keine Teilausgabe.
- Shapely1.8: neue Suite7/7 und unveränderte Stützoffsetsuite13/13 PASS.
- Beide Legacy-Engines gegenüber d0db95a nur Release-Stempel geändert:
  `engine73-stamp-only.json`. Goldens23/23 vor Versionswechsel, dann bewusster
  Stamp-Refreeze, danach23/23 PASS. Keine Bewegungs-/Geometriereferenz gelockert.
-28 PDF-Bauer Exit0;28 tatsächliche erste PDF-Seiten auf .73 geprüft, Seitenzahl
  und SHA256 in `pdf73-stamps.json`. Nicht nur Ausgabe des Builders übernommen.

## Exakte vollständige lokale Workflowwiederholung

`full-ci73.py` liest alle run-Blöcke der tatsächlichen .github/workflows/tests.yml
und führt sie mit bash -e -o pipefail aus. Nur Abhängigkeitsinstallation wird
nicht erneut als Test ausgegeben. **8/8 Schritte Exit0**, kein Test ausgelassen:

1. Vollständiges Quellreview-Budget inkl. Manifest.
2. Host-/Sprach-/Generatorverträge, alle Release-Suiten einschließlich neuer
   Kapazitätssuite, Review-Reproduzierbarkeit und Mutation.
3. Legacy-Audit, beide Analyse-Golden-Engines.
4. Generator-/Host-Sweep:481 Checks,0 FAIL.
5. Shellsyntax setup.sh/update.sh.
6.2078/2078 Makrochecks,23/23 Goldens,82 Auditdateien/0 FAIL, sämtliche im Workflow
   aufgeführten numerischen Geometrie-/Extrusions-/Kontur-/Toolchaintests,
   G-Code-RE und Streaming-Simulationen.
7. Vollständige zusätzliche R91-Streaming-Simulationen.
8. Megatest: **224 Läufe,237 Dateien,0 FAIL** (historischer Schrittname nennt101).

Alle Ausgaben stehen verlustfrei gzip-komprimiert in `full-workflow/`.
`results.json` enthält die Befehle, Exitcodes, Laufzeiten und ursprünglichen
Lognamen; zum Lesen jeweils `.gz` anhängen. `LOG-HASHES.json` bindet Länge und
SHA256 sowohl ursprünglicher Logbytes als auch der Speicherdatei.

## Zusatzprüfungen und Erstfehler

`final-docs/`:Konfiguration und Dokument-/Templateprüfungen Exit0, neue7 und
Paket11 und Stützoffset13 Tests Exit0. Der erste Rechtschreiblauf fehlte lokal
pyspellchecker und meldete156 heuristische Verdachtsfälle. Das ursprüngliche
Fehllog als spell-initial-missing-dictionary.txt.gz und results.json bleiben erhalten. Nach Installation der vorgesehenen
Wörterbuchabhängigkeit erneuter unveränderter Test:2067 Strings,0 Verdachtsfälle,
Exit0. Keine Wortliste geändert oder Fehler ignoriert; final-results.json
unterscheidet die bestätigten Nachläufe von der ursprünglichen Schleife.

Abschließende stabile Review-Reproduzierbarkeits-/Mutationstests3/3 und neue
Kapazitätstests7/7 nach Staging aller Belege nochmals PASS (review73-final.txt
und capacity74-final.txt). Ein lokaler
abweichender alter Arbeitsstand mit71 Dateien ist vor Wiederherstellung von
.72 vollständig unter releases/recovery-before-72 gesichert und per Hash
geprüft; keine fremde Brancharbeit verworfen oder Branch gewechselt.

## Lieferumfang und offene Grenzen

Vollständiges .73-Software-ZIP aus zuvor committetem Quell-Freeze, danach nur
ZIP+SHA256 separat committen. Der Validator prüft genaue Git-Dateiliste,
Blobs/Modi/CRC/Sidecar und unveränderte historische .69/.70/.71/.72-Archive.
Paketvalidierung und exakter ZIP-Hash stehen im Lieferbeleg/PR; kein zirkulärer
ZIP-Eigenhash im eigenen Quell-Freeze. Neue GitHub-CI separat bestätigen,
keinen noch laufenden oder abgebrochenen Lauf als PASS ausgeben. Kein Merge.

Keine neue Teilegeometrie, Toleranz-, Stütz-/Bewegungsänderung oder physische
Abnahme. Erhaltene .72-Produktionsbelege30093/24866 bleiben gültige historische
Belege, keine hier behaupteten neuen Bibliotheksaufträge. Lily-.71-Druckpaket
unverändert; physische0.3mm-Düse erforderlich.32607/93061 bleiben blockiert,
kein Teilauftrag als vollständiges Orchid-Set. Keine All-Botanicals-Freigabe.
