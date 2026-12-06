# .103 – Profil-Laden waehrend SD schreibfrei sperren

Vertrag: ../PROFILE-LOAD-26.103.md. Kein Gesamt-M01/Profilvalidierungsabschluss.
Echter gepinnter Klipper-GCode-/VirtualSD-/PauseResume-/Retract-Dispatch;
Motor/Heizung/UI-Transport simuliert. Sieben Ladeeinstiege vor JEDEM Save,
RAM/Prompt/Arm/Timer/Feedback gesperrt. Ausserhalb des Guards alte Koerper
nur eingerueckt, alle gerenderten Plaene und Dispatchfolgen unveraendert.

prepare (einmalig): 23 alte Goldens/Stamp-only-Refreeze, 28 PDFs, Quelltreue.
dual: 588 Methoden je Umgebung, 66 vollstaendige Logs, jedes Byte verglichen.
workflow: alle acht ausgelieferten CI-Bloecke, komplette gehashte .87-Deltas.
watch-ci: exaktes Quell-HEAD. package: zwei immutable-source Voll-ZIPs.
review: zwei vollstaendige Reviewarchive, feste unveraenderte Grenzen.
finalize: Abschlussassertionen/SHA256SUMS; erst summary.json bestaetigt Erfolg.
.74/.75 workflow06: lossless inklusive alter Gzipcontainer/Gitledger.
Historische ZIPs bleiben. Der unerwartet alte lokale Workspace ist im Stash
gesichert, .102 auf demselben Branch per Fast-forward wiederhergestellt.

Erster Testlauf: Modulabwesenheits-Fixture versehentlich mit Status-Refresh;
16/17. Vollstaendiger Fehlerlog bleibt in context-first.txt.xz, korrigierter
Rig ohne native Installation separat in context-final.txt.xz. Produkt unveraendert.

Abschluss: 588 Methoden je Umgebung, 66 vollstaendige Logs; alle acht lokalen
Bloecke exit 0, exakte Quell-CI completed/success, 2085 Makros, 23 Goldens,
28 PDFs. Zahlen/Hashes: summary.json und SHA256SUMS. Kein Gesamtabschluss.
