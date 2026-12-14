# Zwischenstand nach .107s – nicht geprüft

Auf ausdrücklichen Wunsch wurden keine Tests oder Testsuiten ausgeführt.
Dies ist ein Arbeitsstand, keine Druckerfreigabe und kein fertiges Update.

## Logbefund und Änderungen

* `R2-DOCTOR-20261213-154431` dokumentiert einen Klipper-Shutdown beim
  `BASE_SDCARD_PRINT_FILE`: Eine verschwundene Datei löste in Klippers
  rekursiver Dateiliste `FileNotFoundError` aus. Der SD-Dateilisten-Guard aus
  .107h bleibt erhalten. Das beweist nicht die Ursache des zuletzt gemeldeten
  verschwindenden Startmenüs.
* Im Klipper-Stand 9ef7a5b kann `CANCEL_PRINT` bei einem direkt mit M25
  gehaltenen Reader nur `action:cancel` senden, ohne den Reader zu schließen:
  `sd_paused` ist dabei nicht notwendigerweise gesetzt. Für den wartenden
  Startdialog folgt auf `CANCEL_PRINT_BASE` nun `SDCARD_RESET_FILE`, nachdem
  die Heizungen ausgeschaltet wurden. Keine SD-Freigabe eines laufenden
  Drucks durch diesen neuen Zweig.
* Create schreibt keinen automatischen Abbruch des Startdialogs mehr. Die
  Ausgabe bleibt im Dateisystem; eine spätere Erzeugung darf keine in der
  Zwischenzeit geänderte Auswahl automatisch ersetzen. Alle erzeugten
  Dateien müssen daher explizit ausgewählt werden. Das ist eine bewusste
  Änderung gegenüber der früheren automatischen Auswahl, kein neues Menü.
* Der Worker versucht einen Klipper-seitig serialisierten `gen_busy`-Hold;
  nur ein ruhender Reader an Position 0 darf als Pre-Print-Quelle zugelassen
  werden. Startentscheidung und manuelles G28 sollen während des Holds
  warten. Bei unbekanntem Status wird nicht begonnen. Zeitüberschreitungen,
  fremde Startwege und alle Wechselwirkungen sind nicht validiert.
* Ein fehlgeschlagener Dateiladevorgang wird mit einem verzögerten Check
  gemeldet; wenn gar kein Reader geladen wurde, werden Heizungen abgeschaltet
  und der Wartemodus geräumt. Bei Klipper-Shutdown sind verzögerte G-Codes
  nicht als Notabschaltung zuverlässig.
* Blocks erzeugt Druck-G-Code; freischwebende Zellen werden abgewiesen.
  Shapely und der vorhandene Blocks-Adapter bleiben Voraussetzungen.
* Range und Anzeige verwenden denselben geometrischen Grenzdetektor; dieser
  ergänzt fehlende Marken zwischen vorhandenen Marken und im Spiralteil.
  Das ist bei mehrdeutigen Pfaden nur eine Schätzung und insbesondere für
  mehrere sequentielle Objekte, wechselnde Modi und kontinuierliche Spiralen
  nicht nachgewiesen. Die Indexierung läuft über die Arbeitsqueue und kann
  den Start zeitweise sperren. Dateien werden für die Indexierung nicht
  überschrieben. Ein Range-Quellwechsel zwischen Queue und Ende wird erkannt,
  aber bereits erzeugte Ausgaben können als Teildatei zurückbleiben.
* Die Textur-Normale wurde gegenüber dem früheren Pfad umgekehrt. Ob OUT
  für beide Umlaufrichtungen, Löcher und offene Konturen nach außen weist,
  ist weiterhin nicht garantiert.

## Weiter offen

Die FIFO speichert flüchtige Callbacks und ist nicht rebootpersistent. Bei
Busy eingefrorene Nonces können mehrere Anfragen desselben Kanals auf den
letzten Wert reduzieren; nach Neustart werden alte Nonces nicht automatisch
wiederholt. Andere externe Schreiber/Startbefehle sind nicht vollständig
serialisiert. Der Periodenbefund im Log und `Timer too close` beweisen keine
bestimmte Ursache; die Maßnahmen aus .107r bleiben ungetestet. Kein Verhalten
an Drucker, Heizungen oder Motoren ist hierdurch bestätigt.
