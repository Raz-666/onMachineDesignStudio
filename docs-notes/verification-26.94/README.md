# .94: SD-Schreibsperre fuer CLEAR_OVERRIDES

Vertrag ../CLEAR-OVERRIDES-26.94.md. 14 neue Methoden, echte gepinnte Klipper-
Handler fuer GCode/VirtualSD/PauseResume/FirmwareRetraction, simulierter Motor/
Heiz-/UI-Transport. Roter Vorabtest: sechs echte SD-Familien werden von .93
noch trotz Sperre veraendert. Historische SHA-fixierte Kopie bleibt als
Gegenbeispiel und Schreibplanorakel. Ausserhalb der Sperre 66 Saves und Sync
unveraendert; neue ehrliche Erfolgsmeldung ohne 1:1-Versprechen. Urspruenglich
im Test falsch geschaetzte 68 Saves wurden anhand des Originalplans auf 66
berichtigt; acht Speicherfehlerpunkte enthalten ausdruecklich den letzten Save.

265 Methoden je Testumgebung bestanden, davon 14 neue. Vollstaendige Logs in
36-Member-TAR/XZ samt Member-/Container-SHA, alle Bytes zurueckverglichen.
Die neue Suite wird nach Quellfreeze nochmals in beiden Umgebungen geprueft.
Acht vollstaendige lokale Workflowlogs verlustfrei gegen unveraenderte .87-
Basis komprimiert, restore-log.py rekonstruiert Basis-/Voll-SHA und Laenge.
Keine gekuerzten Loginhalte. Archiver separat, RSS-Grenze unveraendert.

23 alte Goldens vor/mit altem Stamp, Refreeze nur Version; Engines/Web nur
Stamp, SD-Produzenten/LCD/JSON-Exporter und alle anderen Makros unveraendert.
28 PDF-Bauten/Stempel/Hashes. Zwei unabhaengige vollstaendige committed-source
ZIP-Bauten, alle vier Stempel/Blobs/Modi/CRC/Sidecar. Historische Archive bleiben.
Zwei komplette Reviewarchive bytegleich, alle Quellbytes verglichen, Snapshot
vor finalem Beleg-Metadatenfreeze. 128 MiB/10000 und Dateifilter unveraendert.
Quell-CI gilt fuer exakten Quellcommit, nicht den spaeteren Paket-/Belegcommit.

Arbeitsbereich erneut auf altes .30-Dirty-Checkout zurueckgefallen: erst alle
71 Dateien/TAR bytegesichert, dann jede Original-SHA/Groesse und den gesamten
Binarypatch mit .93-Recovery verglichen. Alle identisch, keine neuen Originale
oder doppelten Archive notwendig. Erst danach denselben aktiven Remote-Branch
auf bestaetigtes 82652a1 wiederhergestellt. workspace-recovery-proof.json
prueft Wiederherstellbarkeit erneut durch echte Basis+Patch-Rekonstruktion.

Keine globale Alles-fertig-/AS_SLICED-/LIVE-Lock- oder Hardwarefreigabe.
Abschluss: alle acht lokalen Workflowbloecke exit 0; exakt dieser Quellcommit
hat completed/success auf GitHub, PR-Mergetree gleich. 265 Methoden je Umgebung,
14 neue nochmals auf eingefrorener Quelle, 2081/2081 Makrochecks, 23/23 Goldens,
28 PDFs samt Stempel/Hash. Zwei volle Quell-ZIPs bytegleich; Details in summary,
archive-validation und SHA256SUMS. Paket-/Belegcommit folgt nach Quell-CI und
ist nicht selbst der hier qualifizierte Quellcommit.
