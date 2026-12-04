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

Duale Matrix, vollstaendiger lokaler Workflow, Quell-CI und reproduzierbares
komplettes ZIP werden erst nach erfolgreichem Abschluss ergaenzt.
Keine vorweggenommene Freigabe; MASTER/A38/C39/Botanicals, 32607/93061 offen.
