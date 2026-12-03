# Wiederherstellung vor Arbeit 26.58

Der Sandbox-Checkout stand wieder auf 9cc3896 mit dem alten 26.30-Diff.
Alle Änderungen und ungetrackten Dateien zuerst in einem neuen Recovery-Stash
bewahrt; keinen alten Stash angewendet. Der Tracking-Diff ist bytegleich zum
bereits versionierten Recovery-Patch 26.54/26.33. Beide abweichenden ungetrackten
Textdateien sind ebenfalls bytegleich zu den dort bewahrten Einzeldateien;
die übrigen drei ungetrackten Dateien stimmen mit dem aktuellen HEAD überein.
Daher keine zweite große Binärkopie ins Repository aufgenommen.

Der anfängliche Fast-forward scheiterte an zwei flachen Historiengrenzen.
Nach Vertiefung der bestehenden Historie gelang der echte Fast-forward auf
41eb10d. Kein Reset, Force-Push, Branchwechsel oder alter Stash-Pop.
Manifest benennt Hashes und bereits vorhandene Sicherungsorte. Originalquellen
und Python-Umgebung mussten als ausgeschlossene Caches neu hergestellt werden;
256 verwendete Quell-Dateihashes gegen die letzten Originalbelege geprüft:
0 Abweichungen. Keine Zugangsdaten verwendet oder gespeichert.
