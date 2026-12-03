# 26.65 – echte Originalplatte 3031; Gesamtauftrag weiter offen

**Weiterhin kein vollständiges Botanicals-Set fertig/freigegeben.** ALLE
Originalsets und die übrigen offenen MASTER-/A38-/C39-Aufgaben bleiben Auftrag.
Der folgende konkrete Fortschritt ist keine Umdeutung einzelner Teile in Sets.

## Umsetzung

26.64 schützt vor explodierenden nativen Masken-Arrangements, lehnt aber auch
MultiPolygon-Schnitte ab, deren globales Koordinatenprodukt unnötig groß ist.
26.65 zerlegt keine Quellkonturen: ausschließlich bereits vorhandene disjunkte
Polygonkomponenten eines ansonsten budgetbedingt abgelehnten Schnitts werden
konservativ per STRtree abgefragt und nativ geschnitten. Leere Zwischenräume
brauchen keinen Schnitt, überlappende Hüllboxen einschließlich Randkontakten
werden nie per Flächenheuristik übersprungen. Das Ergebnis wird nativ vereinigt.

Die alten Grenzen bleiben: 2 Mio. Koordinatenpaare pro nativem Schnitt,
50 Mio. Gesamtarbeit, 65.536 Ergebnisknoten und 250.000 gespeicherte Knoten.
Neue Grenzen für Komponenten, Abfragen und Kandidatenpaare sichern auch dichte
Kreuzgitter ab. Ungültige Komponenten, überschrittene Grenzen und Abbruch
verwerfen die ganze Kandidatenlage; nie einen als Erfolg ausgegebenen Rest.
Normale bisher budgetkonforme Operationen behalten ihren bisherigen nativen
Pfad. Keine neue externe Abhängigkeit neben dem bereits erforderlichen Shapely.

Keine Glättung, Rasterpräzision, Konturfüllung, Vergrößerung oder Löschung;
keine zusätzliche Nahtkorrektur, keine angehobene Druck-/Quelltoleranz.
Punkt-/Linienkontakte und Löcher bleiben in den Setoperationen erhalten.

## Tatsächlich erzeugte Originalausgabe

Bambus-Inventar 10344-1, Originalnummer **3031**, Farbe **71**, Menge **1**:
G-Code in ORIGINAL-Lage tatsächlich gebaut, Mengenabgleich exakt 1/1.
Unabhängig gegen die rohen Originaldreiecksschnitte nachgeprüft:
**11.536 Quellsegmente, 25.068 Stützsegmente**, ein tatsächliches Objekt;
kein getesteter Quellsegment-Mittelpunkt außerhalb der bestehenden
0,002-mm-Prüftoleranz. Dieser Mittelpunktbeleg ist ausdrücklich kein vollständiger
Beadsweep-, Passungs-, Montage- oder physischer Drucknachweis.

Die tatsächlich verwendeten fünf komponentenweisen Maskenschnitte zusätzlich
gegen den unzerlegten nativen GEOS-Schnitt geprüft: jeweils leere symmetrische
Differenz. Koordinatenreihenfolge/letzte Floatbits sind nicht byteidentisch;
bei einem Vergleich meldet GEOS `equals` false trotz leerer symmetrischer
Differenz und Hausdorff-Abstand ca. 1,79e-15 mm. Diese Abweichung ist dokumentiert,
nicht durch Rundung/Buffer oder eine neue Toleranz verborgen.
Alle bisherigen 256 LDraw-Quellhashes unverändert.

## Testhygiene und ehrliche Gateführung

13 gezielte Komponententests, einschließlich dichter Kreuzgitter,
Kandidaten-/Summen-/Ergebnis-/Speicherbudgets, Abbruch, ungültiger Komponenten,
Löcher, Kleinstfragmente und Randkontakte; außerdem Shapely-1.8-Gegenprobe.

Der erste Makro-Volltest endete **2076/2078**, nicht grün: R76s als gesund
vorgegebene Host-Fixture las die reale Runner-Last aus `/proc/loadavg` und war
unter paralleler Inventarlast nicht mehr „gesund“. Jetzt isoliert die Fixture
Last, Speicher und Watcherdiagnose; die echte Überlast-/Swap-Warnlogik der
Engine ist unverändert. Zwei Gegenproben erzwingen Runner-Last 99,9 und prüfen
zugleich, dass der echte Überlastentscheid weiterhin negativ ausfällt.
Initialfehler bleiben als Beleg erhalten; der vollständige Makronachlauf muss
separat bestanden sein, bevor er als grün gemeldet wird. Diese konkrete
Testhygienekorrektur schließt nicht pauschal Register #67 ab.

## Standkontinuität und weitere Inventare

Arbeitsbranch/HEAD/Remote erneut geprüft, vorherige Paket-/Fortschrittscommits
sind weiterhin Vorfahren; kein Rücksetzungszeichen. Langläufer benutzen einen
gegen alle **317** Git-Blobs geprüften eingefrorenen Werkzeugstand aus 1e36ade,
damit spätere Doku-/Testcommits keine laufenden Inventarprüfungen vermischen.
Jeder neue Inventarprozess ist auf 900 MiB und 20 Minuten begrenzt. Fehlende
Nachweise/Timeouts bleiben INCOMPLETE; vorhandene Ergebnisse werden nicht
überschrieben. Abgeschlossene gleichartige Nachweise dürfen wiederverwendet
werden, laufende Teiloutputs nicht. Die gesamte 48-Inventar-Warteschlange läuft
weiter; 13 Referenzen ohne direktes Inventar werden nicht zu Nullteile-PASS.

Eine neuere öffentliche CSV-Spiegelquelle (bkfunk/brickdata, Snapshot Juni 2026)
gefunden. Der Release-Asset-Download scheitert hier am Redirect mit EOF; deshalb
keine unverifiziert behaupteten neuen Inventare/Originalzuordnungen und keine
Ersetzung der bisherigen gepinnten CSV-Dateien. Details in den Belegen.

Alle 28 PDFs auf 26.65 neu gebaut und Stempel aus jedem PDF extrahiert.
Normales vollständiges UPDATE-Paket mit Paketwurzel und SHA256-Sidecar,
kein Differenzcheckpoint. 26.64 und frühere Archive/Audio unverändert erhalten.
Kein Druckerkontakt/-start, kein verfrühter grüner CI-/Merge-/main-Neubau-Anspruch.

## Abgeschlossener lokaler Nachlauf

Makro-Volltest nach isolierter Fixture **2078/2078 bestanden**. Insgesamt
**34 lokale Suiten/Gates mit Exit 0, 345 unittest-Fälle**, Golden 23/23,
Audit 82 Dateien / 0 FAIL. Die ursprünglichen beiden Fehler bleiben sichtbar.
Bambus 10344-1 vollständig erneut: **24 statt 25** gesperrte Positionen,
Originalplatte 3031 nun zugelassen; kein neuer Altbestands-Blocker in den
abgeschlossenen Gegenproben. Weiterhin kein komplettes Originalset freigegeben.
Der Scope benennt für jeden Eintrag den letzten abgeschlossenen Bericht;
spätere Warteschlangenergebnisse dürfen nur als nachträgliche Belege ergänzt
werden, niemals diese unveränderliche ZIP still ersetzen.
