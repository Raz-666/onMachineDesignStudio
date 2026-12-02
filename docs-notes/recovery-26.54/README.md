# Gesicherter Altstand vor Fortsetzung 26.54

Die Arbeitskopie war erneut auf 9cc3896 mit lokalen Änderungen aus 26.29/26.30
zurückgefallen. Vor jeder Synchronisierung wurden der vollständige binäre
Tracked-Patch und alle fünf ungetrackten Dateien gesichert. Drei ungetrackte
Dateien sind bereits bytegleich im gemergten Stand enthalten; die zwei anderen
liegen unverändert unter `unique-untracked/` (Markdown verlustfrei gzip-komprimiert, Python als `.py.txt`, nicht aktiv).
Hashmanifest daneben. Beide Recovery-Stashes bleiben unangetastet.

Nach Nachladen der abgeschnittenen Git-Historie ausschließlich Fast-forward auf
d78edc1, ohne Reset, Force-Push, Zweigwechsel oder Übernahme alter Änderungen
über aktuelle Dateien. Der ältere Text ist Archivmaterial, keine neue Anweisung.
