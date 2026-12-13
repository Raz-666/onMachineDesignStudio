# Update-Transaktion nach .107b – Entwicklungsstand

`tools/r2_update_transaction.py` ist ein separater Wartungshelfer für ein
**ausdrücklich angegebenes** ZIP und Paketverzeichnis. Er gehört zum neuen
Quellstand, nicht zum bereits veröffentlichten `.107b`-ZIP. Der alte installierte
`update.sh` wird nicht nachträglich ersetzt oder abgesichert. Der Erstbezug des
Helfers samt `r2_release_preflight.py` und die reale Integration sind noch nicht
nachgewiesen; dies ist keine allgemeine Drucker-/Updatefreigabe.

## Verhalten und Grenzen

- Der Bediener muss bestätigen, dass Drucker und sämtliche Writer gestoppt
  sind. Der Helfer erkennt den tatsächlichen Maschinenzustand **nicht** und
  beendet oder startet keine Dienste.
- Er kopiert ein reguläres ZIP in einen privaten Ordner neben dem Paket,
  prüft das Snapshot-ZIP gegen einen **unabhängig** erhaltenen SHA-256, die
  erwartete Version und die vorhandenen Vorprüfungsregeln. Ein Hash belegt
  allein weder Herkunft noch Vollständigkeit des Pakets.
- Die bestehende Paketstruktur wird kopiert und das ZIP darauf vorbereitet;
  unbekannte vorhandene reguläre Dateien bleiben erhalten. Ziele mit Links,
  Spezialdateien oder Git-Checkout werden verweigert. Die Prüfung ist keine
  Schutzgrenze gegen gleichzeitig eingreifende Prozesse desselben Benutzers.
- Danach wird das bisherige Paket in das private Wiederherstellungsverzeichnis
  verschoben und das neue an seinen Platz. Das alte Paket und das geprüfte ZIP
  bleiben erhalten. Bei einem regulären Fehler beim zweiten Rename wird die
  Rückbenennung versucht. **Die beiden Renames sind kein atomarer Austausch.**
  Stromverlust oder Rollbackfehler können ein fehlendes Paketverzeichnis
  hinterlassen. Dann nicht neu starten: Pfad aus der Fehlermeldung sichern und
  das enthaltene `previous-package` im Wartungsfenster gezielt wiederherstellen.
  Der Helfer löscht dieses Backup nicht automatisch.
- Die Sperrdatei koordiniert nur andere Instanzen dieses Werkzeugs; alter
  Updater, Klipper, Watcher und sonstige Writer respektieren sie nicht zwingend.
  Kein pauschales `pkill`, kein Firmware- oder Systemneustart.

## Aufrufschema – noch kein Aufruf auf einem Gerät

```text
python3 tools/r2_update_transaction.py /PFAD/ZUM/EXPLIZITEN-UPDATE.zip \
  --sha256 UNABHAENGIG_GEPRUEFTER_SHA256 \
  --version R2-JJJJ-MM-TT.N \
  --package-dir /PFAD/ZUM/klipper-e3-r2d2 \
  --confirm-printer-and-writers-stopped
```

Der Aufruf tauscht tatsächlich Verzeichnisse aus. Nicht mit Platzhaltern oder
während eines Drucks ausführen. Vorher ein unabhängiges vollständiges Backup
von Konfiguration, G-Code, Daten und Paket sowie den Wiederherstellungsweg
prüfen. Danach Konfiguration/Maschinenzustand prüfen; ein Neustart oder ein
Druck wird nicht automatisch angestoßen.

Offline getestet: sieben Tests mit temporären Verzeichnissen (fehlerhafter
Hash/Version/ZIP, Links, Sperre, Staging- und Rename-/Rollbackfehler) sowie ein
vollständiges `.107b`-ZIP gegen eine temporäre Pseudoinstallation. Kein echter
Drucker, keine installierte Firmware, keine Dienste und kein alter Updater
wurden angefasst. Crash-/Stromverlust-, Parallelwriter- und Feldtests fehlen.
