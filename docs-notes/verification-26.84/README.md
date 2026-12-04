# Pruefbelege 26.84: alte Tower-/Layer-Hooks sperren

Vertrag: `docs-notes/CALIBRATION-TOWER-HOOKS-26.84.md`. Drei alte Befehle
koennen nicht mehr Heiz-, Praeferenz-, Layer-/L2-/Pause-/Ende-Aenderungen in
sechs laufende SD-Kalibrierungen einspielen. Vor jedem Seiteneffekt sperren:
active, abort_pending, cleanup_pending und versioniertes natives Startfenster.
Eigene SD-Stufen/Layer weiterhin wirksam. Altes tt_active fuer spaetere
Normaldateien bewusst erhalten, kein stilles Zuruecksetzen von Praeferenzen.

Vorheriger Ablehnungstest scheitert sechsmal auf echter alter Implementation.
Gepinnte nicht installierbare .83-Fixture mit Body-/Dateihashes, zwei bleibende
Altcode-Gegenzeugen. Erster kompletter Testlauf fand drei Harnessprobleme:
mode zu frueh printing vor BEGIN, standby-Dateiauswahl mit nativer erster
Workergrenze verwechselt, Stats-Objekt vor sync als Dict behandelt. Korrigiert
mit echtem ersten reactor.pause im gepinnten Reader und ohne abgeaenderte
Produktassertion. Alter Neunertest fand zusaetzlich fehlenden print_stats-
Status: Startfenster nur bei vorhandenem Status pruefen, normale Ausgaben
mit fehlendem _FLOW_SD/print_stats jeweils und gemeinsam gegen .83 vergleichen.
Falscher Pfad check_manual.py scheiterte; wirklich r265_manual_check.py
benutzt. Seine drei vorhandenen Hinweise werden nicht als Vollparitaet ausgegeben.

13 neue Methoden; echte gepinnte VirtualSD-/Dispatcher-/PauseResume-Logik,
Status-/Recordinggeraete statt realer Hardware. Paused/laufende G1-Grenze,
initiales Bett/Hotend, Temp-Zwischenstufe heizen/kuehlen, erste native
Startfreigabe, Stop-/Cleanupfehler mit Retry, isolierte Fehlersperren, frueher
Guard ohne alten Parameterkontext, normale Start-/Stop-Persistenz und
Normal-/fehlender-Status-Bodyparitaet. Keine physische Temperatur-/Motor-
oder MCU-Stoppzeitabnahme. Normale Dateien/Verzeichnisse nicht reserviert.

Sechs Produzenten und beide Menue-Dateien bytegleich .83. Beide Legacy-
Engines ausschliesslich neuer Release-Stempel. 23 alte Goldens vor Stampbump
UND mit In-Memory-Altstempel gleich; danach absichtlicher Stamp-Refreeze und
23/23 neu bestanden. Kein Geometrie-/Bauteiltoleranz-/Formelorakel geaendert.
Alle 28 PDF-Builder erfolgreich, Release-Stempel und Hashes gelesen/geprueft.

Abschliessende duale Matrix, kompletter lokaler Workflow, Quell-CI und
reproduzierbares vollstaendiges ZIP folgen erst nach erfolgreichem Abschluss.
Keine vorweggenommene Freigabe; MASTER/A38/C39/Botanicals, 32607/93061 offen.
