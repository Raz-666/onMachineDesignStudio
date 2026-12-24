# .97 – Smooth-Kontext, begrenzter Softwareabschluss

Vertrag: ../SMOOTH-CONTEXT-26.97.md. Andere fuenf Werkzeuge bleiben offen.
Echter gepinnter Klipper-GCode-/VirtualSD-Dispatch; Motor-/Thermikgeraete simuliert.
Keine physische Abnahme, kein globaler MASTER-/M01-Abschluss.

Runners: prepare (einmalige Stempel-/Golden-/PDF-Umstellung), dual (340 Methoden
je Umgebung), workflow (alle acht CI-Bloecke), watch-ci (exakte Quell-CI),
package (zwei komplette immutable-source ZIPs), review (zwei komplette
Reviewarchive). Ergebnisse erst nach beendetem Lauf in summary.json.
Logs bleiben vollstaendig; workflow-XX.txt.delta.xz wird ueber restore-log.py
mit hashgepruefter .87-Basis bytegenau rekonstruiert. Keine gekuerzten Logs.
Historische ZIPs und bestehende Pruefsummen werden nicht ueberschrieben.

Neue Fixture: drei unveraenderte .96-Makrokoerper, SHA-Fixierung im Test und
fixture.json. Historische Gegenprobe akzeptiert falsches aktuelles Material;
der heutige Vertrag lehnt es ohne Save/native/move/Erfolgswirkung ab.

Abschluss: 340 Methoden je Umgebung, 44 vollstaendige Logs; alle acht lokalen
Bloecke exit 0, exakte Quell-CI completed/success, 2085 Makros, 23 Goldens,
28 PDFs. Zahlen/Hashes: summary.json und SHA256SUMS. Kein Gesamtabschluss.
