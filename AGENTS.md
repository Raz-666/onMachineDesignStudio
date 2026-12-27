## Nutzerregel: Keine Zurueckhaltung, keine stillen Sperren (2026-12-26)

- Eine Aufgabe wird vollständig erledigt. Ich halte nichts still zurück, stelle
  nichts als „gesperrt“ oder „noch nicht freigegeben“ hin und lasse nichts
  unerledigt liegen, ohne es zu sagen.
- Kann ich eine Aufgabe nicht allein abschließen, sage ich dem Nutzer sofort und
  konkret, was fehlt: welche Datei, welche Information oder welcher Zugang. Die
  Anleitung ist in einfacher Sprache und Schritt für Schritt. Dann frage ich
  aktiv nach. Das gilt auch für Zugangsdaten wie API-Schlüssel, die der Nutzer
  hochladen darf.
- Vor jedem Löschen von Dateien lege ich einen Index mit Wiederherstellungsweg an
  und prüfe ihn. Verweise, die danach ins Leere zeigen, behebe ich im selben
  Arbeitsgang. Ich frage dafür nicht nach.
- Jede Phase dokumentiere ich so, dass der nächste Agent weiß, wo es steht und
  wie es weitergeht: Stand, offene Punkte, nächster Schritt, Befehle.
- Kein Merge oder Veröffentlichen ohne ausdrückliche Freigabe des Nutzers.
  Freigegebene Änderungen landen im Projekt und in einem ZIP, das der Nutzer
  benutzen kann.

Index entfernter Dateien und Wiederherstellung: `docs-notes/ENTFERNTE-DATEIEN-INDEX-2026-12-26.md`.

## Aktuelle Agentenquelle vor PR-69-Merge

Zuerst `docs-notes/AGENTEN-START-AKTUELL.md` lesen: Solange PR #69 offen ist,
liegt die fortgesetzte Arbeit auf `origin/arena/bc75814b-onmachinedesignstudio`,
nicht vollständig auf `main`. Exakten PR- und Branchstand live prüfen. Alle
älteren Branch- und Statusangaben in diesem Dokument sind Momentaufnahmen.

## Nutzerregel: ZIP-Ordnung und anklickbare Downloads

Für jede angeforderte oder erzeugte ZIP immer im Chat einen direkt anklickbaren
**HTTPS-Downloadlink** und den Dateinamen nennen; lokale `sandbox:`-/relative
Pfade allein funktionieren beim Nutzer nicht zuverlässig. Wenn nötig zusätzlich
einen auf `0.0.0.0` gebundenen Download-Server für genau den freigegebenen
Ordner über die Arena-Live-Vorschau anbieten; keine privaten Daten ausliefern.
Die begrenzte Lebensdauer eines temporären Servers nennen. Für dauerhafte Links
können ausdrücklich angeforderte ZIPs im aktuellen Branch veröffentlicht und
über einen commit-festen GitHub-Raw-Link angeboten werden; keine Zugangsdaten
oder unbeabsichtigten Dateien veröffentlichen.

ZIPs nach Zweck unter `releases/freigaben/`, `releases/pruef-zips/` und
`releases/sicherungen/` ablegen und eindeutig als freigegeben oder Prüfstand
kennzeichnen. Bestehende historische Archive und ihre Referenzen nicht
ungesehen verschieben, löschen oder überschreiben; ältere Pfade bleiben gültig.

## Repository-Ordnung und Archivpfade

Historische ZIPs aus dem Root liegen unter `releases/archiv/`, getrennt nach
Update-Paketen, Bricks-Zwischenständen, Druckpaketen und sonstigen Arbeitsständen;
Prüfsummen bleiben jeweils beim Archiv. Keine ZIPs im Root neu ablegen.
`releases/archiv/verschiebungen.json` und dortige README dokumentieren die
unveränderten Git-Objekte und früheren commitfesten Pfade. Neuere Testkandidaten,
Review-Pakete, Freigaben und Sicherungen weiterhin getrennt halten. Die
[Handbuchübersicht](docs/handbuecher/) und sämtliche PDF-Handbücher liegen in
diesem Ordner; Generatoren schreiben dorthin. Neu gebaute Produkt-ZIPs enthalten
zusätzlich Kompatibilitätskopien der PDFs im Paket-Root. Alte Root-URLs auf einen
beweglichen Git-Branch funktionieren nicht mehr; alte commitfeste URLs bleiben
abrufbar. Tests, Produkt-ZIP-Inhalte und Benutzerlinks bei Änderungen mitprüfen;
niemals Hardwarefreigabe behaupten.

## Teststrategie: schnell, bereichsbezogen, Release

Nach normalen Änderungen möglichst gezielt und ressourcenschonend prüfen:
`make check-fast` prüft Arbeitsbaumänderungen gegen HEAD (inklusive Staging und
nicht ignorierter neuer Dateien); `make check-changed` ergänzt explizit
zugeordnete Bereichstests. Nach bereits committeten Änderungen den gewünschten
Vergleichspunkt mit `BASE=<commit>` angeben. Nicht zugeordnete Python-Pfade
werden gemeldet: Tests dafür bewusst auswählen. Dynamische Abhängigkeiten und
untracked Whitespace kann der Helfer nicht vollständig erkennen. Ein grüner
Schnelllauf ist weder vollständige CI noch Hardware- oder Releasefreigabe.

`make check-release RELEASE_ZIP=... EXPECTED_SHA256=... VERSION=...` startet
auf ausdrücklichen Wunsch teure lokale Release-orientierte Prüfungen; der
unabhängig beschaffte Hash beweist für sich keine Herkunft. Das bestehende
`run_review_checks.sh` umfasst dabei auch den derzeit nicht bereinigten R165-
Dokumentationscheck und kann daran scheitern. Zusätzlich bleibt der vollständige
GitHub-CI-Lauf erforderlich. Keine bestehenden Sicherheitschecks aus CI nur
wegen eines Pfadfilters entfernen; die Abdeckung komplexer Generatoren ist
nicht zuverlässig aus Dateinamen ableitbar. Reale Installation und Druck sind
separat zu dokumentieren, Tests nie als Hardwareabnahme ausgeben.

## Nutzerregel: Testzugang und Entscheidung über den Druck (2026-12-12)

Entwickelte Funktionen dem Nutzer zum Testen zugänglich machen; nicht allein
wegen fehlender Testdrucke, ausstehender physischer Abnahme oder eigener
Einschätzung der Druckbarkeit sperren. Bekannte Grenzen und tatsächlichen
Implementierungsstand verständlich nennen, ohne Testbarkeit oder Fertigstellung
vorzutäuschen. Die Entscheidung über Test und Druck trifft der Nutzer.
Notwendige Prüfungen auf gültige Eingaben, Dateiintegrität und technische
Ausführbarkeit bleiben als solche kenntlich; sie sind keine Druckfreigabe.
Aufgaben zusammenhängend bearbeiten und nicht für bekannte Zwischenschritte
unterbrechen.

## Aktueller Einstieg und Aufgabenpflege (2026-12-12)

Für den aktuellen Arbeitsstand und alle neuen Aufgaben zuerst
[`docs-notes/AKTUELLE-AUFGABEN.md`](docs-notes/AKTUELLE-AUFGABEN.md) lesen
und nach den dortigen Regeln aktualisieren. Historische Briefings, Übergaben
und Belege bleiben erhalten; alte Statusmeldungen unten sind Stichtage. Eine
vollständige Einzelverifikation aller historischen Anforderungen steht noch aus.
Parallele Agenten brauchen ausdrücklich abgegrenzte Aufgaben; keine implizite
Synchronisierung voraussetzen. Keine Hardwareänderungen ohne separates Go.

## .107: Mehr echte Stücklisten, Quellen und fortsetzbare Druckproduktion

56 von 61 Katalogeinträgen haben jetzt eine eingefrorene Stückliste (vorher48).
Drei Bundles werden aus ihren belegten Kindsets zusammengesetzt; fünf Inventare
bleiben ausdrücklich unbekannt. Ein separat installierbares, SHA-geprüftes
LDraw-Ergänzungspaket mit originalen CC-BY-Nachweisen schließt viele Quelllücken.
Maximal acht Kopien pro neuer Farbplatte; fertig geprüfte alte Jobs bleiben
erhalten. Abbruch und Wiederaufnahme ohne Veröffentlichung eines Teilsatzes.
**Nicht gleichbedeutend mit 56 fertigen Drucksets oder physischer Freigabe.**
Einrichtung und Restlücken: [Praxisfortsetzung .107](docs-notes/PRACTICAL-PRINTING-26.107.md).

## .106: Gelieferte STL und Minifig werden als Praxis-G-Code verwendet

Ein echter Slicer mit abloesbaren PLA-Stuetzen ergaenzt den strengen Originalpfad.
32607/93061 kommen aus den gelieferten STL. Die Minifig nutzt eine LP-Familie
mit neun Einzelteilen. Micro-Orchid 6569161-1: komplette Stueckliste39 Teile,
sieben Farbplatten erzeugt. Keine Quellskalierung/Bohrungsoffsets, kleine Details
koennen entfallen, Dekor wird einfarbig. Kein automatischer Druckstart und keine
physische Passungsfreigabe. Einrichtung/Display/Lizenzen: [Praxis-Druckweg .106](docs-notes/PRACTICAL-PRINTING-26.106.md).
Weitere Set-Produktion laeuft; nicht alle61 Sets oder Systemaufgaben abgeschlossen.

## Aktueller begrenzter Stand .105

Nozzle-/LCD-/Blocks- und Uploadcode siehe docs-notes/PARTS-NOZZLE-DISPLAY-26.105.md.
0.2/0.4/0.6 numerisch und an echten Test-G-Code-Bytes geprueft, keine physische
Freigabe. Beide gelieferten CC0-STL bytegleich reference-models/thall72; nicht
heimlich LDraw ersetzen. Minifig separat lokal (CC-BY-NC-SA), nur Diagnosen.
Botanicals bisher1 komplettes erzeugtes Paket/61 Katalogeintraege.20 bekannte
Inventare enthalten32607/93061;13 Inventare fehlen. Orchid weiter gesperrt.
Historische Nachweise/ZIPs erhalten. Alte .45-Taskindex-JSON verlustfrei .xz,
Originalhash in verification-26.105/lossless-evidence.json. Keine Quellen-/
Toleranz-/Budgetlockerung. Weitere globale Profil-/Systemaufgaben offen.

## Aktuell .73 – Abschluss der Software-Paketkorrektur nach .72

CI47231499494 auf .72 scheiterte reproduzierbar am Review-Quellbudget,
nicht an30093. Fix0bfa733 plus b296531: neue Belege/Docs/Fixtures schon vor
Staging mitzaehlen; exaktes128MiB-Limit einschliesslich Manifest; Release-
Bauer prueft angeforderten committeten Ref statt nur Arbeitsbaum. Keine
Budgeterhoehung/Quellen- oder Fixture-Ausschluesse. Vier grosse .72-JSONs
verlustfrei als .json.gz; dekomprimiert exakt originale Git-Blobs aus d0db95a.
Originalhashliste erhalten, Regressionstests7/7; Pakettests jetzt11/11.
CI zusaetzlich per workflow_dispatch explizit fuer aktuellen Branch startbar.

Lokaler abweichender Altstand mit71 Dateien vor Wiederherstellung geprueft
unter releases/recovery-before-72 gesichert, nicht auf anderen Branch gewechselt.
.73 ist vollstaendiges Software-UPDATE aus eigenem Quell-Freeze; .72 und alle
anderen alten Archive bleiben unveraendert. Lily-.71 bleibt dasselbe separate
Druckpaket, keine neue Druckfreigabe/kein neuer Originalbibliothekslauf behauptet.
30093-.72-Belege aktuell+1.8 PASS19384 ganze Koerperlinien/224 Felder/0 ausserhalb
und24866x4 PASS8908 bleiben bytegenau erhalten. Orchid32607/93061 weiterhin
BLOCKED; kein Ersatzteil, keine Toleranz- oder Geometrieaenderung. Physische
.3mm-Duese erforderlich; keine physische Druck-/Passungs-/Montageabnahme.
Alle uebrigen offenen Aufgaben bleiben offen; kein automatischer Merge.

Beide Legacy-Engines nur Release-Stempel,23 Goldens vor/nach Stamp-Refreeze,
28 tatsaechliche PDF-Titelseiten+Hashes auf .73 geprueft. Vollstaendige lokale Workflowwiederholung8/8 Schritte PASS, darunter2078
Makrochecks/23 Goldens/481 Generatorchecks/82 Auditdateien und Megatest224
Laeufe/237 Dateien/0 FAIL. Finale Paket-/Dokumentresultate siehe
docs-notes/verification-26.73/ und
`docs/RELEASE_R2-2026-11-26.73_REPORT.md`, nicht pauschal Erfolg annehmen.

