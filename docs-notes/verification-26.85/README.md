# Pruefbelege 26.85: alte Layerplaene im SD-Kalibrierdruck sperren

Vertrag: `docs-notes/CALIBRATION-LAYER-PLANS-26.85.md`. Vier alte Befehle
SET_STOP_AT_LAYER (auch 0), PAUSE_NEXT_LAYER, PAUSE_AT_LAYER und interner
_END_AT_LAYER pruefen vor Parametern und Seiteneffekten active/beide
Fehlersperren/versioniertes natives Startfenster. Nur erklaerende RESPOND-
und kurze M117-LCD-Zeile: direkte SD Pause/Abbruch verwenden. Keine falsche
Pause/Ende-Zusage, keine Plan-/Praeferenz-/Sperraenderung oder roher Cancel.
Vorhandene Normalplaene bewusst nicht geloescht, Normaldruckausgabe identisch.

Neuer Ablehnungstest faellt VOR Produktfix bei allen sechs Werkzeugen durch.
Gepinnte .84-Testfixture (kein Git-History-Zugriff) und zwei bleibende Altcode-
Gegenzeugen: gespeicherte Pause-/Statusplaene trotz SD sowie direkter nativer
Cancel mit injizierter Ausnahme, heissen Zielen und ohne abort_pending.
Kein erfundener realer Drucker-/MCU-Stoppbeweis. Erste Vollsuite dauerte 41s,
der Bash-Aufruf endete vorher mit Timeout; Prozess nicht dupliziert, wirklicher
Logabschluss 13/13. Danach verwaltete Hintergrundjobs. Explizites LCD-Orakel
anschliessend ergaenzt; finaler Default-Plantest separat vollstaendig wiederholt.

13 neue Methoden: alle sechs paused/laufende echte positive Extrusionsgrenze,
initiales Bett/Hotend, echte erste Reactorfreigabe vor BEGIN, Temp-Zwischenstufe
heizen/kuehlen, Stop-/Cleanupfehler mit Retry, isolierte Fehlersperren, Guard
vor alten Daten/ungueltigen Parametern, Normal-/fehlender-Status-Paritaet und
weiterhin funktionierende direkte SD-Pause/Weiter/Abbruch. Gepinnte originale
Klipper-Reader/Dispatch/PauseResume, Geraete sind Status-/Recordingdoubles.
Normale Cancel-vor-PRINT_END-Reihenfolge nur mit Transportrecordern geprueft,
kein nativer Normaldruck oder Hardwarezertifikat behauptet.

Turnstart hatte unerwartet wieder alten lokalen HEAD .29/.30. 71 Dateien
unveraendert SHA-erfasst in releases/recovery-after84 und eigenem Git-Stash
bewahrt. Flache History erst vertieft, dann nur fast-forward auf gepushtes
.84. Kein reset/keine Anwendung alter Daten/kein anderer Branch. Identitaeten
und Manifest separat, grosse Backups absichtlich keine Produkt-/Reviewdaten.

Sechs Produzenten und Menuequellen bytegleich .84. Legacy-Engines nur neuer
Release-Stempel. 23 Goldens vorher und mit In-Memory-Altstempel gleich,
danach absichtlicher Stamp-Refreeze und 23/23 neu bestanden. Alle 28 PDFs
neu gebaut, Stempel/Hashes gelesen. Neun alte Kalibrier-/Pausechecks gruen;
Manualchecker samt vorhandener Hinweise erhalten, keine Volltextparitaet.

Final: 13/13 neue Plan-, 13/13 Hook-, 17/17 Rechner-, 13/13 Z-, 14/14
Motion-, 14/14 Cleanup-, 13/13 Stopp- und 13/13 Temperaturtests unter
Shapely 2.2.0 und 1.8.5.post1: 110 Testmethoden je
Umgebung. Alle acht lokalen Workflow-Schritte exit 0: Makros 2078/2078,
Goldens 23/23, R197 481/481, 82 Auditdateien ohne Fehler und 224 Megatest-
laeufe/237 Dateien/0 Fehler. GitHub-Quell-CI 47448065019 auf a048a44
completed/success, PR-64-Mergebaum identisch zur Quelle. Komplettes ZIP mit
3542 Dateien aus genau diesem Quellcommit: exakte Git-Blobs/Modi/CRC/
Sidecar, zwei Bauten bytegleich. Historische Archive .69 bis .84 unveraendert.
Backup/Stash des alten Workspaces bei Abschluss erneut hashgeprueft.
Paket-/Belegcommit folgt separat; Quell-CI bezeichnet nicht den spaeteren
selbstreferentiellen Paketstand. MASTER/A38/C39/Botanicals und 32607/93061
bleiben offen, keine physische Hardwarefreigabe.
