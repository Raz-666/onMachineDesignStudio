# Praxisplatten: Quellenbindung beim Slicen – Arbeitsstand

Die akzeptierte Praxisplatte besitzt eine private STL-Queuekopie. Bisher wurde
aber für den zusätzlichen JSON-Beleg der Dateihash *nach* dem Slicen und der
Veröffentlichung noch einmal von dieser Quelle gelesen. Ein zwischenzeitlicher
Wechsel konnte damit einen Hash für andere Bytes melden als die vom Slicer
verwendeten. Auch das Ablehnen einer seit Annahme geänderten Quelle erfolgte
zuvor im Watcher vor dem eigentlichen Sliceraufruf, nicht als gemeinsame
Kopierprüfung im Plattenbauer.

Änderung im Arbeitsbaum: gezielte Prüfung im 187-Test-Block bestanden; die
vollständige Wiederholung nach späteren Watcher-/Menükorrekturen steht aus:

- Neue Einzelplatten kopieren höchstens 32 MiB in ein privates temporäres STL,
  prüfen regulären Dateityp, Vorher-/Nachher-Dateiidentität und, sofern im
  gespeicherten Job vorhanden, dessen angenommene Revision. Beim Kopieren wird
  kooperativ auf Abbruch geprüft. Der Slicer und sein bestehender Cache lesen
  diese Arbeitskopie; ein erneuter Hash danach erkennt gewöhnliche Änderungen
  der privaten Kopie während des Laufs.
- Der Hash steht als `R2-PRACTICAL source-stl-sha256` im privaten fertigen
  G-Code, bevor Metadaten und dauerhafte Ausgabereceipts erstellt werden. Er
  beschreibt die **zusammengesetzte Platten-STL**, nicht die Originalität der
  Einzelteile. Der separate JSON-Beleg verwendet denselben Hash und wird wie
  bisher nach der Ausgabe best effort geschrieben; er kann etwa bei einem
  Stromausfall fehlen. Die G-Code-Zeile überlebt dagegen den normalen Replay
  einer bereits versiegelten Ausgabe. Vorhandene historische/recoverte Platten
  werden nicht nachträglich verändert oder als neu belegt ausgegeben.
- Neue Offlinefälle decken spätere Änderung der Originaldatei, Änderung der
  privaten Kopie beim Sliceraufruf, veraltete Auftragsrevision, Abbruch während
  des Kopierens und Replay ab. Die Datei `test_bricks_plate_jobs.py` hatte den
  direkten unittest-Einstieg vor einer später definierten Replay-Testklasse;
  dieser steht jetzt am Ende, damit auch diese Klasse im direkten Lauf erfasst
  wird. CI-Eintrag ergänzt; die Einzeltests bestanden im 187-Test-Block.

Keine exklusive Zugriffssperre gegen fremde Prozesse, kein Schutz gegen jeden
gezielt synchronisierten Eingriff und kein physischer Passungs-, Material- oder
Qualitätsnachweis. Die Datei-/Verzeichnissemantik und zusätzlicher Plattenkopie-
Aufwand müssen auf dem tatsächlichen Pi separat geprüft werden. Eine
vollständige Provenienz- und Recoveryprüfung aller anderen Jobfamilien bleibt
weiter offen.
