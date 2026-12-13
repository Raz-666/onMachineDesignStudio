# Drucker-Erprobung: Vorbereitung und Haltepunkte

Stand: Integrator-Arbeitsbaum, kein getestetes Lieferpaket. Dies ist ein
**Vorbereitungsplan, keine Installations-, Bewegungs- oder Druckfreigabe**.
Keine Befehle am Gerät wurden hierfür ausgeführt. Entscheidungen und
maschinenbezogene Daten bleiben beim Nutzer, nicht im öffentlichen Issue.

## 1. Vor jeder Änderung klären

- Einen abgeschlossenen Zeitpunkt ohne laufenden Druck, Generator oder andere
  Schreibvorgänge wählen. Die laufende Botanicals-Produktion weder unterbrechen
  noch ihre `releases/`-Ergebnisse verändern; ihren Zustand zuerst abstimmen.
- Tatsächlich installierte Paketversion und -pfad, Klipper-/Moonraker-Version,
  Hardwareprofil und eigene Konfiguration erfassen. Sie sind hier unbekannt.
  Kein Teilupdate und kein unbesehenes Überschreiben eines bestehenden Systems.
- Ein vollständiges, zum geplanten Stand passendes Paket erst nach Paket- und
  Upgradeprüfung bereitstellen; der lokale Arbeitsbaum ist kein Release. Die
  beiden Postprozessor-Einstiege benötigen denselben mitgelieferten Kern. Ein
  Kandidat braucht eine eindeutige Quell- und Paketidentität samt Hash; das
  historische .107-Paket enthält lokale Änderungen nicht automatisch.
- Vorher unabhängige, überprüfte Sicherungen des **gesamten** bestehenden
  Paketstands, der Konfiguration einschließlich lokaler Anpassungen und
  Variablen, relevanter Diensteinstellungen sowie benötigter Druckdateien und
  Daten an einem separaten Ort vorsehen. Wiederherstellungsweg, zuständige
  Person und benötigte Zeit klären und wenn möglich abseits des Druckers testen.
  Der Backuphelfer kopiert nur ausgewählte Dateien, nicht den vollständigen
  Paketbaum oder automatisch alle Variablen und G-Codes; er ersetzt diese
  Sicherungen nicht. Der Originalarchiv-Dienst sichert normale Watcher-/
  Fixpfade nicht automatisch.
- Keine Zugangsdaten, lokalen Pfade oder Gerätedaten öffentlich veröffentlichen.

## 2. Technische Haltepunkte vor einem Update

- Vollständige CI für den endgültigen Stand, Paketinhalt und ein Upgrade von der
  tatsächlich installierten Version sowie Rollback sind noch nachzuweisen.
  Der lokale Lauf von 92 CI-Hostvertragsskripten erfolgte **vor** danach
  gezielt nachgeprüften Archiv- und Startdialogänderungen; der Watcher-Sweep
  wurde aus Rücksicht auf die Produktion nicht wiederholt. Simulatoren und
  Gerätedoubles ersetzen keinen Test der installierten Firmware oder Maschine.
- Der derzeitige Updatehelfer entpackt über den bestehenden Paketbaum; ein
  Fehler kann einen teilweise ersetzten Stand hinterlassen. Seine Archivwahl,
  die begrenzte Backupfunktion und die nachfolgenden Neustarts sind keine
  atomare Installation mit automatischem Rollback. `--force`, `--unpacked`
  und `--git` sind keine schreibfreien Prüfungen. Den genauen Ablauf vor einer
  separaten Installationsentscheidung überprüfen. Auch `setup.sh --check` ist
  nicht garantiert schreibfrei (u. a. möglicher Python-Bytecodecache).
- Die separate Host-Vorprüfung `tools/r2_release_preflight.py` prüft ein
  ausdrücklich benanntes ZIP mit vorgegebenem Hash und Versionsmarkern,
  führt aber **kein Update** aus und ist nicht in `update.sh` eingebunden.
  Sie ersetzt weder vollständige Lieferlisten-/Herkunftsprüfung noch Backup,
  Produktionsreservation, sicheren Bootstrap oder Rollback. Ein Lesezugriff
  kann Dateisystem-atime oder Überwachungsprotokolle verändern.
