# .101 – begrenzter deklarierter Temp-SD-Ergebniskontext

Vertrag: ../TEMP-CONTEXT-26.101.md. Iron/Gesamt-M01/physische Abnahme offen.
Echter gepinnter Klipper-GCode-/VirtualSD-/firmware_retraction-Dispatch,
Thermik/Motoren simuliert. .96-Pins/.97-Smooth/.98-PA/.99-Retract/.100-Flow
bleiben erhalten. Temp setzt zwei gespeicherte Wuensche, keine Heizung und
keine behauptete Speichertransaktion. Kein globaler Best-Erfolgstext.

Runners: prepare (einmaliger Stamp/23Golden/28PDF-Refreeze), dual (521 Methoden
je Umgebung / 60 vollstaendige Logs), workflow (alle acht CI-Bloecke),
watch-ci (exaktes Quell-HEAD), package (zwei immutable-source Voll-ZIPs),
review (zwei komplette Reviewarchive), finalize (Abschlussassertionen/Hashes).
Erfolg erst nach abgeschlossenen Pruefungen in summary.json verbindlich.
Workflowlogs komplett per restore-log.py aus gehashter .87-Basis; Dual-Tar.XZ
mit jedem Originalbyte verglichen. Historische .100-Fixture reproduziert
Materialwechsel mit alter Uebernahme und den alten unbedingten Best-Text.
.78/.79-Workflow06-Gziplogs verlustfrei als Deskriptoren: Originalcontainer,
Gitbytes und unveraenderte alte SHA256SUMS geprueft. Historische ZIPs bleiben.

Initialer vollstaendiger Makro-Preflight:2084/2085; der unveraenderte R106-
Kompatibilitaets-Sweep entdeckte im neuen Helper den direkten Zugriff auf
die bei Minimal-/Referenzfixture fehlende heater_bed-Configsektion. Sicherer
get-Zugriff ergibt nun unbekannten Kontext statt Templatefehler; keine
Default-Temperatur erfunden, kein Checker angepasst. Eigene negative
Dispatchprobe prueft fehlende Bettsektion. Vollstaendiger Anfangslog in
macro-initial.txt.delta.xz, Schema wie Workflow06-Deskriptor gegen .87.

Rekonstruktion des kompletten ersten Preflight-Logs:
`python3 docs-notes/verification-26.101/restore-log.py macro-initial.txt NEW_OUTPUT`
(neuer Zielpfad, bestehende Datei wird nicht ueberschrieben).

Abschluss: 521 Methoden je Umgebung, 60 vollstaendige Logs; alle acht lokalen
Bloecke exit 0, exakte Quell-CI completed/success, 2085 Makros, 23 Goldens,
28 PDFs. Zahlen/Hashes: summary.json und SHA256SUMS. Kein Gesamtabschluss.
