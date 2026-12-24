# 26.69 – vollständige Druckdateien für Micro Peace Lily

## Konkretes Ergebnis

Für **6614217-1 / Micro Peace Lily** wurden erstmals alle **16 Originalpositionen
und 46 Exemplare** als vollständiger G-Code-Auftrag erzeugt. Keine Position,
Farbe oder Menge wurde ersetzt oder ausgelassen. Es sind **15 Druckdateien**
für sieben Original-Farb-IDs. Für jede Datei steht die Filamentfarbe im
Druckplan; innerhalb der Dateien sind keine zusätzlichen Farbwechsel nötig.

**Voraussetzung: tatsächlich montierte und eingerichtete 0,3-mm-Düse.** Der
Nutzer hat bestätigt, eine solche Düse einsetzen zu können. Die Dateien sind
nicht als unverändertes 0,4-mm-Profil freigegeben. PLA, 1,75-mm-Filament,
Referenzbett 220 × 220 mm, Z-Grenze 250 mm, angeforderte Schichthöhe 0,2 mm,
Modellstützen, Originalfarben. Tatsächliche gemeinsame Schichthöhen je Platte
stehen in Manifest und G-Code. Kein automatischer Start oder Druckerzugriff.

Das vollständige Druckpaket enthält G-Code, Stückliste, Druckplan, Manifest,
Schlussprüfung und eine deutsche Anleitung. Es ersetzt nicht das normale
vollständige UPDATE-Paket. Beides wird getrennt versioniert veröffentlicht.

## Unabhängiger Nachweis der tatsächlich ausgegebenen Dateien

Alle finalen Dateien wurden nach der vollständigen Auftragszusammenführung
nochmals gelesen. Geprüft wurden die Dateihashes, tatsächlichen Objekte,
Originalnummern/Farben/Mengen, unveränderten Quelldateihashes und **151.813
vollständige Bauteil-Bahnmittellinien**. **Keine** dieser Mittellinien liegt
außerhalb der unabhängigen Originalreferenz; dafür wurde keine Puffer- oder
Abstandstoleranz zugelassen. Zusätzlich wurden 251.235 Stützsegmente und
28.669 Brimsegmente gelesen; diese sind keine Original-Bauteilmittellinien.

Die Referenz ruft weder den Produktionsschnitt noch dessen Interface-Auflösung,
Winding-Vereinigung, Mesh-Reparatur oder Bahnplanung auf. Sie prüft die
Nahtzertifikate separat gegen die ursprünglichen Dreiecke, schneidet diese mit
kanonischer Kantenrichtung und rekonstruiert begrenzte Zellen anhand der lokalen
BFC-Materialseite vorhandener Quellkanten. Jede äußere und innere Grenze muss
wieder durch positiv gerichtete Originalkanten gedeckt sein; jede Eingangsspur
muss vom bewiesenen Material überdeckt bleiben. Freie Außenränder werden nicht
geschlossen. Ein Fehlversuch oder Abbruch verhindert die atomare Ausgabe.

Der .68-Befund mit Winding 0 bleibt erhalten. Ein einzelner globaler Suchstrahl
ist bei offenen inneren Quellflächen kein verlässlicher Volumentest: Eine
entfernte innere Spur kann den Zähler an einem tatsächlich innenliegenden Punkt
ändern. Dieser Gegenfall ist separat getestet. Es wurde nicht lediglich der
alte Grenzwert aufgeweicht oder der fehlgeschlagene alte Beleg überschrieben.

Winzige reine Rechennaht-Korrekturen der Referenz sind separat protokolliert:
maximal 64 ULP der Koordinatengröße, gegenseitig eindeutige entgegengesetzte
Enden, keine vollständige Kantenlöschung und keine neue fremde Kreuzung.
Das ist keine Ausnahme vom Kreuzungswächter. Ganze ausgegebene Mittellinien
müssen anschließend ohne Toleranz in der Quellreferenz liegen.

Exakte, unverzweigte kollineare Quellketten werden nur als geometrisch gleiche
Kontaktkante betrachtet. Kein Begradigen annähernd kollinearer Kanten, keine
überbrückte Lücke, keine Projektion oder neue Koordinate. Die ursprünglichen
Einzelkanten bleiben im Beleg und in der unabhängigen Prüfung erhalten.

## Ausdrücklich genehmigte Ausnahme nur für 53451

Der Nutzer hat für **53451 allein** einen Abstand gegenüberliegender,
gegenseitig eindeutig zugeordneter Originalrandkanten bis **0,013 mm** und eine
maximale tatsächliche Originalpunktverschiebung von **0,0065 mm** genehmigt.
Diese Ausnahme ist im Reparaturpfad und im unabhängigen Zertifikatsaudit auf
diese Teilenummer begrenzt. Kein Dreieck wird hinzugefügt oder gelöscht.
Für alle anderen Teile sowie für gewöhnliche Schnittnähte und Randstreifen
bleibt die bisherige **0,01-mm-Grenze** bestehen. Keine globale Lockerung der
Geometrie-, Linienbreiten-, Stütz- oder Ressourcenprüfungen.

## Grenzen und verbleibender Gesamtauftrag

**Ein vollständiges Originalinventar als geprüfte Druckdateien ist nicht die
physische Abnahme eines zusammengebauten Sets.** Kein vorhandener Beleg zeigt
bereits einen realen Ausdruck, die Klemm-/Steckpassung, gefahrlose Entfernung
aller Stützen oder den tatsächlichen Zusammenbau. Der Nutzer muss diese Schritte
am eigenen Drucker durchführen. Kein erfundenes Montageergebnis; die Bauanleitung
des Originalsets verwenden. Keine Änderung der Originalgeometrie für bequemere
Passung und keine unbestätigte Skalierung.

ALLE anderen geforderten Botanicals bleiben Teil des Auftrags. Der bisherige
0,4-mm-Gesamtprüfer bleibt getrennt erhalten; sein eingefrorener Stand wird
nicht nachträglich als 0,3-mm-Erfolg ausgegeben. Andere offene System-/Kalibrier-
Aufgaben sind durch dieses Druckpaket nicht erledigt. Der getrennte main-Neubau
von .68 war bytegleich; der Arbeitsbereich wurde nicht zurückgesetzt.
