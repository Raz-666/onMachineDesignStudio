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