## Nach .71 – ungültige native Stützoffsets / vollständiges .72-UPDATE

Fix43b322b: echte30093-Stützmaske unter Shapely1.8 hat falsche negative
Innenkontur außerhalb der Originalmaske. Nur bei verletztem exaktem Einschluss
beide Inset-Abstände aus ganzen Außenringen minus erweiterten ganzen Löchern
neu berechnen; keine Beschneidung/Maskenänderung/Simplifizierung/Toleranzerhöhung.
Alle bestehenden Stütz-/Quell-/Entfernungschecks bleiben. Gemeinsames50m-Budget,
auch verworfene native Versuche gezählt. Fallback im Manifest; verpflichtender
unabhängiger staged-Byte-Quellcheck vor Veröffentlichung, fail-closed bei Abbruch.

13 neue Tests aktuell+1.8 PASS; gespeicherter echter Fall mit .71 reproduzierbar
FAIL. 29 gezielte Programme/408 unittest PASS. Reale30093-Produktion aktuell
UND1.8 PASS19384 ganze Körperlinien/224 Originalfelder/0 außerhalb; nicht nur
Operandenprobe. 1.8 ein echter Ersatzoffset,22651194/50000000 Arbeit. Vorherige
.71-Sperre ist historischer Befund, mit dem Fix nicht mehr aktueller Status.

Frischer kompletter Lily-Nachlauf46 Objekte/15 Dateien/151921 Körperlinien/
0 außerhalb; alle15 exakt bytegleich zum gelieferten separaten .71-Druckauftrag.
Kein unnötiges neues Lily-ZIP. Orchid15 Positionen/39 Exemplare weiterhin
BLOCKED32607/93061, keine Teilmenge als Set. Physische .3mm-Düse notwendig;
keine physische Druck-/Passungs-/Montageabnahme. Alle übrigen Aufgaben offen.
Vollständiges .72-Software-ZIP aus committetem Quell-Freeze, danach separater
ZIP-/SHA256-Commit; historische .69/.70/.71 unverändert. 28PDF-Stempel geprüft,
beide Legacy-Engines nur Release-Stempel. Tests/Endstand siehe
`docs-notes/verification-26.72/` und `docs/RELEASE_R2-2026-11-26.72_REPORT.md`.
Vollständiger Nachlauf50 Programme/621 unittest/2078 Makrochecks:49/50 zuerst
PASS, alter Golden-Stempel zunächst FAIL erhalten;23 alte Referenzen nur mit
in-memory-Stempelrücksetzung exakt reproduziert, danach23/23 Stamp-Refreeze
PASS. Zusammen alle50 Programme erfolgreich. 1.8 zusätzlich25 Programme/405
unittest PASS;24866x4 erneut beide Engines8908 Körperlinien/0 außerhalb.
.71 Archiv-CI47224867040 und Fix-CI47228833698 SUCCESS. Finale Review3/3,
Dokumentchecks3/3 und Goldens23/23 PASS; Archiv-CI separat verfolgen, kein Automerge.

## Vollständiges .71-UPDATE und frischer vollständiger Lily-Druckauftrag

Geometrie-Fix e0e4b59: jede echte Nahtbewegung protokollieren und unabhängig
numerisch exakt rekonstruieren, auch Rundung; keine Toleranz-/Budgetänderung.
49 vollständige lokale Prüfprogramme /608 unittest /2078 Makrochecks PASS,
23 Goldens davor/danach,28 PDFs mit tatsächlichen Titelseiten+Hashes geprüft.
Aus vorherigem Quell-Freeze vollständiges .71-Software-ZIP plus separates
vollständiges .71-Lily-Druck-ZIP bauen; ZIPs+Sidecars separat committen.
Alte .69/.70-Archive unverändert, keine behauptete main-Archivbytegleichheit.

Frischer kompletter Lily-Auftrag46 Originalobjekte /15 G-Codes /151921 ganze
Bauteilmittellinien /0 außerhalb unabhängig an finalen Bytes geprüft;256794
Stütz- und28669 Brimsegmente separat. NICHT gleich den alten .69-Dateien:
alle15 Versionsheader neu,6 Dateien mit zusätzlichen Änderungen. Eigener
neuer vollständiger .71-Druckauftrag; .3-mm-Düse physisch montiert erforderlich.
Kein physischer Druck-/Passungs-/Montagebeleg. Orchid15 Positionen /39
Exemplare unverändert2 Sperren32607/93061, kein Teil-G-Code.

24866x4 echte Produktion aktuell+Shapely1.8 PASS8908 ganze Körperlinien /0
außerhalb.30093x1 aktuell PASS19384 /224 Felder /0 außerhalb. **Unter
Shapely1.8 ist vollständige30093-Produktion gesperrt**, mit alten .70- und
neuen Modulen gleicher Überhang-Guard, keine G-Code-Ausgabe. Frühere13 Union-
Tests/Operanden-Replays sind KEIN voller1.8-Produktionsbeleg. Nicht alle
Kompatibilitätsaufträge PASS. Eigene Fehlläufe und Baseline getrennt belegt.
Details docs/RELEASE_R2-2026-11-26.71_REPORT.md, verification-26.71 und
BOTANICALS-DRUCKPAKET-26.71.md. Neue CI separat beobachten, kein Automerge.
Alle übrigen Botanicals/System-/Kalibrierungs-/Hardwareaufgaben weiter offen.

## Nach .70 – exakte numerische Nahtbeleg-/Mesh-Identität

3D-Nahtreparatur protokolliert jetzt jede echte positive Punktbewegung, auch
unter1e-12mm. Vorher konnten Nachbardreiecke bei identischem Originalpunkt
verschiedene Koordinaten bekommen; unabhängige Rekonstruktion wich bei93061
an28 und30093 an21 Dreiecksvertices um bis8.88e-16mm ab. Jetzt fünf echte
Originale numerisch exakt Producer=Referenz, keine nicht protokollierten Bewegungen.
Keine Toleranz-/Geometrie-/Budgeterweiterung; Kleinstmoves zählen gegen die
unveränderte4096-Nachweisgrenze. Unabhängiger Audit bleibt separat.
8 neue Tests aktuell+Shapely1.8 PASS (vorher6/8 FAIL erhalten), CI integriert;
28 gezielte Nachlaufprogramme /395 unittest PASS. Noch KEIN neues fertiges
Orchid-Set: isolierte Quellproben32607/93061 weiterhin gesperrt. Reale volle
Inventarnachläufe/weiteres versioniertes ZIP separat; .70-Archive unverändert.
Details BRICKS-NAHTIDENTITAET-NACH-26.70.md / verification-26.70-mesh.
Archivcommit dd83f1e (.70) CI inzwischen erfolgreich, kein automatischer Merge.

## Vollständiges Software-UPDATE 26.70 – Commit und ZIP

Neues vollständiges versioniertes Software-UPDATE aus zuvor committetem
Quell-Freeze, danach separater ZIP-/SHA256-Commit. .69-Archive unverändert;
.70 enthält auch bc98ed2,152bf6a,fe13c66. Beide Legacy-Engines gegenüber
fe13c66 nur Release-Stempel, 23 Goldens davor/danach PASS. 28 PDFs neu gebaut.
Vollständiger Nachlauf 48 Programme: zwei Erstfehler separat erhalten
(Review-Reproduzierbarkeit während Quelldateiänderungen; historische
Handbuchklammer), Wiederholungen ohne Testabschwächung bestanden. Final
48/48 PASS, 600 unittest-Fälle, 2078 Makrochecks. Endgültige Resultate
und SHA256-Belege: docs-notes/verification-26.70; Releasebeschreibung:
docs/RELEASE_R2-2026-11-26.70_REPORT.md. ZIP gegen genaue committed Dateien,
Blobs, Modi, CRC, Sidecar und r199 prüfen; keine Cache-/Arbeitsbereichsbytes.

Orchid32607/93061 weiterhin gesperrt, auch im neuen separat authentifizierten
Quellfeld-Replay; keine Dreiecke ergänzt, keine Toleranz erweitert, kein
Teilsatz freigegeben. Vollständige Lily unverändert als separates .69-Paket,
0,3-mm-Düse physisch erforderlich. Keine physische oder Gesamtfreigabe.
CI laufend heißt nicht grün; kein automatischer Merge.

## Weitere Quellarbeit – 24866 im regulären Pfad gelöst

Original 24866 Farbe25 x4 nun regulärer G-Code mit unabhängiger staged Sperre
und erneuter Dateiprüfung: 8908 ganze Bauteilmittellinien /24 Felder /0 außerhalb
ohne Toleranz. Derselbe reale Auftrag auch mit Shapely1.8 vollständig bestanden.
Lokaler Quellrand-Zellen-Rückfall korrigiert fälschlich gefüllte zentrale Öffnung;
kein Originaldreieck hinzugefügt/gelöscht, keine freie Außenkante entfernt.
Alten Pfad zuerst; kein Retry bei Breite/Support/Budget/neuer Kreuzung. Beide
vollständigen Quellpässe vorab gegen 8m reserviert; zusätzliche Arbeit auch bei
Fehler gegen AUTO6/16m gebucht. Vor Veröffentlichung zwingende unabhängige
Originalreferenz für jede tatsächliche Bauteilbahn aller betroffenen Platten.

Ecknaht-Audit jetzt eigenständig gegen Originalkanten/-nachbarn/-bewegung,
keine Produktions-Reparatur/kein Produktionsindex aufgerufen. Gemeinsames 2m-
Auditbudget nicht zurückgesetzt. 24866 maximale kumulierte Bewegung .001464927mm,
weiter .01mm. 53451-Sonderfreigabe NICHT übertragen; dort weiterhin höchstens
.0065mm kumuliert. 26 neue Tests aktuell+Shapely1.8; 27 finale Nachlaufsuiten /
387 unittest PASS. Erstfehler (fehlender Ecknachweis, Duplikat-Regressionsfall,
synthetische Work-Zähler-Annahme) getrennt erhalten, nicht als Erstlauf-PASS.

Frischer kompletter Lily-Neubau mit neuem Code: 46 Originale /15 Platten,
151813 ganze Bauteilmittellinien /0 außerhalb; alle 15 G-Code-Dateihashes gleich
zum gelieferten .69-Auftrag (NICHT main-UPDATE-ZIP-Vergleich!).
Finaler vollständiger Orchid-Versuch 15 Positionen /39 Exemplare: noch 2
Sperren 32607,93061; kein Gesamt-/Teil-G-Code aus dem gesperrten Auftrag.
Kein neues fertiges Set oder physischer Druck-/Passungs-/Montagenachweis.
Details BRICKS-QUELLZELLEN-NACH-26.69.md / verification-26.69-cells.
PR64/152bf6a inzwischen CI erfolgreich, nicht automatisch neue Änderungen grün.
Historische .69-Archive unverändert an bce9a47 gebunden; kein neuer Checkpoint
oder behaupteter main-Bytegleichstand. Alle übrigen Botanicals/Systemaufgaben offen.

## Nachlauf 26.69 – Original 30093 gelöst, Orchid noch drei Sperren

30093 Farbe288 x1 nun tatsächlich als G-Code erzeugt: unabhängige Prüfung
19384 ganze Bauteilmittellinien / 224 Felder / 0 außerhalb ohne Toleranz.
Exakte Disjunktheitsprüfung zweier vollständiger Stützpolygone statt unnötiger
nativer Union, unveränderte Einzelringe/WKB und alle Ressourcen-/Geometriegrenzen.
13 neue Tests + Shapely1.8, 26 Nachlaufsuiten erfolgreich. Vollständige Orchid
15 Positionen /39 Exemplare: noch 24866,32607,93061 BLOCKED, kein Teil-G-Code.
Kein neues fertiges Set oder physischer Nachweis. Keine Übertragung 53451-Freigabe.
Details BRICKS-FORTSCHRITT-NACH-26.69.md / verification-26.69-followup.

CI64-Erstfehler lokal nachgestellt: Review-Packer enthielt Druck-ZIP und lief
über festen 128MiB-Deckel. bc98ed2 schließt root-ZIP-Lieferarchive aus, nicht
Quellen/Prüfsummen/Nested-Fixtures; 3 Packer-Tests PASS. .69-Archive bleiben
unverändert an bce9a47 gebunden, enthalten die spätere Packer-Korrektur NICHT.
Späteren main-Neubau deshalb NICHT bytegleich nennen; kein neues Checkpoint-ZIP.
Weitere reine Probe gemischter Nähte/Interfaces nicht erfolgreich, NICHT produktiv.
Alle übrigen Botanicals und anderen offenen Aufgaben bleiben Auftrag.

## 26.69 – erstes vollständiges Originalinventar als Druckdateien

