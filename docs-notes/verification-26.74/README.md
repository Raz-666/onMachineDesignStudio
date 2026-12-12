# .74: PA-SD-Funktionsstand, keine Gesamtfreigabe

Quellstand `8cef1eda182a652228c550543b3f816e7286b15f`, Funktionscommit
`6e0f9b3`, Flow-Followup `8cef1ed`. Komplettes ZIP, kein Patch-/Teilset-Paket.
Siehe `archive-validation.json` fuer Gitblob-/Modus-/CRC-/SHA256-/Archivschutz.
Historische ZIPs .69 bis .73 und Lily-Archive unveraendert. Zweiter kompletter
Neubau aus demselben Ref ist bytegleich, Originalarchiv nie ueberschrieben.

21 neue PA-Tests: LINES/ANGLE gegen tatsaechlichen Alt-Makroausdruck, Basis-/
Brim-/Messbeadabdeckung, vier Duesen, E-Bilanz, Grenzen ohne Clamping,
Queue/Frozen-Override-/Resultatvertrag sowie echte gepinnte Klipper-
VirtualSD/Dispatch/PauseResume-Ablaufe mit simulierten Geraeten.
Auch unter Shapely1.8 bestanden. Gemeinsame Flow-/Smooth-Suiten bleiben gruen.
Drei komplette weitere echte SD-Readerlaeufe (nicht physische Drucke) in
`actual-pa-streams.json`: Default LINES10/BASE3 und zwei ANGLE-Varianten.

Lokale Workflow-Wiederholung 8/8, Makro2078/2078, Golden23/23,
Audit82Dateien/0FAIL, Megatest224Laeufe/237Dateien/0FAIL. Diese lokale
Wiederholung begann vor dem abschliessenden Flow-Followup. Der neue Flow-
Apply-/Pause-Beleg wurde danach mit allen21PA-Tests auf beiden Shapely-
Versionen separat wiederholt. GitHub-CI des exakten Quellcommits wird separat
belegt: Run47279683257 completed/success. Der gepruefte PR-Mergebaum ist
Gitbaum-identisch mit dem ZIP-Quellstand (siehe ci-merge-tree-equality.json).
Keine Gleichsetzung eines waehrend der Entwicklung laufenden lokalen
Batches mit einem unveraenderlichen Checkout.

Der erste Gesamtlauf scheiterte am LCD-Inventarorakel: die genau zwei neuen
PA-Start-/Statuspfade fehlten in der expliziten Ergaenzungsliste. Kein alter
Pfad entfernt, nur diese beiden deklariert, kein generischer Allowlist-Bypass.
Der vollstaendige Fehlerlog bleibt komprimiert erhalten. Dezimalfeeds werden
wie im Alt-Makro ohne Integer-Trunkierung serialisiert. Die eingefrorene
Flow-Vorgabe wird im echten SD-Stream angewendet und im pausierten
Messabschnitt auf ihren tatsaechlichen Extrusionsfaktor geprueft.

Die28PDFs sind neu gebaut und auf den Titelstempel geprueft. Die23normalen
Generator-Goldens waren vor der Versionsaenderung bytegleich und sind danach
absichtlich nur fuer den neuen Release-Stempel eingefroren. Keine Lockerung
eines Geometrie- oder Hardwareorakels.

Workspace-Kontinuitaet: Vor dem Wiederherstellen des bereits gepushten Standes
waren71abweichende alte Dateien vorhanden. Vollstaendig bytegeprueft gesichert
unter releases/recovery-before-source-trace, nicht blind zurueckgespielt.
Die Sicherung speichert56einzigartige Dateien sowie15gegen den unveraenderlichen
Gitblob bytegepruefte identische Dateien verlustfrei referenziert. Keine alten
ZIP-Dateien geloescht/geaendert.

Offen bleiben32607/93061, der vollstaendige Botanicals-Satz sowie MASTER/A38/
C39global. Die isolierten Quellschnitt-/T-Junction-Versuche sind nicht in
Produktion uebernommen. Keine physische Druck-, Haftungs- oder Montageabnahme.
PR64bleibt offen, kein Main-Merge ohne Freigabe.
