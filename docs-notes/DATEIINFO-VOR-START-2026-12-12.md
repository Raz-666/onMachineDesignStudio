# Dateiinformationen vor der Startentscheidung

## Untersuchung und Bedienung

Der vorgesehene Weg ist weiterhin: Datei auswählen, im wartenden Menü
**Start? → File info** die Dateiwerte und Hinweise ansehen, dann erst
**PRINT AS SLICED**, **AS LEGACY** oder **CANCEL START** wählen. Weitere
Werte und angebotene Fixes stehen unter **Pre-Print → File**. Die Auswahl
selbst startet dabei nicht automatisch den Druck. Die Anzeige wird vom
Watcher aus der ausgewählten Datei gefüllt; es kann einen Moment dauern.

Getestete Generatoren Shape, Seal und Angle erzeugen `_FILE_INFO` mit
Schichthöhe, Schichtzahl und Geschwindigkeiten; die Anzeige wurde anhand
real erzeugter Dateien bis in die tatsächlichen Makrovariablen geprüft.
Diese Generatoren legen Temperaturen nicht zwangsläufig numerisch in der
Datei ab, sondern verwenden das Material-Preset beim Start. Deshalb darf
man keine erfundene Dateitemperatur versprechen. Fremde Dateien können
andere oder keine Metadaten enthalten; `?` bedeutet unbekannt.

## Festgestellte Fehlerquellen und Änderung

- Eine vorübergehend unbestätigte Auswahl konnte nach Verbrauch des Nonce
  verloren gehen; kein weiterer Peek war garantiert. Auswahl wird jetzt vor
  dem Senden bis zu fünfmal erneut geprüft. Jede Wiederholung prüft Datei,
  Revision, aktuelle Auswahl, Dialog-Epoch und Druckerzustand erneut.
  Während Bewegung wird weiterhin gewartet; nach einem unsicheren
  Sendetimeout wird ein möglicherweise schon ausgeführtes Skript NICHT
  automatisch wiederholt.
- Nach Watcher-Neustart bleibt das Priming aller Job-Nonces bestehen. Nur
  eine aktuell eindeutig gehaltene Auswahl darf ihre Anzeige erneut erhalten.
- Tatsächliche Temperaturbefehle mit anderer Wortreihenfolge wie
  `M109 T0 S213` werden erkannt; Kommentare, andere Werkzeuge und andere
  Lüfter werden nicht als Werte des ersten Werkzeugs ausgegeben. Die
  begrenzte Kopfdateisuche erfasst keine vollständige Temperatur-/Lüfterkurve.
- Das Startmenü zeigt unbekannte Temperaturen als `?`, kennzeichnet ein
  Material-Preset ausdrücklich als Preset und unterscheidet bei Speed
  gemessene Außenwand, konfigurierte Außenwand und erste Schicht. Weitere
  sichtbare Zeilen zeigen L1-/Reisespeed, Wandbeschleunigung, Retraction-
  Status und begrenzt erfassten Lüfterwert. Diese Anzeige ändert keine
  Startentscheidung oder Temperatureinstellungen.
- Der eingebettete Offline-Webmenüstand war gegenüber LCD und externem
  Menüexport veraltet. Er wurde aus derselben Quelle neu eingebettet.

Die gezielte Matrix aus Auswahl, Watcher, Klipper-Referenz, Menü-/Webexport
und Generatoren bestand 59 Tests. Ein breiterer Versuch mit 93 Tests hatte
zuvor drei Fehler in `test_live_menu_usability`: diese Tests erwarten, dass
bereits vor dieser Änderung vorhandene `LIVE frei`-Bedienelemente fehlen.
Sie wurden nicht durch Entfernen dieser vorhandenen Funktionen „repariert“.
Kein physischer Drucker oder installiertes Update stand zur Verfügung;
deshalb ist der konkrete Feldvorfall nicht sicher einer einzigen Ursache
zuzuordnen und die tatsächliche Anzeige am Gerät noch abzunehmen.