Micro Peace Lily 6614217-1: 16 Positionen / 46 Originalexemplare / 15 Dateien,
0,3-mm-Düse (Nutzer kann sie einsetzen), PLA, Originalfarben. Alle finalen
Dateien erneut gelesen: 151813 ganze Bauteilmittellinien ohne Abstandstoleranz
innerhalb unabhängig rekonstruierter Originalreferenz, alle Quellen-/Datei-
hashes und Mengen/Farben/IDs geprüft. KEINE physische Passungs-/Montageabnahme.
Noch kein behaupteter real zusammengebauter Satz; ALLE übrigen Botanicals und
anderen Aufgaben weiter Auftrag. Vollständiges Druck-ZIP zusätzlich zum normalen
UPDATE-ZIP erstellen, kein Diffcheckpoint. .68-main-Neubau bytegleich, kein Reset.

Nur 53451: explizite Nutzerfreigabe gegenüberliegende Naht <=0,013mm, tatsächliche
Punktverschiebung <=0,0065mm, gegenseitig eindeutig/protokolliert. Alle anderen
Teile/Schnittnähte/Randstreifen bleiben <=0,01mm. Referenz prüft echte staged
Dateibytes vor atomarer Ausgabe, keine Aufweichung von Breite/Support/Budgets.
Exakte unverzweigte Quellketten erlaubt, keine angenähert geraden Kanten oder
Lücken begradigen. Kind-Chargen-Belege auf finale Zeilenindizes umgebunden.
Prüf-/Paketendstand im .69-Releasebericht; Details BOTANICALS-DRUCKPAKET-26.69.md.

## 26.68 – konkrete Bricks-Implementierung, weiterhin null Set-Freigaben

Exakte interne Quellkanten-Interfaces als separater, streng belegter 2D-Union-
Rueckfallpfad; keine neue Schliesskante/Koordinate/Mesh-Aenderung. Stuetzhilfen:
Loch-Schnittmengen anhand kompletter vorhandener Innenringe zerlegen, native
Paar-/Ergebnis-/Gesamtbudgets unveraendert, Randkontakte erhalten. 36 neue
Tests lokal und Shapely1.8 bestanden. 44 Gates / 513 unittest schliesslich
gruen, Makro 2078/2078, Golden23/Gen481/Audit82, 28 PDFs .68. 23 betroffene
Suiten nach der Ausgabesperre nochmals bestanden; Details im Releasebericht. 66792 erreicht echte Planung/G-Code,
ABER unabhaengiger Rohquell-Mittelpunktpruefer fehlgeschlagen: keine Ausgabe
als gepruefte Druckvorlage! Neue Interface-Kandidaten bleiben deshalb
auch im Produktionsbuilder ausdruecklich ohne Teil-G-Code gesperrt. 53451/60474/61252 weiter blockiert. ALLE Original-
Botanicals und uebrige offenen Aufgaben bleiben Auftrag, 0 fertige Sets.
Details: docs-notes/BRICKS-QUELLSCHNITTE-26.68.md. .67-main-Neubau bytegleich
bestaetigt, Arbeitsstand erhalten, kein Reset. Keine Hardwarefreigabe.

## 26.67: Smooth als echter SD-Druck

Lokaler Abschluss: 42 Gates schließlich grün / 477 unittest, Makro 2078/2078,
Golden 23/23, Gen Sweep 481/481, Audit 82/0 FAIL, alle 28 PDFs .67.
20 neue Smooth-Tests plus Shapely1.8; echter Default19-Reader complete/331Moves.
Initialfehler und Nachläufe erhalten, kein erfundener fehlerfreier Erstlauf.
.66 nach PR61 bei zwei grünen CI-Läufen gemergt, main-Neubau bytegleich.
Inventar-Freeze: 25 BLOCKED, 23 NOT_VERIFIED, 13 MISSING_INVENTORY; 0 Freigaben.
Weitere Ergebnisse bis main-Vergleich getrennt sichern, ZIP nicht überschreiben.
C39-09..12 global und Register #67 bleiben offen. Details verification-26.67.


Smooth-LCD startet jetzt eine separat erzeugte, bestaetigte Virtual-SD-Datei:
Haftbasis mit 2mm Brim auf L1 (maximal halber Testfeed), unveraenderte Messlinien
auf L2. Echte Pause/Weiter/Abbruch sowie Z/Fan im Hauptmenue Kalib SD Steuerung.
Gemeinsamer Fehlerhook `_FLOW_SD_ERROR` im eigenen virtual_sdcard bleibt Pflicht.
Ergebnis rechnet mit dem erfolgreich abgeschlossenen Snapshot, nicht spaeteren
Menueaenderungen. Kein Autostart und keine Hardwareabnahme. Allgemeiner Umbau
von PA/Temperatur/Retract/weiteren Kalibriermustern und ALLE Botanicals offen.
Details: `docs-notes/SMOOTH-SD-26.67.md`. Vollstaendig freigegebene Originalsets: 0.

## 26.66 – konkreter PA-Smooth-Fehler behoben, Gesamtauftrag offen

Nach jeder Leerfahrt zur naechsten Smooth-Messlinie jetzt 2mm Rueckzug
wieder ausgleichen; erste Linie nicht doppelt primen. E-Bilanz mit bewusstem
Altfehler-Gegenversuch in 6 Regressionstests, CI ergaenzt. Kein fertiger
allgemeiner Kalibrierungs-SD-/Brim-/Live-Regler-Umbau; C39-09..12 offen.
ALLE Original-Botanicals weiter Auftrag, vollstaendig fertig/freigegeben 0.
Eingefrorene Inventarqueue laeuft weiter; eingefrorener Zwischenstand:
61 Eintraege, 18 BLOCKED, 30 NOT_VERIFIED, 13 MISSING_INVENTORY.
26.65-main-Neubau hat dieselben bisherigen Dateibytes/-modi, aber 9 spaetere
Belegdokumente zusaetzlich: NICHT bytegleich, historische ZIP unveraendert.
Ab jetzt erst alle Quelldokumente einfrieren, dann nur ZIP/Sidecar committen;
spaetere Inventarbelege bis zum main-Vergleich getrennt unter releases/ sichern.
Details: docs-notes/KALIBRIERUNG-26.66.md; keine Hardwareabnahme.

## 26.65 – Originalplatte 3031 und gesicherte Arbeitsstand-Kontinuität

Exakte native Schnitte vorhandener disjunkter Stützmasken-Komponenten, keine
Quellvereinfachung und unveränderte native Paar-/Gesamtbudgets. 3031 Farbe71 x1
wirklich als G-Code gebaut und unabhängig gegen Rohquell-Mittelpunkte geprüft.
Bambus jetzt 24 statt 25 gesperrte Positionen; vollständig fertige Sets weiter 0.
ALLE Botanicals und alle übrigen offenen MASTER-/A38-/C39-Pakete bleiben Auftrag.
R76-Testfixture von realer Runnerlast isoliert, echte Hostwarnungen unverändert:
Makronachlauf 2078/2078, 34 lokale Suiten/Gates, 345 unittest-Fälle. Initialfehler
bleiben dokumentiert; Register #67 nicht pauschal abgeschlossen. Alle 28 PDFs65.
Stand/Remote/Vorfahren geprüft; Inventarprüfer auf 317 Git-Blobs eingefroren.
Details: `docs-notes/BRICKS-PAKETSTAND-26.65.md`, keine Hardwareabnahme.

## 26.64 – vollständiges Update-Paket; ALLE Originalsets weiter offen

Normaler UPDATE-Paketprozess wiederhergestellt, keine weiteren Diffcheckpoints
als Ersatz. Versionen/alle 28 PDFs konsistent, unveränderlicher Git-Snapshot,
CRC/SHA256-Sidecar. Native Stützmasken-Overlays begrenzt, keine Quellvereinfachung.
32 lokale Suiten/Gates; Makro 2078/2078, Golden 23/23, Audit 82/0 FAIL.
Drei alte Inventare unverändert 7/12/11 gesperrt; Feldblumen jetzt vollständiger
Bericht mit 10/20 gesperrten Positionen statt Signal 9. ALLE Botanicals bleiben
Auftrag; vollständig fertig/freigegeben weiterhin 0. Andere offene MASTER-/
A38-/C39-Aufgaben bleiben Implementierungsarbeit, keine bloße Hardwareabnahme.
Details: `docs-notes/BRICKS-PAKETSTAND-26.64.md` und Paketregeln dort.

## 26.63 – ALLE Botanicals; null vollständige Freigaben

Verbindlicher Umfang: ALLE Botanicals, nicht nur drei Inventare. Snapshot plus
beibehaltene Referenzen: 61 Einträge, 48 direkte Inventare, 2.883 Positionen /
21.039 Exemplare. Keine aktuelle Live-Katalog-Vollständigkeitszusage.
4 vollständige BLOCKED-Nachweise (3 alt + 1 neu), 2 neue Läufe Signal 9 und
unvollständig, 13 ohne direktes Inventar, 42 noch nicht vollständig geprüft.
Kein Nullteile-/Bundle-/Teilsatz-PASS. Vollständig fertig/freigegeben: 0.
Konservativer räumlicher Nahtindex; bei 39 echten Originalteilen exakt gleiche
korrigierte Dreiecke/Nahtstreifen, erheblich weniger sinnlose Kantenvergleiche.
299 Tests / 19 Suiten, daraus KEINE neue Originalfreigabe ableiten.
Code e518e8e / c43936b gepusht. Version bleibt 26.54. ZIP zusätzlich über
GitHub-Prerelease verlinken. Andere offene A38-/C39-/MASTER-Aufgaben bleiben
unerledigte Implementierungsarbeit, nicht nur Hardwareabnahme.
Details: `docs-notes/BRICKS-ARBEITSSTAND-26.63.md`.

## Bricks-Arbeitsstand 26.62 – Stützanker geprüft, keine neue Originalfreigabe

Stützwände zuerst unabhängig belegen, nur deren echte bereits gedruckte Beads
als Füllanker zulassen; unveränderte Luft-/Seitenabstände und Endreproof auf
endgültigen Modellbasen. Gezielte begrenzte Stützfüllungssuche mit Manifestbeleg.
279 Tests (17 Suiten), sechs Shapely-1.8-Gegenproben und zehn bisher zugelassene
Originalexemplare erneut rückgeprüft; letztere sind KEINE neuen Zulassungen.
Alle 56 Positionen / 447 Exemplare nochmals angefordert, 256 Quellhashes identisch.
Weiterhin 7/12/11 gesperrt, keine neuen Sperren und keine neuen Freigaben.
Erfolglose Rand-/Raster-/Reihenfolgeexperimente entfernt; numerische zusätzliche
Reparaturkandidaten nicht integriert. Kein vollständiges Set, kein Installer,
Version bleibt 26.54. Details: `docs-notes/BRICKS-ARBEITSSTAND-26.62.md`.

## Bricks-Arbeitsstand 26.61 – zehn weitere Originale rückgeprüft

Bereits gedruckte, zuvor unabhängig belegte Quellwände als reale Füllanker
nutzen, ohne Höhenpuffer. Nur ankerlose Füllenden innerhalb derselben Original-
kontur begrenzt verlängern; voller Beadsweep, Löcher, Grenzen und Pfaderhalt
geprüft. Alte Stützanforderung nach erfolgreicher Endprüfung nicht als fiktiven
Kopfkontakt behalten; alle endgültigen Modellbasen/Entnahmewege neu prüfen.
1941 hellgrau × 8 und 4733 lime × 2 wirklich als G-Code erzeugt/rückgeprüft:
47.568 Quellsegmente, null getestete Mittelpunkte außerhalb 0,002 mm.
265 Tests (16 Suiten) und zusätzliche Shapely-1.8-Gegenproben bestanden.
**Gesamtauftrag bleibt offen:** Narzissen/Tulpen/Rosen noch 7/12/11 Positionen
gesperrt; keine neuen Sperren. Kein Installationsupdate, Version bleibt 26.54.
Details: `docs-notes/BRICKS-ARBEITSSTAND-26.61.md`.

## Bricks-Arbeitsstand 26.60 – acht weitere Originale 49668 rückgeprüft

MODEL-Füllrichtung bei ankerlosen Füllbahnen begrenzt innerhalb desselben
Originalkerns neu wählen, freie Wände weiterhin ablehnen. Tatsächliche
Quell-Beads aktualisieren, alle Stützstarts und ggf. Gesamt-Abzug endgültig
neu prüfen. 49668 rot × 8 aus dem Rosen-Inventar wirklich als G-Code erzeugt:
10.440 Quellsegmente rückgeprüft, null getestete Mittelpunkte außerhalb 0,002 mm.
251 Tests (15 Suiten) und zusätzliche Shapely-1.8-Gegenproben bestanden.
**Gesamtauftrag bleibt offen:** Narzissen/Tulpen/Rosen noch 8/12/12 Positionen
gesperrt; keine neuen Sperren. Kein Installationsupdate, Version bleibt 26.54.
Details: `docs-notes/BRICKS-ARBEITSSTAND-26.60.md`.

