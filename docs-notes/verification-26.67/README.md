# 26.67 Offline-Abschluss und erhaltene Erstfehler

42 lokale Suiten/Gates schließlich Exitcode 0, 477 unittest-Fälle.
Makro 2078/2078, Golden 23/23, Gen Sweep 481/481, Audit 82 Dateien/0 FAIL.
Alle 28 PDF-Builder Exit 0 und 28 .67-Stempel geprüft.

`initial-results.json` und `initial-*.txt`: erste vollständige Batterie,
mit 2074/2078 Makro und jeweils nichtgrünem Spell-/Gen-Sweep.
R54-Fall erbte printing, drei neue Menüpfade waren noch nicht im geplanten
Inventar, neues Wertlabel brauchte einen Minimalstatus-Default, deutscher
Wortschatz war dem englischen Linter unbekannt, Webexport war noch veraltet.
Eng begrenzt korrigiert, keine Tests entfernt, keine Produktionsguards gelockert.
Nachlauf: Makro, Spell, Gen Sweep, Config, neue Smooth-Suite und Golden.
`results-final.json` enthält diese sechs Nachläufe und die unveränderten übrigen
36 erfolgreichen Erstläufe. Nicht als ein fehlerfreier Erstlauf ausgeben.

Smooth: 20 eigene Tests einschließlich Cleanup-Fehlerinjektion, zusätzlich
Shapely 1.8. Zwei alte FLOW-Dateien bytegenau gegen .66-Producer gefroren.
`smooth-initial-failure.txt` bewahrt die ersten drei Entwicklungsfehler.
Nominale Tangentialkontakte des ersten Entwurfs wurden geometrisch durch
expliziten 90%-Pitch ersetzt, nicht durch gelockerte Kontaktprüfungen.

`actual-smooth.gcode.txt` ist eine echte generierte Defaultdatei als Beleg,
KEIN automatisch auswählbarer Druckauftrag. `actual-smooth-reader.json`:
realer gepinnter Klipper-Dispatcher/Reader bis complete, 19 Messlinien und
331 Moves; Gerätestatus ist simuliert. Erstes 5s-Fixture-Joinlimit unter Last
vermerkt, identische Datei mit begrenztem 30s-Join erneut geprüft. Kein
Produktionszeitlimit angehoben. Replay als Text beigelegt.

`main66-comparison.json`: separat nach grünem Merge aus origin/main gebaute
.66-ZIP ist byteidentisch mit dem unveränderten veröffentlichten Archiv.
Die .67-ZIP wird erst nach diesem Quell-Freeze gebaut; nur ZIP/Sidecar folgen.
Spätere Inventarbelege bleiben bis zum main-Vergleich getrennt unter releases/.

Weitere Originalinventare: verification-26.67-inventory. Keine neue Geometrie-
oder ganze Setfreigabe, sondern zusätzliche vollständige BLOCKED-Belege mit
dem unveränderten eingefrorenen .65-Prüfer. Alle Botanicals bleiben Auftrag.
Keine Hardware-/Haftungs-/Montageabnahme; 0 ganze Originalsets freigegeben.
