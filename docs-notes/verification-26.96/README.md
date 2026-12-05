# .96: Retract-LIVE-Prioritaet, nicht eine weitere isolierte Schreibsperre

Vertrag ../LIVE-PRIORITY-26.96.md. Vier Pins pro nativem Schluessel; Datei,
Saved-Apply, generischer Editor, Drive-Preset und Start integriert. Explizite
Freigabe ohne nativen Reset; fuenf LCD-/Webaktionen. Normales Lifecycle-Reset
loescht die RAM-Pins nicht, Klipper-Neustart schon. Direkte *_BASE-Adminbefehle
und globale andere Parameter sind keine hier behauptete Prioritaetsgrenze.

21 neue Methoden, 300 je Umgebung bestanden, 40 vollstaendige Duallogs. Alte
.95-Datei-/LIVE-Fixtures reproduzieren die rote Matrix. Drei alte Erwartungen
bewusst angepasst (LIVE-Text, native Prioritaet, alter Menue-Gesamthash mit exakt fuenf neuen Releaseknoten), mit neuem Gegenbeispiel statt
blosser Orakelneufassung. Vollstaendige Tests mit gepinnten echten Klipper-
Handlern und simuliertem Motor/Heiz/UI-Transport, keine Hardwarefreigabe.
Frueher Renderfehler durch Semikolon im Meldungstext korrigiert; fehlender
Sound-Transportstub im neuen Harness ergaenzt, keine Produktlogik versteckt.

23 Goldens vor Bump und mit altem Stamp; Refreeze nur Version. 28 PDFs samt
Stempel/SHA. Acht volle lokale CI-Bloecke; exakte Quell-CI/PR-Mergetree.
Zwei volle committed-source-ZIPs mit Blob/Mode/CRC/Sidecar-/Stamppruefung,
historische ZIPs unveraendert; zwei volle Reviewarchive/all-source Vergleich.
Abschluss: alle acht lokalen Bloecke exit 0, exakte Quell-CI completed/success, 2085/2085 Makros, 23/23 Goldens, 28 PDFs. Siehe summary.json und SHA256SUMS. Quell-CI gilt nicht
fuer den spaeteren reinen Paket-/Belegcommit.

q.py und SHA-fixierte Wrapper verwenden vorhandene .94/.95-Pruefprogramme,
statt sie erneut zu kopieren. Ausgefuehrter Quellhash/Anpassungen in reuse-*.
Neue Belege vollstaendig im Shared-Container: evidence.py list/restore kann
jeden urspruenglichen XZ-Blob bytegleich inkl. Original-SHA rekonstruieren.
restore-log.py liest darin acht unverkuerzte Workflow-Deltas mit Base-/Voll-SHA.
LZMA-Archiver vom Testprozess isoliert, RSS-Limit unveraendert. Alte fuenf .91..94-
Belege ebenfalls verlustfrei, siehe older-evidence-preservation und fuenf
*.delta.xz-Deskriptoren neben ihren Originalpfaden. Alte SHA-Ledger unveraendert;
Original-XZ mit tools/restore_evidence_delta.py wiederherstellen. Original-
Komprimat UND alle rohen Bytes vor Ersatz direkt gegen Git verglichen.
Keine Grenzerhoehung/Dateifilteraenderung/Produktkuerzung oder ZIP-Loeschung.

Globale andere Prioritaeten/Profilvalidierung, MASTER/A38/C39/Botanicals/
32607/93061 und physische Druck-/Pass-/Montageabnahmen bleiben offen.

Die neuen q/fidelity/finalize-Helfer liegen vollstaendig und verlustfrei als
*-source.py.xz im Belegpool; SHA-gepruefte Loader bleiben am alten Aufrufpfad.
Die strikten R135/R175b-Menueinventare erwarten jetzt genau die fuenf neuen
Freigabeaktionen; alle bisherigen Eintraege bleiben unveraendert verpflichtend.
Die vorherigen Kandidaten sind verworfen, nicht als bestanden qualifiziert.
