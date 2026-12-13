# Zwischenstand .107r – ungeprüfter Arbeitskandidat

Dieser Stand ist ein Teilblock, keine Erledigung sämtlicher offenen Aufgaben
und keine Druckerfreigabe. Auf Nutzerwunsch wurden weder Tests noch Release-
Gates oder ZIP-Tests ausgeführt. PDFs sind noch vom vorherigen Stand.

* Der optionale Idle-Sprach-Tick wird vor G28 und während Druck, Dialog oder
  außerhalb des Idle-Zustands angehalten. Er wird vom Zustands-Watcher bei
  Idle wieder aktiviert; der große `configfile`-Status wird nur noch für eine
  fällige Sprachausgabe gelesen. Auch der Watcher liest `save_variables` nur
  in den Zweigen, die es benötigen. Die Ursache des MCU-Shutdowns ist damit
  nicht nachgewiesen; andere Timer und Ursachen bleiben offen.
* Für Dateien bleibt ein fehlgeschlagener Bearbeitungsversuch zur späteren
  Wiederholung offen. Ohne bestätigte `gen_busy`-Anforderung wird im Live-
  Scan nicht geschrieben; anschließend wird der Druckstatus erneut gelesen.
  Die Verzeichnis- und Bildliste werden bei Busy aufgeschoben. Wartende
  Worker-Jobs warten auf eine achtsekündige Ruhephase. Shape nutzt jetzt den
  Worker mit einem Snapshot der Variablen.
* Ältere Featurebefehle leiten Innenwand/Infill/Ironing-Beschleunigung sowie
  Innenwand/Infill-Geschwindigkeit auf die existierenden Overridepfade um;
  Ironing-Liveflow wird während einer erkannten SD-Kalibrierung abgewiesen.

## Weiter offen / Grenzen

Die Job-FIFO enthält flüchtige Python-Callbacks und überlebt keinen Neustart.
Während Busy eingefrorene Nonces können mehrere Anfragen desselben Kanals
zusammenfallen lassen; beim Start werden gespeicherte Nonces zur Vermeidung
alter Wiederholungen übernommen statt wartende Aufträge wiederherzustellen.
Eine persistente, atomare Queue mit jeweils eigenen Parametern, Bestätigung,
Abbruch- und Wiederanlaufvertrag ist weiterhin offen. Mehrere Generatoren
laufen weiterhin synchron; nicht alle Eingabepfade erlauben Aufträge während
des Drucks. Der Dateiscan holt unveränderte/verpasste Dateien im nächsten
Idle-Lauf nach, aber fremde Schreiber und Startpfade sind nicht vollständig
abgesichert. `gen_busy` ist kein eigentümergebundener atomarer Lock: Worker,
Scan und externe Startpfade können weiterhin konkurrieren, insbesondere wird
die Worker-Hold-Anforderung nicht verlässlich verifiziert. Kein allgemeines
Versprechen, dass Jobs während Druck oder Reboot erhalten bleiben.

Die Schritte sind ungetestet. Auch ein erfolgreiches Homing nach Abschalten
des Sprach-Timers beweist die Ursache nicht. Ein Druck oder Homing ohne
Beaufsichtigung wird aus diesem Kandidaten nicht abgeleitet.
