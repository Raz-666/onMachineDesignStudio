# 26.83: bewegungsloser LCD-Riemenrechner aus echten Frequenzeingaben

## Umfang C39-08

Maintenance > Riemen / Diagnose > Spannung aus Hz fuehrt jetzt von
Hersteller-/Riemendaten ueber drei selbst gemessene Grundfrequenzen zu einer
klar als Naeherung gekennzeichneten Zugkraft. Keine neue Luftbewegung, kein
Sensorersatz, keine automatische Spannungskorrektur. Das alte CALIBRATE_BELT
bleibt bytegleich im geparsten Gcode-Body: dessen Rechteck ist weiterhin nur
Bewegungs-/Schlupfdiagnose, dessen X/Y-Verhaeltnisse werden nicht angewendet.
Die beiden Werkzeuge sind absichtlich getrennt.

## Bedienung ohne Weboberflaeche

1. Anleitung im neuen Untermenue lesen. Physisch nur am gestoppten,
   abgekuelten Geraet und nach Herstelleranleitung messen/verstellen. Der
   Rechner selbst setzt weder Motoren noch Heizer noch die Stromversorgung.
2. **Frei mm:** Laenge des geraden frei schwingenden Riemenabschnitts zwischen
   Kontaktpunkten, in **mm**. Nicht Riemenumfang oder Verfahrweg! Vom Hersteller
   vorgeschriebene Achsposition und Randbedingungen einhalten. Fuer jede Achse
   beziehungsweise andere freie Laenge neue Eingaben/Messreihe.
3. **Masse g/m:** lineare Masse genau dieses Riemens inklusive seiner Breite,
   aus belastbarer Spezifikation oder unabhaengiger Massen-/Laengenmessung.
   Keine ganze Riemenmasse in Gramm, kein erratener GT2-Pauschalwert.
   Unbekannt: leer lassen, dann gibt es keine Berechnung.
4. **Soll N?:** optional die Hersteller-Zugkraft fuer genau diese Maschine,
   Riemenausfuehrung und Messposition in **N**. Null bedeutet **unbekannt**, nicht
   Ziel 0N. Ohne Hersteller-Soll keine Zielabweichung/Zielfrequenz und kein
   automatisch erfundener Ersatzwert. Keine Umdeutung von kgf/Gramm nach N.
5. **Neue 3er-Messung** loescht Frequenzen/Ergebnis, behaelt Laenge/Masse/Soll.
   Mit externem Messgeraet oder geeigneter App dreimal leicht zupfen und
   denselben **Grundton in Hz** erfassen. Keine eingebaute Mikrofon-/Sensor-
   oder Smartphone-Anbindung! F1, F2 und F3 eingeben, dann **Nur rechnen**.
6. Das LCD zeigt T~, Median fMed, relative Spannweite Streu und bei bekanntem
   Soll dessen N-Wert, fSoll~ und Delta~. Die drei Originalfrequenzen bleiben
   in den Eingabefeldern sichtbar. Alle neuen Namen/Ergebnisse passen in
   20 Spalten, auch bei leeren Daten und den Rechengrenzen.
7. Streuung, Obertoene, Masse, freie Laenge und Herstellermethode pruefen.
   Es gibt absichtlich kein gruenes PASS, keinen erfundenen Toleranzbereich
   und keine Anweisung, nach dieser Zahl allein nachzuspannen. Eine kleine
   Streuung beweist keinen richtigen Grundton. Nach mechanischer Aenderung
   neue Messreihe; keine Kalibrierung/Abnahme allein aus dem Rechenergebnis.

Die sechs Zahlenfelder werden nur im RAM gehalten; Neustart oder **Alle
Eingaben leeren** entfernt sie. Keine automatischen SAVE_VARIABLE-/SAVE_CONFIG-
Schreibvorgaenge, keine Aenderung an rotation_distance, Offsets, Riemenskalierung,
Druckprofilen, Firmware-Retract, Kalibrier-Snapshots oder Testergebnissen.
Der reine Rechner kann auch waehrend eines Drucks Zahlen bearbeiten, das
ist **keine Erlaubnis, dann physisch am Riemen zu messen oder zu verstellen**.
Die Anleitung verlangt gestopptes, abgekueltes Geraet nach Herstellerverfahren.

## Modell und Einheiten (keine Hersteller-Spezifikation)

Idealisierte flexible, homogene, gleichmaessig gespannte Saite mit Grundton f:

- Wellengeschwindigkeit c = sqrt(T/mu).
- Grundton mit festen Enden f = c/(2L).
- Daraus **T = mu*(2L*f)^2**, mit mu in kg/m, L in m, f in Hz, T in N.
- Fuer Eingaben MASS[g/m] und SPAN[mm] gilt exakt die Einheitenumrechnung
  **T = 4*MASS*SPAN^2*f^2 / 1,000,000,000**.
