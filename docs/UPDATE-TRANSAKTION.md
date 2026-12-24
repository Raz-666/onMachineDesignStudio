# Geprüfter Updateweg ab .107c

Für bereits installierte ältere Versionen ist `tools/r2_safe_update.py` ein
eigenständig herunterladbarer Bootstrap (nur Python 3). Er prüft zuerst eine
Kopie des ausdrücklich angegebenen ZIPs gegen den angegebenen SHA-256 und
startet erst dann die im ZIP enthaltene Transaktion. Ab .107c ist derselbe Weg
auch über `update.sh --safe` erreichbar. Der bisherige Aufruf ohne `--safe`
bleibt aus Kompatibilitätsgründen der alte Updater und erhält diese Prüfungen
**nicht**. Einen alten Updater kann das neue ZIP nicht rückwirkend absichern.

## Wartungsablauf

1. Druck beenden, Heizer ausschalten, Klipper und sämtliche Writer einschließlich
   Postprozessor stoppen. Ein unabhängiges Backup von Konfiguration, G-Code,
   Daten und Paket erstellen. Genügend freien Speicher für ZIP, Paketkopie und
   Backup bereitstellen. Der Helfer überprüft den Maschinenzustand nicht.
2. Das gewünschte ZIP und `r2_safe_update.py` aus vertrauenswürdiger Quelle
   herunterladen. Erwarteten SHA-256 unabhängig vergleichen. Ein Hash allein
   beweist keine Herkunft.
3. Im Wartungsfenster den Bootstrap mit echten Pfaden aufrufen:

```text
python3 r2_safe_update.py /PFAD/ZUM/UPDATE.zip \
  --sha256 UNABHAENGIG_GEPRUEFTER_SHA256 \
  --version R2-2026-11-30.107c \
  --package-dir /PFAD/ZUM/klipper-e3-r2d2 \
  --confirm-printer-and-writers-stopped
```

Ab installierter .107c alternativ `bash /PFAD/ZUM/klipper-e3-r2d2/update.sh
--safe` mit denselben Argumenten. Keine Platzhalter verwenden. Die ZIP-Kopie
wird auf Hash, Version, Pfade, Typen, Pflichtdateien und CRC geprüft, bevor ein
neues Paket vorbereitet wird. Unbekannte vorhandene reguläre Dateien bleiben
erhalten. Links, Spezialdateien und Git-Checkouts als Ziel werden verweigert.

4. Das ausgegebene Wiederherstellungsverzeichnis aufbewahren. Darin liegen das
   geprüfte ZIP und `previous-package`. Konfiguration und Maschinenzustand
   prüfen, bevor Dienste manuell wieder gestartet werden. Es findet weder ein
   automatischer Neustart noch ein Druck statt.

## Wichtige Grenzen

Die Sperre koordiniert nur diesen Helfer, nicht Klipper, andere Updater oder
sonstige Writer. Die beiden Verzeichnis-Renames sind **kein atomarer Austausch**:
bei Stromverlust oder misslungenem Rollback kann man `previous-package` manuell
zurücklegen müssen. Nicht blind neu starten. Der Bootstrap führt nach erfolgreichem
Hashvergleich Code aus dem ZIP aus; er ist keine Signaturprüfung. Die Prüfung ist
keine Sicherheitsgrenze gegen parallele Prozesse desselben Benutzers.

Offline in temporären Installationen getestet; keine Erprobung auf einem
Drucker, keine Aussage über dessen installierte Firmware oder Dienste.

## Nach Unterbrechung: Wiederherstellung vorbereiten

1. Drucker, Klipper und alle Writer weiterhin gestoppt lassen; nichts automatisch
   neu starten. Wenn möglich zuerst eine unabhängige Kopie des gesamten
   Paket-Elternverzeichnisses einschließlich versteckter `.r2-update-*`-Ordner
   anlegen. Auch eine teilweise Installation kann wichtige Daten enthalten.
2. Im Elternordner des installierten `klipper-e3-r2d2` nach den versteckten
   `.r2-update-*`-Verzeichnissen suchen. Es kann mehrere geben: Zeitpunkte und
   Inhalt vergleichen, nicht einfach das neueste ungeprüft auswählen. `candidate.zip`
   ist die Updatekopie, `new-package` das vorbereitete Paket und
   `previous-package` das vorherige Paket, sofern der jeweilige Schritt erreicht
   wurde. Nicht jedes Verzeichnis enthält alle drei.
3. Fehlt das eigentliche Paketverzeichnis und wurde das passende
   `previous-package` eindeutig identifiziert, kann dieses bei weiterhin
   gestoppten Writern an die ursprüngliche Stelle zurückgelegt werden. Vorher
   eine Kopie sichern. Existiert dort bereits ein Paket, dieses **nicht** durch
   Verschieben oder Kopieren überschreiben: Zustand und Versionen erst prüfen
   und beide Stände sichern. Bei Unklarheit fachkundige Hilfe hinzuziehen.
4. Auch nach Rücklegen des Pakets Konfiguration und integrationsabhängige
   Dateien außerhalb des Paketordners prüfen. Ein späterer Fehler bei der
   SD-Guard-Installation kann außerhalb des Paketordners Änderungen hinterlassen;
   die Paketkopie allein ist kein vollständiger System-Rollback.

Diese Hinweise ersetzen kein Backup und keine Prüfung der tatsächlichen
Installation. Insbesondere wird nach einem Stromverlust keine automatische
Wiederherstellung oder Integrität aller Daten garantiert.
