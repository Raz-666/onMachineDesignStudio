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
