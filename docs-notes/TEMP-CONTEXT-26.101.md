# .101 – abgeschlossene Temp-SD-Ergebnisse nur im deklarierten Kontext

`TEMP_SD_RESULT BLOCK=<ganzer bester Block>` delegiert an einen getrennten
internen Guard. Nur BLOCK, kein FORCE/CAPTURE ueber den oeffentlichen Weg.
Frischer `_TEMP_SD_BEGIN` loescht alte Diskdaten und friert schema=1,
trusted/context/test zu start/step/blocks/lpb/job im RAM ein. CAPTURE nur
einmal am frischen aktiven Anfang (test_line=0); kein nachtraegliches
Umetikettieren eines Drucks. Erfolgs-SAVE erst nach bisherigem vollstaendigem
Layer-/Blocknachweis und erfolgreich zurueckgekehrtem bewegungslosem Cleanup.
Gespeichertes Ergebnis muss exakt dem RAM-Ergebnis entsprechen: Neustart,
alte/defekte/editierte Daten sind nur historisch und nicht uebernehmbar.

## Deklarierter Kontext und Grenzen

Bekanntes erklaertes Material; reale Config-Duese, Filament, rotation_distance,
optionales gear_ratio, min_extrude_temp/max_temp und Bett-max_temp. Fehlende
oder ungueltige Werte sind KEIN erfundener Default-/Hardwarebeleg. Eingebaute
Materialwerte fuer Temperaturen/Fan/PA/Smooth/Flow/Retract sowie vorhandene
Material-, Drive-, Bett-, Fan-, PA-/Smooth-, Flow-/Retract-Praeferenzen samt
Schaltern; Temp-Bett/Fan/Speed-Editorfelder. Typen/Endlichkeit werden geprueft.
Die beiden Hotend-Zielwuensche samt ON sind ausgewaehlte **Ausgaben**, bewusst
kein Selbst-Invalidierer; mehrere beste Bloecke bleiben nacheinander waehlbar.
Material-Hotend-Defaults/-Overrides bleiben dagegen Kontext. Sweepeditoren
START/STEP/BLOCKS und Abkuehlen rechnen den alten Lauf nicht neu.

Manuelle **wirksame** Aenderungen ueber FLOW_SD_FAN latschen fan_changed,
auch nach Rueckstellen. Die geplante rohe Producer-Fanumstellung nach L1
loest diesen manuellen Latch nicht aus. PA/Smooth/Flow werden an den
_TEMP_SD_VALUE-Blockgrenzen verglichen; Unterschiede latschen motion_changed.
Kein kontinuierliches Monitoring innerhalb eines Blocks, keine Erkennung
von manuell/raw geaendert-und-zurueckgestellten Werten zwischen Stichproben.
Test-Metadaten enthalten Start-Hotend/Bett/initialen Fan und erste Motion-
Signatur; kein Anspruch auf vollstaendige physische Temperatur-/Fan-Historie.
Der unveraenderte Producer/Job-Hash identifiziert den eingefrorenen Auftrag,
kein Sensor-, Firmware- oder physischer Herkunftsnachweis.

## Uebernahme und Fehler

Vor jeder Wirkung: active/abort/cleanup aus, mode idle/finished, weder nativer
Druck noch Pause noch VirtualSD-Worker. Kontext/RAM/Schema/trusted und Latches
gueltig; ganzer vorhandener Block 1..12, gueltiger ganzzahliger eingefrorener
Bereich mit nicht-null Schritt und aktuellen min_extrude/max_temp-Grenzen.
Rechnung ausschliesslich start+(BLOCK-1)*step; auf-/absteigender Sweep.
Dann bestehender SET_OVERRIDE_VALUE erst hotend_first, dann hotend_after.
Kein Heizen/M104/M109, keine Bewegung, kein M221, keine native Retract-
Aenderung und keine Freigabe der vier .96-LIVE-Pins. Keine eigene globale
Best-Meldung, wenn nur ein Setter oder eine Teil-SAVE-Sequenz erfolgreich war.
Bestehende einzelne Setter bestaetigen weiterhin ihre eigenen Writes.
Fehler vor/nach Wirkung und zwischen den beiden Settern koennen Teildaten
hinterlassen. Kein versprochener Rollback, keine atomare SAVE-Transaktion.

## Belege / bewusste Ausnahmen

SHA-fixierte originale .100-Makros zeigen im echten gepinnten Dispatch alte
Materialwechsel-Uebernahme. Neue Gegenproben: erfolgreicher Lauf/Neuauswahl,
aufsteigend, Hardware-/Thermallimit-/Material-/Profilwechsel, fehlender Kontext,
Fan/Block-Motion-Latches, geplantes L1-Fanverhalten, corrupt/restart/extra Params,
Druck-/Fehlersperren und Savefehler vor/nach erster Wirkung/zweitem Setter.
Alle16 LIVE-Pinmasken bleiben unveraendert; bisheriger Temp-SD-Test bleibt mit
vor BEGIN wirklich deklariertem Material/rotation_distance erhalten.
Der erste neue Testlauf hatte einen Fixture-Gatefehler: body() endet vor dem
zusaetzlichen ersten Block-Heizgate. Die Motion-Gegenprobe durchlaeuft jetzt
wie der bestehende SD-Test erst block_gate(1)/heat(), ohne Timeoutlockerung.

Historische .78/.79-Gzip-Prueflogs sind verlustfrei gegen die gehashte .87-
Basis rekonstruiert (inklusive originaler gzip-Container/Gitledger). Keine
Budgetanhebung, Logkuerzung, Archivloeschung oder Geometrieaenderung.
Iron, Gesamt-M01/Profilhierarchie und physische Druck-/Passungs-/Montageabnahmen
bleiben offen. Smooth/PA/Retract/Flow behalten ihre separaten Vertraege.
Botanicals/Orchid32607/93061 bleiben unveraendert; nur53451 hat Naht-Sonderzugabe.
