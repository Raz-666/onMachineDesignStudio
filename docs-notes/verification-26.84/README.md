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

Final: 13/13 neue Hook-, 17/17 Rechner-, 13/13 Z-, 14/14 Motion-, 14/14
Cleanup-, 13/13 Stopp- und 13/13 Temperaturtests unter Shapely 2.2.0
und 1.8.5.post1: 97 Testmethoden je Umgebung. Alle acht lokalen
Workflow-Schritte exit 0: Makros 2078/2078, Goldens 23/23, R197 481/481,
82 Auditdateien ohne Fehler und 224 Megatestlaeufe/237 Dateien/0 Fehler.
GitHub-Quell-CI 47431337987 auf a2f657f completed/success, PR-64-Mergebaum
identisch zum Quellbaum. Komplettes ZIP mit 3485 Dateien aus exakt
diesem Quellcommit: exakte Git-Blobs/Modi/CRC/Sidecar, zwei Bauten bytegleich.
Historische Archive .69 bis .83 unveraendert. Paket-/Belegcommit folgt separat;
Quell-CI-Erfolg bezeichnet nicht den spaeteren selbstreferentiellen Paketstand.
MASTER/A38/C39/Botanicals und 32607/93061 bleiben offen, keine Hardwarefreigabe.
