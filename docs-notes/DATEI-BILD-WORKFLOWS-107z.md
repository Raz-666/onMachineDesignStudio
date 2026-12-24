# .107z: Bildwarteschlange und explizite Dateipruefung

**Bildjobs.** Bei Annahme durch den Watcher binden Lithophane (stehend und
flach), Stencil, ColorPic und StringArt PHOTO ihre Bilddatei an Dateisystem-
Identitaet, Groesse, mtime und ctime. Der begrenzte 16-MiB-Reader prueft diese
Identitaet am offenen Dateideskriptor und noch einmal am Pfad. Ein Austausch
oder eine Aenderung vor oder waehrend des Lesens verweigert den Job vor der
Bilderzeugung. Der unveraenderte Bildinhalt wird einmal eingelesen und als
Bytes verarbeitet. Die Dateiliste aktualisiert auch bei gleichem Namen und
neuer Revision ihre Abmessungen. StringArt-Deduplizierung unterscheidet
Bildrevision und alle erfassten Geometrieparameter; eine spaetere
Watcher-Abfrage ersetzt nicht mehr die fuer den Job erfasste Ausgabeoption.

Grenze: Dies ist keine Hash- oder Dateisystemreservation und die Revisions-
aufnahme erfolgt beim Watcher, nicht bei Anzeige oder erstem LCD-Klick.
Zwischen Klick und Watcher-Annahme kann ein gleichnamiges Bild getauscht
werden. Ein angreifender Prozess oder Aenderungen nach dem Leseabschluss sind
nicht ausgeschlossen; die bereits eingelesenen Bytes bleiben jedoch die des
Jobs. Bildloeschen und andere Bild-/Plotterpfade haben keinen solchen neuen
Vertrag. Nicht automatisch eine physisch sichere Ausgabe oder Fehlerzustellung.

**FILE_CHECK.** RETAG und RE-FIX verwenden vor jedem Rewrite den verifizierten
Original-Snapshot unter `.r2_originals`, konservative Idle-/Bewegungspruefung,
Busy-Acknowledgement und die lokale Aux-Sperre gegen Scanner, Dateifixes und
Generatorworker. Bekannte Kalibrierungs-/Datenexporte, Symlinks und Plotter-
Dateien werden nicht umgeschrieben. Bei Archivfehler oder Aenderung zwischen
Snapshot und Rewrite bricht der Lauf ab und meldet einen Fehler statt Erfolg.
Der Quellhash wird nach dem Archivieren erneut gegen den Snapshot verglichen. Der bisher unerreichbare RETAG=2-Zweig
ist erreichbar. Pro ausdruecklicher Anforderung werden hoechstens 20 Eintraege
behandelt; weitere Anforderungen setzen in derselben Watcher-Laufzeit nach dem
letzten Namen fort, am Ende beginnt ein neuer Durchlauf. Ein Neustart oder
Moduswechsel setzt den Cursor zurueck; neu eingefuegte fruehere Namen kommen
spaetestens im naechsten Durchlauf dran. Keine Hintergrund-Fortsetzung.

Bei Fehlern nach einem gestarteten Rewrite ist keine Transaktion oder Ruecknahme
versprochen; fruehere Dateien koennen bereits bearbeitet sein. Der Idle-Snapshot
und die kooperativen Sperren verhindern keine unabhaengigen Writer oder externe
Start-/Zustandswechsel. Originale per `python3 tools/r2_archive.py --root
<gcodes> list` / `verify` ansehen und nur nach Stillsetzen von Drucker und
Writern mit `restore --file ... --to ... --confirm-printer-and-writers-stopped`
an einen neuen Namen wiederherstellen. Das Archiv braucht freien Speicherplatz.

105 gezielte Offline-Tests (reale Reader/Generatoren und Watcher-Callback-ASTs,
Klipper-/Transport-/Geraetedoubles), Konfigurationsvalidator und Syntaxpruefung
bestanden. Keine reale Pi-, Moonraker-, Drucker-, Netz- oder Stromausfallabnahme.
