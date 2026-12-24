# Wiederherstellung vor .93

Der neue Arbeitsbereich stand unerwartet wieder auf 9cc3896 mit dem alten
.30-Dirty-Stand. Vor jeder Aenderung wurden alle 71 geaenderten/ungetrackten
Dateien samt SHA/Groessen in releases/recovery-next/workspace-before.tar.gz
gesichert und jede Archivdatei gegen den Worktree byteverglichen. Erst danach
Remote-Branchkopf 529f8ff verifiziert und derselbe Branch wiederhergestellt.

Dauerhafte verlustfreie Deduplikation: Der vollstaendige Binary-Diff der
66 getrackten Dateien ist exakt identisch mit dem bereits getrackten
recovery-26.33/workspace-before-sync.patch.gz. Basis bleibt 9cc3896, Patch-SHA
im Manifest. Von fuenf alten ungetrackten Dateien liegen drei unveraendert am
Originalpfad; die zwei abweichenden Originale liegen hier komplett als GZ.
Manifest enthaelt alle Original-SHA/Groessen und jeweilige Rekonstruktion.
Keine historischen ZIPs geloescht/ersetzt; keine verlorenen Originalbytes.
