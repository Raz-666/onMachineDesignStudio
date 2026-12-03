# 26.63 – Gesamtumfang korrigiert, weiterhin KEIN fertiges Botanicals-Set

**Nutzerauftrag: ALLE originalgetreuen Botanicals, nicht nur drei ausgewählte
Sets. Vollständig fertig/freigegeben: 0.** Das ist weiterhin ein nicht erfüllter
Auftrag. Weder Testzahlen noch zusätzliche Diagnoseberichte ersetzen einen
bestandenen kompletten Originalsatz. Produktversion bleibt 26.54; kein Installer.

## Konkrete Änderungen

1. `e518e8e`: Gesamtauswahl aus Botanicals-Thema und allen Unterthemen des
   bereitgestellten CSV-Snapshots, vereinigt mit sämtlichen beizubehaltenden
   konfigurierten Referenzen. Nicht auf die drei bisherigen Inventare oder die
   feste 46er-Liste beschränkt. Fehlende Bestände bleiben ausdrücklich sichtbar.
   `verify_bricks_sets.py --all-botanicals --sets-csv … --themes-csv …` wählt den
   Gesamtumfang; `--scope-only` erzeugt nur eine ausdrücklich NICHT freigegebene
   Umfangsliste. Netzwerk-/Druckpfad unverändert.
2. `c43936b`: Konservative räumliche Vorauswahl für numerische Ecknähte und
   Quellrandstreifen. Der bisherige Planer verbrauchte das gesamte Zwei-Millionen-
   Vergleichsbudget schon mit weit entfernten, unmöglichen Kantenpaaren. Nun
   begrenzt ein XY-Index die Kandidaten, sämtliche bestehenden exakten 3D-,
   Eindeutigkeits-, Orientierungs-, Verschiebungs- und Flächenprüfungen bleiben.
   Kein höheres Nahtlimit, keine erfundene Fläche oder gelockerte Druckfreigabe.
   Indexaufbau und -abfragen haben eigene Grenzen und Cancel-Prüfungen.

Bei **39 tatsächlichen Originalteilen** der bisherigen vollständigen Inventare
gegen die alte Alle-Paare-Suche verglichen: reparierte Dreiecke, Korrekturen und
Nahtstreifen exakt identisch. Ecknaht-Vergleiche insgesamt 8.508.317 → 101.871;
Streifenvergleiche 10.758.167 → 227.888. Das beseitigt unnötige Planerarbeit,
ist aber **keine neue Teile- oder Setfreigabe**.

60474 kam damit über die zuvor vorzeitig erschöpften Ecknaht-/Streifenbudgets
hinaus; anschließend weiterhin Detail-/Schicht-/Suchbudgetfehler. Kein PASS.
Keine Anpassung der Materialbreite oder der Originalgeometrie, um das zu umgehen.

## Tatsächlicher Gesamtumfang im gepinnten Snapshot

**61 erfasste Einträge:** 47 aus Botanicals-Thema/Unterthemen (davon 15 in der
bisherigen Konfigurationsliste nicht enthalten), fünf weitere erhaltene ältere
Referenzen und neun konfigurierte, im Set-Snapshot nicht vorhandene Referenzen.
Diese 61 sind kein Beleg, dass der aktuelle Live-Katalog vollständig ist.

Für **48 Einträge** enthält der Snapshot direkte Teileinventare: insgesamt
**2.883 Positionen / 21.039 Exemplare**, mit Original-IDs, Farben und Mengen.
Alle Anforderungen stehen in `verification-26.63-work/all-61-inventory-requests.json`.
Das heißt ausdrücklich **nicht**, dass alle 48 schon vollständig durchgeprüft sind.
13 Einträge ohne direktes Inventar bleiben offen; darunter Bundles, deren
Komponenten noch korrekt aufzuschlüsseln sind. Keine Nullteile-Freigabe.

Der ehrliche Status in `botanicals-scope.json`:

| Zustand | Anzahl |
|---|---:|
| Vorhandener vollständiger Inventarlauf BLOCKED | 4 |
| Lauf durch Signal 9 beendet, Prüfung unvollständig | 2 |
| Kein direktes Teileinventar im verwendeten Snapshot | 13 |
| Inventar vorhanden, noch nicht vollständig geprüft | 42 |
| Vollständig fertig/freigegeben | **0** |

