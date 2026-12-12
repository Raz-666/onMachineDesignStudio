# .100 – manueller Flow-Rechner, begrenzter deklarierter Kontext

Vertrag: ../FLOW-CONTEXT-26.100.md. Kein SD-Sweep, kein RAM-Abschlusszeuge
fuer einen Druck! RAM-Zeuge gilt nur fuer die manuelle Berechnung. Echte
gepinnten Klipper-Dispatchtests; Thermik/Motoren simuliert. .96-LIVE-Pins
und .97/.98/.99 bleiben erhalten. Temp/Iron/Gesamt-M01/physische Abnahme offen.

Runners: prepare (einmalige Stamp-/Golden-/28PDF-Umstellung), dual (470 Tests
je Umgebung, 56 vollstaendige Logs), workflow (alle acht CI-Bloecke), watch-ci
(exaktes HEAD), package (zwei immutable-source Voll-ZIPs), review (zwei volle
Reviewarchive), finalize (belegte Abschlussassertionen/Hashliste).
Zahlen erst nach erfolgreichem Abschluss in summary.json verbindlich.
Workflowlogs vollstaendig per restore-log.py rekonstruierbar; Dual-Tar.XZ
mit jedem Byte verglichen. .99-Fixture reproduziert Materialwechsel und
ungueltige Uebernahme waehrend SD-Aktivitaet. Zwei alte .80/.81-Gziplogs
verlustfrei durch Deskriptoren ersetzt; Originalcontainer und historische
SHA256SUMS unveraendert rekonstruierbar. Keine Archivloeschung/Budgetanhebung.

Abschluss: 470 Methoden je Umgebung, 56 vollstaendige Logs; alle acht lokalen
Bloecke exit 0, exakte Quell-CI completed/success, 2085 Makros, 23 Goldens,
28 PDFs. Zahlen/Hashes: summary.json und SHA256SUMS. Kein Gesamtabschluss.
