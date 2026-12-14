# Originalarchiv: Prozesssperre und Austausch vor Sperrübernahme

**Teilblock A38-04, Offline-Nachweis; keine Druckerfreigabe.** Der vorherige
Stand nutzte bereits `flock` für kooperierende Prozesse. Neu ist eine erneute
Identitätsprüfung *nach* dem Warten auf die Sperre: Das geöffnete
Archivverzeichnis und die geöffnete `.lock`-Datei müssen noch dieselben
Geräte-/Inode-Identitäten wie ihre aktuellen Verzeichniseinträge haben; eine
ersetzte Sperre oder ein ausgetauschtes Archiv wird vor der Mutation verweigert.
Ein nicht-regulärer bzw. mehrfach hartverlinkter Lock bleibt unzulässig.

`tools/test_archive_concurrency.py` nutzt separate Spawn-Prozesse und temporäre
Verzeichnisse. Acht gleichzeitige kooperierende Archiveingänge bleiben im
Manifest erhalten; Lock- und Verzeichniswechsel während des Wartens werden
abgewiesen. Symlink- und Hardlink-Locks werden verweigert. Eine gezielte
Gegenmutation ohne Nachkontrolle akzeptiert dagegen die ersetzte Sperre. Mit
bestehenden Archiv-, Restore-, Live-, File-Fix- und Engine-Regressionsfällen
bestanden 47 Tests offline.

**Grenzen:** `flock` schützt nur teilnehmende Prozesse. Der Test simuliert eine
lokale Dateisystem- und Scheduler-Umgebung; kein Nachweis für NFS, plötzlichen
Stromverlust oder reale SD-/Pi-Hardware. Fremde Prozesse können nach der
Identitätsprüfung Einträge erneut austauschen, Daten verändern oder die Sperre
ignorieren. Der Quellpfad und die späteren Manifest-/Blob-Zugriffe sind nicht
lückenlos über Verzeichnis-Deskriptoren gepinnt; Hardlink-/Parent-/Dateitausch-
Rennen und nicht-kooperative Writer bleiben offen. Die Archivierung ist keine
Druckstart- oder Rewrite-Reservation. Fsync allein garantiert keine Haltbarkeit
über alle Dateisysteme und Geräte. Kein Shutdown-Fix; Ursachen des zuletzt
berichteten MCU-Shutdowns bleiben unbekannt.
