# Pruefbelege 26.83: bewegungsloser LCD-Riemenrechner

Vertrag: `docs-notes/BELT-TENSION-26.83.md`. C39-08-Teilpfad, keine globale
Hersteller-/Sensor-/Hardwareabnahme. Drei extern gemessene Grundtoene plus
bekannte freie Laenge und lineare Masse; optionales Hersteller-Soll. Hier
wurden ausschliesslich synthetische Zahlen eingegeben, KEINE Sensorwerte
am Drucker erhoben. Reine RAM-Operationen/RESPOND, keine Motor-/Heizerbefehle,
keine SAVE_VARIABLE-/SAVE_CONFIG-, Offset-/Skalierungs-/Profilkorrekturen.

Die finale neue Suite hat 17 Methoden: unabhaengiges Decimal-Orakel in SI,
Permutationen/Median/Spannweite, quadratische Skalierung und Rechengrenzen,
fehlende Daten/Sollwerte, atomare Ablehnung von Text/NaN/Inf/Unbekanntem,
frische Messreihen/Snapshotinvalidierung, erneut validierter RAM-Zustand,
komplette LCD-Eingabefolge ohne Webzwang und leere/20-Spalten-Templates.
Zwei falsche Einheitenfaktoren und Mittelwert-statt-Median als Gegenmutationen
weichen vom unabhängigen Orakel ab. Alle sechs gepinnten SD-Reader koennen
nach reiner Rechnerbedienung ohne Frozen-/Praeferenzaenderung fertig werden.
Geraete/Displaykontext sind Status-/Recordingdoppelgaenger, keine physischen
Mess-/Kraft-/Display-/Motorbelege. Normale standby/printing/paused-Zustaende
im RAM-Nebenwirkungstest sind ausdrueckliche Statusdoppelgaenger.

Baseline: fehlender Rechner im alten Paketstand (KeyError) vor Implementierung.
Erster 14-Test-Lauf schlug wegen als Literal statt Jinja-Ausdruck geschriebener
leerer Dicts fehl; korrekt auf VALUE="{ {} }" umgebaut. Zweiter Lauf deckte
ein Semikolon in RESPOND auf (Klipper schneidet dort ab), entfernt. Dritter
14-Test-Lauf gruen. Danach zwei zusaetzliche LCD-/Gegenmutationsmethoden:
erster 16-Test-Lauf fand fehlenden menu-Templatekontext im Testhelper; auf
wirklichen ENV-Kontext umgestellt, 16/16 gruen. Maximalbreiten der sechs
Eingabefelder anschliessend explizit ergaenzt/geprueft. Keine Betriebsgrenze
oder Produktassertion abgeschwaecht. Configvalidator fand zusaetzlich einen
fehlenden expliziten lower-Filter beim bereits kleingeschriebenen Resetkey
und einen Semikolonrest in alter erweiterter Menuehilfe; korrigiert, 0 Fehler.

Ein alter Arbeitsablauf nannte ein nicht existentes embed_menu_export.py.
Fehllauf erhalten, diesmal unter set -e abgebrochen; den wirklichen
menu_json_export.py --embed web/index.html ausgefuehrt und menu_sync_check.py
geprueft. Neue LCD-Struktur und Web-Fallbackexport sind tatsaechlich synchron.

Zusaetzlich 30 unabhaengige synthetische Decimal-Zahlenproben und zwoelf
strukturierte native Reader-Bedienablaeufe (paused und laufende G1-Grenze je
Werkzeug). Laufender Snapshotvergleich am tatsaechlichen Unterbrechungsrand,
nicht aufgrund angenommener vorheriger Zeilenfolge. Alle sechs Produzenten
bytegleich .82, CALIBRATE_BELT-Body parsergenau gleich .82. Keine Geometrie,
FIFO, Heizgrenze, Kalibrier-Ergebnisformel oder Bauteiltoleranz geaendert.
Beide Legacy-Engines nur Release-Stempel; 23 alte Goldens mit In-Memory-
Altstempel gegen .82 unabhaengig bewiesen, dann intentionaler Stamp-Refreeze.

Der erste Quell-CI-Lauf 47416625945 scheiterte im Hostblock. Detail-Logs
waren am Netzwerk-Redirect nicht abrufbar; Annotationen allein nennen keinen
spezifischen Testfehler. Im neuen Test fand sich eine Git-History-Abhaengigkeit,
die ohne Git-History isoliert reproduzierbar scheitert. Jetzt exakte SHA-
gepinnte .82-Fixture mit Provenienz statt git show im Test; positiv geprueft
mit GIT_DIR=/dev/null und verbotenem subprocess.check_output. Kein Fetch der
vollen Historie und keine abgeschwaechte historische Bodypruefung.

