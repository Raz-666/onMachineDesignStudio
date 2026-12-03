# 26.68 – eingebettete Primitive und Stützmasken mit Löchern

## Konkrete Implementierung, keine Set-Freigabe

Der Auftrag umfasst weiterhin ALLE originalgetreuen Botanicals-Sets. Kein
Ersatzteil, keine Skalierung, keine Änderung von Inventarnummern, Farben oder
Stückzahlen. Vollständig freigegebene Sets: **0**. Andere offene Aufgaben
bleiben offen; diese Änderung ist keine allgemeine Fertigmeldung.

### Bereits vorhandene Quellkante statt freier Naht

Ein offenes LDraw-Primitiv kann mit seinen beiden Enden exakt im Inneren einer
bereits vorhandenen Schnittkante enden. Bisher behandelte der Generator das
auch dann als freie Lücke, wenn die vorhandenen Quellkanten bereits eine
vollständige äußere Kontur liefern.

Der neue Rückfallpfad prüft ausschließlich exakte Inzidenzen. Beide Enden müssen
eindeutige, entgegengesetzte Einheitsbilanzen haben und dürfen genau einem
vorhandenen Kantenintervall zugeordnet sein. Die abgeleitete Kontur muss danach
alle bisherigen Winding-, Schnittknoten- und Budgetprüfungen bestehen. Das
interne Intervall muss vom nachgewiesenen Material überdeckt sein; kein Stück
positiver Länge darf auf einer Außen- oder Lochgrenze liegen.

Es werden keine Mesh-Dreiecke gelöscht oder ergänzt und keine Koordinaten
verschoben. Nur die Darstellung der inneren Kontaktlinie in der exakten
zweidimensionalen Vereinigung entfällt. Es entsteht keine neue Schließkante.
Eine freie, auch nur geringfügig neben der Quellkante liegende Lücke besteht
diese Prüfung nicht. Numerische Nahtkorrekturen bis 0,01 mm bleiben separat
protokolliert und unverändert begrenzt. Exakte interne Interfaces erscheinen
in einem eigenen Belegfeld, nicht als angeblich korrigierte numerische Naht.

### Gleiche Stütz-Schnittmenge, kleinere einzelne Rechenschritte

Für ein gültiges Stützpolygon mit tatsächlichen Innenringen gilt:

`A geschnitten (Außenring minus Löcher)` wird als Schnitt mit dem Außenring
und anschließender Differenz mit jedem vollständigen Innenring berechnet.

Das betrifft nur eine bisher wegen des einzelnen Koordinatenprodukts
abgewiesene Stützberechnung. Jeder tatsächliche native Overlay-Schritt behält
das bisherige Paar-, Ergebnis- und Gesamtbudget. Ganze Ringe werden nicht
vereinfacht, gerastert, geteilt oder ausgelassen. Zwischenflächen ohne die noch
nicht abgezogenen Löcher bleiben private Rechenoperanden und werden niemals
als Stützmaske ausgegeben. Linien- und Punktkontakte an Lochgrenzen bleiben
erhalten. Ein Fehler während eines Teilschritts verwirft den ganzen Kandidaten.

## Tatsächlicher Stand von 66792

66792 aus dem vollständigen Inventar 6614217-1, Farbe 19, Anzahl 1, erreicht mit
unveränderten 0,4-mm-Düsen-/0,2-mm-Schichtparametern und Modellstützen die
Bahnplanung in Z_NEG. Vorher scheiterten alle sechs Achslagen; die beiden
vertikalen Lagen scheiterten bereits am offenen Quellschnitt.

Echter G-Code für dieses einzelne Originalteil wurde lokal erzeugt. Der
zusätzliche unabhängige Rohquell-Mittelpunktprüfer hat jedoch **nicht bestanden**:
Er meldet bei Quell-Z 1,7 mm einen Mittelpunkt mit Winding 0 und Abstand
etwa 0,216 mm zur Rohschnittkante. Ob dies an den sich überlappenden offenen
Quellprimitiven oder an der abgeleiteten Kontur liegt, ist noch zu klären.
Dieser Befund wird nicht als bestanden umgedeutet. Solche neuen Interface-
Kandidaten sind deshalb in der Produktionsausgabe ausdrücklich gesperrt; der
zusätzliche Regressionstest verlangt einen Fehlerbericht ohne irgendeine
G-Code-Teilausgabe. Nur die isolierte Entwicklerplanung bleibt untersuchbar.
Die vor dieser zusätzlichen Sperre erzeugte lokale G-Code-Datei wird
nicht als geprüfte Druckvorlage veröffentlicht. Keine Bauteil-, Passungs-,
Stützenentfernungs-, Hardware- oder vollständige Set-Freigabe.

Die übrigen drei Teile des kleinen Inventars bleiben ebenfalls gesperrt:
53451, 60474 und 61252. Zusätzliche schräge starre Drucklagen wurden getrennt
untersucht, ohne die Produktionssuche zu erweitern oder deren Budgets zu erhöhen.
Sie ergaben keine neue bestandene Bahnplanung. Keine dieser Untersuchungen
ändert den Auftrag, alle Originalsets fertigzustellen.

## Prüfbelege

36 neue synthetische Regressionstests: 21 für exakte Quellinterfaces und 15
für die Stütz-Lochzerlegung, jeweils zusätzlich mit Shapely 1.8 geprüft.
Analytische Sollflächen, unveränderte Eingabebytes, Löcher, Randkontakte,
Mehrdeutigkeit, fehlende Quellkante, Budgetfehler und Abbruch sind enthalten.
Initial fehlgeschlagene Tests und der fehlgeschlagene Rohquellprüfer bleiben
als solche erhalten; siehe `verification-26.68/` und den Releasebericht.

Das Vollpaket bleibt ein normaler versionierter UPDATE-Snapshot. Die
Paketprüfung ist ausdrücklich keine Druckfreigabe der Botanicals.

### Numerischer Vergleich der echten Stützmaske

Die unveränderten WKB-Eingaben einer tatsächlich zuvor abgewiesenen
Stütz-Schnittmenge wurden zusätzlich gegen den direkten nativen GEOS-Schnitt
verglichen. Die mathematische Mengenzerlegung ist exakt; die numerische
Reihenfolge ist jedoch nicht byte- oder topologiegleich zum Direktaufruf:
`equals=False`, symmetrische Differenz nicht leer, Differenzfläche etwa
4,38e-16 Quadratmillimeter und Hausdorff-Abstand etwa 2,51e-15 Millimeter.
Diese Werte bleiben unverändert im JSON-Beleg erhalten. Kein Runden, kein
Puffern und kein Umdeuten in einen leeren Unterschied. Die Eingabebytes sind
unverändert. Auch dieser Vergleich ist keine physische Druckfreigabe.
