# .95: Material-/Presetwriter vor allen SD-Praeferenzwrites sperren

Vertrag ../MATERIAL-PROFILES-26.95.md. Zwei fruehe Guards; alle entsperrten
Inhalte und alle sonstigen Makros (ausser Versionsstempel) bytegleich.
14 neue Methoden mit echten gepinnten Klipper-Handlern und simuliertem
Motor-/Heiz-/UI-Transport, kein Hardwarebeweis. Altes .94-Fixture vollstaendig
verlustfrei komprimiert, SHA und Originalbytes gegen Git verglichen.
Roter Vorabtest: alle sechs Familien. Zwei Harnessfehler im Erstlauf nur im
Test korrigiert (Listenrenderer, Statusrefresh bei bewusst installiertem Modul).
Nicht als Produktregression oder Transaktionsgarantie umgedeutet.

279 Methoden je Umgebung bestanden; 14 neue nochmals auf eingefrorener Quelle.
Vollstaendige 38-Member-Duallogs TAR/XZ, Member-/Container-SHA und Bytevergleich.
Acht komplette lokale Workflowbloecke, verlustfreie .87-basierte Logdeltas und
Rueckvergleich; LZMA-Archiver isoliert fuer unveraenderte RSS-Grenze.
23 Goldens vor Bump und mit altem Stempel, Refreeze nur Versionsstempel.
28 PDFs/Bauten/Stempel/Hashes. Zwei unabhaengige vollstaendige committed-source-
ZIP-Bauten, alle Blobs/Modi/CRC/Stempel/Sidecar, historische ZIPs unveraendert.
Zwei volle Reviewarchive mit allen Quellbytes; feste 128MiB/10000/Dateifilter
unveraendert. Abschluss: alle acht lokalen Workflowbloecke exit 0; exakte Quell-CI completed/success, PR-Mergetree gleich. 2083/2083 Makrochecks, 23/23 Goldens, 28 PDFs. Details in summary.json und SHA256SUMS.

Wegen knapper fester Reviewreserve verwendet q.py die bereits vollstaendig
vorhandenen .94-Pruefskripte, statt sie erneut zu kopieren. Vor Ausfuehrung
Vergleich mit dem festgehaltenen Git-Blob; jede explizite Anpassung und die
SHA des tatsaechlich ausgefuehrten Codes sind in reuse-*.json.meta.xz dokumentiert.
Kein Produktpayload/alter Beleg geloescht, kein Limit erweitert. Der volle
Makrorenderlog steht im verlustfreien Workflow-06-Delta, nicht nochmals doppelt.
Arbeitsbereich begann sauber auf bestaetigtem .94-Paketcommit, kein Recovery
oder Ueberschreiben vorheriger Originale erforderlich.

Andere Writer, Profilwertvalidierung, dauerhafte per-key-LIVE-/globale
AS_SLICED-Prioritaet und MASTER/A38/C39/Botanicals/32607/93061/physische
Druck-/Pass-/Montageabnahmen bleiben offen. Quell-CI gilt fuer exakte Quelle,
nicht den spaeteren Paket-/Belegcommit.

Die unverkuerzten .xz-/JSON-Originale liegen verlustfrei in evidence.tar.xz.
evidence.py list/restore rekonstruiert jedes originale XZ samt SHA;
restore-log.py liest auch direkt aus dem Container. Keine Belegbytes gekuerzt.
