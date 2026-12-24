# Weitere Originalarbeit nach 26.69: 24866 gelöst

## Tatsächlicher Fortschritt

Für **24866, Originalfarbe 25, alle vier Exemplare aus Micro Orchid 6569161-1**
ist jetzt im regulären Erzeugungspfad tatsächlicher G-Code entstanden. Vor
atomarer Veröffentlichung wurden alle tatsächlichen staged Bauteilbahnen
unabhängig gegen Originalquellen geprüft; nach der Veröffentlichung nochmals
gelesen und mit den staged Belegen verglichen:

- **4/4 Originalobjekte**, Originalnummer/Farbe/Menge exakt.
- **8.908 ganze Bauteilmittellinien**, 24 unabhängige Referenzfelder,
  **0 außerhalb**, keine Abstandstoleranz.
- Zusätzlich 38.708 Stütz- und 3.616 Brimsegmente beobachtet, nicht als
  ursprüngliches Bauteilmaterial bezeichnet.
- Derselbe reale Originalauftrag mit **Shapely 1.8** erneut erzeugt und
  unabhängig vollständig geprüft: ebenfalls 8.908 Bauteilmittellinien,
  0 außerhalb. Keine bloß synthetische Kompatibilitätsbehauptung.
- Kontrollprofil: PLA, 0,3-mm-Düse, angeforderte 0,2-mm-Schichten,
  Modellstützen. Kein Druckerzugriff, keine Heizung, kein Autostart.

Der vollständige Orchid-Versuch enthält weiterhin alle **15 Positionen /
39 Exemplare**. Noch **2 statt 3 Positionen gesperrt: 32607 und 93061**.
Kein Teilsatz wird als vollständige Orchid verteilt; aus dem gesperrten
Gesamtauftrag entsteht kein Teil-G-Code. Die abschließenden Laufdetails stehen
in `verification-26.69-cells/`. Das ist kein neues Release-/Checkpoint-ZIP.

## Ursache: Öffnung durch globale Winding-Summe fälschlich gefüllt

Bei **Z = -0,399999 mm** liefert der bisherige Produktionsschnitt für 24866
46,18844437450699 mm² und behandelt den Mittelpunkt (0,0) als Material. An
überlappenden offenen Quellprimitiven können zwei entfernte positive
Außenkreuzungen eine tatsächlich vorhandene negative Innenkante in der
Gesamtsumme überstimmen. So wird die zentrale Öffnung in dieser Ebene fälschlich
gefüllt. Die nachfolgende Quellflächenprüfung sperrte den bisherigen Auftrag
zurecht; der Fehler wurde nicht durch Erfinden einer Deckfläche kaschiert.

Der neue, getrennte Produktions-Rückfallpfad wählt begrenzte Materialzellen
anhand ihrer lokalen gerichteten Quellrand-Inzidenz. Jede endgültige Kontur
muss positiv durch vorhandene Quellkanten gedeckt sein, jede gesamte
Eingangsspur muss im bewiesenen Material liegen. Keine neue Schließkante,
keine entfernte freie Außenspur, keine Skalierung oder zusätzliche Dreiecke.
Der Mittelpunkt bleibt eine Öffnung. Das neue Ergebnis ist als abgeschlossene
Punktmenge exakt gleich der unabhängig rekonstruierten Originalreferenz;
`cap71-replay.py/json` erhält diesen konkreten Gegenfall.

Reine Rechenenden dürfen höchstens **64 ULP** der Koordinatengröße voneinander
abweichen. Der vorhandene Nahtprüfer wird dafür ausschließlich mit einer
entsprechend verkleinerten Grenze aufgerufen: gegenseitig eindeutige Enden,
keine vollständige Kantenlöschung, keine neue fremde Kreuzung, jede Änderung
protokolliert. Andere interne Spuren dürfen nur ungeändert intern bleiben;
freie Ränder werden nicht mit einer normalen 0,01-mm-Teilnaht geschlossen.

## Bisherige Grenzen bleiben bestehen

- Der unveränderte alte Pfad bleibt erste Wahl. Nur vier fest benannte
  Quellgeometrie-Fehlerkategorien dürfen den getrennten Rückfall auslösen.
  Keine Wiederholung bei zu kleiner Linienbreite, fehlenden Stützen,
  Ressourcenerschöpfung oder einer abgewiesenen neuen Kantenkreuzung.
- **Beide vollständigen Quellpässe** werden vor der Wiederholung konservativ
  reserviert. Zusammen weiterhin höchstens 8.000.000 Quellarbeit pro Teil;
  die zusätzliche Arbeit wird auch bei Fehlschlag gegen die unveränderten
  16.000.000 der sechsachsigen AUTO-Suche gebucht. Kein Zählerreset.
- Kanten-, Anordnungs-, Flächen-/Kanten-, Index- und Knotenarbeitsbudgets
  bleiben begrenzt. Unverändert: Linienbreiten-, Stütz-, Detail-, Z-,
  Bett-, Bahn- und sonstige Geometrieprüfungen.
