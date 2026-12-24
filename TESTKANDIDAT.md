# Testkandidat R2-2026-12-12.110

**Prüfstand, kein final freigegebenes Release:** Der Quellstand mit den
Funktionsänderungen wurde offline und in CI geprüft; der Versions-/Paketstand
wird separat geprüft. Das Update wurde nicht auf dem Ziel-Raspberry-Pi oder
Drucker installiert. Kein automatischer Druckstart. Aktualisieren nur nach
ausdrücklicher Entscheidung, im beaufsichtigten Wartungsfenster mit eigener
Sicherung und Rückfallmöglichkeit.

**Bekannte Grenzen:** Experimentelles Range-3D-COIN ist keine verifizierte
Spardose: verbundener Hohlraum, Münzdurchgang, Passung und Druckbarkeit sind
nicht nachgewiesen. Botanicals-Originalbestände sind teilweise unbekannt;
Stützen, Material, Passung und Montage sind nicht physisch abgenommen.
Pi-Audio, Systemdienste, reales Pause-/Filamentverhalten und Druckerablauf
benötigen eigene Tests. Im Bricks-Menü heißen zwei unterschiedliche Einträge
„Botanicals“; einer führt zum Generator, einer zu den Original-Quellsets.
Ältere Abschnitte unten beschreiben historische
Zwischenstände, nicht vollständig alle Neuerungen.

Dieser Stand ist ein installierbares **Test-Update** mit dem integrierten
Arbeitsstand, einschließlich der bestätigten Queues für Geometrie, Dichtungen, Kabelbinder, Winkel, Formrohlinge, Bilderrahmen, Klemmbausteine, Figuren und G-Code-Brick-Kits sowie der dauerhaft quittierten StringArt-Queue und der einmaligen Aktualisierung der Generated-Liste im gehaltenen Druckdialog sowie der verbesserten Erkennung blasser Motive für Plotter und Stempel. Das Projekt ist noch in Arbeit: insbesondere sind Plotter-,
Bildgenerator- und Pre-Print-Wege nicht an diesem Drucker erprobt; die
Geschenkverpackungen sind als neue experimentelle Faltentwürfe integriert;
Laschen, Verschlüsse, Griffe und Faltbarkeit sind praktisch noch nicht erprobt. Auch die neuen Rahmen, Klemmbausteine, Figuren und G-Code-Brick-Kits sowie die Queue-Wege sind nur offline getestet; Klemmkraft und Passungen erfordern praktische Versuche. Neue Queue-Aufträge übernehmen Bettgrenzen und Düse bereits bei der Annahme; Altaufträge ohne gespeicherte Werte verwenden den bisherigen Konfigurationsweg. Ältere Handbuchabschnitte
können die neuesten Änderungen noch nicht vollständig beschreiben.

**Neu in .22:** Bettgrenzen und Düse werden für neu angenommene
Generator- und Modifieraufträge bereits am Druckerdisplay eingefroren und bei
Planung, Plattenaufteilung sowie Ausführung wiederverwendet. Eine spätere
Änderung der Konfiguration verändert diese gespeicherten Jobs nicht.

**Neu in .21:** Fehlteile sind direkt am Display unter Bricks bzw.
Botanicals → Fehlteile anzeigen durchblätterbar. Das Display zeigt bis zu
256 Positionen, die vollständige Liste mit Gründen steht im Bericht. Kann die
Katalogzuordnung nicht abgerufen werden, wird eine tatsächlich vorhandene
LDraw-Datei mit gleicher Nummer verwendet und die nicht überprüfte Zuordnung
im Manifest gekennzeichnet. Der Praxis-Slicer berücksichtigt die gewählte
Stützart. Unter Bricks → Katalog → Jobs ist die freie RAM-Reserve für den
Praxis-Slicer einstellbar (Standard 256 MB, vorher 500 MB); bei Speicherfehlern
höher einstellen. Die Einstellung wird für jeden neu angenommenen Plattenjob
übernommen. Der Slicer läuft nur im Leerlauf.