- Der Startdialog besitzt noch Fehlerpfade, die ohne aktiven Waiter im
  Wartemodus bleiben oder nach Homingfehlern den Homingzustand hinterlassen
  können. Neue Vorheizung in den geprüften Dialogpfaden folgt erst nach dem
  initialen Intercept; bestehende Heizziele werden nicht automatisch
  zurückgesetzt und spätere Heizfehler sind nicht bereinigt. In einem Offline-
  Modell mit gepinntem SD-Reader und manuell gesteuertem Pause-Yield blieb nach
  Homingfehler und zweimaligem Cancel der Reader offen, obwohl der eigene
  Modus idle anzeigte. Abbruch und Timer sind nicht für jede Störung
  garantiert. Diese Punkte vor einer Geräte-
  testentscheidung gesondert bewerten und einen sicheren manuellen Stopp am
  konkreten Gerät klären.
- Der File-Fix-Prüffilter ist keine exklusive Sperre gegen Druckstart, Bewegung
  oder fremde Writer. Fixes nicht parallel zu Druck, Bewegung, Dateibearbeitung
  oder anderen Writern verwenden; ein vollständiger Fence-Vertrag fehlt. Drei
  Preview-Aufrufe nach Fixes und die Auswahl-/ACK-Identität sind offen.
- Originalarchiv und Root-Links haben dokumentierte Konkurrenz-/Crashgrenzen;
  sie sind kein Ersatz für ein externes Backup. Einzelheiten und weitere offene
  Anforderungen stehen in [AKTUELLE-AUFGABEN.md](AKTUELLE-AUFGABEN.md).

## 3. Spätere, getrennt zu entscheidende Stufen

Jede Stufe benötigt eine eigene ausdrückliche Entscheidung des Nutzers; kein
Übergang zur nächsten Stufe allein wegen grüner Offline-Tests. Die konkreten
Aktionen müssen anhand der tatsächlichen Konfiguration zuvor festgelegt werden.

1. **Bestandsaufnahme ohne Änderungen:** Versionen, Zustand, Sicherungen und
   Abschaltmöglichkeit prüfen. Keine Installation und keine Testbefehle, die
   Dienste, Dateien, Heizung oder Bewegung beeinflussen.
2. **Installation/Update:** erst nach abgeschlossener Paket-/Upgradeprüfung,
   gesichertem Rollback und gesondertem Go. Der vorhandene Updatehelfer kann
   Dateien überschreiben und Dienste neu starten; er ist keine Leseprüfung.
3. **Kalte Prüfung ohne Bewegung:** nur nach Bewertung der tatsächlich
   ausgelösten Aktionen. Dienste, Fehlermeldungen und Dateiansichten prüfen,
   ohne Start-, Homing-, Bewegungs-, Heiz- oder Fixbefehle auszulösen. Eine
   bloße Menübezeichnung beweist nicht, dass eine Aktion bewegungslos ist.
4. **Heizung und Bewegung:** separat entscheiden; Freiraum, Aufsicht,
   Maschinenlimits, Abschaltweg und erwartete Reaktion vorab festlegen.
   Kein unbeaufsichtigter Betrieb und kein automatischer Übergang zum Druck.
5. **Kleiner kontrollierter Probedruck:** erst nach separater Freigabe und
   erfolgreicher Prüfung der vorherigen Stufen; beobachteter sicherer Abbruch,
   klare Verantwortlichkeit und geeignete Vorlage sind vorauszusetzen.

Bei unerwarteter Bewegung/Heizung, falscher Version oder Konfiguration,
fehlendem Backup, unerklärter Fehlermeldung, unerreichbarem Abbruch oder
abweichendem Zustand: **Stufe nicht fortsetzen**, nach dem für die konkrete
Maschine bekannten sicheren Verfahren stoppen und Ursache klären. Keine
automatische Wiederaufnahme oder pauschale Fern-Diagnose behaupten.