## Bricks-Arbeitsstand 26.59 – Stützstarts und konkrete Original-Fehlerstellen

Neue Stützstarts nach echten Bahnen statt allein neuer Beadfläche erkannt;
Zwei-Anker-Stützbrücken behalten das PLA-Brücken-Kühlprofil. Leere
Vorgängerschicht liefert auch bei Shapely-2-NaN-Abständen keine Anker.
Begrenzte numerische Fehlerstellen für Quellkappen/Linienbreite/Offset bis in
atomare Originalsatzberichte erhalten. 239 Tests (14 Suiten) und zusätzliche
Shapely-1.8-Gegenproben bestanden. **Kein neues Originalteil freigegeben,
kein vollständiger Satz fertig.** Kein Installationsupdate, Version 26.54.
Details: `docs-notes/BRICKS-ARBEITSSTAND-26.59.md`.

## Bricks-Arbeitsstand 26.58 – 74 weitere Originalexemplare rückgeprüft

MODEL-Stützen zusätzlich mit nachgewiesenem Gesamt-Abzugsweg nach unten nach
Bett-/Brimfreigabe; Druckabstände unverändert. Abstandsflächenkonstruktion und
arithmetische Schnitt-Ereignisse korrigiert, Farbprüfung auf gleicher Ebene.
59443 × 69 und 87580 × 5 in den vier Original-Inventarpositionen tatsächlich
als G-Code erzeugt und gegen rohe Originaldreiecke rückgeprüft. **Gesamtauftrag
weiter offen:** Narzissen/Tulpen/Rosen noch 8/12/13 Positionen gesperrt, kein
vollständiger Satz fertig. Kein installierbares Update, Version bleibt 26.54.
Details: `docs-notes/BRICKS-ARBEITSSTAND-26.58.md`.

## Bricks-Arbeitsstand 26.57 – Originalanschlüsse statt pauschaler Sperre

Eindeutige lange/kurze Quellkantenabschnitte und enge koplanare Eckanschlüsse
numerisch zugeordnet (max. 0,01 mm, vollständig protokolliert). 3941 × 2 rot
und 3942c × 4 orange jetzt tatsächlich als G-Code erzeugt und gegen unveränderte
Originaldreiecke rückgeprüft. **Gesamtauftrag nicht fertig:** vollständige Sets
40646-1 / 40461-1 / 40460-1 noch 9 / 14 / 14 Positionen gesperrt. Kein neues
installierbares Update, Produktversion bleibt 26.54. Details: `docs-notes/BRICKS-ARBEITSSTAND-26.57.md`.

## Bricks-Arbeitsstand 26.56 – Gesamtauftrag weiter offen

Freigegebene eindeutige numerische Nähte bis 0,01 mm mit Einzelnachweis,
geclippte reale Ereignisflächen und vollständig nachgeprüfte Modellstütz-
Kandidaten. Sechs zuvor gesperrte Inventarpositionen zusätzlich bahnfähig;
15 ausgewählte Originalobjekte tatsächlich als G-Code rückgeprüft. **Kein
vollständiger Satz fertig:** 40646-1 noch 10/16, 40461-1 14/19 und 40460-1
15/21 Positionen gesperrt. Kein installierbares Update, Version bleibt 26.54.
Details: `docs-notes/BRICKS-ARBEITSSTAND-26.56.md`.

## Unveröffentlichter Bricks-Arbeitsstand 26.55

Startauflagen für Rundungen, genauere Ereigniskappenprüfung und offizielle/
Unofficial-Originalquellen in Arbeit. Kein Gesamtabschluss, kein neues Update.
Stand und offene Nahtentscheidung: `docs-notes/BRICKS-ARBEITSSTAND-26.55.md`.

## 26.54: Exakte Farbgrenzen und vollständige Originalsatz-Prüfung

Direkte Farbextrusion schneidet jetzt an berechneten Quellflächen-/PNG-Grenzen;
kleine gleichpalettige Farbinseln gehen nicht zwischen Abtastpunkten verloren.
Gegenläufige innere Nullkanten nur bei belegter Richtungsbilanz aufgehoben,
keine offenen Quellen repariert. Konkrete Lagen-/Quellhash-Diagnosen im Bericht.
Reale vollständige Inventare 40646-1 / 40461-1 / 40460-1 (447 Teile, 56 Positionen)
geprüft, weiterhin BLOCKED statt unvollständiger Druckausgabe. **Gesamtauftrag
Bricks/Botanicals bleibt offen**, einschließlich weiterer Startauflagen/Supports,
Originalgeometrie-/Detailfälle und Komplettabnahme; nicht nur Hardwaretests.
Details: `docs-notes/BRICKS-ORIGINALPRUEFUNG-26.54.md`.

## 26.53: Modellstützen und manuelle Quellfarben im direkten G-Code

Zusätzlich zu Bettstützen: senkrechte PLA-Modellstützen mit echten oberen und
unteren Luftschichten, nachgewiesener extrudierter Basis und seitlichem Zugang.
Zuschaltbare feste Quellfarben/PLANAR-PNG als tatsächlich getrennte Extrusionen;
normaler PAUSE-Parkweg, manuell laden/primen, bewusst RESUME. Kein automatisches
Entladen/Purgen oder Werkzeug-Raten. Farbhaut nur begrenzt abgetastet, nicht
pixelgenau. FIFO/Zweifachbindung/atomare Ausgabe erhalten. **Bricks insgesamt
bleibt offen:** allgemeine Originalgeometrie, weitergehende Supports/Dekors und
vollständige originalgetreue Botanicals-Sätze sind nicht durch diese Profile
abgenommen. Physische Abnahme separat, kein Test-Go.
Bedienung/Grenzen: `docs-notes/BRICKS-STUETZEN-FARBEN-26.53.md`.

## 26.52: Ganze Originalteilelisten als atomarer G-Code-Auftrag

32 Exemplare sind nur noch interne Chargengrenze. Gesamte bestaetigte Liste
wird begrenzt abgearbeitet und Teil/Farbe/Kopienzahl gegen echte G-Code-Objekte
abgeglichen. Gemeinsame Freigabe aller Platten mit BOM/Druckplan; bei gesperrten
Positionen Diagnosebericht statt scheinbar fertigem Teilsatz. Quellenrevision
ueber Chargen gebunden. Geschlossene orientierte Schnittueberlagerungen werden
ohne erfundene Kontur vereinigt. Kein Druckstart. **Gesamtauftrag noch offen:**
allgemeine Supports/Geometrie, Dekor-Filamentseparation, alle Botanicals-Saetze
und physische Abnahme fehlen weiter. `docs-notes/BRICKS-GESAMTAUFTRAG-26.52.md`.

## 26.51: Zuschaltbare Bettstützen im direkten Original-G-Code

Bricks-Teileliste: Stuetzen Aus (Standard) / Nur vom Bett. Begrenzte dichte
PLA-Stuetzen mit freiem senkrechtem Korridor, echtem XY-Abstand und einer
Luftschicht; keine Stuetzen auf dem Modell. Eigene SUPPORT-Extrusionen,
Kontaktbrim/Erstlage, gemeinsame Budgets, FIFO/STOP und Zweifachbindung.
AUTO bevorzugt geeignete Lagen ohne Stuetzen. Originalgeometrie unveraendert;
3001 Z_NEG jetzt mit zwei Originalinstanzen direkt als G-Code. Allgemeine
Supports/Dekorfarbseparation/Komplettsaetze und physische Abnahme bleiben offen.
Bedienung/Grenzen: `docs-notes/BRICKS-BETTSTUETZEN-26.51.md`.

## 26.50: Direkter Original-G-Code mit wählbarer starrer Drucklage

Bricks-Teileliste bekommt Original/Auto-sechs-Lagen und explizite Achslagen.
Nur echte Drehung, keine Skalierung/Spiegelung/Ersatzformen. Jeder Kandidat
braucht tatsächliche Bahn-/Druckraum-/Materialprüfung; neue Lagen zusätzlich
belegte ebene Quell-Auflage. Matrix/Instanztransformation im Manifest,
Lage in FIFO-Snapshot und LCD-Zweifachbestätigung, kein Auto-Start.
Gepinntes Original 3068b: aus zuvor abgelehnter Quelllage direkt ausführbare
umgedrehte Mengen-G-Codes. Supports/Dekorfarbseparation/Komplettsätze bleiben
offen. Bedienung/Grenzen: `docs-notes/BRICKS-DRUCKLAGE-26.50.md`.

## Verbindliche Nutzerkorrektur: Bricks muss G-Code erzeugen

Der Nutzer hat den 3MF-Fokus ausdrücklich korrigiert: Der Bricks-Generator
soll wie die anderen Generatoren direkt G-Code erzeugen. OBJ/3MF-Export und
der Verweis auf externes manuelles Slicing erfüllen diesen Auftrag NICHT.
Keine weiteren Export-/Textur-Zwischenreleases als Ersatz für diesen Druckpfad.

Der vorhandene native `make_bricks`-G-Code-Pfad ist nicht an die aktive
Originalkatalog-Teileliste angebunden. Diese Lücke ist Implementierungsarbeit,
nicht allein Feldabnahme. Original-IDs dürfen nicht auf generische alte
B2x4-/Figuren-Ersatzgeometrie umgedeutet werden. Quellteile müssen echte,
geometrisch passende Extrusionspfade ergeben; Mengen/Farben, gemeinsame FIFO,
Bestätigung, Abbruch, Brim/langsame Erstlage und normaler Druckjob-Lifecycle
gehören dazu. Kein Auto-Druckstart. Alte Ausgaben/Exportfunktionen erhalten,
aber nicht als erfüllten Bricks-Generator präsentieren.

Konkreter Auftrag und Abnahmekriterien: `docs-notes/BRICKS-GCODE-NUTZERKORREKTUR.md`
(von docs-notes aus `BRICKS-GCODE-NUTZERKORREKTUR.md`).
26.49 implementiert einen begrenzten direkten Original-G-Code-Pfad; allgemeine
Support-/Dekorfarbseparation und volle Botanicals-Saetze bleiben offen.
Bedienung/Grenzen: `docs-notes/BRICKS-GCODE-26.49.md` bzw. `BRICKS-GCODE-26.49.md`.

## 26.48: Planare Bricks-Originaldekoration (Teilstand)

Der gleiche 3MF-Platten-/FIFO-Pfad erhält jetzt unterstützte PLANAR-PNG-TEXMAP-
Dekorationen einschließlich BFC-/Unterteil-UV, Alpha über belegtem Grund-RGB,
ICC nach sRGB und separaten Quell-/Ableitungshashes. Keine Filamentseparation,
kein Repair/Slicing/Auto-Start. Andere Projektionen, Glossmaps, unbekannter
Alpha-Untergrund und unsichere/übergroße Quellen blockieren weiterhin.
Bedienung/Grenzen: `docs-notes/BRICKS-TEXTUREN-26.48.md` (von docs-notes aus
`BRICKS-TEXTUREN-26.48.md`). U46-01 und der übrige Backlog bleiben teilweise/offen.

## 26.47: Bricks-3MF und Oberflächendiagnose (Teilstand)

Originalmengen jetzt zusätzlich als farbgetrennte 3MF-Platten mit einzelnen
Build-Instanzen, belegten festen Flächenfarben und BFC-Quellorientierung.
LCD: Teileliste > 3MF Platten > 2x; README/Manifest mit Oberflächenbefunden.
Kein Solid-Repair, Slicing oder fertiger Original-/Botanicals-Komplettsatz.
U46-01 bleibt teilweise, übrige Aufträge unverändert. Bedienung, Grenzen und
Originalquellenbeleg: `docs-notes/BRICKS-3MF-26.47.md` (von docs-notes aus
`BRICKS-3MF-26.47.md`). 26.46 und alle älteren ZIPs/Audio bleiben erhalten.

## 26.46: Schablonenfüllung, Tools und Frame-Platten (Teilstand)

Neue Pfade/Abnahme/Grenzen: `docs-notes/TOOLS-UND-PLATTEN-26.46.md` und
`NUTZERAUFTRAEGE-26.46.md`. Originalmengen-OBJ-Platten sind kein geslicter
Bricks-Komplettsatz. Blocks/Mold unter Pre-Print/Tools, Offset im Elternmenü;
zusätzliche reale Einzel-Gcode-Adapter, keine erfundene Multifile-Semantik.
Schablonen füllen tatsächliche Materialmasken, Bands=1 zusätzlich. Frame-Liste
prüft reale Gruppenpfade inkl.Rückteile/Brims vor Add; keine pauschale Jobzahl.
Gemeinsame Erstlagenbremse und mehrere Kontaktbrims, globale Brim-Abnahme und
weitere SD-Kalibrierungen ausdrücklich weiter offen. Audio/alte ZIPs erhalten.