Lokal passierte der erste Vollworkflow den Hostblock, scheiterte aber in R197
an vier Web-Integrationschecks. Prozent-g-Formatierung war im Browser nicht
unterstuetzt, leere Dict-Wahrheit und ungeschuetzte Sollzugriffe nicht auf
beiden Oberflaechen gleich. Korrektur: drei bereits im Snapshot formatierte
Anzeigestrings, explizite result-Laenge und default(0) fuer Sollzugriffe.
Zahlen/Formel bleiben unveraendert. Neue 17. Methode prueft die ausgelieferte
JavaScript-Auswertung gegen Jinja fuer ALLE neuen Namen/Enables mit leeren,
normalen, fehlenden-Soll- und Grenz-Snapshots. Erster Browser-Gegenlauf fand
noch NaN-Labels, danach explizite Laenge statt Dict-Wahrheit und 17/17 gruen.
R197 bekommt den tatsaechlich neuen, begrenzten RAM-Status (sechs Zahlen plus
Ergebnisdict); bisheriges 26-Objekte-Budget fuer die anderen Objekte bleibt
unveraendert, genau ein benannter Rechnerstatus kommt dazu. Keine beliebigen
Generatorobjekte oder groesseren Quelldaten im Livepoll.

Erster ZIP-Kandidat aus 888a98a war noch NICHT geliefert/committet. Er liegt
unveraendert mit eigenem Ref/Hash unter releases/belt83/initial-candidate/,
wird nicht als fertige Freigabe ausgegeben. Endpaket entsteht zweimal neu
vom korrigierten Quellcommit. Alle bis .82 gelieferten Archive unveraendert.

Zweiter Quell-CI-Lauf 47419012426: Host-/Golden-/Generator-/Shell-Gates
gruen, Fehler im folgenden STL/Makroblock. Im unabhaengig ausgefuehrten
R135-Menueinventar-Gate ist ein konkreter Fehler exakt reproduziert: alle 25 neuen
Rechnerpfade waren noch nicht in der ausdruecklichen Planliste. Vorheriges
Gate weist genau diese 25 Pfade ab; jetzt explizite literale Liste aller
25 Pfade statt Wildcard/automatischem Akzeptieren. Kein alter Pfad entfernt,
keine alte Golden-Datei umgeschrieben, kein Geometrie-/Drucklimit geaendert.
Vorher/nachher-Orakel und exakter .82-Menuevergleich getrennt belegt. Auch
der zweite ZIP-Kandidat aus 8e4392b ist unveraendert lokal bewahrt, nicht
committet/geliefert. Endpaket wird erneut aus dem korrigierten Quellcommit
gebaut. Keine Behauptung eines fehlerfreien ersten Komplettlaufs.

Der vollstaendige zweite lokale Makrolauf ergab 2074/2078, also vier
konkrete Fehler, nicht nur das isoliert gepruefte Inventar. Neben R135:
R67/R106 hatten noch keinen Pflichtstatus fuer _BELT_TENSION_UI im alten
Mockdrucker; exakt die sechs Nullwerte und das leere Ergebnis aus der
installierten Definition ergaenzt (auch Minimaldrucker erbt sie). Ein neues
Eingabelabel war zu lang; Masse/Soll kurz beschriftet und maximale Eingabewerte
jetzt auf <=16 statt nur <=20 Zeichen geprueft. Keine Beseitigung von Pruefungen,
keine Dummy-Messwerte und kein ausgeblendeter neuer Menuepfad. Der dritte
Quell-CI 47421971510 wurde fuer diesen Nachlauf vorzeitig abgeloest; sein
ZIP-Kandidat ebenfalls unveraendert lokal bewahrt, nie geliefert. Jetzt vor
neuem Freeze zusaetzlich den ganzen Makrolauf pruefen, nicht nur das Inventar.

Vor dem letzten Quell-Freeze: ganzer Makrolauf 2078/2078 gruen,
17/17 Rechner-Tests unter beiden Shapely-Versionen gruen. Die alten vier
Fehler sowie der unabhaengige vollstaendige Nachlauf sind erhalten.

Final: 17/17 Rechner-, 13/13 Z-, 14/14 Motion-, 14/14 Cleanup-, 13/13 Stopp-
und 13/13 Temperaturtests unter Shapely 2.2.0 und 1.8.5.post1
erfolgreich: 84 Testmethoden je Umgebung. Alle acht lokalen Workflow-Schritte
exit 0: 2078/2078 Makrochecks, 23/23 Goldens, R197 481/481, 82 Auditdateien
und 224 Megatestlaeufe/237 Dateien ohne Fehler. GitHub-Quell-CI 47423461549
auf 0645365 completed/success, PR-64-Mergebaum identisch zum Quellbaum.
Alle 28 PDFs neu gebaut, Stempel/Hashes geprueft. Vollstaendiges ZIP mit
3433 Dateien aus genau diesem Quellcommit: exakte Git-Blobs/Modi/CRC/
Sidecar und zwei komplette Bauten bytegleich. Historische Archive .69 bis
.82 unveraendert. Paket-/Belegcommit folgt separat; Quell-CI-Erfolg bezeichnet
nicht den spaeteren selbstreferentiellen Paket-/Belegstand. Keine Gesamtfreigabe.
MASTER/A38/C39/Botanicals und 32607/93061 bleiben offen. Keine physische Druck-,
Haftungs-, Passungs-, Montage-, Kraft-/Frequenzsensor- oder Hardwarefreigabe.