## Korrektur und Zwischenstand: echte SD-Auswahl

Der frühere Test mit manuell gesetztem `waiting` allein belegt die Auswahlkette nicht. Ein neuer Rig-Test führt `SDCARD_PRINT_FILE` mit dem echten virtuellen SD-/Pause-Code aus, prüft den Halt bei Position 0 und übergibt die dabei entstandene Preview-Anforderung an den echten Watcher-Push-Callback; danach rendert er beide Menüs. Reactor und Moonraker sind simuliert; die periodische Erkennung des Watchers und reale Hardware sind damit nicht vollständig abgenommen.

Die Feature-Vorschau liest zusätzlich die Featuremarkierungen über die ganze Datei, nicht nur die ersten 400.000 Zeichen. Sie vereinigt diese mit einem vorhandenen Header-Inventar; das ist eine Markierungs-/Deklarationsliste, kein Beweis für tatsächliche Extrusion oder für unbekannte Slicer-Konventionen. Die kurze LCD-Zusammenfassung kann weiterhin abgeschnitten sein; der vollständige Text wird beim Anwählen an die Konsole ausgegeben. Einzelne Features und Geschwindigkeiten müssen noch umfassend für beide Menüs geprüft werden.

Temperaturen aus explizitem `PRINT_START` werden für erste und spätere Schichten getrennt eingelesen. Die Anzeige der originalen Dateiwerte nutzt `_PREVIEW`, nicht nachträglich aus Materialpresets gefüllte `_STATE`-Temperaturen. Alte Dateien ohne explizite Werte bleiben unbekannt. Die Einfrierung benutzerdefinierter Materialtemperaturen in neu erzeugten Dateien ist **noch nicht implementiert**: voreiliges Eintragen würde das bisher dynamische Startverhalten ändern. Auch Werte aus anderen späteren Heizkommandos werden noch nicht vollständig erfasst. Die Aufgabe ist nicht fertig und es gibt keine Hardwareabnahme.

## Fortsetzung: Listen, Fremdmetadaten und neue Generatorjobs

Startauswahl und Pre-Print haben jetzt zusätzlich `All features` mit einzelnen
LCD-Zeilen für bis zu 32 erkannte bzw. deklarierte Typen statt ausschließlich
einer abgeschnittenen Zusammenfassung. TYPE-/FEATURE-/APPLY_TYPE-Markierungen
werden über die gesamte Datei gelesen; unbekannte Marker werden als CUSTOM
zusammengefasst. Dies ist kein Beweis, dass bei jedem Marker auch extrudiert
wurde, und keine universelle Unterstützung beliebiger unbekannter Dialekte.
Explizite numerische Slicer-Konfigurationen werden auch im Dateiende erfasst;
Prozentangaben oder Ausdrücke werden nicht als absolute Werte ausgegeben.

Für neu angenommene Queue-Jobs der Generatoren Shape, Seal, Ties und Angles
werden ausgewählte Materialtemperaturen inklusive gespeicherter Benutzerwerte
bei der Auftragsannahme eingefroren und vor Veröffentlichung als echte
`PRINT_START`-Parameter in die erzeugte Datei geschrieben. Das ist eine
bewusste Semantikänderung: spätere Änderungen des Presets ändern diese Datei
nicht mehr. Aktive gezielte Overrides bleiben davon getrennt. Alte Jobs/Dateien
und andere Generatoren werden nicht nachträglich mit Werten erfunden. Ein
fehlender Materialdatenbank-Snapshot fällt kompatibel auf das alte Verhalten
zurück, ein ungültiger vorhandener Wert wird abgelehnt. Hardwaregrenzen werden
bei verfügbarer Klipper-Konfiguration berücksichtigt; Klippers eigene
Temperaturschutzprüfungen bleiben maßgeblich.

