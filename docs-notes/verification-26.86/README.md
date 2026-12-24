# Pruefbelege 26.86: nativen Extra-Unretract-Wert wirklich setzen

Vertrag: `docs-notes/UNRETRACT-EXTRA-26.86.md`, A38-13/C39-13-Teilpfad.
Alter SET_UNRETRACT_EXTRA speicherte/meldete einen Wert, der gepinnte reale
SET_RETRACTION-Handler ignorierte den falschen Schluessel jedoch still.
Neue native Wirkungsprobe scheitert vor Fix; .85-Gegenzeugnis bleibt aktiv.
Jetzt korrekt UNRETRACT_EXTRA_LENGTH, Finite-/Schluessel-/Bereichspruefung vor
Writes, ohne Modul keine Scheinspeicherung, Abfrage aktueller nativer Wert.
Native Annahme VOR Speichern und ret_unretx, kein Erfolg bei nativer Ausnahme.
Keine behauptete Geraet/Dateisystem-Transaktion: separate SAVE-Ausnahme laesst
neuen nativen Wert bei alter Praeferenz zurueck, anschliessende Abfrage bleibt
wahr. Aktive/beide Fehlersperren/natives Startfenster sperren mit LCD-Hinweis.

15 Methoden mit originalem SET_RETRACTION/G10/G11 aus dem gepinnten Klipper
(e6c3e65..., SHA und GPLv3-Quelle getrennt). Konfigurationskonstruktion und
Geraetetransport sind Doubles. Native Statuswerte und EMITTIERTE E-/Feed-
Woerter einschliesslich State-Restore, keine physische Extrusionsmenge oder
installierte Firmwareversion behauptet. Keine doppelte Setter-Implementation
im Test. 0/.05/3, stale Praeferenzabfrage, Text/NaN/Inf/Unbekanntes, fehlendes
Modul, native und separate SAVE-Ausnahme, Altfehler; sechs echte gepinnte
SD-Reader paused/laufende positive G1-Grenze/initiales Bett-Hotend/Stop- und
Cleanupfehler mit Retry/erste native Reactorfreigabe/isolierte Sperren.
Erster 14er-Lauf fand Textvalidierung als echten Produktfehler: float('nan')
gab bei Text einen STRING-Default zurueck. Jetzt numerischer Ausserbereichs-
Sentinel fuer explizite Ablehnung, nicht Text still als 0. Keine abgeschwaechte
Assertion. R111 korrigiert falschen Key UND prueft schreibfreie Ablehnung ohne
Modul; optionaler Status nur im positiven Fall ergaenzt, Minimaldrucker sonst
unveraendert (keine erfundene globale optionale Hardware).

Turnstart wieder alter .29/.30-Workspace: 71 Dateien SHA-erfasst unter
releases/recovery-after85 und in eigenem Git-Stash bewahrt. Fetch nach
Timeout nicht dupliziert, Liveness/Ref geprueft, dann nur fast-forward auf
gepushtes .85; kein Reset/Stash-Anwenden/Branchwechsel. Manifest separat.

Sechs Produzenten und Menuequellen bytegleich .85, Legacy-Engines nur Stempel.
23 alte Goldens vor Bump UND mit In-Memory-Altstempel gleich, danach bewusster
Stamp-Refreeze mit 23/23. Kein Geometrie-/Formel-/Bauteiltoleranzumbau.
Separater Live-Setter und andere Retractwege nicht global abgenommen.

Fuenf strukturierte native Handlerfaelle zusaetzlich ausgefuehrt: 0/.05/3,
Altfehler und SAVE-Ausnahme/aktuelle Abfrage, nur synthetische Recordings.
Alle 28 PDFs neu gebaut, Stempel/Hashes gelesen und gesichert.

Final: 15/15 neue native Extra-, 13/13 Plan-, 13/13 Hook-, 17/17 Rechner-,
13/13 Z-, 14/14 Motion-, 14/14 Cleanup-, 13/13 Stopp- und 13/13 Temperaturtests
unter Shapely 2.2.0 und 1.8.5.post1: 125 Methoden je
Umgebung. Alle acht lokalen Workflow-Schritte exit 0: Makros 2078/2078,
Goldens 23/23, R197 481/481, 82 Auditdateien/0 Fehler und 224 Megatestlaeufe/
237 Dateien/0 Fehler. GitHub-Quell-CI 47456972142 auf e1171d0 completed/
success, PR-64-Mergebaum identisch zur Quelle. ZIP mit 3604 Dateien
exakt aus diesem Quellcommit: Git-Blobs/Modi/CRC/Sidecar, zwei Bauten bytegleich.
Historische Archive .69 bis .85 unveraendert. Backup/Stash erneut geprueft.
Native Offlineproben laufen im Repository/CI; analyse-Referenzen wie bisher
nicht Teil des Produkt-Installationspakets und kein Runtimeimport. Paket-/
Belegcommit folgt separat; Quell-CI bezeichnet nicht den selbstreferentiellen
spaeteren Paketstand. MASTER/A38/C39/Botanicals und 32607/93061 bleiben offen,
keine physische Hardwarefreigabe.
