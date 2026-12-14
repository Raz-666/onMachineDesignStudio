# Scale, wartende Auswahl, Range und Force-End — Entwicklungsstand

Dieser Stand ist **nicht auf einem Drucker erprobt und keine Druckfreigabe**.
Er behebt keinen nachgewiesenen Grund für den zuletzt gemeldeten MCU-Shutdown;
der exakte betroffene Bedienknopf und das aktuelle `klippy.log` fehlen. Den
Auslöser nicht erneut testen. Ein Firmware-Neustart behebt keine unbekannte
Ursache; elektrische, mechanische und Host-Ursachen bleiben offen.

## Änderungen

* Scale akzeptiert explizite relative Unterordner-Dateien und prüft Pfade vor
  dem Speichern. Ein erzeugtes Shape wurde offline zweimal hintereinander
  skaliert. Dateinamen mit nicht unterstützten Zeichen werden abgewiesen.
* Nach einem abgeschlossenen Generatorjob kann eine begrenzte, flüchtige
  Gen-Dateiliste auch während eines unberührten Startdialogs aktualisiert
  werden. Die Auswahl ist immer explizit; kein Hintergrundjob startet sie.
  Der Wechsel eines gehaltenen Lesers verlangt Position 0, inaktives SD,
  keine offene Entscheidung und keinen aktiven Generator. Der alte Leser wird
  zurückgesetzt und die neue Datei erneut unter Bestätigung gehalten. Die
  Liste umfasst bis zu 12 Einträge und wird bei Scanlimits oder ungeklärtem
  Druckerstatus zurückgestellt; die vollständige Aktualisierung bleibt für
  Leerlauf vorgemerkt.
* Ein vorliegender Fehler bei Range mit absolutem E und ersetzter Bodenschicht
  wurde mit künstlichem G-Code reproduziert: Der erste verbleibende Zug konnte
  die Extrusion der entfernten Schicht enthalten. Der neue Stand setzt die
  E-Basis am Übergang und übernimmt den dort aktiven Feature-Typ. Bereits mit
  dem alten Verfahren erzeugte betroffene Dateien nicht unbesehen drucken.
* Die Feature-Zuordnung wertet E-Deltas und markierte XY-Bewegungen statt nur
  des Vorzeichens absoluter E-Koordinaten aus. Die zugrunde liegende
  Modalgrammatik (G90/G91/M82/M83/G92, kompakte Wortformen, Ablehnung ganzer
  Zeilen) folgt seit Teilblock A38-09 per Zeilenorakel der gepinnten
  Klipper-Referenz; Feature-Ink verlangt bewegte XY-Strecke oder I/J-Bogen
  und Generator-Header gewichten echte Pfadlängen inkl. Bogenlänge - Details:
  [FEATURE-MODAL-ORAKEL.md](FEATURE-MODAL-ORAKEL.md). Generator-Header
  verwenden die beobachteten Typen und die gewichteten angeforderten Werte.
  Dies ist
  keine Simulation der tatsächlich durch Makros veränderten Geschwindigkeit oder
  des physischen Materialflusses; unmarkierte alte Dateien behalten ihre
  ungeprüften Angaben. Vollkreis-Bögen ohne weitere auswertbare G1-Geometrie
  können bei der Metadatenprüfung zurückgewiesen werden.
* Force-End fordert das Abschalten der Heizungen vor einem falliblen Abbruch
  an und meldet Leerlauf erst nach erneuter Prüfung des SD-Lesers. Flow erhält
  bei bestätigtem Force-End den separaten Abbruch. Der wartende normale Cancel
  prüft den Leser ebenfalls erneut. Es handelt sich nicht um einen beweisbar
  wirksamen Hardware-Not-Aus, und es wird keine Ursache des MCU-Shutdowns
  behauptet.

## Offline-Nachweise und offene Prüfungen

Es gibt neue Tests mit dem gepinnten Klipper-G-Code-Parser und virtuellem
SD-Leser; Heizung, Bewegung und Timer bleiben Test-Doubles. Frühere Läufe:
173 gezielte Tests, 113 Generator-/Geometrietests (2 ausgelassen), 58
Watcher-/SD-/Flow-Tests, 28 Taper/Twist-Checks, 16 Scale/Texture-Checks.
Die historische Auswahltestsuite scheitert bereits auf dem Ausgangsstand
(18 Fehlschläge, 5 Fehler) an inzwischen entfernten Recovery-/Autoselect-
Verträgen; die Makro-Megasuite bricht auf HEAD ebenfalls bei der veralteten
Range-Grenzwert-Erwartung ab. Diese Tests wurden nicht deaktiviert. Ihre
Sicherheitsaussagen müssen einzeln gegen das heutige Verhalten geprüft und
modernisiert werden, bevor ein sauberer vollständiger Release-Gate vorliegt.

Aktuelles Doctor-Paket mit `klippy.log`, Versionsständen, Zeitpunkt und exaktem
Bedienelement sowie betroffene Quelldateien und Feature-Erwartungen bleiben für
die Ursachenanalyse erforderlich. Ohne diese Daten und reale Hardwaretests
kann insbesondere der Shutdown nicht als behoben gelten.

## Weitere Prüfung: bestätigter Abbruch nach Homing-Fehler

Beim Vergleich der alten Sicherheitsprüfungen mit dem aktuellen Verhalten
wurde ein weiterer konkreter Zustand nachvollzogen: Nach fehlgeschlagenem
Homing kann ein über M25 gehaltener Leser noch offen sein, obwohl der native
Pause/Resume-Cancel keinen SD-Pausezustand erkannt hat. Auch der bestätigte
Abbruch außerhalb des Wartedialogs setzt einen zuvor geladenen Leser jetzt
explizit zurück und prüft anschließend frisch, ob Leser und Druckstatus wirklich
frei sind, bevor er Leerlauf meldet. Heizungsaus bleibt vor dem nativen Abbruch.
Offline-Tests decken den echten gepinnten SD-/PauseResume-Pfad und einen
zurückgegebenen, aber wirkungslosen Reset ab. Der zweite bestätigende Tastendruck
bleibt erforderlich; die Tests beweisen kein Verhalten am physischen Gerät.

Die alte Makro-Megasuite wurde an zwei Stellen gegen aktuelle Verträge
weitergeführt: Ein ungültiges Range-Ende muss abgewiesen statt still gekürzt
werden; nach Bewegung auftretendes Homing muss der Texture-Guard abweisen, und
eine getrennte synthetische Datei testet anschließend die Feature-Übergabe.
Ein veralteter Sound-Worker-Quelltexttest meldet weiterhin einen Fehler statt
bei einem fehlenden Namen die gesamte Suite abzubrechen. Der spätere Voll-Lauf
hat nach 480 Sekunden noch nicht abgeschlossen und wurde beendet; es liegt
kein Gesamtergebnis vor. Der Testlauf löscht außerdem nicht mehr pauschal alle
`V*.gcode`-Dateien im Arbeitsverzeichnis, weil deren Eigentümer nicht feststeht.
Die historischen Recovery-/Autoselect-Tests bleiben unverändert und rot;
ihre alten Vertragsannahmen dürfen nicht einfach ohne gleichwertige
Sicherheitsprüfung entfernt werden.
