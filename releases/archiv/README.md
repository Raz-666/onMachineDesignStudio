# Historische ZIPs aus dem Hauptverzeichnis

Diese Archive wurden aus dem Repository-Hauptverzeichnis hierher verschoben,
**nicht neu gebaut oder verändert**. Es handelt sich um historische Stände;
eine Datei in diesem Ordner ist nicht automatisch aktuell, installierbar oder
hardwareseitig freigegeben.

- [`update-pakete/`](update-pakete/): ältere vollständige Update-ZIPs mit ihren
  vorhandenen SHA256-Dateien.
- [`bricks-zwischenstaende/`](bricks-zwischenstaende/): ältere Bricks-Arbeitsstände,
  keine vollständigen System-Updates.
- [`druckpakete/`](druckpakete/): ältere erzeugte Druckpakete. Inhalt und
  Eignung vor Verwendung prüfen.
- [`arbeitsstaende/`](arbeitsstaende/): sonstige frühere Arbeitsstände.

Die Zuordnung alter und neuer Pfade mit identischen Git-Blob-IDs steht in
[`verschiebungen.json`](verschiebungen.json). `.zip.sha256` bleibt neben der
jeweiligen ZIP. Git-Blob-ID ist nicht SHA-256. Prüfsummen betreffen Integrität,
nicht Authentizität oder Druckerfreigabe.

**Alte Links:** Dateinamen ändern sich nicht, Pfade aber schon. Direkte alte
Links auf einen *beweglichen* Branch/Root-Pfad funktionieren nach dem Merge
nicht mehr. Commitfeste frühere Links bleiben auf GitHub verfügbar: vor der
Verschiebung war dies Commit `61d9007928b222c7209519bda8890b2619578fe4`.
Alte Release-/Review-/Backup-Archive in anderen Ordnern wurden nicht verändert.
Neuere Testkandidaten stehen separat unter [`../testkandidaten/`](../testkandidaten/).
