# .93: Retract-Praeferenzschalter

Vertrag ../RETRACT-TOGGLE-26.93.md. 15 neue Methoden mit echten gepinnten
Klipper-GCode-/VirtualSD-/PauseResume-/FirmwareRetraction-Handlern. Nur Ton-
transport aufgezeichnet, Motor/Heizhardware simuliert. Roter Vorabtest zeigt
sechs SD-Schreibfehler der Originalquelle; SHA-fixierter alter Toggle erlaubt
auch ungueltiges Aktivieren. 144 gueltige Kombinationen, Savefehler vor/nach
Wirkung, kein Native-/Retraction-RAM-/G10-Latch-Effekt und alle Nicht-Retract-
Togglezweige bytegleich gerendert. Keine unbemerkte native Anwendung versprochen.

Eine alte Renderprobe erwartet nun ausschliessliche Delegation; eine neue
prueft den echten Helfer auf eigenen Save-Key, ehrlichen Praeferenzhinweis
und fehlenden nativen Setter. Keine native Attrappe ersetzt den Helfer.
Bisherige anderen Makros/SD-Produzenten/Menuequellen unveraendert, Webanzeige
und Engines nur Versionsstempel. 23 alte Goldens vor/mit altem Stamp geprueft,
Refreeze nur Version. 28 PDF-Bauten/Stempel/Hashes. Alle alten Archive bleiben.

34 komplette Dual-Umgebungslogs werden verlustfrei als TAR/XZ mit Member-
Groessen/SHA und Containerhash abgelegt; vor Freeze jeder Inhalt byteverglichen.
Acht volle Workflowlogs als verlustfreie Deltas gegen unveraenderte .87-Basis;
restore-log.py rekonstruiert jeden vollstaendigen Text mit Basis-/Voll-SHA und
Laengenpruefung. Kein Loginhaltsverlust. Archiver separater Prozess; 80-MiB-
RSS-Grenze und Reviewgrenzen 128 MiB/10000 unveraendert. Zwei komplette
Reviewarchive bytegleich mit jedem Quellbyte verglichen, vor Metadatenfreeze.

Quell-CI und Vollpakete beziehen sich auf den exakten Quellcommit. Spaeterer
Paket-/Belegcommit ist nicht derselbe CI-Commit. Zwei komplette ZIP-Bauten aus
committed Blobs, alle vier Versionsstempel/Modi/CRC/Sidecar geprueft. Abschluss-
werte werden erst nach beendeten Pruefungen ergaenzt. Kein dauerhafter LIVE-
Lock, keine globale AS_SLICED- oder physische Druck-/Pass-/Montagefreigabe.
Wiederherstellung des alten Arbeitsbereichs verlustfrei: ../recovery-26.93/.
