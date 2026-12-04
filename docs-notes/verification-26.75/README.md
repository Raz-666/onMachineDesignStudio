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

Vollworkflow, genaue CI-Revision und ZIP-Pruefung werden nach Abschluss
separat hinzugefuegt. Keine vorweggenommene CI-/Paket-/Gesamtfreigabe.
32607/93061 BLOCKED, MASTER/A38/C39/Botanicals global weiter offen.