- f ist der Median der drei Messungen (sortierter mittlerer Wert, kein
  Mittelwert). Streu = 100*(max(f)-min(f))/Median, keine Standardabweichung
  oder Messunsicherheit. Alle Messwerte und min/max bleiben im RAM-Snapshot.
- Bei Soll >0: fSoll = sqrt(Soll/mu)/(2L), Delta = T-Soll. Vorzeichen sind
  reine Rechendifferenzen, keine automatische Verstellempfehlung.

Biegesteifigkeit, Zaehne, Einspannung, Umlenkungen, gekoppelte Abschnitte,
Messposition und falsch erfasste Obertoene koennen die Schaetzung verfaelschen.
Herstellermessmethode und spezifizierte Randbedingungen haben Vorrang. Keine
universelle Riemenmasse, Sollspannung, Deflektionsstrecke oder Frequenz wird
vorgegeben. Es wurden keine neuen realen Riemendaten erhoben/bestaetigt.

**Reine synthetische Zahlenprobe, KEINE Material-/Maschinenempfehlung:**
L=200mm, mu=6g/m und 99/100/101Hz ergeben Median 100Hz, Spannweite 2 Prozent
und T~9.6N. Ein nur fuer diese Rechnung angenommenes Soll 15N ergibt 125Hz
und Delta -5.4N. Unabhaengiges Decimal-Orakel verwendet getrennte SI-
Umrechnung, nicht dieselbe 1e9-Implementierungsformel.

## Eingabe-/Snapshot-Vertrag

- BELT_TENSION_SET SPAN=... MASS=... TARGET=... F1=... F2=... F3=...
  editierbar einzeln oder zusammen. Alle gelieferten Schluessel/Werte werden
  **vor jeder Aenderung** validiert. Unbekannte Parameter, Text, NaN/Inf und
  Werte ausserhalb der Rechengrenzen lassen bisherige Daten/Ergebnis exakt
  unveraendert. Ohne Parameter nur Hilfe.
- Rechengrenzen: SPAN 1..2000mm, MASS 0.01..100g/m, Frequenzen 0.1..1000Hz,
  optionales TARGET 0.01..1000N. Bei allen Feldern 0 als ausdruecklich leer.
  Dies sind Zahlen-/UI-Grenzen, **keine sicheren Betriebs-/Herstellerwerte**.
- Jede angenommene Editierung invalidiert das Ergebnis. SPAN/MASS oder F1
  beginnen eine neue Frequenzreihe. Jede Editierung nach vorhandenem Ergebnis
  beginnt ebenfalls eine neue Reihe. Nicht gleichzeitig gelieferte F1/F2/F3
  werden dabei geloescht. Daher Laenge/Masse/Soll vor F1/F2/F3 setzen und fuer
  eine Wiederholung Neue 3er-Messung benutzen. Ein atomarer Gesamtaufruf darf
  alle drei frischen Messwerte mitgeben.
- BELT_TENSION_CALCULATE ist eine **separate** Aktion, validiert auch den
  kompletten RAM-Status erneut und ersetzt ungueltige/veraltete Ergebnisse
  durch leer. Erst bei bekannter Laenge/Masse und drei gueltigen Frequenzen
  entsteht ein neuer Eingabesnapshot. TARGET=0 bleibt als unbekannt markiert.
- BELT_TENSION_NEW loescht Messreihe/Ergebnis; BELT_TENSION_RESET alle sechs
  Zahlen/Ergebnis. Keine dieser Aktionen ruft CALIBRATE_BELT auf.

## Nachweise und offen

`tools/test_release85_belt_tension.py`: echte gepinnte Klipper-Dispatch-Logik,
Recording-/Statusdoppelgaenger, unabhaengige Decimal-Rechnung, Permutationen,
quadratische Skalierung, falsche Einheiten-/Mittelwert-Gegenmutationen,
atomare Ablehnung, veraltete Snapshots, leere/20-Spalten-LCD-Templates und
komplette LCD-Eingabefolge sowie Browser-/Jinja-Paritaet mit leerem und
berechnetem Snapshot. Alte Diagnosebody-Fixture ist SHA-gepinnt, der Test
braucht keine Git-History. Alle sechs laufenden SD-Kalibrierungen koennen
nach reiner Rechnerbedienung ohne Snapshot-/Praeferenzaenderung fertig werden.
Keine reale Display-, Mikrofon-, Kraftmessungs-, Motor- oder Druckerabnahme.
Abschlussbelege unter `verification-26.83/`.

C39-08 hat jetzt einen begrenzten gefuehrten Frequenzrechner, nicht automatisch
eine komplette Hersteller-/Sensor-/Hardware-Riemenabnahme. Reale Riemendaten,
Messgeraetegenauigkeit, passende Herstellervorgaben und reale Wiederholmessung
bleiben offen. MASTER/A38/C39 gesamt, Botanicals und 32607/93061 bleiben offen.
Keine Geometrie-/Toleranz-/FIFO-/Kalibrier-Ergebnisformelaenderung und keine
physische Druck-, Haftungs-, Passungs- oder Montagefreigabe.
