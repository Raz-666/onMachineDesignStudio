# Zwischenstand nach .107s – nicht geprüft

Auf ausdrücklichen Wunsch wurden keine Tests oder Testsuiten ausgeführt.
Dieser Arbeitsstand wird als .107t-Zwischenpaket bereitgestellt; er ist nicht getestet und keine Druckerfreigabe.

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
* Historischer Stand vor dem Konturblock unten: die Textur-Normale wurde gegenüber dem früheren Pfad umgekehrt. Ob OUT
  für beide Umlaufrichtungen, Löcher und offene Konturen nach außen weist,
  ist weiterhin nicht garantiert.

## Weiter offen (historischer Stand vor dem Journal unten)

Die ursprüngliche FIFO speichert flüchtige Callbacks und ist nicht rebootpersistent. Bei
Busy eingefrorene Nonces können mehrere Anfragen desselben Kanals auf den
letzten Wert reduzieren; nach Neustart werden alte Nonces nicht automatisch
wiederholt. Andere externe Schreiber/Startbefehle sind nicht vollständig
serialisiert. Der Periodenbefund im Log und `Timer too close` beweisen keine
bestimmte Ursache; die Maßnahmen aus .107r bleiben ungetestet. Kein Verhalten
an Drucker, Heizungen oder Motoren ist hierdurch bestätigt.

## Fortsetzung: Journal für Range/Blocks (ungetesteter WIP)

- Der Watcher kann explizit angenommene Range- und Blocks-Aufträge mit ihren
  Parametern und Quellrevision in `printer_data/.r2-generator-queue.sqlite3`
  ablegen. Erst die gesonderte Queue-Meldung bestätigt die Speicherung. FIFO
  gilt unter den wiederhergestellten, noch wartenden Journal-Aufträgen; die
  bisherigen Druck-, Bewegungs- und RAM-Schranken bleiben vorgeschaltet.
- Nach Neustart werden wartende Einträge erneut eingeordnet. Ein zuvor bereits
  laufender Eintrag wird als `interrupted` markiert und **nicht** automatisch
  wiederholt: Ausgabe oder Teildatei manuell prüfen. Status lesen (Pfad bei
  angepasster Installation entsprechend ändern):
  `python3 /PFAD/ZU/tools/r2_durable_queue.py --data-dir ~/printer_data`
  Dabei den tatsächlichen Installationspfad des Werkzeugs einsetzen. Ein geänderter/ersetzter Quelldatensatz wird abgewiesen; die
  Dateirevision ist kein Inhalts-Hash und kein Lock gegen fremde Schreiber.
- STOP/Clear versuchen auch die dauerhafte Stornierung. Ein Speicherfehler
  lässt den betroffenen Auftrag wartend und meldet einen Fehler. Weder
  Stromausfallsicherheit noch die STOP-/Druckstart-Rennen sind validiert.
- **Lücke:** Nonce-Kanäle sind kein dauerhaftes Eingangsprotokoll. Vor der
  Speicherbestätigung (insbesondere während Druck, bei deaktiviertem oder noch
  nicht gestartetem Watcher und bei mehreren schnellen Klicks) können Anfragen
  überschrieben oder bei Neustart verloren gehen. Andere Generatoren sind
  weiterhin nur im RAM und ihre Wiederaufnahme nach Neustart ist nicht gelöst.
  Dieses Teilstück nicht als vollständige persistente Gesamtlösung darstellen.
- Range meldet nun einen Fehler statt das gewünschte Ende stillschweigend auf
  die erkannte Layerzahl zu kürzen. Die Erkennung selbst bleibt heuristisch;
  Spiralpfade, Modi und Loch-/Texturorientierung sind weiterhin offen.
- Keine Tests oder Druckerprüfung ausgeführt. Dies ist keine installierbare
  Freigabe; frühere Timer-/MCU-Maßnahmen sind ebenfalls nicht verifiziert.

## Weiterer Block: Range, Textur und gemeinsame Hold-Nutzung

- Der Range-Index liest die Layerhöhe begrenzt aus Datei-Anfang **und -Ende**;
  Orca-/Prusa-Konfiguration steht häufig erst am Schluss. Bei Spiralbewegungen
  wird der verbleibende Z-Anteil zwischen Indexgrenzen mitgenommen, und
  Kommentare werden nicht mehr als XYZ-/E-Parameter interpretiert. Das ist
  weiterhin eine Schätzung, insbesondere bei unbekannter/variabler Layerhöhe
  oder sequentiellen Objekten; keine pauschale Ablehnung von G91/G92/M82/M83.
- Textur verwendet einen begrenzten Vorlauf pro Kontur: Umlaufrichtung und
  Verschachtelung geschlossener Außenkonturen unterscheiden Außenfläche und
  Löcher, nahe Innenwände können auch bei offenen Konturen die Seite anzeigen.
  Ohne eindeutige Nachbargeometrie bleibt der Fallback pfadrichtungsbezogen;
  Dateiheader und Meldung weisen darauf hin. Die winkelbasierte Kopplung
  mehrerer Innen-/Außenwände und die mechanische Druckbarkeit bleiben Grenzen.
  Absolute Extrusionswerte werden beim Ausgeben nach ihrer Änderung statt
  ihrem Vorzeichen bewertet, und aufgelöste Spiralbögen behalten interpoliertes Z.
- Texturaufträge gehören jetzt nach Speicherbestätigung ebenfalls zum Journal;
  Quelldatei und MAP-Bild werden vor/nach Ausführung auf Revision geprüft.
  Vor der Bestätigung sowie für andere Generatoren gelten die oben genannten
  Eingangs-/Neustartlücken weiterhin.
- Watcher-Dateiscan, Datei-Fixes, Warteschlangen-Worker und Bereinigung eines
  verwaisten `gen_busy` nutzen eine gemeinsame lokale Ablauf-Sperre. So kann
  ein in diesem Prozess noch laufender Scan/Fix nicht mehr gleichzeitig mit
  einem Generator seinen Hold freigeben. Ein abgebrochener HTTP-Aufruf kann
  trotzdem unklar bleiben; externe Prozesse sind nicht von dieser lokalen
  Sperre umfasst. Während eines Drucks bleiben die Fix-Nonces bis Idle liegen.
- Range und Textur geben in langen Leseläufen kooperativ nach und prüfen
  STOP. Toolchain-Schritte teilen, wenn möglich, den laufenden Watcherzustand
  statt eine unabhängige Kopie zu importieren. Nicht alle Generatoren haben
  kooperative Haltepunkte. Eine Lösung für jeden Timer-Absturz ist dies nicht.
- Nur statische Syntaxprüfung der bearbeiteten Python-Dateien; keine Tests,
  kein Hardwarelauf und keine bestätigte Klipper-Installationsprüfung.
