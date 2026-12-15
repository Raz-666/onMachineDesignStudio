# Testkandidat R2-2026-12-12.14

Dieser Stand ist ein installierbares **Test-Update** mit dem integrierten
Arbeitsstand, einschließlich der bestätigten Queues für Geometrie, Dichtungen, Kabelbinder, Winkel, Formrohlinge, Bilderrahmen, Klemmbausteine, Figuren und G-Code-Brick-Kits sowie der dauerhaft quittierten StringArt-Queue und der einmaligen Aktualisierung der Generated-Liste im gehaltenen Druckdialog sowie der verbesserten Erkennung blasser Motive für Plotter und Stempel. Das Projekt ist noch in Arbeit: insbesondere sind Plotter-,
Bildgenerator- und Pre-Print-Wege nicht an diesem Drucker erprobt; die
Geschenkverpackungen sind als neue experimentelle Faltentwürfe integriert;
Laschen, Verschlüsse, Griffe und Faltbarkeit sind praktisch noch nicht erprobt. Auch die neuen Rahmen, Klemmbausteine, Figuren und G-Code-Brick-Kits sowie die Queue-Wege sind nur offline getestet; Klemmkraft und Passungen erfordern praktische Versuche. Bett und Düse werden beim Start des Workers aus der Konfiguration gelesen. Ältere Handbuchabschnitte
können die neuesten Änderungen noch nicht vollständig beschreiben.

**Bricks:** Der normale Bausteingenerator und der Online-Katalog sind enthalten. Im Online-Katalog erzeugt „Praxis-GCode“ mit dem installierten Cura-Slicer Platten mit Stützen; „Streng-GCode“ bleibt als Alternative verfügbar. Praxis unterstützt PLA, PETG, ABS, ASA und TPU; Dekore werden in der Körperfarbe ausgegeben und feine Details können je nach Düse entfallen. Der Setup-Schritt unten installiert Node.js falls nötig, lädt den gepinnten Slicer und zusätzliche Quelldateien; Internet und gegebenenfalls sudo sind dafür nötig. Für Katalogquellen und Minifig-ZIP gelten weiterhin die jeweiligen Zugangsdaten, Verfügbarkeit und Lizenzen. Katalogaktionen verwenden noch den bisherigen Nonce-Transport und sind nicht wie die neu umgestellten Generatoren neustartfest; entfernte Kataloggeometrie ist bei Annahme nicht vollständig lokal eingefroren. Praxis- und Minifig-Aufträge werden nach der Planung in einzelne dauerhafte Plattenjobs mit je eigener Geometriekopie zerlegt; fertige Platten bleiben bei späterem Fehler erhalten. Die Liste zeigt bis zu acht wartende Jobs, der Zähler alle. Außerdem sind Cake-Hälften sowie BY_LAYER-Platten der eingebauten Bricks und Figuren einzeln in der Queue. Mehrteilige Rahmen und G-Code-Brick-Kits erhalten nach ihrer Planung ebenfalls einzelne Plattenjobs. Andere mehrteilige Generatoren sind noch nicht allgemein aufgeteilt. Große Praxisaufträge benötigen ausreichend freien RAM und können sonst warten. Brim und Stützen entfernen, Maße und Passung selbst prüfen.

**Labels:** Neue Label-Aufträge werden unabhängig gespeichert; mehrere Platten und ein separater Stempelgriff werden als Gruppe veröffentlicht. Die Umsetzung ist offline geprüft.

**Dateibezug:** Neue bestätigte dateibasierte Generator-/Modifier-Queue-Aufträge erhalten eine private Kopie ihrer
Quelldatei (und bei Bedarf Map/Preset), bevor SAVED gemeldet wird. Eine spätere
Auswahl oder Änderung des Originals ändert den Auftrag nicht. Das benötigt
freien Speicherplatz; beim Kopieren gleichzeitig veränderte Dateien werden
nicht bestätigt. Bei Wiederholung nach einer unvollständigen Annahme wird eine vorhandene Kopie vor Verwendung auf gleichen Inhalt geprüft. Bereits vor diesem Update angenommene Altaufträge behalten die
frühere Revisionsprüfung. Toolchain-Zwischenschritte bleiben unsichtbar; nur
fertige Ausgaben erscheinen im SD-Menü.

Die Ausgabe ersetzt weder automatisch den ausgewählten Druck noch startet sie
einen Druck: erzeugte Dateien ausdrücklich im SD-Menü auswählen. Beim Testen
Dateivorschau, Maße, Material, Temperaturen, Verfahrwege und erste Schicht
beobachten; der früher gemeldete MCU-Abbruch ist noch nicht ursächlich geklärt.

## Update im Wartungsfenster

Vorher Konfiguration, G-Code und das bisherige Paket sichern. Druck und Heizer
beenden und alle Writer einschließlich Klipper und `r2-postproc` stoppen. Die
Datei `klipper-e3-r2d2-UPDATE-R2-2026-12-12.14.zip` und ihre `.sha256`-Datei
in `~/printer_data/config/` hochladen und den Prüfsummenwert mit dem separat
übermittelten SHA-256 vergleichen. Für eine bestehende normale Paketinstallation:

```sh
cd ~/printer_data/config
sha256sum -c klipper-e3-r2d2-UPDATE-R2-2026-12-12.14.zip.sha256
HASH=$(cut -d " " -f 1 klipper-e3-r2d2-UPDATE-R2-2026-12-12.14.zip.sha256)
sudo systemctl stop r2-postproc klipper
unzip -p klipper-e3-r2d2-UPDATE-R2-2026-12-12.14.zip klipper-e3-r2d2/tools/r2_safe_update.py > /tmp/r2-safe-update.py
python3 /tmp/r2-safe-update.py klipper-e3-r2d2-UPDATE-R2-2026-12-12.14.zip --sha256 "$HASH" --version R2-2026-12-12.14 --package-dir "$HOME/printer_data/config/klipper-e3-r2d2" --confirm-printer-and-writers-stopped
python3 "$HOME/printer_data/config/klipper-e3-r2d2/tools/r2_install_sd_guard.py"
bash "$HOME/printer_data/config/klipper-e3-r2d2/tools/setup_practical.sh"
sudo systemctl start klipper r2-postproc
```

Die Schritte einzeln ausführen: Prüfsumme erst mit dem separat übermittelten
Wert vergleichen. Nur bei erfolgreichem Update **und**
erfolgreichem Installieren beider Klipper-Erweiterungen die Dienste wieder
starten. Der Updater gibt den Pfad des gesicherten vorherigen Pakets aus;
dieses Verzeichnis behalten. Der Updater verweigert Git-Checkouts, Paketbäume
mit Symlinks und abweichende Paketpfade, statt sie umzuschreiben. In diesem
Fall nicht mit Gewalt überschreiben. Ein Hash prüft Identität der Bytes,
beweist aber für sich allein nicht deren Herkunft.

Offline geprüft wurden u. a. Queue-Neustart, Bildrevisionen, Plotter, Auswahl
und Update-Transaktion. Das ersetzt nicht den Test des konkreten Druckers.
