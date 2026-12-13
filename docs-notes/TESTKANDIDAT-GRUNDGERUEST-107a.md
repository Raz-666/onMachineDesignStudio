# Grundgerüst-Testkandidat .107a

**Vorläufiger Kandidat zur Offline- und Paketprüfung – kein freigegebenes
Drucker-Update.** Diese Kennzeichnung ist wichtig: `.107a` enthält Änderungen
gegenüber dem historischen `.107`, ist aber weder auf dem Drucker noch mit der
installierten Klipper-/Moonraker-Version oder einem echten Upgrade geprüft.
Der Name und die Versionsstempel unterscheiden den Kandidaten vom alten
Paket; sie garantieren keine Kompatibilität mit einer unbekannten Installation.

## Ziel für die priorisierte Erprobung

Druckgrundgerüst einschließlich Dateiauswahl/Startdialog, Feature-Tracking,
Pre-Print-Werkzeugen und Live-Tuning. Das Paket ist ein vollständiger
Softwarestand und enthält weiterhin andere vorhandene Komponenten; deren
Druck-/Feldtauglichkeit, Bricks-Generator, Botanicals-Produktion und
physische Passung sind **kein** Abnahmekriterium dieses Kandidaten und werden
damit nicht für fertig erklärt. Keine Teilinstallation einzelner Dateien.

## Was offline geprüft wurde – und was nicht

Auf dem `.107a`-Quellstand bestanden gezielte Tests zu Pre-Print-Toolchain,
Override-/Livepfaden und Startdialog, die Golden-Fixtures für beide Einstiege
(je sechs Fälle) sowie das Makro-/LCD-Rendering (2085/2085). Die Feature-
Erkennung bestand auf diesem Stand die Tag-Ladder (36/36), Audit (25/25) und
zwei Vokabular-/Infillprüfungen (je 46/46); der Web-UI-Quellcheck bestand
27/27. Dabei werden unter anderem echte Makrotexte bzw. gepinnte Parser und
SD-Referenzen mit Reactor-/Gerätedoubles verwendet. Eine erfolgreiche Offline-Batterie ist kein Beweis für den realen
Reactor, die installierte Firmware, Achsbewegungen, Temperaturen oder alle
G-Code-/Slicerdateien. Den jeweiligen Stand und spätere Nachläufe siehe
[AKTUELLE-AUFGABEN.md](AKTUELLE-AUFGABEN.md). Insbesondere Tests, die offene
Fehler *charakterisieren*, sind keine bestandene Fehlerbehebung.

## Vor einem Druckertest zwingend offen

- Der Startdialog kann bei Lade-/Homingfehlern in unvollständig bereinigtem
  Zustand bleiben. Im Offline-Modell blieb nach Homingfehler und zweimaligem
  Cancel ein SD-Reader offen, obwohl der eigene Modus idle zeigte. Keine
  automatische Wiederaufnahme, kein blinder Reset und kein weiterer Start aus
  einem unklaren Zustand. Die partielle Vorheizänderung behebt das nicht.
- Das bestehende Update-Skript überschreibt Dateien im laufenden Paketbaum,
  bietet keinen atomaren Rückweg und kann Dienste und Prozesse beeinflussen.
  Der separat entwickelte ZIP-Vorprüfer ist nicht in den alten installierten
  Updater eingebunden. Kandidat und Hash allein sind kein sicheres Update.
- Installierte Version, konkrete Config/Hardware und verfügbare unabhängige
  Sicherung/Rollback sind unbekannt. Vor jeglicher Installation müssen diese
  und der konkrete Upgrade-/Rückweg geprüft werden. Laufende Produktion und
  andere Prozesse nicht unterbrechen; kein pauschales `pkill` oder Watcher-
  Takeover als Diagnose. Fremde Dateien und Variablen erhalten.
- Die bestehende MCU-Auto-Recovery kann bei bestimmten Shutdownklassen einen
  Firmware-/Dienstneustart und schließlich einen Pi-Reboot auslösen. Bei
  fehlender oder unlesbarer Einstellung fällt sie derzeit auf **an** zurück.
  Diese vorhandene, vom Nutzer früher gewünschte Funktion wurde nicht still
  umgestellt; ihre Einstellung und das Fehler-/Stopverfahren sind vor einer
  aktiven Erprobung ausdrücklich zu klären.
- File-Fix/Preview-Identität und Dateireservation sind nicht vollständig
  abgesichert. In-place-Fixes nicht als Teil des ersten Gerätetests einplanen.

[Erprobungsvorbereitung und Stopkriterien](DRUCKER-ERPROBUNG-VORBEREITUNG.md)
enthält die getrennten Entscheidungen für Installation, passive Beobachtung,
Heizen/Bewegen und ggf. einen beaufsichtigten kleinen Probedruck. Ein
Software-Cancel ist kein garantierter physischer Not-Halt. Keine Geräte- oder
Hardwareaktion wurde hier ausgeführt oder freigegeben.