**Bricks und Botanicals – Teilaufträge:** Verfügbare Teile werden vorbereitet,
fehlende Positionen mit Mengen und Gründen in Manifest und README aufgeführt.
Auch wenn keine Position verfügbar ist, bleibt ein Fehlteilebericht erhalten.
Am Display zeigt das Botanicals-Menü „Teile erzeugen“ den neuen Teileauftrag;
„Teilebericht“ und „R2 Eigenentwurf“ bleiben separat. Der Botanicals-Katalog
ist ein Entwurf und keine bestätigte Original-Setliste. Die Farbnamen werden
auf Katalog-Farbnummern abgebildet. Die Druckeranzeige nennt die Anzahl
fehlender Positionen, weitere Details stehen im Ergebnisordner.

**Hinweis zu .16:** Die Minifig-Aufnahme konnte in der normalen Klipper-
Symlink-Installation an fehlendem Modulpfad scheitern. .17 behebt dies;
eine zuvor nicht bestätigte Aufnahme bitte erneut auslösen.

**Bricks und Plattenqueue:** Praxis-GCode und Minifig verwenden den
installierten Cura-Slicer, Streng-GCode die direkte Originalgeometrie. Beide
Wege speichern zunächst eine neustartfeste Vorbereitung mit Teileliste und
Druckeinstellungen. Der lokale Minifig-Import wird bereits dabei als prüfsummengebundene
Kopie übernommen. Die Vorbereitung bestätigt noch keine entfernte Quelle: Erst nach
Abruf und Planung sind die einzelnen Plattenjobs mit eigener STL- bzw.
kopierter Originalquellen angenommen. Streng-GCode plant bei ausreichender
Queuekapazität pro Exemplar einen unabhängigen Plattenjob; dieser berechnet
und veröffentlicht seine Platte selbst. Sehr große Listen verwenden bei nicht
ausreichender Queuekapazität den bisherigen gestaffelten Gesamtplan. Eine laufende Vorbereitung wird nach Neustart zur
Prüfung markiert und nicht automatisch wiederholt. Suche und Modell-Exporte
verwenden weiterhin den älteren Katalogtransport. Für entfernte Quellen und
Minifig gelten Zugang, Verfügbarkeit und Lizenzen; für Praxis gelten außerdem
Setup, Material-, RAM-, Stütz- und Passungshinweise wie im Handbuch.

Auch Cake-Hälften, BY_LAYER-Bricks/Figuren, Rahmen, G-Code-Brick-Kits,
Labels/Stempelgriffe, Gussformen und Schablonen/Collage werden nach Planung
in separat abbrechbare Plattenjobs aufgeteilt. Fertige Ausgaben bleiben bei
späterem Fehler erhalten. Verzweigte Toolchains erzeugen nach dem gemeinsamen
Vorlauf einzelne Fortsetzungsjobs; Cake/Mold BOTH ohne Sektoren werden dabei
erst in den jeweiligen Zweigjobs erzeugt. Weitere nicht genannte
Mehrfachausgaben können ein gemeinsamer Job bleiben. Die Queue zeigt bis zu acht Einträge namentlich,
der Zähler erfasst alle. Die Umsetzung ist offline geprüft.

**Blocks und Live-Retract:** Blocks bietet am Display wieder die Auswahl
zwischen Druck-G-Code und STL-Modell. Im Live-Retract-Menü lassen sich die
einzelnen LIVE-Prioritäten und alle gemeinsam wieder freigeben.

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
Datei `klipper-e3-r2d2-UPDATE-R2-2026-12-12.110.zip` und ihre `.sha256`-Datei
in `~/printer_data/config/` hochladen und den Prüfsummenwert mit dem separat
übermittelten SHA-256 vergleichen. Für eine bestehende normale Paketinstallation:

```sh
cd ~/printer_data/config
sha256sum -c klipper-e3-r2d2-UPDATE-R2-2026-12-12.110.zip.sha256
HASH=$(cut -d " " -f 1 klipper-e3-r2d2-UPDATE-R2-2026-12-12.110.zip.sha256)
sudo systemctl stop r2-postproc klipper
unzip -p klipper-e3-r2d2-UPDATE-R2-2026-12-12.110.zip klipper-e3-r2d2/tools/r2_safe_update.py > /tmp/r2-safe-update.py
python3 /tmp/r2-safe-update.py klipper-e3-r2d2-UPDATE-R2-2026-12-12.110.zip --sha256 "$HASH" --version R2-2026-12-12.110 --package-dir "$HOME/printer_data/config/klipper-e3-r2d2" --confirm-printer-and-writers-stopped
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
