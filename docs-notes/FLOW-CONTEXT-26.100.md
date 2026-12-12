# .100 – Flow-Wandmessung ist kein SD-Sweep

## Abgegrenzter Vertrag

`FLOW_CAL [MEASURE=<mm>] [TARGET=<mm>] [BASE=<Prozent>]` ist ein manueller
Rechner. Er bestaetigt NICHT, wann/mit welchem Material oder Flow die Wand
wirklich gedruckt wurde. Eingabe nach Messen bewusst neu berechnen. Fuer
SD-Dateien mit z.B. FLOW=125 explizit `BASE=125` angeben: der Producer backt
Flow in E ein; aktuelles M221 oder gespeicherter Override beweisen das nicht.
Ohne BASE bleibt kompatibel die eingeschaltete gespeicherte Flow-Praeferenz
(sonst 100) die **deklarierte Rechenbasis**, keine gemessene Druckherkunft.
TARGET/MEASURE sind endlich 0.1..2mm, BASE/Ergebnis 50..150 Prozent.
Vorhandene LCD-Felder/Makroaufrufe bleiben, keine erfundene SD-Jobverknuepfung.

Rechnung: round(BASE * TARGET / MEASURE, 1); Uebernahme wie bisher auf ganze
Prozent. `flow_cal_meas`/`flow_cal_result` bleiben kompatible Zahlen;
`flow_cal_context` speichert schema=1/kind=manual_wall, Eingaben/Resultat und
Kontext. `FLOW_CAL.result` ist der RAM-Zeuge derselben **Berechnung**.
Vor den drei nichttransaktionalen Saves wird er geloescht, erst nach allen
Saves gesetzt. Fehler nach Wirkung koennen Teildaten hinterlassen; keine
Rollback-/Atomizitaetsbehauptung. Unvollstaendige Daten haben keinen Zeugen.

`FLOW_CAL_APPLY` ohne Parameter prueft vor jeder Wirkung: idle/finished,
kein nativer Druck/Paused/VirtualSD-Worker, kein active/abort/cleanup; gespeicherte
Struktur gleich RAM, richtige Art/Schema, skalare Ergebnis-/Messfelder gleich,
aktueller deklarierter Kontext gleich. Alte skalare Resultate/defekte Daten,
Neustart, veraenderte Messfelder oder Kontext: nur historisch, neu berechnen.
FLOW_CAL selbst respektiert dieselben Druck-/Fehlersperren und validiert
Parameter vor Save/Display. Direkte Hilfsaufrufe umgehen das nicht.

Kontext: erklaertes bekanntes Material; reale Config-Duese/Filament/
rotation_distance/optionales gear_ratio; eingebaute Materialwerte fuer
Temperaturen/Fan/PA/Smooth/Flow/Retract; vorhandene einschlaegige gespeicherte
Material-, Drive-, Temperatur-, Fan-, PA-/Smooth-, Flow-/Retract-Praeferenzen
mit Schaltern und Flow-Zielwert. Fehlender Material-/Hardwarekontext und
ungueltige Typen/NaN/Inf ergeben keine uebernehmbare Berechnung.
Abkuehlen und andere Sweepeditoren sind keine Neuberechnung. Aenderungen und
Rueckstellen zwischen zwei Aufrufen werden nicht historisch erkannt; keine
physische Erkennung/innerhalb-Druck-Messung/Materialidentitaetspruefung.

## Wirkung und Gegenproben

Nur Delegation an bestehenden `SET_OVERRIDE_VALUE NAME=flow`: gespeicherter
Wunsch und Spiegel, KEIN M221, KEIN Heizen, KEINE Bewegung, KEIN Reset von
Retract-LIVE-Pins. Kein eigener pauschaler Erfolgstext nach Setter. Die
Uebernahme aendert ihren eigenen Flow-Basiskontext; erneutes Uebernehmen kann
deshalb Neuberechnung erfordern. Fehler vor/nach Save sind nicht rollbackbar.
Admin-/BASE-Befehle und andere Writer sind kein geschuetzter Sicherheitsrand.

SHA-fixierte originale .99-Makros zeigen per echtem gepinntem Dispatch:
Materialwechsel uebernimmt alte Rechnung; aktiver SD-Zustand aendert den
Wunsch. Neue Tests pruefen positive Rechnung/explizites BASE, beide alten
Gegenbeispiele, Hardware/Material/Defaults/Prefs, defekte/neustartalte Daten,
Endlichkeitsgrenzen/Parameter, Savefehler vor/nach Wirkung, sechs echte
VirtualSD-Lebenszyklen und alle 16 .96-LIVE-Pinmasken. Geraete sind simuliert.

Temp/Iron, gesamte M01-Profil-/Parameterhierarchie, PID/Probe/Resonanz und
physische Druck-/Passungs-/Montageabnahme bleiben offen. Smooth/PA/Retract
behalten ihre separaten Vertraege. Originalbibliotheken/Orchid32607/93061
bleiben unveraendert gesperrt, nur53451 hat die besondere Nahtzugabe.
Historische ZIPs werden weder geloescht noch ersetzt; .100 ist Vollsoftware.
