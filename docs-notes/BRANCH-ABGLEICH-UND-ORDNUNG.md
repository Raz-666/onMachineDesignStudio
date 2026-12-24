# Branch-Abgleich und künftige Ordnung

## Nutzerziel

`main` soll der gemeinsame, nachvollziehbare Projektstand werden: Arbeit aus
anderen Zweigen wird geprüft und bei Eignung übernommen oder als Aufgabe mit
Begründung festgehalten. Nicht blind alles mergen: Ein alter Entwurf kann einen
neueren Fix überschreiben; bei Druckersoftware sind Qualität, Sicherheit und
Hardwarefreigabe gesondert zu prüfen. Ein Arbeitszweig ist eine Kopie zum
Weiterarbeiten, kein zweites dauerhaftes Hauptprojekt. Ein Pull Request ist der
vorgeschlagene Vergleich, ein Merge die tatsächliche Übernahme.

## Momentaufnahme und Abgleich

Untersucht über GitHub-Vergleiche vor dem Dokumentationscommit; vor jeder
Löschung, jedem Merge und jeder Freigabe erneut prüfen. Aktueller Arbeitsbranch
`arena/2a924644-onmachinedesignstudio`, Ausgangspunkt `dda8b28`; PR #66 zeigt
auf `main`. CI für `dda8b28` lief zum Zeitpunkt dieser Untersuchung noch.
Nur PR #66 war offen. Eine neue Dokumentationsänderung startet erneut CI.

| Branch | GitHub-Abgleich gegen Arbeitsbranch | Einordnung |
|---|---|---|
| `arena/c9270225-onmachinedesignstudio` | 0 nur dort erreichbare Commits | Vorgänger; dessen Commit-Historie ist im Arbeitsbranch enthalten, aber noch nicht in `main`. Vor Abschluss von PR #66 behalten. |
| `arena/bda2f726-onmachinedesignstudio` | 0 | In aktueller Historie enthalten; späterer Löschkandidat. |
| `arena/dcd22e1e-onmachinedesignstudio` | 0 | In aktueller Historie enthalten; späterer Löschkandidat. |
| `arena/dd5058ac-onmachinedesignstudio` | 0 | In aktueller Historie enthalten; späterer Löschkandidat. |
| `arena/fa800e48-onmachinedesignstudio` | 0 | In aktueller Historie enthalten; späterer Löschkandidat. |
| `arena/4ea70100-onmachinedesignstudio` | 0 | In aktueller Historie enthalten; späterer Löschkandidat. |
| `arena/6ce4402e-onmachinedesignstudio` | 0 | In aktueller Historie enthalten; späterer Löschkandidat. |
| `arena/82ead60b-onmachinedesignstudio` | 0 | In aktueller Historie enthalten; späterer Löschkandidat. |
| `docs/bilingual-system-overview` | 0 | In aktueller Historie enthalten; späterer Löschkandidat. |
| `arena/21794c12-onmachinedesignstudio` | 2 nur dort erreichbare Commits | **Nicht löschen.** Zwei alte Änderungen ausschließlich an `docs-notes/MASTER-TODO.md`; siehe unten. |
| `codespace-supreme-space-couscous-x6g7v9q9ww9fvwvg` | GitHub meldet für die äußere Historie keinen gemeinsamen Vorfahren | **Nicht löschen.** Enthält ein altes Git-Bundle und einen Gitlink; siehe unten. |

„0 nur dort erreichbare Commits“ bezieht sich auf Git-Abstammung, nicht auf
unveränderte Dateien heute: Inhalt kann später absichtlich entfernt oder
verändert worden sein. Es sagt auch nichts über nicht gepushte lokale Arbeit,
Links auf den Branchnamen oder Installation von diesem Branch. Keine Löschung
wurde vorgenommen. Branch-Namen/Spitzen-Hashes stehen in GitHub; vor einer
späteren Bereinigung zusätzlich eine externe Sicherung bzw. wiederherstellbare
Referenz und Prüfung bestehender Links und Nutzerzustimmung sicherstellen.
Die hier aufgeführten Zweige können sich inzwischen geändert haben.

### Abweichender Aufgabenlisten-Zweig `arena/21794c12…`

- `cb3a2b3f89af52a09df0842c5d57afc766bf329b` ändert nur
  `docs-notes/MASTER-TODO.md`: J8 wird dort als fertig markiert und eine
  historische Release-Zusammenfassung ersetzt vorhandene Detailblöcke.
- `a76fd08862061c00138d7b1c2e052b595cf751d8` stellt Teile der historischen
  R266.3-/R267-Details wieder her. Der aktuelle Arbeitsstand enthält diese
  Detailblöcke bereits, jedoch noch eine ältere offene PR-Aussage.