- Der neue Pfad darf ohne tatsächlichen unabhängigen staged G-Code-Beleg
  **nicht veröffentlichen**. Bei einer betroffenen Platte werden alle
  Bauteile geprüft, nicht nur das neue Teil oder Plan-/Objektzähler.
- Der erste Regressionsnachlauf fand, dass doppelte Quellflächen vom neuen
  Pfad zunächst zu großzügig akzeptiert wurden. Jetzt werden geometrisch
  gleiche Dreiecke auch bei zyklischer/umgekehrter Punktfolge ausdrücklich
  gesperrt. Der alte Ablehnungstest und eine neue Regression bestehen.

## Unabhängiger Ecknahtnachweis ergänzt

Die erste tatsächliche Probe wurde vom bisherigen Referenzprüfer noch
abgewiesen: Ein unabhängiger Nachweis der bereits vorhandenen Ecknaht-Reparatur
fehlte. Diese Sperre wurde nicht entfernt. Ein neuer separater Auditpfad
rekonstruiert nun selbst Randinzidenzen und alle möglichen Gegenkanten aus den
zuvor unabhängig authentifizierten Originalkanten. Er verwendet weder den
Produktions-Reparaturpfad noch dessen Randkantenindex.

Er prüft die eindeutige koplanare Zielkante, den tatsächlichen offenen
Rim-Nachbarschaftsverlauf, die Projektions-/Abstandsbedingungen, konkurrierende
Ecken auch bei ausgelassenem Zertifikat, jeden betroffenen Dreiecksindex,
Normalausrichtung und die kumulierte Verschiebung vom unveränderten Original.
Die schon verbrauchte Audit-Arbeit wird gegen dieselbe 2.000.000-Grenze
weitergezählt. Gefälschte/fehlende Angaben bleiben gesperrt.

Bei 24866 sind es zwei solche bereits vorhandenen Eckkorrekturen; maximale
kumulierte Originalpunktverschiebung **0,0014649270109536351 mm**, unter der
unveränderten **0,01-mm-Grenze**. Kein Dreieck hinzugefügt oder gelöscht.
Die gesonderte Nutzerfreigabe für **53451 allein** bleibt auf 0,013-mm-Gap /
0,0065-mm-Originalpunktbewegung beschränkt; auch der neue Eck-Audit erzwingt
für dieses Teil höchstens 0,0065 mm kumuliert. Keine Übertragung auf Orchid.

## Prüfungen, Paketstand und verbleibender Auftrag

**26 neue Tests** mit aktuellem Shapely und Shapely 1.8 bestanden. Sie umfassen
analytische Öffnungen/Inneninseln, freie Ränder, fehlende Kanten, invertierte
Flächen, Zertifikatmanipulation, ungenannte konkurrierende Ecken, kumulierte
Verschiebung, Budgetreservierung auch bei Fehlversuchen, unveränderte Altpfade
und die Sperre vor Veröffentlichung bei fehlendem staged Beleg. Weitere
betroffene Suiten und anfängliche Fehler sind getrennt in den Belegen erhalten.
Ein zunächst zu strenger Test erwartete positive Basisaudit-Arbeit auch bei
einem synthetischen Mesh ohne zu prüfende Kantenpaare; diese Fixture-Annahme
wurde berichtigt, nicht das Auditbudget oder die Produktionsprüfung.

Zusätzlich wurde die vollständige **Micro Peace Lily 6614217-1** mit dem neuen
Code frisch erzeugt und alle endgültigen Dateien nochmals unabhängig gelesen:
16 Originalpositionen /46 Exemplare /15 Platten, 151.813 ganze Bauteilmittellinien,
0 außerhalb. **Alle 15 tatsächlichen G-Code-Dateihashes sind gleich dem bereits
gelieferten .69-Druckauftrag.** Das ist ein belegter G-Code-Regressionsvergleich,
keine Behauptung eines bytegleichen späteren main-UPDATE-Archivs. Der finale
Nachlauf aller **27 betroffenen Suiten /387 unittest** ist erfolgreich beendet.

PR64/Stand `152bf6a` hat seine CI inzwischen erfolgreich abgeschlossen. Das ist
noch kein CI-Ergebnis für die hier nachfolgenden Quellzellen-Änderungen. Kein
Merge eines roten/laufenden neuen Standes behauptet. Die historischen .69-
Archive bleiben unverändert an bce9a47 gebunden und enthalten diese späteren
Änderungen nicht; kein behaupteter bytegleicher späterer main-Neubau.

**Keine physische Druck-, Passungs-, Stützenentfernungs- oder Montageabnahme.**
Die Mittellinienprüfung ist kein Bead-Volumen-Nachweis. Die unveränderte
vollständige Micro Peace Lily benötigt weiterhin die tatsächlich montierte und
eingerichtete 0,3-mm-Düse. Orchid ist noch kein vollständiges Druckpaket; alle
anderen Botanicals und offenen System-/Kalibrierungsaufgaben bleiben Auftrag.
