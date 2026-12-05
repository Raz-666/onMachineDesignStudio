# 26.90: Direct-/Bowden-Preset hinter derselben SD-Sperre

## Begrenzter Vertrag

SET_EXTRUDER_DRIVE umging bisher die geschuetzten Retract-Setter: es speicherte
vor nativer Annahme, konnte waehrend SD-Kalibrierungen Retract/Preferences/Z-Hop
veraendern und meldete auch ohne Firmwaremodul Erfolg. .89-Fixture SHA-fixiert;
Gegenproben zeigen Latch-Bypass und gespeichertes Profil trotz nativer Ausnahme.

Gleicher frueher Guard wie .86-.89: aktive sechs SD-Familien, abort_pending,
cleanup_pending und natives versioniertes printing-Dateifenster vor BEGIN.
Nur RESPOND/M117, vor Parametern oder benoetigtem Kontext. Direkte SD-
Pause/Weiter/Abbruch bleiben bedienbar. Reservierte Dateinamen sind kein Siegel.

Genau TYPE=DIRECT|BOWDEN, Gross-/Kleinschreibung erlaubt, keine weiteren
Parameter. Vor jeder Aenderung vorhandenes firmware_retraction und aktuelles
natives Extra pruefen: endlich >=0 und endliche Summe mit neuer Laenge. Die
anderen drei Werte werden vollstaendig durch bestehende Presetkonstanten
ersetzt: DIRECT .6 mm / 40 mm/s / 40 mm/s; BOWDEN 4.5 / 30 / 30. Keine
neuen Geometrien, Empfehlungen, Minima/Maxima oder tolerierten Ersatzwerte.

Nur diese drei Schluessel nativ senden; aktuelles Extra erhalten, gespeichertes
Extra nicht lesen oder ersetzen. Erst native Annahme, dann vier ret_*-RAM-
Spiegel, anschliessend bestehende sieben Praeferenzschreibvorgaenge mit _PACE;
DIRECT schaltet zh_on wie bisher aus, BOWDEN laesst es unberuehrt. zh_height,
File-/Live-Spiegel und ignore_overrides bleiben unveraendert. Kein aktives
Extra-Override erfunden. Ohne Modul/gueltiges Extra KEINE Speicherung und
keine falsche native Erfolgsmeldung; das ist bewusst strenger als .89.

Expliziter Profilbefehl behaelt seine normale idle/printing/paused- und
Ignore-Policy: kein globaler AS_SLICED-/LIVE-/PRINT_START-Prioritaetsfix.
Keine Aenderung an SET_OVERRIDE_VALUE oder Startreihenfolge. Erfolgreiche
explizite Profilanwendung setzt nativen is_retracted wie der Originalhandler
zurueck; anders als _APPLY_OV_RETRACT ist das kein all-off-No-op.

## Kein geraete-/dateiuebergreifender Rollback

Native Ausnahme vor Wirkung: kein RAM/Save/Erfolg. Ausnahme nach nativer
Wirkung: Firmware kann neu sein, RAM/Praeferenzen bleiben alt. Speicherfehler
nach nativer Annahme/RAM: neue Firmware und Spiegel, ggf. teilweise gespeicherte
Praeferenzen; kein Erfolgstext, KEIN Rueckrollen behauptet. Explizite Probe am
dritten Save haelt diesen Unterschied fest. _PACE bleibt echte Macro-Logik,
G4-Transport im Offline-Rig ist nur ein Device-Double.

## Platz ohne Datenverlust

Nach .89 blieben 9861 Bytes Reviewreserve. Ausschliesslich die generierte
web/menu_structure.json und derselbe eingebettete JSON-Wert werden jetzt ohne
JSON-Whitespace ausgegeben. Vollstaendiger Dokumentvergleich mit altem
Exporter: jede geordnete Struktur, Templates, Actions, Ranges, Counts, Hash,
live_objects unveraendert. menus/lcd_menues.cfg und alle sechs SD-Produzenten
bytegleich. Rueckwaertiges Lesen alter Exporte unveraendert; altes Placeholder-
null und Re-Embedding getestet. Kein Filter-/Limittrick, kein Archiv/Beleg
entfernt oder ersetzt. 128 MiB / 10000 Review-Eintraege bleiben fest.

## Proben und Grenzen

15 native/SD-Methoden plus drei Exportmethoden: beide Presets und LCD-Toggle
in beide Richtungen; drei Normalmodi / beide Ignore-Zustaende; Original-
SET_RETRACTION/G10/G11 mit E/Feed/State-Restore; fehlendes Modul, ungueltiges
Extra/Parameter, native Vor-/Nachwirkung und Save-Fehler. Sechs echte gepinnte
SD-Reader jeweils paused/running, initiale Heizgates, erstes natives Reactor-
Yield vor BEGIN, Cancel-/Cleanupfehler mit Retry, isolierte Latches mit
fehlendem Kontext und falschen Parametern. Originalhandler-Pin/SHA wie .89,
keine ersetzte Retract-Implementierung. Status/Config/Geraete sind Doubles,
keine installierte Firmware oder physische Extrusionsmenge behauptet.

Historische .69-.89 ZIPs/Belege bleiben unveraendert. 28 PDF-Neubauten und
Versionsstempel, alte 23 Goldens vor und nach absichtlichem Stamp-Refreeze,
volle lokale Workflowbloecke, zwei Umgebungen, exakte Quell-CI und zwei
vollstaendige Produkt-ZIPs werden vor Abschluss separat belegt.
MASTER/A38/C39/Botanicals/32607/93061 bleiben offen, nur bestehende .3-mm-Duese
und 53451-Sondernahtzugabe. Keine physische Druck-/Passungs-/Montagefreigabe.
