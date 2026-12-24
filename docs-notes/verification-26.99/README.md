# .99 – begrenzter Retract-SD-Kontext, LIVE-Prioritaet erhalten

Vertrag: ../RETRACT-CONTEXT-26.99.md. Drei andere Werkzeuge und Gesamt-M01 offen.
Echter gepinnter Klipper-GCode-/VirtualSD-/firmware_retraction-Dispatch mit
simulierten Motoren/Thermik; keine physische Abnahme. .97-Smooth/.98-PA und
.96-LIVE-Prioritaet erhalten. Resultat ist Wunschpraeferenz, keine Pin-Freigabe.

Runners: prepare (einmalige Stamp-/Golden-/PDF-Umstellung), dual (428 Methoden
je Umgebung), workflow (alle acht CI-Bloecke), watch-ci (exakte Quell-CI),
package (zwei komplette immutable-source ZIPs), review (zwei komplette
Reviewarchive), finalize (Abschlussassertionen/Hashliste).
Abschlusswerte erst nach beendeten Pruefungen in summary.json.

52 volle Dual-Logs; Workflowlogs verlustfrei per restore-log.py aus hash-
gepruefter .87-Basis rekonstruierbar. SHA-fixierte .98-Fixture: Retract-BEGIN,
Retract-VALUE, Retract-RESULT, FLOW-SD-FAN; Quelle/Hashes in fixture.json/Test.
Historische Gegenproben: alter Materialwechsel und falscher Best-Text ohne
natives Modul. Alle 16 LIVE-Pin-Masken nach erfolgreichem Messlauf geprueft.
Historische ZIPs und alte Pruefsummen bleiben unveraendert.

Abschluss: 428 Methoden je Umgebung, 52 vollstaendige Logs; alle acht lokalen
Bloecke exit 0, exakte Quell-CI completed/success, 2085 Makros, 23 Goldens,
28 PDFs. Zahlen/Hashes: summary.json und SHA256SUMS. Kein Gesamtabschluss.