## 26.45: Achsen-Diagnose und erweiterte Quellenprüfung

CALIBRATE_STEPS-Laufzeitfehler (falsche Sektionen/steps_per_mm/M92) repariert.
XYZ ist jetzt bewusst read-only: Abweichung und vorhandene rotation_distance,
keine Messdruck-Autokorrektur. LCD-Referenzeditor bewegt nichts mehr und plant
kein SAVE_CONFIG; Ergebnis/Hardwarehinweis auf dem Display. Quellensuche
rekursiv auf neuere Register/Codekommentare/Stubs erweitert, keine Kandidaten
pauschal erledigt. Neu geprüfte Befunde S45-01..05 samt Akzeptanz/Resten:
`docs-notes/ACHSEN-UND-QUELLEN-26.45.md` bzw. `ACHSEN-UND-QUELLEN-26.45.md`.
Alle REGISTER-/A38-/C39-/Analyse-Aufträge bleiben aktiv; weitere SD-Muster,
Settings/Resultatgültigkeit und Originalmontagen sind weiter Implementierung,
nicht nur Feldabnahme. 26.44 und ältere ZIPs unverändert erhalten.

## 26.44: FLOW-Startfenster gegen Legacy-Eingriff reserviert

Zusaetzlicher Schutz vor dem ersten _FLOW_SD_BEGIN: der native SD-Reader setzt
print_stats bereits vor der ersten Dateizeile auf printing und gibt den Reactor
frei. _STATE_WATCHER reserviert nun auch dieses kurze Fenster fuer FLOW, ohne
Legacy-Dialog/Heiz-/Homepfad einzuschieben. Eigener Negativmutationsnachweis;
aktive FLOW-SD-Suite jetzt 20 Methoden. 26.43 bleibt unveraendert archiviert,
26.44 ist das empfohlene Paket. Alle Grenzen/offenen Aufgaben aus 26.43 bleiben.
Details: `docs-notes/FLOW-START-26.44.md` bzw. `FLOW-START-26.44.md`.

## Stand 26.43: erster echter FLOW-SD-Stream, Abnahme bleibt geteilt

FLOW_PRINT_CREATE baut ueber dieselbe globale FIFO eine ausfuehrbare, versiegelte
SD-Datei mit eingefrorenen Werten. Expliziter LCD-Start (2x), frisches Mesh,
kooperatives Heizen, normaler print_stats/Layer/SD-Fortschritt sowie echte
Pause/Weiter/Z/Fan/Cancel-Routen und Cleanup implementiert. Die .42-Vorpruefung
und alle alten Muster bleiben erhalten. Details: `docs-notes/FLOW-SD-26.43.md`
(bzw. `FLOW-SD-26.43.md` innerhalb docs-notes).
**Keine volle C39-09..13-/Hardwareabnahme:** Homing/Mesh nur an nativen
Befehlsgrenzen abbrechbar, kein sofortiger physischer MCU-Stopp. Stationaere
Pause ohne Parken, Haftung/Probe/MCU-Nachlauf am Zielgeraet noch zu pruefen.
Andere Kalibriermuster weiterhin mit eigenem Altgeometrieorakel zu migrieren;
Material-/Hardwarevererbung und Resultatgueltigkeit separat. Alle aelteren
Analyse-/REGISTER-/Botanicals-/RC-/Audio-Auftraege bleiben offen.

## Aktueller Sicherungsstand 26.42: FLOW-Vorpruefung in der globalen Queue

Workspace unveraendert .41 vorgefunden, sauber auf dessen Main-Merge gefast-forwarded.
Neue FLOW_PLAN_CREATE-Anbindung beider Engines an echte FIFO/Idle/RAM/STOP samt
atomarem, nicht druckbarem Pruefpaket. LCD: Plan erstellen + Status/Entsperren,
Doppelklick bindet Parameter UND Hardware. Alter FLOW_TEST unveraendert per
Konsole erhalten, nicht mehr versehentlich direkter LCD-Druckstart.
**Noch kein Virtual-SD-Druckjob!** C39-09..13, Start/Mesh/Overrides, Z/Fan/Pause/
Cancel/Cleanup und alle alten Register-/Analyse-/Botanicals-/RC-/Audio-Reste
bleiben Implementierungsauftraege, nicht still auf Feldtests verschoben.
Details: `docs-notes/FLOW-QUEUE-26.42.md` bzw. `FLOW-QUEUE-26.42.md` in docs-notes.

## Sicherungsstand 26.41: Wiederherstellung und FLOW-Geometriepilot

Workspace erneut alt vorgefunden; zuerst gesichert, dann sicher auf .40/Main-Merge
fast-forwarded. Originaldateien unter `docs-notes/recovery-26.41/` (seit 26.12.2026 ausgelagert, siehe `docs-notes/ENTFERNTE-DATEIEN-INDEX-2026-12-26.md`) und
Hashinventar erhalten, nicht blind zurueckspielen. Kein Reset/Force-Push.

`tools/r2_flow_plan.py` liefert eingefrorenen Parametersnapshot, gleiches hohles
FLOW-Messmuster plus kontaktierenden 2mm-Brim/50%-Erstschicht und Grenzpruefung.
**Nur Offline-Bibliothek, BLOCKED_INTEGRATION, keine druckbare Datei.** Aktiver
FLOW_TEST und beide Engines rufen sie noch nicht auf. Queue, sicherer Start/Mesh,
LCD- und echte Virtual-SD-Pause/Z/Fan/Cancel samt Cleanup bleiben zu implementieren.
C39-09..13 und der gesamte alte Backlog bleiben offen. Keine Hardwareabnahme.
Details: `docs-notes/FLOW-PILOT-26.41.md` (von docs-notes aus `FLOW-PILOT-26.41.md`).

## Nutzerumfang 26.40: neue Kataloge OHNE Backlog-Reset

Neue Anhänge erweitern den Auftrag, sie ersetzen keine alten Aufgaben.
REGISTER-81, A38-01..24 samt Analyse-Quellenindex und C39-01..13/B39-ALL bleiben
verbindlich. Insbesondere echte steuerbare Kalibrierungs-SD-Jobs/Mesh/Brim sind
weiter Offline-Umbauarbeit, nicht auf Feldabnahme verschoben.

.40 integriert die gelieferten Rebrickable/LDraw- und RC-Quellenadapter,
SQLite-/Seitenkatalog, getrennte persistente Teilelisten, Originalmesh-OBJ/BOM-
Export und die bestehende globale Generatorqueue. Aktiver alter nativer
Bricks-Katalog/Figurenzweig deaktiviert, alte Daten/Consolefunktionen erhalten.
Quell-Setinventar ist NICHT Originalmontage oder druckfertiges Komplettkit;
RC-Quellenkollektionen noch ohne verifizierte Kit-BOM. Keine Vollerledigung.

Verbindlicher Vertrag: `docs-notes/GENERATOR-GRUNDREGELN.md`.
Umfang, Einrichtung, Bedienung, Limits und Reste: `docs-notes/KATALOGE-26.40.md`.
Zusätzlich A38-06-Teilbug repariert: globales STOP/SKIP auch im Busy-Yield-Warten.

# AGENTS.md — Einstieg für Coding-Agenten (Codex, Claude, …)

Dieses Repo ist das **R2-D2 Ender-3 Klipper-Makrosystem** des Nutzers
(Modded Ender-3: SKR Mini E3 V3.0, Linear Rails, Dual-Z parallel,
BMG Direct Drive, MicroProbe, 12864-LCD, Mainsail). Sprache des Projekts ist
**Deutsch** (Doku, Menüs, Meldungen) – Antworten an den Nutzer auf Deutsch,
du-Anrede, technisch präzise, ohne Fülltext.

## Nutzerprioritaet nach 26.38 / Teilpaket 26.39

`KALIBRIERUNG-NUTZERBEFUNDE-26.39.md` zusaetzlich lesen. Kalibrierdrucke muessen
wirklich als Druckjobs abbrechbar sein, Babystepping und Live-Fan erlauben,
Mesh nutzen und langsame erste Schichten/Brim erhalten. Alte direkte Makros
sind das NICHT; .39 repariert nur die konkret belegten Teilpfade, nicht mit
mode=printing eine falsche Sicherheit behaupten. C39-09..12 als Naechstes.
Botanicals: Nutzer will ALLE originalgetreu, Referenzzuordnung selbst bearbeiten.

## Vorrangiger Einstieg 26.38

Die Branch-/Versions-/Merge-Angaben im folgenden älteren Stand sind historisch.
Aktiven Branch und Remote immer prüfen, nie auf den dort genannten alten Branch
wechseln. `.37` ist bereits gemergt; `.38` bearbeitet Analyse-Restaufträge und
die verbindliche Botanicals-Originaltreue. Aktuelle Nachweise stehen in
`docs-notes/RELEASE-26.38-VERIFICATION.md`; nächste freie Nummer stets anhand
der vorhandenen ZIPs ermitteln, keine alte ZIP überschreiben.

