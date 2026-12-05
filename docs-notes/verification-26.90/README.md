# 26.90: Drive-Preset und verlustfrei kompakter Menueexport

Vertrag ../DRIVE-PROFILE-26.90.md. SET_EXTRUDER_DRIVE wird jetzt vor jeder
Parameter-/Statusabfrage durch dieselben sechs SD-/Abbruch-/Cleanup-/Pre-BEGIN-
Sperren geschuetzt. Nur TYPE=DIRECT|BOWDEN; native Annahme nach vollstaendiger
Pruefung des benoetigten aktuellen Extra, dann vier RAM-Spiegel, dann bestehende
Saves und Erfolgsanzeige. Konstante Laengen/Geschwindigkeiten und Z-Hop-Policy
unveraendert; kein neuer Extra-On-Schalter, File-/Live-Spiegel bleiben stehen.
Ohne Modul KEIN vorgespiegelter Erfolg oder Preference-only Profilwechsel.
Caller-/AS_SLICED-/LIVE-/Start-Prioritaet bleibt separat offen. Native Wirkung,
RAM und Dateispeicherung bilden keine zurueckrollbare Transaktion; Tests fuer
Ausnahme vor/nach nativer Wirkung und am dritten Save legen Grenzen offen.

15 native/SD-Methoden + 3 Menueexportmethoden. Gepinnte originale Klipper-
SET_RETRACTION/G10/G11-Handler, Gcode-Dispatcher und sechs reale SD-Reader,
Config/Status/Geraetetransport sind Doubles. E-/Feed-Worte keine physische
Extrusionsmessung. Zwei strukturierte Presetaufnahmen. Echte unveraenderte
LCD-Toggle-Action in beide Richtungen gerendert und ausgefuehrt. _PACE bleibt
echtes Makro; nur G4-Transport wird im Rig registriert. Fruehe first.txt-
Fehler waren fehlender G4-Transport und falsche Testannahme von zwei literal
getrennten LCD-Befehlen statt eines dynamischen Toggles. Produktguards nicht
abgeschwaecht; volle Fehl-/Erfolgsausgaben erhalten. before.txt zeigt die
wirkliche fehlende fruehe Sperre vor dem Produktfix. Historische .89-Fixture
SHA-fixiert und als Bypass-/Save-vor-Native-Gegenbeispiel weiterhin getestet.

Nur Whitespace im generierten externen/eingebetteten Menue-JSON kompakt.
run-menu-proof.py / menu-whitespace-proof.json vergleichen vollstaendige
geordnete Dokumente inkl. aller Actions/Templates/Ranges/Hashes/Counts und
unveraendertem LCD-Quelltext: 2655 Sections, 358674 Bytes nur Whitespace gespart.
HTML ausserhalb des JSON nur Versionsstempel geaendert. Placeholder-null-
Entfernung und wiederholtes Embed deterministisch getestet. Feste Reviewgrenzen
128 MiB / 10000 unveraendert, Filter nicht geaendert, kein historisches
Archiv/Beleg entfernt. Alle sechs Produzenten und LCD-Quellen bytegleich .89;
Legacy-Engines nur Stamp. 28 PDFs neu gebaut/Stempel/Hashes und 23 alte Goldens
vor/nach bewusstem Stamp-Refreeze geprueft.

Volle Workflowlogs verlustfrei *.delta.xz gegen unveraenderte .87-Basis.
`python restore-log.py 6 /neuer/pfad.txt` rekonstruiert Block 6, SHA/Laenge der
Basis und gesamten Ausgabe geprueft und alle acht Logs byteverglichen.
Kompression laeuft von Anfang an in separatem Kindprozess, kein vererbter
LZMA-RSS-Peak im nachfolgenden Benchmark; 80-MiB-Grenze unveraendert.
Quell-CI bezieht sich auf den exakten Quellcommit, nicht den nachfolgenden
selbstreferentiellen Paket-/Belegstand. Zwei komplette Produkt-ZIP-Bauten
werden gegen unveraenderlichen Quellcommit/Blobs/Modi/CRC/Sidecars validiert;
historische .69-.89 ZIPs unveraendert. Abschlusszahlen stehen in summary.json.
Native Referenzen wie bisher nur analyse/ in Repo/CI, nicht Installationspaket.
MASTER/A38/C39/Botanicals/32607/93061 insgesamt offen, nur bestehende
53451-Sondernahtzugabe/.3-mm-Duese, keine Hardware-/Druck-/Montagefreigabe.

Vor Vollfreigabe wurden die alten R146-Renderproben an den ausdruecklich
geaenderten Modulvertrag angepasst: nur lokales positives Fixture erhaelt
aktuelles Extra; fehlendes Modul verlangt jetzt explizite Ablehnung statt
Preference-only-Erfolg. Native-vor-RAM-vor-Save wird zusaetzlich geprueft.
Erster lokaler Workflow nach Block 1/teilweise Block 2 kontrolliert angehalten,
Ausgaben first-source-* voll erhalten; nachfolgender exakter Quellstand startet
alle acht Bloecke neu. Vorlaeufige ZIPs von 2f0ba09 bleiben ausschliesslich
unter releases/drive90/unreleased-source-2f0ba09, nicht ausgeliefert.

GitHub-CI 47496029823 (.1ed800a) verweigerte Block 2: die neue Exportprobe
wollte Vergleichscode per git show aus .89 laden, Actions verwendet bewusst
einen Shallow-Checkout. Referenzexporter nun SHA-fixiert unter testfixtures/,
LCD-Quelle gegen .89-SHA geprueft; keinerlei Git-Historie mehr zur Testlaufzeit
noetig. Keine fetch-depth-Ausweitung oder abgeschwaechte Inhaltspruefung.
GitHub-Logdownload ist in dieser Sandbox nicht erreichbar; API-Annotationen
und voller lokaler angehaltener Lauf second-source-* erhalten. Beide
vorlaeufigen ZIP-Paare nur unter releases/drive90/unreleased-source-*/, nicht
publiziert. Endgueltiger Quellstand startet alle acht lokalen Bloecke und CI neu.