- **Korrektur nach genauer Git-Prüfung:** Die frühere Skepsis allein wegen
  PR-Titel und -Beschreibung war falsch. Die tatsächliche Commitliste von
  [PR #20](https://github.com/Raz-666/onMachineDesignStudio/pull/20) enthält
  den V5-Releasecommit `f7f914dc343dbe04876f41c168469bca472ff78c`. Dieser ist
  Vorfahr des zweiten Elternteils `0ffc9538ab7cea2f9fe31bb695ba46ec709d9e06`
  des Merge-Commits `1ef51283140b407d4d759ccffbe36300628fbf2e`, nicht des
  ersten Elternteils. Der V5-Quellstand wurde somit über PR #20 übernommen.
  Das ist keine Aussage zur Vollabnahme von J8, zur Druckerfreigabe oder zur
  Übernahme der zwei späteren, weiterhin ausschließlich im alten Branch
  erreichbaren Aufgabenlisten-Commits.
- Die dortige Behauptung eines finalen V5-ZIPs nennt nur den gekürzten Hash
  `fb84d321…6390`; sie ist nicht ausreichend zur Identifikation. In 179
  untersuchten getrackten ZIPs fand sich kein `macros/01_state.cfg` mit dem
  exakten V5-Versionsmarker. Anders strukturierte, verschachtelte oder externe
  Archive wurden damit nicht ausgeschlossen. Historische Details bleiben
  erhalten; kein Branch wird deswegen gelöscht.
- Ein begrenzter statischer Abgleich der alten Detailblöcke findet die sechs
  Muster HEARTS, GOLF, BASKETBALL, RAUFASER, ROOFTILES und CROCHET weiterhin
  sowohl in `tools/r2_texture.py` als auch in den Makro-Codes; diese enthalten
  inzwischen 113 Einträge statt der historischen 55. Die Einstiegspunkte
  `make_stencil` und `_stencil_bridges267` sind in `tools/r2_postproc.py`
  vorhanden. Das ist weder ein vollständiger Verhaltensvergleich aller J8/J9-
  Anforderungen noch ein Nachweis von Auswahlbarkeit, Druck oder Passung.

### Unverbundener Codespace-Zweig

Der äußere Commit `ffdd05fb650fb145e80639341bb95f1355847756` enthält
`r2d2-repo.bundle` (34.379.775 Bytes, SHA-256
`8e8a4004ee14a5c1272136d2103bb9931654e2b6b7f02a60a97c52841ae32b0a`)
und Gitlink `temp-repo` auf `d417be49c33cd0de3143d544c21303889abb7887`.
Das Bundle wurde aus dem Branch gelesen, mit `git bundle verify` geprüft und
meldet eine vollständige Historie mit `master`/HEAD auf demselben Commit.
GitHubs Vergleich meldet diesen **inneren** Commit als Vorfahren des aktuellen
Arbeitsbranches (0 nur im inneren Commit; damals 878 Commits danach). Das
spricht dafür, dass der darin bezeichnete damalige Produktstand enthalten ist;
es macht die äußere Codespace-Historie, den Originalcontainer oder mögliche
externe Referenzen nicht überflüssig. Keine Löschung; Archivierung und weitere
Referenzen vor etwaiger Bereinigung prüfen. Der heruntergeladene Prüfstand lag
nur im ignorierten `.cache/branch-audit/`, das Original blieb auf GitHub.

## Vereinbarte Arbeitsweise für künftige Agenten

1. `main` ist das gemeinsame Ziel, nicht automatisch ein freigegebenes Release.
   PR #66 ist inzwischen nach `main` gemergt; neue Agenten sollen nach aktuellem
   GitHub-Abgleich vom aktuellen `main` starten. Ein laufender neuer Arbeitszweig
   kann Änderungen enthalten, die dort noch nicht übernommen sind.
2. Auf einem Arbeitsbranch entwickeln, Aufgaben, Grenzen und Tests festhalten;
   am Ende PR **gegen `main`** vorschlagen. Keine direkten fremden Branch-
   Änderungen, kein Merge ohne geltende Plattformregeln und Nutzerentscheidung.
3. Vor Integration: exakten PR-Umfang, CI des aktuellen Commits, Sicherheits-
   und Paketfolgen sowie Konflikte/abweichende Arbeit prüfen. CI-Erfolg ist
   keine Drucker- oder Hardwareabnahme. Testkandidat und Freigabe unterscheiden.
4. Erst nach erfolgreicher Übernahme und Verifikation von `main` plus Prüfung
   von fremder Arbeit und Links: unnötige Zweige einzeln zur Löschung
   vorschlagen. Abweichende Historien nicht als „alt“ pauschal entfernen.
5. Eine bewusste Benutzer-Installationsquelle pflegen: Ein Git-Clone ohne
   Branchangabe nimmt normalerweise den Standardbranch `main`, aber
   `update.sh --git` nutzt den jeweils ausgecheckten lokalen Branch und `origin`;
   ZIP-Installation verwendet ein festes Paket. Details im
   [Wegweiser](BRANCHES-UND-REPOSITORY-ORDNUNG.md). `main` ist nicht automatisch
   ein freigegebenes Release. Keine Änderung an einem realen Drucker ohne
   gesonderte Zustimmung.