Der Test umfasst echten Queue-Intake, gespeicherten Snapshot, den tatsächlichen
Durable-Worker, Veröffentlichung und erneutes Einlesen. Der SD-Test nutzt den
realen Hold und Watcher-Push, aber simuliert Reactor/Moonraker; keine
Druckerabnahme. Ein Vergleich des breiteren historischen Testlaufs mit dem
unveränderten Ausgangsstand zeigt dieselben 23 Fehler und fünf Exceptions in
`test_generator_selection_safety`; sie sind somit nicht durch diese Änderungen
eingeführt, aber auch nicht durch diesen Vergleich behoben. Die zwei anderen
geprüften Hold-/SD-Suiten bestehen.

Grenzen: Der Vollscan läuft bisher im Watcher und kann große Dateien auf einem
langsamen Rechner verzögern; mehrere Temperatureinstellungen an späteren
beliebigen Stellen oder wechselnde Slicerprofile werden nicht vollständig
als zeitlicher Verlauf dargestellt. Andere Generatoren und fremde Dialekte
sind noch nicht vollständig abgenommen; 32 Einträge sind keine Garantie für
beliebig viele frei erfundene Header-Typen. Diese Grenzen verhindern eine
pauschale Erklärung des gesamten Dateiinformationsauftrags als abgeschlossen.

## Nachtrag: spätere Heizbefehle und weitere Generatoren

`Alle Tempwerte` in beiden Dateimenüs zeigt bis zu zwölf unterschiedliche,
explizit numerische Zielwerte pro Heizer in der Reihenfolge ihres ersten
Auftretens über die ganze Datei (einschließlich 0 = aus). Unterstützt sind
M104/M109 für T0, M140/M190, SET_HEATER_TEMPERATURE für extruder/heater_bed
und die expliziten PRINT_START-Parameter. Bei weiteren Werten warnt eine eigene
Zeile. Das ist ein Wertinventar, keine zeitliche Simulation der Ausführung;
Variablen, andere Werkzeuge und indirekte Makros werden nicht erfunden. Das
erste Bettheizen wird nicht mehr aus einem erst nach dem Layer-Marker
auftauchenden Befehl abgeleitet. Explizites PRINT_START hat bei der Vorschau
Vorrang gegenüber vorherigem Aufheizen.

`Datei Speeds` zeigt in beiden Menüs vorhandene Feature-Messwerte und
Slicer-Konfigurationen einzeln (M bzw. C); fehlende Werte bleiben unbekannt.
Ein Hinweis zeigt mehr als 32 Featuretypen an und gibt die gesamte Liste auf
der Konsole aus.

Der Materialtemperatur-Snapshot für neu angenommene Queuejobs ist zusätzlich
an Frame, Moldblank, Bricks, Figures, Giftbox, Labels, Litho, ColorPic und
Stencil, Mold und Brickkit angeschlossen. Bei aufgeteilten Frame-/Moldblank-/Label-/Stencil-/
Litho-/Mold-/Brickkit-Platten wird er über den gespeicherten Elternauftrag mitgeführt. Die
Worker wurden für diese Generatoren mit echten erzeugten Dateien und
benutzerdefinierten Temperaturen geprüft. StringArt enthält bereits eigene
explizite PRINT_START-Werte, die nicht überschrieben werden. Reine quellenerhaltende Transformationen bekommen keine fremden Materialwerte untergeschoben; Mold und Brickkit erzeugen dagegen eigenständige neue Druckkörper.

Der Watcher liest die Datei weiterhin synchron vollständig, was auf langsamer
Hardware die Anzeige verzögern kann. Die Darstellung unterstützt bewusst
keine vollständige Klipper-Makroausführung und unbekannte Slicerkonventionen;
eine Hardwareabnahme bleibt aus. Ein vollständiger Projekt-/Generatorenabgleich
ist damit nicht bewiesen.
