# 26.87: separaten Live-Retraction-Setter ehrlich und vor Writes pruefen

## Fehler und begrenzter Vertrag

Der .86-Setter SET_LIVE_RETRACTION schrieb RAM vor nativer Annahme, wandelte
Text still in 0 um und uebergab immer alle vier Felder. Eine spaeter ungueltige
Geschwindigkeit konnte im echten nativen Handler bereits die neue Laenge
hinterlassen. Auch ein Aufruf OHNE Parameter setzte den nativen is_retracted-
Zustand zurueck. Fehlendes Modul wurde mit erfundenen Standardwerten ueberdeckt.
Die archivierte .86-Fixture bleibt mit SHA im Test fixiert; Gegenbeispiele
zeigen diese Fehler weiterhin. Der neue Abfragetest scheiterte vor dem Fix
an is_retracted=False (vorher True), nicht nur an einem Ausgabetext.

- Vier erlaubte Schluessel LENGTH/SPEED/UNRETRACT_SPEED/EXTRA; native Namen
  RETRACT_LENGTH/RETRACT_SPEED/UNRETRACT_SPEED/UNRETRACT_EXTRA_LENGTH.
  Nur gelieferte Felder werden an SET_RETRACTION_BASE uebergeben. Ausgelassene
  Werte stammen aus dem aktuellen nativen Status, nicht aus Praeferenzen/RAM.
- Gesamte Anfrage VOR erstem nativen oder RAM-Write validieren: keine fremden
  Schluessel, Text, NaN/Inf, negative Laenge/Extra, Geschwindigkeit kleiner 1
  oder ueberlaufende Laenge-plus-Extra-Summe. Native Minima aus gepinntem
  Originalhandler, keine erfundenen Softwaremaxima/Maschinenempfehlungen.
  Fehlender/unbrauchbarer benoetigter Status wird nicht ersetzt.
- Erst native Annahme, dann ret_len/ret_spd/ret_unret/ret_unretx, live_retract_on
  und bestehende drei RAM-Override-Spiegel; KEIN SAVE_VARIABLE. Native Ausnahme
  vor Annahme laesst RAM/Praeferenzen unveraendert, ohne Erfolgsmeldung.
  Ausnahme NACH nativer Wirkung kann neuen nativen Wert bei alten RAM-Spiegeln
  hinterlassen. Kein behaupteter Rollback/uebergreifende Transaktion; folgende
  Abfrage liest den wirklichen nativen Stand.
- Keine Parameter: nur Statusabfrage, ohne nativen Setter/RAM-Writes und ohne
  Reset des Retract-Zustands. Ohne firmware_retraction nur erklaerte Ablehnung.
- Guard vor Parametern und altem Kontext: _FLOW_SD.active, abort_pending,
  cleanup_pending sowie native printing-Startfenster der sechs reservierten
  versionierten Prefixe Flow/Flow-V, Smooth/Smooth-V, PA/PA-V, Retract/Retract-V,
  Temp/Temp-V, Iron/Iron-V. Nur Console/LCD-Sperrmeldung; kein Write/Move.
  Prefix ist Reservierung, kein kryptografischer Echtheitsbeleg. Normale Dateien
  wie Flow/user.gcode in idle/printing/paused bleiben editierbar.

## Ehrliche Prioritaetsgrenze

Die alte Zusage "LIVE wins ... every print start" war nicht implementiert:
live_retract_on wird deklariert/gesetzt/zurueckgesetzt, nicht als Sperre gelesen;
die RAM-ov_*-Spiegel werden nicht von _APPLY_OV_RETRACT konsumiert. Dieser Pfad
liest save_variables, PRINT_START ruft _LIVE_RESET auf. .87 setzt ausschliesslich
AKTUELLEN nativen Zustand plus RAM-Spiegel. Eine normale Datei, Profilanwendung
oder PRINT_START kann ihn danach aendern. Persistente Override-/Datei-/Profil-
Prioritaet und weitere Retracteinstiege bleiben eigene offene Arbeit, kein
stiller globaler Umbau oder Lock roher nativer/interner Befehle.

## Belege und Grenzen

`tools/test_release89_live_retraction.py`: 20 Methoden. Derselbe unveraenderte
GPLv3-Originalhandler fuer SET_RETRACTION/G10/G11 aus Klipper-Commit
`e6c3e65fd583f2759f60dbec20a559e45d08fbd3`, SHA256
`87d9ad3fe69bf5e563b5e1a68fad6d9346b4e128d3eb08b233347d757e4d4010`.
Provenienz/Referenz bereits in .86 erfasst. Dispatcher und VirtualSD-Reader
stammen aus gepinnten Originalen; Konfiguration, Status/Motor-/Speichertransport
sind Doubles. Native Parameter/Status und emittierte E-/Feed-Woerter mit
G-Code-State-Restore sind Offlinebelege, KEINE physische Extrusionsmenge,
installierte Firmwareversion oder Maschinenfreigabe.

Einzelfeld in idle/printing/paused, alle Felder/Reihenfolge, echte G10/G11-
Emissionen, ungueltige Eingaben/ein spaeter ungueltiges Feld/native Minima/
Summenueberlauf, fehlendes Modul/Status, Abfrage mit Retract=True, getrennte
Ausnahmen vor/nach nativer Wirkung. Alle vier ausgelieferten LCD-Gcode-
Templates werden unveraendert ausgefuehrt. Sechs reale SD-Reader: Pause,
laufende positive Extrusionsgrenze, beide initialen Heizgates, erste native
Reactorfreigabe vor BEGIN, Cancel-/Cleanupfehler und Retry; isolierte Latches
vor fehlendem Kontext/ungueltigen Parametern einschliesslich LCD-Sperrhinweis.
Normale Druckzustaende sind hier Status-Doubles, keine vollstaendige Abnahme
des normalen Dateiinterceptors oder gespeicherter Profilprioritaet.

Sechs Produzenten und Menuequellen bleiben bytegleich .86. Legacy-Engines nur
Versionsstempel; kein Geometrie-, Toleranz-, Heiz-, Schichtplan- oder
Ergebnisformelumbau. Historische Archive bleiben unveraendert. Wieder alter
Workspace zum Start: 71 Dateien mit Manifest/Tar/Patch und Git-Stash gesichert,
nur Fast-forward zum gepushten .86; Backup/Stash werden nicht angewendet.
Abschlussbelege unter verification-26.87, Paket aus unveraenderlichem Quellcommit.

MASTER/A38/C39 insgesamt und Botanicals bleiben offen, 32607/93061 blockiert.
Keine physische Druck-/Haftungs-/Passungs-/Montage-/Heiz-/Motor-/MCU-Freigabe.
Die .3-mm-Duese bleibt als bestehende Vorgabe erhalten, keine neue Zulassung.
Fuer reale Erprobung eigenes sicheres Drucker-Testfenster und installierte
Konfiguration pruefen; native API-Minima sind keine Druckempfehlungen.
