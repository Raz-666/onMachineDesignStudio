# .102 – Iron-SD: absoluter Ergebnisbericht nur im deklarierten Kontext

`IRON_SD_RESULT CARD=<ganze Karte>` erlaubt ausschliesslich CARD und delegiert
an einen getrennten Guard. Keine automatische Uebernahme/Umrechnung in relative
Featurewerte. Gemeldet werden eingefrorener Flow in Prozent einer vollen Linie
und absolute Geschwindigkeit in mm/s. Slicerwerte getrennt beurteilen.

## Eingefrorene Herkunft und Auswahl

Frischer `_IRON_SD_BEGIN` loescht alte Diskdaten und ergaenzt cards/values/job
im RAM um schema=1, trusted/context/test. CAPTURE nur einmal am frischen
aktiven Anfang (test_line=0), nicht ueber den oeffentlichen Ergebnisaufruf.
Erfolgs-SAVE weiterhin erst nach vollstaendigem Karten-/Layernachweis und
erfolgreich zurueckgekehrtem bewegungslosem Cleanup. Diskergebnis muss exakt
dem RAM-Ergebnis entsprechen. Neustart, alte/defekte/editierte Daten oder
fehlender/veraenderter Kontext: historisch, neu messen. Das ist KEINE
kryptographische Authentifizierung gegen privilegierte Makro-/Datei-Edits.

Bekanntes deklariertes Material; reale Config fuer Duese, Filament,
rotation_distance, optionales gear_ratio, min_extrude_temp/max_temp,
Bett-max_temp und printer.max_velocity/max_accel. Fehlende/ungueltige Werte
sind kein erfundener Defaultbeleg. Eingebaute Materialwerte und vorhandene
Material-/Drive-/Temperatur-/Bett-/Fan-/PA-/Smooth-/Flow-/Retract-/Motion-
Praeferenzen samt Schaltern werden verglichen; iron_cal_temp/pa_cal_accel
sind Kontext. Einfrieren von Hotend/Bett/initial_fan im Test, erste gemessene
PA/Smooth/global-Flow-Werte an der Kartengrenze. Typ-/Endlichkeitspruefung;
Geschwindigkeit <= aktuelle (zugleich unveraenderte) Config-Maximalgeschwindigkeit.

FLOW_SD_FAN latscht jede manuelle wirksame Aenderung, auch nach Rueckstellen.
Unterschiedliche PA/Smooth/global-Flow-Werte an `_IRON_SD_VALUE`-Kartengrenzen
latschen motion_changed. Kein kontinuierlicher Monitor: direkte rohe/native
Befehle, vor erster Kartengrenze oder zwischen Grenzen geaendert und wieder
zurueckgestellte Werte sind nicht universell erkannt. Gear/config/material
sind deklariert, keine physische Sensorerkennung. Abkuehlen oder neue
Karteneditorwerte berechnen den alten Snapshot nicht neu.

Vor Bericht: kein active/abort/cleanup, mode idle/finished, kein nativer Druck,
keine Pause und kein VirtualSD-Worker. Ganze vorhandene Karte 1..6; die gesamte
Werteliste muss gueltige Paare enthalten (Flow 1..100, Speed >=1, innerhalb
Config-Maximalgeschwindigkeit). Erfolg fuehrt nur zu RESPOND/M117. Keine
Speicher-, Override-, Heiz-, Bewegungs- oder nativen Retract-Befehle. Alle16
.96-LIVE-Pinmasken unveraendert. Anzeigeausfall kann eine Teilanzeige erzeugen,
aber keinen partiellen Einstellungswrite. Keine Speichertransaktion behauptet.

## Nachweise und bewusste Grenzen

26 neue gepinnte Dispatchtests plus 24 bestehende Iron-/Guard-Tests; historische
SHA-fixierte originale .101-Makros melden nach Materialwechsel weiterhin die
alten Werte ohne Kontextwarnung. Neue Gegenprobe sperrt. Karten 1..6,
Hardware/Material/Praeferenzen, fehlende Config, Fan-/Motion-Latches, unbekannte
Provenienz, Neustart, defekte Daten, Druck-/Fehlersperren, Extra-Parameter,
unerlaubtes erneutes Capture und Anzeigeausfaelle werden geprueft.

Producer/Geometrie/LCD/Web-Auswahl bleiben unveraendert (nur Produktstamp).
Die bisherige Iron-Messstreifenstrategie wird NICHT zur vollflaechigen
Ironing-Karte erklaert. Kein physischer Buegel-/Oberflaechenqualitaetsnachweis.
Historische .76/.77-Logs sind verlustfrei inklusive originaler Gzipcontainer
rekonstruierbar; Reviewbudget/Filter unveraendert, keine historischen ZIPs
entfernt. Gesamt-M01/Profilhierarchie und reale Druck-/Passungs-/Montageabnahme
bleiben offen; Botanicals/Orchid32607/93061 unveraendert, nur53451 Sondernaht.
