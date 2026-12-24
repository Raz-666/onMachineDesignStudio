# Ausfuehrungsisolation

Nach dem Quellfreeze wurde der vollstaendige lokale Workflow erneut in einem
frischen Interpreter ausgefuehrt. Die ausgefuehrten q.py-Originalbytes wurden
vorher separat aus q-source.py.xz rekonstruiert und gegen SHA256
`ee1877106530d0e79e1e72ac93a0a4c1c2e4cb32c0f5bf57659441f929228324`
geprueft. PYTHONPATH zeigt auf das unveraenderte verification-26.96-Verzeichnis.

Grund: Der SHA-pruefende Pool-Loader komprimiert mit LZMA preset 9; dessen
RSS-Hochwassermarke vererbte der erste lokale Versuch an den Streamingtest
(82 MB bei unveraenderter 80-MB-Grenze). 2085/2085 Makrochecks waren dabei
bereits gruen. Keine Testgrenze und kein Produktcode wurden geaendert.
Der Wiederholungslauf fuehrt alle acht Bloecke vollstaendig aus, nicht nur
den zuvor fehlgeschlagenen Einzeltest. Quellcommit/CI/ZIP bleiben identisch.
Die Workflow-Deltas enthalten den vollstaendigen Wiederholungslauf.
