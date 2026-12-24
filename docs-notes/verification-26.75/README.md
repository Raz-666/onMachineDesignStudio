# Pruefbelege 26.75

Retract-SD-Implementierung, kein physischer Drucknachweis. Neue Suite: 23
unittest (einschliesslich fuenf importierter bestehender Kalibrier-Guards),
unter Shapely 2.1.2 und 1.8.5.post1 erfolgreich. PA 21 und FIFO 29 separat
regressionsgeprueft. Drei zusaetzliche vollstaendige tatsaechliche gepinnte
Klipper-VirtualSD-Durchlaeufe mit simulierten Geraeten: Default 150 Layer/
2463 Bewegungen, Dezimalfall 18/351, Null-Retract 8/191. Alle complete,
Heizer aus, Snapshotresultate und MCR-Restauration geprueft.

28 PDF-Bauer erfolgreich, alle 28 Wurzel-PDFs mit .75-Stempel ausgelesen und
gehasht. Generator-Goldens vor Versionswechsel 23/23 bytegleich; erst danach
bewusster reiner Versionsstempel-Neufreeze und erneut 23/23 erfolgreich.

`lossless-evidence-compression.json`: .69-Originalinventar verlustfrei gzip,
vorher und nach Dekompression identisch zum unveraenderten Git-Blob und zum
historischen SHA256. Keine Erhoehung des Reviewlimits/keine neue Ausnahme.
Historische proof-file-hashes bleiben auf die urspruenglichen Originalbytes
bezogen. Alte ZIPs werden nicht umgeschrieben.

Final: alle 8 Vollworkflow-Schritte exit 0, 2078/2078 Makrochecks,
23/23 Generator-Goldens. GitHub-CI 47292958873 completed/success auf eeca84e;
PR-64-Mergebaum identisch zum Quellbaum. 3053 ZIP-Dateien/Modi exakt aus diesem
Commit, CRC und SHA256-Sidecar korrekt; zwei unabhaengige Vollbauten bytegleich.
Alte ZIPs .69 bis .74 unveraendert. ZIP/Paketbelege werden erst nach dem
Quellcommit angehaengt; kein selbstreferentieller ZIP-Inhalt und keine
CI-Behauptung fuer einen spaeteren Paket-/Belegcommit.
GitHub-Rohlog-Download scheiterte am umgeleiteten Host; keine solchen Rohlogs
behauptet. Vollstaendige lokale Workflowlogs und GitHub-Stepmetadaten liegen vor.
32607/93061 BLOCKED, MASTER/A38/C39/Botanicals global weiter offen.

Erster Vollworkflow: Schritte 1..5 erfolgreich, Schritt 6 mit 2077/2078
Makrochecks fehlgeschlagen: neuer bestaetigter Retract-Erstellen-Eintrag
fehlte im historischen R160-Exaktzaehler (62 statt jetzt 63). Nur diesen
Zaehler angepasst, zusaetzlich explizite Retract-Producermarke verlangt.
Keine alte Zeile/Pruefung entfernt. Unveroeffentlichtes e943721-ZIP bleibt
unter releases/retract75/rejected-e943721 erhalten und wird nicht geliefert.