Bei zurückgesetztem Workspace: Änderungen inkl. ungetrackter Dateien erst
sichern, Remote/Historie nachladen, sicher fast-forward/mergen. Kein Reset,
Force-Push oder blindes Wiederanwenden alter Patches. Die alte Workspace-
Differenz war mehrfach identisch zur erhaltenen .33-Recovery-Sicherung.
Aufgabenführung: REGISTER-81 plus ANALYSE-RESTAUFTRAEGE-26.38 und MASTER-TODO
zusammen lesen. Nutzer hat ZIP/Commit/Push/**Merge nach grünen Checks** beauftragt.
Botanicals: keine native Ersatzkonstruktion als fertigen Originalnachbau anbieten.

**Wenn der Nutzer „mach einfach weiter" sagt:** lies der Reihe nach
1. zuerst dieses Dokument (Aktueller Stand, Regeln),
2. `git status --short --branch` + `git log --oneline -3`,
3. `docs-notes/MASTER-TODO.md` (die **einzige** Aufgabenliste),
4. `docs-notes/OFFENE-FRAGEN.md` (Entscheidungen, die auf den Nutzer warten),
5. `docs-notes/UEBERGABE.md` §6 (Erste Schritte).

---

## Aktueller Stand (2026-11-26, Release R2-2026-11-26.26)

- **Aktiver Session-Branch:** `arena/6ce4402e-onmachinedesignstudio`.
  **HEAD = `2dd9e07` (Release 26.24)** — lokal == Remote, gepusht.
- **Release-Stand:** **R2-2026-11-26.26**. Trackte Release-ZIPs:
  `26.1` … `26.26` (alle im Repo, Download-Links im PR/Repo-Bereich).
  **Nächste Release-Version: 26.27.**
- **26.25/26.26 Inhalt:** **Range-Error-Fix** (R286-Regression durch
  `442e17d` restauriert: Engine-Start-Clamp, Watcher-Pre-Scan `sp`→`src_path`
  + Duplikation entfernt, Makro/LCD-Clamps) + **STL-Entfernung wiederhergestellt**
  (R2.14-Entscheidung war durch `442e17d` regressiert: Engine/Makro/Menü/CLI
  restauriert auf OBJ-only) + **Range-Excerpt-PRINT_END als letzte Zeile**.
- **Inhalt 26.24:** **R271 Toolchain-Absturz-Fix** (Wurzel:
  `TypeError: apply_scale() got an unexpected keyword argument 'scale_xy_mid'`
  — Adapter `tools/toolchain_steps.py:104–127` vs Engine `tools/r2_postproc.py:27861`)
  + **R285 ScaleXY-Middle** (`apply_scale` auf 3 Z-Punkte Bottom→Middle→Top
  mit bezier/linearer Interpolation; Middle X/Y + Position + Curve; LCD-Menü
  `__midx/__midy/__midpos/__midcurve`, Registry, `TOOL_VAR_MAP`, Web-Menü exportiert
  sha `a72f17d5508fb527`). Verifizierung: `test_toolchain.py` 61/61,
  `test_toolchain_steps.py` OK, config_validator sauber, 4 Real-Chain-Läufe grün.
- **Engine:** **EINE** Engine — `tools/r2_postproc.py` == `tools/r2_postproc_next.py`,
  SHA256 `3bac7032ba7e910ccf0b4cf343824ad6efcb8432b5d27757b4da6f6c06cb25fb`.
  Switch-Makros (`R2_POSTPROC_SWITCH`) sind No-Op. **NICHT löschen.**
- **LED-Entfernung:** **alle LED-Verte komplett entfernt** (Commit `e6f5585`);
  Inventar: `docs/LED_LEGACY_INVENTORY.txt`; WebUI-Fake-Farbeffekte ebenfalls entfernt.
  Werkzeug: `tools/strip_leds.py`.
- **Erledigt 26.15–26.23:** STL-Export entfernt (OBJ-only), LCD-Umlaute transliteriert,
  Live-Tuning-Variablen in `_STATE`, Menu-Sync-Guard, `gcode_shell_command`
  (`command: bash <path>` ist korrekt — Klipper-native/KIAUH führt Shell-String via
  `subprocess.Popen` aus), TASK-TRACKER.md.
- **Offene Funktionsbugs (Prioritätsreihenfolge):**
  (1) **Range-Tool „Range error"** (blauer Bildschirm; **NIEMALS „Range Rover"** —
  das war ein Versprecher) → (2) Texturing-Verzerrung → (3) Velocity-Live-Tuning-Runtime
  → (4) Feature-Listen → (5) Druckgeschwindigkeit. ScaleXY-Middle + Toolchain-Absturz
  sind **behoben**.
- **Die AUTORISATIVE Aufgabenliste für Agenten:**
  **`docs-notes/HANDOVER-TASKS.md`** — vollständige, kommentierte Aufgabenliste
  (TEIL A erledigt / TEIL B Prioritäten / TEIL C offen + Feld / TEIL D Ideen),
  mit Commit-Beleg, Grundregeln und dem **einzigen Handover-Prompt** für den
  nächsten Agenten. Daneben `docs-notes/TASK-TRACKER.md` (46-Punkte-Rekonstruktion
  + Änderungsprotokoll).
- **Der Drucker ist im Umbau** — keine Hardware-Tests, keine Feldabnahme,
  keine `printer.cfg`-Änderungen ohne explizites Go + Test-Fenster.
- **NICHT verwechseln:** Dieses Repo ist **nicht** auf `main` mergiert in dieser
  Session — PR **#34** ist offen (Branch `arena/6ce4402e-onmachinedesignstudio`).
  **Merge erst nach Nutzer-Go.**

## Bindende Regeln (nicht verhandelbar)

1. **Evidenz vor Behauptungen.** Jede Aussage mit Code-, Test- oder
   Log-Fundstelle. Ungeprüfte KI-Texte sind kein Beleg.
2. **Aufgabenlisten:** `docs-notes/HANDOVER-TASKS.md` ist die **aktuelle,
   priorisierte Aufgabenliste** (TEIL A–D + Verifizierungsprotokoll) — beginne
   dort. `docs-notes/MASTER-TODO.md` ist die **historische, vollständige
   Rekonstruktion** aller Nutzer-Forderungen (Stand 19.3/V7) — sie bleibt
   als Vollständigkeitsdokument erhalten, wird aber nicht mehr als Arbeitsliste
   genutzt. Erledigt wird in beiden abgehakt + mit Commit genannt.
   **`OFFENE-FRAGEN.md`** listet nur, was auf eine Nutzer-Entscheidung wartet.
3. **Kein Hardware-Anspruch ohne Feldnachweis.** „Am Drucker getestet"
   nur, wenn der Nutzer es bestätigt hat. Sonst: „offline geprüft".
4. **Originalschutz.** Nutzer-Dateien (`printer.cfg`, Quell-G-Code) nie
   ungefragt ändern; `printer.cfg` nur Vorschläge, nie anwenden ohne Go.
5. **Paket ohne `analyse/`.** Release-ZIPs enthalten nur getrackte
   Produktdateien (`git archive`), Präfix `klipper-e3-r2d2/`. Nach einem
   Merge `git fetch origin main` + ZIP aus `origin/main` neu bauen.
   SHA256 gehört in die `.sha256`-Sidecar und den PR-Kommentar, **nicht**
   in committed Doku.
6. **Nie direkt auf `main` pushen.** Arbeit auf dem Session-Branch,
   danach PR. Merge erst nach grünem CI + Nutzer-Go (Nutzer noch nicht
   final entschieden: OFFENE-FRAGEN, Frage 8).
7. **Offline arbeiten.** Keine Hardware-/Netzwerk-Kommandos gegen den
   Drucker; keine echten Geräteaktionen.
8. **Keine Fantasie-Grafiken** (D6): jede Abbildung aus echten Algorithmen/
   Parametern abgeleitet; Rechtschreibung im Bild korrekt.
9. **TESTANLEITUNG/Makros:** vor Release serielle Vollbatterie fahren
   (siehe unten) und Ergebnis mit Commit dokumentieren.

## Das ist das Projekt (Kurzkarte)

| Bereich | Inhalt |
|---|---|
| `macros/` | Klipper-Makros (01_state, 07_start_confirm, 08_print_start_stop, 10_live_tuning, 12_maintenance, 17_generator, …). `01_state.cfg` trägt `variable_version`. |
| `menus/lcd_menues.cfg` | Das LCD-Menü (Pre-Print, Live Tuning, Generators, Maintenance, System). GENERATORS_TOOLS.pdf liest die Zeilen daraus. |
| `web/` | WebUI-Komponente (r2_menu.py etc.). |
| `tools/` | ~130 Python-Module: Generator-/Postprozessor-Engine (`r2_postproc.py`, Kernfunktion `process`), RE-Analyse (`gcode_re.py`), Tests (`test_*.py`, `r*.py`-Checks), PDF-Builder (`make_*_pdf.py`). |
| `tools/r2_postproc_next.py` | Eingefrorene Vorgängerversion (byte-gleich zur Stable beim Kopieren); Guard-Tests. |
| `presets/toolchain/` | Beispiel-Toolchain-Presets (R259): der Watcher seedy `scale-twist.json` beim ersten Start in den Gcodes-`Toolchain/`-Ordner; Nutzer-Presets sind gewöhnliche JSON-Dateien (SD-Browser-Pick). |
| `testfixtures/` | `.gcode.gz`-Fixtures: `rose_215c_pla` (5 MB Orca), `bigrose_020mm`, `stringart3d_generic`. Golden Master. |
| `slicer/` | CURA/ORCA Feature-Listen + Parser (Referenz für Feature-Tags). |
| `docs/` | Freigabedokumente: RELEASE_*_REPORT, TOOLS_INVENTORY, FEATURE_TAGGING.md, SHUTDOWN_REGISTER, LCD_MENU_PORTABILITY, WEBUI_MOONRAKER, STRINGART_DESIGN, frame_design. |
| `docs-notes/` | Internes: MASTER-TODO, OFFENE-FRAGEN, UEBERGABE, PRINTER-CFG-AUDIT, MANUAL-CODE-ABGLEICH. |
| `analyse/` | **137 git-getrackte** Dateien: Abgleich/Crosswalk/Disposition, TSVs, Evidence-Logs, Probe-Scripts. **Im Release-ZIP bewusst NICHT enthalten** (Paket ohne analyse/). Bleibt für Agenten im Repo verfügbar. |
| `analyse/uebergabe-quellen/` | Bereitgestellte Quelldokumente und SHA256SUMS sind getrackt und stehen nach einem Clone zur Verfügung. |
| `backups/` | `r2_postproc_R2-2026-11-13.1_V1.py` (Notfall-Referenz) + SHA256SUMS. |
| `printer.cfg.example` | Vorlage; die echte `printer.cfg` ist ein Nutzerartefakt (Felddatei). |
| `releases/` | Nur lokale Artefakte (gitignored): finale Update-ZIPs + `.sha256`. |
| Root-PDFs | Geshipped Docs (MANUAL, FEATURE_TAGGING, TEXTURING, GENERATORS_TOOLS, CUTSPLIT, CREATIVE_POSSIBILITIES, …). |

## Quellen-Hierarchie (geklärt mit dem Nutzer, 2026-11-18)

Maßgeblich ist **`R2-D2 – Gesamtbriefing für die Coding-GPT.md`**
(im Repository unter `analyse/uebergabe-quellen/`).

| Datei | Rolle |
|---|---|
| Gesamtbriefing (Coding-GPT) | **Maßgeblich.** Enthält alle Ergänzungen 20–31 (Toolchain, Ausgabemodi, Queue, Objektmodell, STL-Export §24, Extrusionskompensation §25, Texture-Innenwand §26, Range §27, RE-Strategie §28, Migrationsdisposition §29, Prioritäten §30). |
| `R2_Vollstaendiges_Startbriefing_Coding-KI_finalizedByGemini.txt` | Frühere Fassung desselben Dokuments (STL dort §5.21). Nur Referenz. `766a0bc…` |
| `GCode_Reverse_Engineering_Masterkonzept.md` | Der Grundgedanke (Konzept), nicht der Implementierungsplan. `c5a1400…` |
| `Reverse Engineering von G-Code Geometrien.md` | Detaildokument. `8db2965…` |
| `slicer-families.md` | Nutzer-Recherche, absichtlich umfassend (Feature-/Musterlisten + Mathematik) — **ungeprüft**, als Ideenquelle nutzen, jede Behauptung vor Verwendung verifizieren. `aa1aece…` |
| `Giessformen generieren.md` | Nutzer-Recherche (AI-Notiz) zum Gießformen-Generator — **ungeprüfte Ideenquelle** für MASTER-TODO J2 (Multi-Part-Teilung, Negativform, Parameterstruktur, direkte G-Code-Erzeugung). `ff780b3e…` |
| `KI in Klipper integrieren.md` | Nutzer-Recherche (AI-Notiz) zur 3D-KI-Brücke (HF-Spaces-API, Spracheingabe, Mainsail-navi.json) — **ungeprüfte Ideenquelle** für MASTER-TODO J6. `90907f56…` |
| `Potential performance& compatibility issues.md` | Nutzer-Analyse zu Risiken (MCU-Shutdowns, Kompatibilität, Ressourcen) — **ungeprüft**, Hinweise kein Auftrag. `9eeb66f…` |
| `my_printer.cfg.txt` | **Die echte printer.cfg des Nutzers** (SKR Mini E3 V3.0 etc.) — für Audits/Tests lesend nutzen, nie ändern ohne Go. `f3b6e3d…` |
| `GCode_Reverse_Engineering_Master_Spezifikation.md` | **Existiert nicht** (nie bereitgestellt). Nicht annehmen, nicht suchen, nicht ersetzen. |

Fehlende Quelldokumete sind im Manifest **nicht** ersetzt: SHA256SUMS listet
was vorlag; alles mit Datei im selben Ordner ist byte-geprüft.

## Release-Prozess (Kurzform)

1. Änderungen auf dem Session-Branch; serielle Gates fahren:
   `python3 tools/macro_render_test.py` (aktuell 2103/2103),
   `python3 tools/r81_golden_check.py`, `python3 tools/r199_zip_check.py <zip>`,
   `tools/r165_doc_check.py`, `tools/r166_template_check.py`,
   `tools/r142_spell_lint.py`, `tools/r197_gen_sweep.py`,
   `tools/r232_preset_audit.py` — alles grün oder nichts mergen.
2. Doku: Release-Bericht `docs/RELEASE_<version>_REPORT.md`
   (explizite **Nicht-Behauptungen** festhalten), `TOOLS_INVENTORY`,
   MASTER-TODO abhaken.
3. Commit → Push → PR (`gh pr create`) → CI abwarten (grüner Status
   erforderlich) → Merge mit Nutzer-Go.
4. **Danach** `git fetch origin main` und das finale ZIP aus `origin/main`
   neu bauen (`git archive`), r199-Check, `releases/` ablegen +
   `sha256sum` in `.sha256` schreiben + im PR-Kommentar nachreichen.
5. Fertiges ZIP samt SHA256-Sidecar wie neuer beauftragt versionieren und mit
   `present_file` übergeben. Neuerer Vertrag: `docs-notes/RELEASE-PAKETREGELN.md`.

## Umgebung & Werkzeuge

- Python-PDF-Toolchain: `reportlab`, `pypdf`, `Pillow`
  (ggf. `pip install --break-system-packages …`; DejaVu-Fonts unter
  `/usr/share/fonts/truetype/dejavu/`).
- PDFs neu bauen: `python3 tools/make_<name>_pdf.py` — jede PDF-Datei im
  Repo ist gebaut, nicht gemalt (D6).
- Das 5-MB-Fixture `testfixtures/rose_215c_pla.gcode.gz` ist der
  Standard-Ground-Truth für Geometrie-/RE-Arbeit.
- Keine Netzwerkzugriffe auf den Drucker; GitHub nur über `git`/`gh`.
- `releases/` und `SESSION_STATE.md` sind gitignored — keine
  Zwischenstände committen.

## Entscheidungen und nächster Einstieg

D1: Ja. Gesamtprüfung: beauftragt. Alle Uploads einschließlich RE-Recherche,
Slicer-Familien und Performance-Hinweisen berücksichtigen; Hinweise vor
Übernahme prüfen, nicht ignorieren. printer.cfg lesend für Offline-Tests erlaubt.
PDF-Ausbau zurückgestellt. Druckertests bleiben bis zur Bereitschaft gesperrt.
Nächster Arbeitsschritt: Gesamtbriefing-spezifische Anforderungen mit dem
bestehenden Abgleich zusammenführen, anschließend STL-Testlücken bearbeiten.
Die bisherige B/C-Einteilung ist vorläufig, nicht einzeln vollständig belegt.
STL-Prüfer `tools/stl_audit.py` und 5 Mesh-Tests sind implementiert;
3 vorhandene E-State-Tests bestehen ebenfalls. Zwei gestapelte Bahnen
reproduzieren doppelte Grenzflächen (2) und nichtmannigfaltige Kanten (5).
Erster neuer Oberflächenbaustein: `tools/contour_mesh.py` (gerades Prisma mit
konkaver Außenkontur und expliziten Durchgangslöchern), plus `loft_mesh` für
positive gleichförmige Skalierung und Verschiebung über mehrere Höhen;
16/16 analytische Tests. Kein Anschluss
an den aktiven Exporter. Details/Grenzen in `analyse/STL-EXPORT-AUDIT.md`.
Read-only Anbindung: `tools/gcode_contours.py` nutzt den bestehenden Shadow-Parser
für exakte geschlossene planare Bahnen samt Zeilen-/E-/Tool-Herkunft (7 Tests).
Rose-Felddatei: strikt 0 Konturen/148529 unbekannte Records; mit explizitem
`--klipper-passive` nur START_PRINT (Zeile 95) unbekannt, aber weiter 0 Konturen.
45285 nichtplanare Extrusionsbewegungen werden erkannt; 4 Bewegungen haben
noch unbekannte Koordinaten. 12 Integrationstests inklusive Rose bestanden.
Kein geratenes START_PRINT-Endergebnis: Modus/Position erholen sich nur durch
nachfolgende Dateibefehle. Parseroptionen stehen im Bericht.
Neue Bahnevidenz: `tools/path_evidence.py`, in `gcode_contours` integriert.
Rose: 708 zusammenhängende Extrusionspfade, 137975 Segmente; 480 planar,
228 nichtplanar, 336 XY-Endabstände <=0,1 mm ohne exakten 3D-Schluss.
Längste Bahn Z10,2→10,4, Zeilen 39269–39869, 601 Segmente, XY-Lücke 0,03585 mm.
5 neue Tests plus 36 bestehende lokal grün; Rose-Zahlen als Regression gesichert.
Opt-in `--seam-gap-mm` erzeugt jetzt explizite planare Nahtvorschläge:
`tools/seam_reconstruction.py`, vorhandene Punkte unverändert, nur neue
Schlusskante mit gemessener Länge. Keine Z-Projektion; kein STL.
Rose bei 0,1 mm: 55 Vorschläge, maximal 32 gespeichert; darunter Brim!
Diese Zahl ist KEINE Modell-/Exportabnahme. 6 neue Tests bestanden.
Marker-Provenienz ergänzt (`contour_context.py`): dateilokaler Objektname
und START-Zeile an Pfaden/Nahtvorschlägen; ungültige Marker löschen Zugehörigkeit.
Feature-Rollen bleiben Hinweise: Hilfsgeometrie ausgeschlossen, Außenwand
unverifiziert. Rose: 22 Hilfs-, 76 Außenwandhinweise, 610 unklassifiziert.
5 neue Tests + bisherige 57 bestanden. Keine geometrische Objektvalidierung.
Physischer Konturbaustein: `physical_contours.py` (explizite konstante Breite,
konvexe Ringe, Gehrungsecken; außen +w/2, Loch -w/2). 7 neue analytische Tests,
insgesamt 69 lokal bestanden. Konkave/variable Breiten bleiben abgelehnt.
Stadium-Breitenformel nur mit bekannten effektiven E-mm/Schichthöhe, kein Messwert.
Offline-Vorschau jetzt durchgängig: `tools/contour_preview.py` liest G-Code,
wählt explizite Vorschlagsindizes und baut ein konstantes konvexes Prisma mit
Loch, expliziter Breite/Z-Grenzen, STL-Prüfung und .stl.json-Provenienz.
Kein Überschreiben, kein automatischer Höhenbeweis, kein aktiver Exportwechsel.
6 neue Tests (inkl. kompletter G-Code→STL-Kette), insgesamt 75 lokal bestanden.
Konkave Ringe ergänzt: `offset_simple_centerline` erhält L-/U-Formen nur bei
bewahrter Topologie (Gehrungsecken, gleiche Eckorientierung, keine
Selbstdurchdringung/Umkehr). Kerben-/Armzusammenfall wird abgelehnt.
Vorschau nutzt jetzt den allgemeinen Weg; `offset_convex_centerline` bleibt.
5 neue Tests, insgesamt 80 lokal bestanden.
Mehrere Inseln/Flächen: `prism_set_preview`/`--group OUTER[:HOLE,...]` bauen
mehrere getrennte, paarweise boundingbox-disjunkte Schalen in eine STL;
Komponentenzahl muss Gruppenzahl entsprechen. Innerhalb einer Gruppe gelten
gemeinsamer Objektmarker, Ebene und Tool; zwischen Gruppen dürfen Objektnamen
abweichen (Mehrobjektdruck, wird protokolliert). 7 neue Tests, 87 gesamt.
Ebenenstapel ergänzt: `stacked_prism_preview`/`stacked_preview_from_report`
verbinden Schichten mit EXAKT identischen Outlines über lückenlos vorgegebene
Höhenbänder zu einem Prisma über Gesamthöhe (eine Schale pro Insel).
Abweichende Outlines, Lücken/Überlappung, nicht steigende Ebenen, Toolwechsel
werden abgelehnt; Provenienz jeder Schicht bleibt erhalten. 5 neue Tests,
92 gesamt lokal bestanden. Kein CLI für Stapel, keine Flächenvereinigung.
Reale Höhen-/Breitenevidenz: `plane_statistics` misst Z-Ebenenabstände pro
Objekt (Rose: 7 planare Ebenen .2→24,0, fünf 0,2-Schritte, dann Sprung 22,8 —
Vase-Modus, Spiralwände sind nichtplanar und fehlen bewusst als Ebenen).
`--assume-layer-height-mm` ergänzt Stadion-Breitenschätzungen unter expliziter
unverifizierter Annahme (Rose bei 0,2: Außenwandhinweise 0,322–0,910 mm,
Brim ~0,6, 108 unstützbare Querschnitte). 5 neue Tests, 97 gesamt.
Nichtplanare Spiralbahn: `spiral_rings.py` tastet monotone Vase-Wände mit
explizitem Pitch (Höhe je Umdrehung, Aufruferangabe) und N Proben je Umdrehung
ab; Ringe mischen Höhen innerhalb des Bandes, Sehneninterpolation, Mittellinie
ohne Breite, nie exportfertig. Anfangs falscher Ansatz (Höhenschnitt) verworfen:
eine monotone Spirale schneidet jede Höhe genau EINMAL. 6 neue Tests, 103 gesamt.
Punktretention für nichtplanare Pfade: opt-in `--retain-nonplanar-points`
behält maximal 4 längste Pfade mit je höchstens 1024 Punkten (Eviction der
kürzesten). Rose: 4 Pfade (599/599/602/602 Punkte), längster Zeilen 39269–39869
Z10,2→10,4. Erste echte Ringprobe: Pitch 0,2, 64 Proben → 1 Ring (Band bis
10,396875), 32 Proben werden als selbstschneidend abgelehnt (Untertastung).
Kein Breiten-/Mesh-Schritt. 4 neue Tests, 107 gesamt lokal bestanden.
Ring-zu-Mesh: `ring_wall.py` näht aufeinanderfolgende Ringe gleicher
Probenzahl zu einer OFFENEN Wandfläche (Vierecke je Probenpaar, Außenrichtung
normalisiert, entartete Dreiecke abgelehnt). Offen nur am ersten/letzten Ring:
erwartete 2N Randkanten, keine nichtmannigfaltigen Kanten, Richtungsungleich-
gewicht genau am Rand. Keine Deckel, keine Breite, kein Festkörper,
Selbstdurchdringung ungeprüft. 4 neue Tests, 111 gesamt lokal bestanden.
Pfadfortsetzung: `path_continuation.py` verbindet lagekontinuierliche Pfade
(exakt geteilter Punkt oder gemessene Geraden-Brücke innerhalb expliziten
Budgets; Höhe darf nie zurückkehren). Rose-Evidenz: 228 exakt fortlaufende
Paare, längster zusammenhängender Wandlauf 115 Pfade (Zeilen 13404–78198).
Erste echte Rose-Wandfläche: Fenster Zeilen 13350–15390, 5 Pfade (1 Brücke
0,0769 mm + 3 gemeinsame Punkte), Pitch 0,2, 64 Proben → 4 Ringe → vernähte
offene Wand (384 Dreiecke, 128 offene Randkanten, keine nichtmannigfaltigen
Kanten). Punktbudget spiral_rings auf 8192 (linearer Scan) angehoben.
3 neue Tests, 114 gesamt lokal bestanden. Kein Deckel/Breite/Festkörper.
Breite an Ringen: `vertex_normal_offset` (1:1-Ecknormal-Verschiebung, exakt
auf Kreisen, Eckabweichung begrenzt dokumentiert) und `wall_surfaces.py`
(Außen-/Innenfläche mit expliziter Breite; Fläche nur, wenn JEDE Ring die
Breite topologieerhaltend annimmt). Rose-Messung: bis 0,24 mm bestehen alle
4 Ringe beidseitig, ab 0,3 mm kippen Blütenkerben (0,4: außen 1/4, innen 0/4)
— die Stadion-Schätzung 0,32–0,91 mm LIEGT darüber: physikalische Breite ist
mit strenger Topologie hier NICHT anwendbar; 0,24 ist ausdrückliche Unter-
Breiten-Annahme, kein Messwert. Erste Außenfläche der Rose: 384 Dreiecke,
128 offene Randkanten, sauber. 5 neue Tests, 119 gesamt lokal bestanden.
GANZE ROSE-WAND: `wall_run.py` streamt lagekontinuierliche Wandläufe mit
gleitendem Punktpuffer (4096) in Ringe je Pitch-Band; ungültige Ringe werden
protokolliert, nicht repariert; Wandfläche nur ohne jede Ablehnung.
Rose-Komplettlauf: 115 Pfade (114 steigend + 1 flacher Rand bei Z 24,0),
62916 Punkte, 114 exakte Fügungen, 114 Ringe Z 1,2→24,0 — bei 96 Proben
VOLLE Wand: 21696 Dreiecke, 192 offene Randkanten, 0 nichtmannigfaltig,
1 Komponente. Bei 64 Proben werden 5 Bänder abgelehnt (66/68/78/82/83).
5 neue Tests, 124 gesamt lokal bestanden. Offenflächen-Mittellinie: kein
Deckel, keine Breite, kein Festkörper, Pitch unverifiziert.
GESCHLOSSENE Vase-Oberfläche: `vase_closure.py` schließt die Wand über
vertikale Projektionsstreifen (jeder Randvertex wandert NUR in Z) und
Ohr-Clipping-Deckel; Abweichung pro Deckel dokumentiert (Rose: unten
0,198 / oben 0,2 mm ≤ Pitch). Rose KOMPLETT GESCHLOSSEN: 22266 Dreiecke,
0 Randkanten, 0 nichtmannigfaltig, 0 Windungsfehler, 1 Komponente,
Volumen 4810,105 mm³. Rand-Abgleich: geflätteter Abschlussring liegt
EXAKT auf der aufgezeichneten Abschlusskontur (max. Abstand < 1e-9,
Flächendifferenz 2,59 mm² durch Sehnenabtastung). 4 neue Tests,
128 gesamt lokal bestanden. Zentrum: Mittellinie ohne Breite;
Volumen setzt nicht-selbstüberschneidende Schale voraus (ungeprüft).
Selbstschnittprüfung: `self_intersect.py` testet alle NICHT-
adjazenten Dreieckspaare (exakte Vertex-Gleichheit wie stl_audit,
Berührung zählt, koplanare Überlappung per Achsenprojektion, räumlicher
Hash mit Median-Zellgröße; input-degeneriert wird abgelehnt).
`close_vase_surface(..., check_self_intersection=True)` auditiert die
VERSCHICKTEN float32-Dreiecke und wirft bei Durchdringung. Rose-Fläche:
0 Selbstschnitte bei 22266 Dreiecken (63194 Paartests nach Pruning,
134021 adjazent übersprungen, 1,6 s) — Volumen 4810,105 mm³ ist damit
GEMESSEN, nicht angenommen. Scope: Falten durch gemeinsame Vertices
werden nicht klassifiziert. 15 neue Tests, 143 gesamt lokal bestanden.
Bead-Breite aus G-Code-Evidenz: `bead_evidence.py` —
`collect_chained_run` (EIN Kollektor, rose_run delegiert), `run_width_evidence`
(Stadium-Schätzung je Pfad), `wall_width_audit` (uniforme Breite an allen
Ringen beidseitig, Ablehnungen sind Ergebnisse). Rose-Befund: Wand = uniform
0,6 mm Einzelwand (113 Pfade 0,5998–0,6001; Bodenloop 0,3222, Randloop 0,3209;
1499,79 mm Filament = 3607,43 mm³). Bei 0,6: außen 54/114 akzeptiert,
innen 0/114 (Blütenkerben enger als der Strang). Schon bei 0,02 lehnen
Ringe 106/109/110 (außen) und 37/88 (innen) ab → KEINE uniforme Breite > 0
volllauffähig; „≤0,24 alle OK" war Fenster-Artefakt (Volllauf: außen 86/114,
innen 69/114). Physische Schale braucht besseres Modell (Miter mit
Verschmelzung/überstrichene Stadium-Fläche). 11 neue Tests, 154 gesamt.
Fremd-Datei-Härtetest (Nutzer-Uploads, älter, mit Stützen/Brim,
KEINE Spiral-Vasen): `testfixtures/{MAN_V3,Pumpkin_Scream_MULTI-011,
vwbus}.gcode.gz` (SHA256 in test_field_gcode verankert). Alle drei parsen
jetzt mit 0 Unknown-Records und vollständiger Feature-Klassifikation:
MAN_V3 = Slice Beam 0.3.0 (PrusaSlicer-Familie, ;TYPE:-Rollen; 9190 Pfade,
5333 Helper: Support 5008, Skirt/Brim 144, Ironing 179, Custom 2; erster
Startblock ohne G21 → konservativ 9 Unknowns nur dort, mit
assume_klipper_defaults vollständig). Pumpkin = Kiri:Moto 4.3.2 (setzt KEIN
G90! G28 W + G80 Marlin-Startblock; ;feature-Grammatik; 192 nichtplanare
Pfade durch Deckenrampe; 415 Helper/6664 Modell). vwbus = Kiri:Moto 4.3.1
(39243 Pfade, davon 31144 Support ≈ 79 %; 8099 Modell). Dafür: G28-Semantik
in r2_shadow korrigiert (homed nur Achsen-Koordinaten, Modi/E/Einheiten
erhalten — vorher Total-Invalidate, machte Kiri:Moto unlesbar; neuer
Record-Typ ‚home‘), FEATURE-Regex erkennt Kiri `; feature <name>`,
HELPER_HINTS += skirt/brim, ironing, custom (Rose: +108 Ironing-Helper
korrigiert, waren unclassified). Kiri `; start object id:`-Marker gefunden,
noch nicht modelliert. 10 neue Tests, 164 gesamt.
Modell-STL aus Fremd-Dateien: `model_export.py::model_shells()` —
nur Wand-Rollen-Hinweise (external/overhang perimeter, perimeter, shells)
werden Kontur; Support/Brim/Ironing/Custom/Infill/unmarkiert nie. Naht-
verschluss nur im expliziten Budget (zugefügte Kante berichtet), Inseln
per Enthaltensein, innere Wandläufe verworfen (Löcher werden NICHT
inferiert), byte-identische Layer mergen zu Prismen-Runs, eine geschlossene
Prismenschale pro Insel/Run über DISJUNKTE Z-Bänder → Summe der Schalen-
volumen ist EXAKT (Cavalieri). Interne Übergangskappen bleiben (dokumentiert).
Orakel: 3 identische Layer → 1 Prisma exakt; Outline-Wechsel → 82 mm³ exakt
als 80+8; Helper tragen nie bei. Fremd-Dateien z∈[0,4]: MAN_V3 18 Schalen/
64,987 mm³/3676 Dreiecke; vwbus 18/348,308/3332; Pumpkin 21/334,337/4236
(50 Loops >256 Vertices ehrlich gezählt). Selbstschnitt-Charakterisierung:
ALLE Paare (6244/12564/22321) liegen NUR auf dokumentierten Übergangs-
ebenen — null echte Wanddurchdringungen; audit-Volumen == Konstruktions-
volumen (float32). Beweis-STLs: analyse/stl-exports/ (+MANIFEST.json).
8 neue Tests, 172 gesamt lokal bestanden.
Stand (Sitzung nach `31b3df8`): STL-§24-Fertigstellung bleibt ZURÜCKGESTELLT
(J1, Richtung „Punktfolke + Haut"). **Toolchain §20: K1 + K2a + K2b/1
erledigt** — `tools/toolchain.py` (39 Tests: Preset-Vertrag, Menü-Registry
mit Drift-Wächter, run_chain-Engine mit §21/§22-Gates) UND
`tools/toolchain_steps.py` (11 Tests): die ECHTEN Engines (make_range/
apply_scale/apply_twist/apply_mirror/apply_texture) als step_runner —
echte Dreierketten laufen offline durch alle Gates, Skalier-/Spiegel-
Orakel an Koordinaten, Engine-Guards werden nachvollziehbare Fehlschläge.
Anker-Registry 5 Werkzeuge (twist/mirror neu), menü-gesichert. r2_postproc/
Makros/LCD UNVERÄNDERT. Offen: K2b/2 Watcher-/Makro-/LCD-Anbindung
(macro_render/r81-Gates), K3 UI, K4 Queue-Abhängigkeit. Danach: J7
Maschinenmodell-Audit (§12), J2 Gießformen (Zuweisung ausstehend),
J6 KI-Vision, J3 UI (navi.json verifiziert), J4 Audio. OFFENE-FRAGEN 15–18.
Der Loft ist keine allgemeine Spiralrekonstruktion; aktiver Export unverändert.

## Aktueller Branch-Status (arena/6ce4402e, R286-Runde, 2026-11-25)

Diese Branch führt die **R286-Feld-Korrekturen** auf V7 (`R2-2026-11-19.3`):

- **Range-Tool (L11):** `make_range` akzeptiert beliebig hohe Schichten;
  der R283-Pre-Scan-Clamp war **tott** (offene `sp`-Referenz -> NameError
  stillschweigend gefangen). Fix: `sp` -> `src_path` in **beiden** Engines,
  Duplizierung des Clamp-Blocks in `r2_postproc_next.py` entfernt. Start-Clamp
  `max(1, ...)` (Commit `531f101`). LCD `__from` min=1 / `__to` min=2,
  Toolchain-Schema synchron.
- **Velocity Live-Tuning:** `SET_LIVE_VELOCITY` nutzt jetzt `SPEED_SCALE`
  (Prozent, 100=normal) - die Anderung wirkt **sichtbar** am Druck, nicht nur
  als Kap. LCD-Menü auf Prozent-Semantik (Bereich 50-300).
- **PP_ENGINE_INFO entfernt** (reines Read-only-Info-Makro, "nix auswählbar").
  Der PP-Engine-Toggle bleibt.
- **Top/Bridge-Logik (User-Korrektur):** belegt via
  `tools/test_r286_topbridge_logic.py` (3/3) - die Engine enthält die
  Korrektur bereits: Top auf Sparse-Infill wird **nie** als Bridge
  klassifiziert; solid+Top+Ironing ist support-getragen.
- **L10:** `crash_archive`-Ordner aus dem Wurzel-Scan/Link-Sync ausgeschlossen.
- **L9 (Engine-Teil):** Scale+Range-Chain offline verifiziert (success,
  Output non-leer, valid) - kein Absturz vom Engine-Code.
- **Textur-Presets auf 95 erweitert (R286, User-Anforderung):**
  `PATTERN_NAMES` (`tools/r2_texture.py`) = **95 Muster** = **95 Presets** in
  `variable_texture_lib` + `tx_codes` + `tx_names` + `tx_descs`
  (`macros/17_generator.cfg`), Parität 95/95/95. **30 neue decorative
  plastische 3D-Druck-Texturen** (PETAL, LOTUS, PEBBLE, GALAXY, BRAID, QUILT,
  GEMSTONE, SHELL, CORAL, MOSAIC, PEARL, VELVET, STRATA, BASALT, MARBL,
  GRANIET, TERRA, WALNUT, MAPLE, ZEBRA, LEOPARD, PYTHON, LAVA, ICE, MOSS,
  FEATHER ...) + 13 Kernfamilien mit `_V2`-Varianten (>=2 Presets pro Typ).
  **Alle nahtlos/endlos** (MAP bildbasiert ausgenommen). Vorschau:
  `docs/textur-matrix-ist.png` (alle 94) + `docs/textur-matrix-soll.png`.
- **ScaleXY-Mittel-Skalierung (R286):** `apply_texture` + Caller
  (`r2_postproc(_next).py`) + LCD-Menüs `__sxymid`/`__sxypos`/`__sxycurve`.
  Mittlere Skalierung in 1%-Schritten, Z-Position in %, aktiv 5%<pos<95%,
  linear/Bezier-Ubergang bottom->middle->top. Skaliert das Relief, Periode
  bleibt integer -> nahtlos. Beleg: `tools/r286_scalexy_texture_check.py`
  **17/17**.
- **Konsolen-Spam reduziert (DOCTOR-Pack 19.3):** LED-Animationen wurden
  (LEDs sind in 26.20 komplett entfernt) mit dem LED-System ausgebaut.
- **L7 Generator-Audit UMSETZT:** `tools/r286_generator_audit.py` **15/15**
  (alle 19 Generator-Makros, Valid Shapes, Parameter, Toolchain-Vertrag).
- **L3/L5/L6 Label-Render-Audit UMSETZT:**
  `tools/r286_label_render_audit.py` **10/10** (Grundlinie/Cap-Height,
  Uniform-Scale, Kleinbuchstaben-Konformität, grow/fixed, stamp+Spiegelung).
- **L8 Watcher-Speicher-Audit UMSETZT:**
  `tools/r286_watcher_mem_audit.py` **10/10** (Caches bounded, Messmethodik;
  RAM-Messung am Drucker bleibt Field-Check).
- **J4 / L1 — ECHTE Audio-Ausgabe auf dem Raspberry (R286, User-Anforderung):**
  Die `klinke`/`hdmi`-Audio-Quelle spielt **REALE 8-bit-Audio**, nicht mehr
  Pulsmodulation/Beep/Konsolentext. Neues `tools/r2_audio_play.sh` synthetisiert
  ein **8-bit-WAV** (quadratische Welle + Envelope, mono, 22 050 Hz) und spielt
  via `aplay`/`paplay`/`ffplay`. Das `M300`-Makro routet `klinke`/`hdmi` zu
  `RUN_SHELL_COMMAND CMD=R2_AUDIO_PLAY`; der Befehl ist als
  `[gcode_shell_command R2_AUDIO_PLAY]` in `r2_setup_lib.sh` registriert
  (R2_PERSIST-Konvention). **Dieselben Töne (_SOUND_LIB) bleiben erhalten** —
  nur die Wiedergabe ist jetzt echte Audio-Ausgabe. Audit:
  `tools/r286_audio_real_check.py` **9/9**. Der `beep`-MCU-Piezo-Pfad ist
  unverändert.
- **L4 Label-Engine / L13 Textur-Träger-Geometrie (Engine-Verifikation):**
  `tools/r286_label_texture_geometry_check.py` → **4/4** (L4: 5/5 Label-Zeilen
  gerendert, 49 Pfade; L13: alle 4 `make_shape`-Generatoren TRIANGLE/SQUARE/
  POLY/CYLINDER mit Textur-Anwendung, je 200 outer-wall-Blöcke). Field-Check am
  Drucker bleibt (visibles Druckergebnis).
- **L12 Dokumentation UMSETZT:** AGENTS.md auf vollem Stand,
  `docs-notes/MASTER-TODO.md` vollständig aktualisiert (alle J3/J4/J5/L4/L13/
  L9–L12/L14/L16 auf umgesetzt; E1/E4 Code-Maßnahmen geliefert).
- **J3 UI-/Display-Konzept geschlossen:** Kombination eigener Port +
  Mainsail `.theme/navi.json`-Sidebar-Menüpunkt (Mainsail-Quelltext verifiziert).

Feld-Checks am Drucker (RAM-Messung L8, Display-Angaben L9, **Hören der
Audio-Töne L1**, Label-Ausbringung L3-L6, L4-Label-L2, Textur-Sichtbarkeit
L13) sind in `docs-notes/MASTER-TODO.md` §L verzeichnet. `TEXTURING.pdf`
(95 Presets) + `LABELS.pdf` neu gerendert.

## Historie

`docs-notes/UEBERGABE.md` enthält bewusst datierte Zwischenstände
(alte Commit-Hashes wie `8ea17fc`, `fab29dc`) — kein Widerspruch zu diesem
Dokument; bei Konflikten gilt: **Code > tests > diese Datei > UEBERGABE**.
