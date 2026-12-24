# Micro Peace Lily – neuer vollständiger .71-Druckauftrag

**Datei:** `micro-peace-lily-6614217-1-26.71-nozzle-0.3mm.zip`.
Vollständiges Originalinventar6614217-1:16 Positionen /46 Exemplare /15
G-Code-Dateien, keine ausgelassene Position und kein Ersatzteil.

## Vor dem Druck

**Physisch montierte und eingerichtete0,3-mm-Düse erforderlich.** Nicht mit
unverändertem0,4-mm-Profil starten. PLA,1,75-mm-Filament, Referenzbett220×220mm,
Z-Grenze250mm, angeforderte0,2-mm-Schicht,120mm/s und1500mm/s² als gesetzte
Obergrenzen (erste Schichten und Funktionen langsamer). Tatsächliche Werte
und effektive Schichten stehen im Manifest; eigene Geräte-/Firmware-/Start-
Endsequenz-/Temperatur-/Filamentgrenzen vorab prüfen. Kein Autostart und
keine automatische Installation. Jede Datei separat in der im Druckplan
angegebenen Filamentfarbe drucken. Original-Bauanleitung für die Montage.

## Tatsächlicher neuer Nachweis

Frischer regulärer Komplettauftrag mit Geometrie-Fix e0e4b59 und .71-Stempeln.
Alle finalen tatsächlichen Dateien nach Chargenzusammenführung erneut gelesen,
Originalquellhashes, IDs/Farben/Mengen und G-Code-SHAs geprüft. Separater Audit:
**46 Objekte /151.921 ganze Bauteilmittellinien /0 außerhalb**, ohne
Abstandstoleranz.256.794 Stütz- und28.669 Brimsegmente getrennt erfasst.
Keine physische Druck-/Passungs-/Stützenentfernungs-/Montageabnahme!
Mittellinienprüfung ist kein Nachweis des gesamten extrudierten Volumens.

Der neue Auftrag ist **nicht bytegleich zum alten .69-Paket**. Alle15 Dateien
haben den neuen Release-Header; bei6 gibt es darüber hinaus Änderungen.
Auch die Anzahl der Bauteilmittellinien ist neu. Die ursprüngliche Annahme
unveränderter Hashes wurde im Vergleich verworfen, nicht als PASS umgedeutet.
Der vorherige vollständige .69-Druckauftrag und seine Prüfsumme bleiben
unverändert erhalten. Keine Aussage zur Bytegleichheit eines main-UPDATEs.

Die neue ZIP enthält15 tatsächliche G-Codes, Manifest, unabhängigen Beleg,
Stückliste, Druckplan/Warnhinweise und interne SHA256-Liste. Alle20 Dateien
und alle G-Code-SHAs gegen den erneut geprüften Produktionsauftrag prüfen;
CRC und externer SHA256-Sidecar separat. Quell-Freeze und endgültige Archiv-
SHA im Druckplan/PR-Kommentar. Das Software-UPDATE enthält keine verschachtelten
ZIPs; das Druckpaket wird gesondert geliefert.

**Micro Orchid6569161-1 bleibt gesperrt:** frischer vollständiger Versuch15
Positionen /39 Exemplare, weiterhin32607 und93061. Kein Teil-G-Code aus
diesem gesperrten Gesamtauftrag. Keine Toleranzen angehoben oder Quellspuren
entfernt. Alle übrigen Botanicals-/System-/Kalibrierungs-/Hardwareaufgaben offen.

Belege `verification-26.71/`, einschließlich frischem Lily-Prüfbeleg und
Dateivergleich. Alle Ergebnisse beziehen sich auf Softwaregeometrie, nicht
auf ein bereits physisch gedrucktes und montiertes Set.
