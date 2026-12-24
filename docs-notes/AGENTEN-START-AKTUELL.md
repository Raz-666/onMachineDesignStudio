# Agentenübergabe: aktueller Arbeitsstand

## Zuerst lesen

Dies ist eine Übergabe, kein Ersatz für den tatsächlichen Git-/CI-Zustand.
Aktuellen Branch, `git status`, PR-Ziel und CI auf GitHub prüfen. Dann
[`AGENTS.md`](../AGENTS.md), [`AKTUELLE-AUFGABEN.md`](AKTUELLE-AUFGABEN.md),
[`GENERATOR-GRUNDREGELN.md`](GENERATOR-GRUNDREGELN.md) sowie den
[Branch- und Repository-Wegweiser](BRANCHES-UND-REPOSITORY-ORDNUNG.md) sowie den
[Branch-Abgleich und die künftige Arbeitsweise](BRANCH-ABGLEICH-UND-ORDNUNG.md) lesen.
Bei widersprechenden älteren Notizen tatsächliche Dateien und Commit-Historie
prüfen. Auf Arena-Vorgaben für den eigenen Arbeitsbranch achten; nicht ungefragt
andere Branches verändern, löschen oder PRs zusammenführen.

## Ausgangspunkt

GitHub-Standardbranch ist `main`. Der hier dokumentierte neuere Arbeitsstand
liegt auf `arena/2a924644-onmachinedesignstudio`, vor dieser Übergabe zuletzt
`3d3deec98c71be313f248dc409476e7495383f36`. Der Branch kann später weitere
Commits enthalten. Ein neuer Agent muss diesen Branch oder einen daraus
abgeleiteten Branch als Ausgangspunkt wählen, nicht ungeprüft `main`.
[PR #66](https://github.com/Raz-666/onMachineDesignStudio/pull/66) wurde auf
Wunsch des Nutzers vom Vorgängerbranch auf `main` als Ziel umgestellt. Der PR
ist nicht allein durch diese Umstellung gemergt; Status und CI vor jeder
Entscheidung aktuell auf GitHub prüfen.

## Stand und Nachweise

- Testkandidat `.110`: `releases/testkandidaten/ci-korrektur/klipper-e3-r2d2-UPDATE-R2-2026-12-12.110.zip`;
  SHA-256 `51d522e4dfa41a21de1c6219b4cb923f928532f12badaaa8743268d3d35635c9`.
  Quellcommit `b0c91a54e6803c1c11710722332ad4ce6a9ea61a`, CI-Lauf
  [51415857763](https://github.com/Raz-666/onMachineDesignStudio/actions/runs/51415857763)
  erfolgreich. Das belegt nicht spätere Änderungen. `TESTKANDIDAT.md` und
  `docs/RELEASE_R2-2026-12-12.110_REPORT.md` enthalten Umfang und Grenzen.
- Aktuellere Teststrategie: `make check-fast`, `make check-changed`, ausdrücklich
  parametrisiertes `make check-release`; Details und Grenzen in
  [TESTSTRATEGIE-WIP.md](TESTSTRATEGIE-WIP.md). Lokale Auswahltests und
  Bundle-Kapazitätsprüfung waren erfolgreich; vollständige CI des neueren
  Teststrategie-Stands war bei Übergabe noch nicht abgeschlossen. Den aktuellen
  Laufstatus nachsehen, nicht einen älteren Erfolg übertragen.
- `tools/r165_doc_check.py` meldete 18 offene Befunde; mehrere sind vermutete
  Heuristik-Fehlalarme, doppelte `Botanicals`-Anzeigen sind separat zu prüfen.
  Nicht pauschal unterdrücken. Die breite lokale Releaseprüfung wurde nicht als
  vollständig erfolgreich nachgewiesen.
- Experimental: COIN-Geometrie ist nicht als zusammenhängender, passender oder
  physisch benutzbarer Münzkanal nachgewiesen. Pi-Audio/systemd sowie reale
  Installation und Druck wurden nicht hardwareseitig abgenommen. Bestehende
  Sicherungen und Vergleichsaufträge sind noch nicht vollständig abgearbeitet.
- Keine Hardwareänderungen ohne separate Zustimmung. Entfernte Recovery-Latch
  nicht aus alten Backups wiederherstellen. Generierter G-Code kann real heizen,
  homen und bewegen; Offline-Erfolg nie als Druckfreigabe ausgeben.

## Nächste Schritte

1. Aktuellen PR- und CI-Status nachsehen; Ziel ist nach Nutzerwunsch `main`.
   Ohne gesonderte Entscheidung `main` nicht mergen oder umschreiben.
2. Verbleibende Aufgaben und historischen Abgleich mit dem tatsächlichen Code
   vergleichen; R165-Befunde differenziert untersuchen. In größeren inhaltlich
   zusammenhängenden Blöcken arbeiten und zunächst gezielt testen.
3. Historische Root-ZIPs liegen jetzt unter `releases/archiv/`; Details und
   frühere commitfeste Pfade siehe dort und im Wegweiser. Die PDFs liegen noch
   im Root, sind aber unter `docs/handbuecher/` verlinkt. Eine echte PDF-/
   Dokumentenverschiebung ist noch offen und muss Generatoren, Tests, Paketlayout
   und alte Links berücksichtigen; keine stillen Pfadbrüche.
4. Vor Release vollständige CI für den **exakten** Commit, Paketprüfungen und
   separat vereinbarte reale Validierung dokumentieren. Review-ZIPs, Freigaben,
   Kandidaten und Sicherungen getrennt halten; veröffentlichte Archive unverändert.

Ein neuer Agent kann als Auftrag erhalten: „Setze auf Branch
`arena/2a924644-onmachinedesignstudio` fort, lies `docs-notes/AGENTEN-START-AKTUELL.md`
und prüfe zuerst den aktuellen Git-, PR- und CI-Stand.“ Falls Arena automatisch
einen neuen Arbeitsbranch erzeugt, diesen vom genannten aktuellen Branch
abzweigen und die dort geltenden Branch-Regeln beachten.
