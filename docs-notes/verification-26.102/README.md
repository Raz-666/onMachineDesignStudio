# .102 – begrenzter deklarierter Iron-SD-Ergebniskontext

Vertrag: ../IRON-CONTEXT-26.102.md. Gesamt-M01/physische Abnahme offen.
Gepinnter Klipper-GCode-/VirtualSD-/firmware_retraction-Dispatch;
Thermik/Motoren simuliert. .96-Pins und .97-.101-Vertraege bleiben erhalten.
Iron meldet ausschliesslich eingefrorene absolute Testwerte. KEINE relative
Feature-Umrechnung, kein Setter, Save, Heizen, Bewegen oder nativer Reset.

Runners: prepare (einmaliger Stamp/23Golden/28PDF-Refreeze), dual (571 Methoden
je Umgebung / 64 vollstaendige Logs), workflow (alle acht CI-Bloecke),
watch-ci (exaktes Quell-HEAD), package (zwei immutable-source Voll-ZIPs),
review (zwei komplette Reviewarchive), finalize (Abschlussassertionen/Hashes).
Erfolg erst nach abgeschlossenen Pruefungen in summary.json verbindlich.
Workflowlogs vollstaendig mit restore-log.py aus gehashter .87-Basis;
Dual-Tar.XZ mit jedem Originalbyte verglichen. Historische .101-Fixture
reproduziert die bisherige kontextlose Meldung nach Materialwechsel.
.76/.77-Workflow06-Gziplogs verlustfrei als Deskriptoren: Originalcontainer,
Gitbytes und unveraenderte alte SHA256SUMS geprueft. Historische ZIPs bleiben.

Abschluss: 571 Methoden je Umgebung, 64 vollstaendige Logs; alle acht lokalen
Bloecke exit 0, exakte Quell-CI completed/success, 2085 Makros, 23 Goldens,
28 PDFs. Zahlen/Hashes: summary.json und SHA256SUMS. Kein Gesamtabschluss.
