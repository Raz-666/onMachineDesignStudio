# .98 – PA-Kontext, begrenzter Softwareabschluss

Vertrag: ../PA-CONTEXT-26.98.md. Vier andere Werkzeuge und Gesamt-M01 offen.
Realer gepinnter Klipper-GCode-/VirtualSD-Dispatch; simulierte Thermik/Motoren,
keine physische Abnahme. .97-Smooth und .96-LIVE-Prioritaet bleiben erhalten.

Runners: prepare (einmalige Stamp-/Golden-/PDF-Umstellung), dual (381 Methoden
je Umgebung), workflow (alle acht CI-Bloecke), watch-ci (exakte Quell-CI),
package (zwei komplette immutable-source ZIPs), review (zwei komplette
Reviewarchive), finalize (Abschlussassertionen/Hashliste).
Abschlusswerte erst nach beendeten Pruefungen in summary.json.

48 volle Dual-Logs; Workflowlogs verlustfrei per restore-log.py aus hash-
gepruefter .87-Basis rekonstruierbar. SHA-fixierte .97-Fixture: PA-BEGIN,
PA-VALUE, PA-RESULT, FLOW-SD-FAN; Quelle/Hashes in fixture.json und Test.
Historische ZIPs und alte Pruefsummen bleiben unveraendert.

Abschluss: 381 Methoden je Umgebung, 48 vollstaendige Logs; alle acht lokalen
Bloecke exit 0, exakte Quell-CI completed/success, 2085 Makros, 23 Goldens,
28 PDFs. Zahlen/Hashes: summary.json und SHA256SUMS. Kein Gesamtabschluss.