Drei BLOCKED-Nachweise sind die älteren 26.62-Läufe (7/12/11 gesperrte
Positionen); sie werden nicht als neu ausgeführte Komplettläufe ausgegeben.
Neu vollständig durchlaufen ist **6614217-1 Micro Peace Lily**, 16 Positionen /
46 Exemplare, vier Positionen gesperrt. **10344-1 Glücksbambus** und
**30701-1 Feldblumen** wurden ebenfalls vollständig angefordert, aber beide
Prozesse endeten mit Exit 137 / Signal 9, ohne endgültigen Inventarbericht.
Die genaue Ursache ist noch nicht bewiesen; kein success oder vollständiger
BLOCKED-Lauf daraus abgeleitet, keine Teil-G-Codes veröffentlicht.
Diese drei neuen Versuche starteten auf `e518e8e`, vor dem räumlichen Index.

## Prüfstand und Sicherheit

- **299 lokale Tests / 19 Suiten bestanden**, 20 neue Tests dieser Runde.
- Suiten 56/57 und beide 63-Suiten zusätzlich mit Shapely 1.8 bestanden.
- Gegenüber der Alle-Paare-Suche unabhängiger Vergleich der exakt resultierenden
  Originaldreiecke/Nahtbelege; keine bloße Laufzeitbehauptung.
- Quellen/Inventar-CSV aus bereits gepinnten Git-Revisionsständen, Hashbindung;
  Bibliotheken und große CSV-Dateien bleiben im ignorierten Cache.
- Keine Druckerkonfiguration verändert, kein Hardwarekontakt, kein Autostart,
  keine API-Zugangsdaten verwendet, keine Hardware-/Montagefreigabe behauptet.
- Die ursprünglichen Original-Naht-, Schnitt-, Loch-, Kleindetail-, Stütz- und
  Entnahmefehler sind nicht pauschal behoben.

## Offene Arbeit, nicht als „wartet nur auf Hardware“ umetikettieren

Die Laufabbrüche bei den beiden neuen vollständigen Anforderungen müssen
reproduziert und im verursachenden Planerschritt ressourcenbegrenzt behoben
werden. Micro Peace Lily scheitert zusätzlich an 53451, 61252 und 66792 sowie
60474 (das letzte wurde mit dem Index separat weiter untersucht). Danach
Original-Schnitt-/Stützfälle reparieren und vollständige Sätze erneut erzeugen,
rohe Originalquellen rückprüfen, Mengen/Farben/Montage belegen. Gesamtkatalog
mit aktuellem Bestand abgleichen, Bundles auflösen, alle übrigen Inventare prüfen.

Die übrigen offenen Nutzeraufgaben aus MASTER-TODO, A38-Register und C39-Matrix
bleiben **weiterhin unerledigte Implementierungsaufgaben**, soweit dort offen.
Sie sind durch diese Arbeit weder abgeschlossen noch auf Hardwareabnahme
reduziert. Kein versprochenes Abschlussdatum und keine unbeaufsichtigte weitere
Agentenarbeit nach Ende einer Antwort als erledigte Arbeit ausgeben.

## ZIP auf GitHub

26.62 war bereits auf dem Arbeitsbranch, nicht auf main und nicht als leicht
auffindbarer Release-Download veröffentlicht. Jetzt ist ein unveränderlicher
ZIP-Link auf der GitHub-Prerelease-Seite vorhanden:
https://github.com/Raz-666/onMachineDesignStudio/releases/tag/bricks-26.62-arbeitsstand

26.63 wird ebenfalls als versioniertes `Bricks-26.63-ARBEITSSTAND.zip` gesichert
und über eine GitHub-Prerelease-Seite direkt verlinkt. **Kein installierbares
Update und kein fertiger Originaldrucksatz.** Die ZIP enthält kumulative Quellen
und Belege, keine fremden DAT-Bibliotheken, CSV-Großdaten oder Druckdateien.
