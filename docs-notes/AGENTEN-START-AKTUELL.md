> **Aktueller Stand (Abgleich nach Runde 31):** Maßgeblich ist
> `docs-notes/OFFENE-AUFGABEN-GESAMT-2026-12-31.md`. Arbeitsbranch
> `arena/12796a75-onmachinedesignstudio`, Stand `3aa3a28`. Neu seit diesem Einstieg:
> Set-Statusmeldungen im Display, Warteschlange mit Ursache und Fortschritt, schlankere
> Bricks-Ordnerstruktur für Teilepläne (alte Ausgaben bleiben lesbar). Offen: Sichtprüfung am
> Drucker, Laufzeit Pi Zero 2 W, Passung 0,2 mm, Bestätigung der Zeitnahme-Bedeutung,
> `test_publication_fifo` (17 Fehler, nicht untersucht). Der Abschnitt unten ist Verlauf vom 12.12.

# Einstieg für den nächsten Agenten — 12.12.2026

## Richtige Arbeitsgrundlage

Solange [PR #69](https://github.com/Raz-666/onMachineDesignStudio/pull/69) offen ist, enthält **`origin/arena/bc75814b-onmachinedesignstudio`** die fortgesetzte Arbeit; `main` enthält sie noch nicht. Für einen neuen Arbeitsauftrag diesen aktuellen Remote-Branch als Ausgangspunkt/Kopie wählen, nicht den alten Arena-Basiscommit und nicht bloß `main`. Der genaue neueste Commit ergibt sich aus GitHub bzw. `git fetch origin` und `git rev-parse origin/arena/bc75814b-onmachinedesignstudio`. Falls PR #69 inzwischen gemergt wurde: zuerst tatsächlichen Merge und Inhalt des aktuellen `main` prüfen; bei Squash-Merge ist reine Commit-Abstammung kein ausreichender Inhaltsnachweis.

Arena kann einen anderen festen Arbeitsbranch zuweisen. Die geltenden Plattformregeln gehen vor: keinen fremden Branch wechseln, erstellen, umbenennen oder beschreiben. Vor jeder Integration `git status --short --branch`, Remote-Refs und `gh pr view 69` prüfen; vorhandene uncommittete Arbeit niemals durch Reset/Checkout verlieren. Ist der zugewiesene Branch nicht auf dem aktuellen PR-Stand, unter Wahrung aller Änderungen und Plattformregeln den Stand in den eigenen Branch übernehmen; Konflikte sorgfältig lösen und bei Unklarheit nachfragen. Kein direkter Eingriff in `main`, keine Branchlöschung und kein Merge ohne geltende Nutzeranweisung und Plattformfreigabe.

## Leseordnung

1. `AGENTS.md`: Nutzerregeln, insbesondere ZIPs, Sicherheit und Tests.
2. `docs-notes/AKTUELLE-AUFGABEN.md`: aktueller Stand und nächste Aufgaben.
3. `docs-notes/R165-R275-DOKUMENTABGLEICH.md`: konkrete Prüfergebnisse, historische Klassifikation und neuer Stand.
4. `docs-notes/BRANCH-ABGLEICH-UND-ORDNUNG.md`: historische Evidenz; dessen frühere Einstiegsempfehlung auf `main` ist eine Momentaufnahme, nicht die aktuelle Quelle vor PR-69-Merge.
5. `docs-notes/PROMPT-NAECHSTER-AGENT.md`: kopierbarer Auftrag. Ältere Übergaben und Versionsnummern sind historische Momentaufnahmen.

## Wo gestoppt wurde

Nach PR-Stand `25beb6a724d6c91739318baaf34d284f21311006` wurde das zweite gleichnamige LCD-Menü unter Bricks in `Botanicals Sets` umbenannt; Generator `Botanicals`, Aktivierung und Katalogbefehl bleiben unverändert. Webexport, eingebettetes Webmenü, Benutzerhandbuch und erzeugtes Handbuch-PDF wurden aktualisiert. 99 betroffene Tests bestanden; Menü-Sync bestanden. R165 meldet nun 17 zuvor klassifizierte heuristische Befunde, Exit 1; R275 bleibt 14/15, Exit 1 (A4). Das ist kein Freibrief, diese Prüfungen als bestanden zu markieren.

Nachtrag (Arbeitsblock 25.12.2026): R165 wurde nach reproduzierter Prüfung korrigiert, nicht unterdrückt. Die 17 Fehlalarme betrafen Wrapper-Weiterleitung (`{rawparams}`), `rename_existing`-Aliasse, G-Code-Wörter und belegte Werte. R165 meldet nun 0 Befunde (Exit 0), R275 15/15 (Exit 0). Negative Gegenproben: `tools/test_r165_heuristics.py` 13/13. Keine Hardware- oder Druckerprüfung. Siehe Aufgabenliste für nächste Schritte.

Der letzte vor diesem Arbeitsblock erfolgreich beobachtete CI-Lauf für den damaligen exakten Kopf `25beb6a7` war `51680437956`; ein weiterer Lauf wurde abgebrochen und die PR-Zusammenfassung war zeitweise `UNSTABLE`. Der abschließende Push dieses Blocks startet automatisch neue CI; deren Ergebnis und den tatsächlich aktuellen HEAD live ermitteln, keine älteren Ergebnisse übertragen. Beispiel: `gh pr view 69 --json state,headRefOid,baseRefName,statusCheckRollup` und `gh run list --branch arena/bc75814b-onmachinedesignstudio --limit 10`.

In großen zusammenhängenden Blöcken arbeiten, zunächst aktuelle Fehler reproduzieren und betroffene Tests ausführen; umfassende CI nach dem Arbeitsblock statt wiederholt mittendrin. Zum Schluss Aufgaben/Übergabe aktuell halten, eigene Arbeit committen und ausschließlich den zugewiesenen Branch pushen; exakten Kopf und CI ehrlich nennen. Keine Änderungen an echter Hardware ohne separates Go; Recovery-Latch nicht aus alten Sicherungen zurückholen. Kein Testlauf ist eine physische Freigabe.
