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
  des Vorzeichens absoluter E-Koordinaten aus. Generator-Header verwenden die
  beobachteten Typen und grob streckengewichtete angeforderte Werte. Dies ist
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
