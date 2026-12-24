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

GitHub-Standardbranch und gemeinsamer Ausgangspunkt ist `main`. [PR #66](https://github.com/Raz-666/onMachineDesignStudio/pull/66)
wurde mit Merge-Commit `47fc3e96e4e3aade37fef3cc01d5bf870a570594` nach
`main` übernommen. Der aktuelle neue Arbeitsbranch `arena/bc75814b-onmachinedesignstudio`
wurde von Arena zunächst auf dem älteren `d9d1c7b` angelegt und anschließend
per Fast-Forward auf diesen Main-Commit gebracht; er enthält damit den Merge.
Neue Agenten sollen vom aktuellen `main` starten und tatsächlichen Stand und
CI prüfen. Laufende Änderungen dieses Arbeitszweigs sind vor dessen eigenem
Merge nicht automatisch Teil von `main`.

## Stand und Nachweise

- Der [Quellenintegritätsabgleich](QUELLENINTEGRITAET-ABGLEICH.md) identifiziert
  historische Git-Fassungen für vier abweichende Quelldateien und eine der acht
  am alten Pfad fehlenden Dateien. Sieben weitere wurden in der begrenzten Suche
  nicht bytegleich gefunden. Die historischen Fassungen sind keine aktuelle
  Produkt- oder Hardwarefreigabe; Konfigurationsinhalt vertraulich behandeln.
- [PR #67](https://github.com/Raz-666/onMachineDesignStudio/pull/67) führt
  Handbuchordnung, Review-Bundle-Schutz, Warnungen für unvollständige OBJ-Vorschauen
  und den geprüften Updateweg zusammen. GitHub-Status und Head-CI vor einem Merge
  prüfen; ältere CI-Erfolge gelten nicht für nachfolgende Commits. Das temporär aus
  `8debad6` gebaute `.110`-Paket bestand ZIP- und Preflight-Prüfung, ist aber kein
  freigegebenes Release und ersetzt nicht den älteren Testkandidaten unten.
- Die Offline-Prüfungen für eingefrorene Queue-Eingaben, Journal-Wiederaufnahme,
  verlorene Bestätigungen und Nachholen warten nicht mehr nur auf manuelle Auswahl:
  die zugehörigen Tests sind explizit in CI; der lokale Changed-Check prüft jetzt
  zusätzlich Quelle/Snapshot/Journal und Update-Transaktion. Das sind simulierte
  Fehlerfälle, keine Stromausfall-, Drucker- oder Sicherheitsfreigabe. Der
  Updateweg und seine Grenzen stehen auch im Produkt unter
  [`docs/UPDATE-TRANSAKTION.md`](../docs/UPDATE-TRANSAKTION.md).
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
- Zum externen Review siehe [Abgleich an PR #66](https://github.com/Raz-666/onMachineDesignStudio/pull/66#issuecomment-8029650913).
  Insbesondere bleiben FORCE-Umgehung bei Gantry-Sync/Z-Tilt und Wiederherstellung
  des Mesh-Velocity-Caps im Fehlerfall zu untersuchen; keine Hardwarefreigabe.
  `build_review_bundle.py` bricht bei unbekannten, nicht ignorierten untracked
  Quellpfaden außerhalb der ausgewählten Verzeichnisse jetzt sichtbar ab.
  Absichtlich ausgeschlossene Archive, Caches, Releases, Umgebungsdateien und
  git-ignorierte Dateien sind nicht abgedeckt. Einige Review-Behauptungen waren
  bereits veraltet oder widersprachen geprüftem Klipper-Upstream. Weitere Punkte
  einzeln gegen den aktuellen Code prüfen statt pauschal übernehmen.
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
3. Historische Root-ZIPs liegen unter `releases/archiv/`, PDF-Handbücher unter
   `docs/handbuecher/`. Generatoren und ausgewählte Tests wurden auf diese Pfade
   umgestellt; der Paketbauer legt Kompatibilitätskopien im Paket-Root ab.
   Vor Freigabe aktuelle Tests, Paketinhalt und alte Links prüfen; Root-URLs
   auf beweglichen Git-Branches ändern sich, alte commitfeste Links bleiben.
4. Vor Release vollständige CI für den **exakten** Commit, Paketprüfungen und
   separat vereinbarte reale Validierung dokumentieren. Review-ZIPs, Freigaben,
   Kandidaten und Sicherungen getrennt halten; veröffentlichte Archive unverändert.

Ein neuer Agent kann als Auftrag erhalten: „Starte vom aktuellen `main`, lies
`docs-notes/AGENTEN-START-AKTUELL.md` und prüfe zuerst Git-, PR- und CI-Stand.“
Falls Arena automatisch einen Arbeitsbranch erzeugt, dessen Ausgangspunkt mit
`main` vergleichen und die dort geltenden Branch-Regeln beachten.
