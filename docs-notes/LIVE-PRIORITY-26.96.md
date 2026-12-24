# .96: Retract-LIVE-Prioritaet vollstaendig pro Schluessel

Vier native Schluessel: RETRACT_LENGTH, RETRACT_SPEED, UNRETRACT_SPEED und
UNRETRACT_EXTRA_LENGTH. SET_LIVE_RETRACTION pinnt nur ausdruecklich gelieferte
Aliase LENGTH/SPEED/UNRETRACT_SPEED/EXTRA, einschliesslich 0 bei Laenge/Extra.
Vorhandene Pins bleiben erhalten. Native Annahme vor Pin/RAM/Erfolg.
SET_UNRETRACT_EXTRA ist ebenfalls ein expliziter EXTRA-LIVE-Edit; sein alter
Praeferenzsave bleibt, aber ein spaeterer Speicherfehler loescht den bereits
nativ angenommenen Pin nicht. Kein geraeteuebergreifender Rollback.

Prioritaet: LIVE-Pin > aktivierte gespeicherte Praeferenz > Datei bzw.
Startkonfiguration pro Schluessel. AS_SLICED/ignore_overrides unterdrueckt
weiterhin gespeicherte Retract-Praeferenzen, NICHT ausdrueckliches LIVE.
Abgedeckt: Dateiabfang, gespeicherter Apply, generischer Werteditor,
Direct/Bowden-Profil, Startpreflight/markierter und Legacy-Start, LIVE und
alter Extra-Setter. Roh-Dateiwerte bleiben getrennt erfasst. Ungueltige
Rohwerte/aktivierte Praeferenzen werden auch hinter Pins nicht versteckt.
Unveraenderte native Minima und Endlichkeit/Summenpruefung, keine Maxima
oder Hardwaretoleranzen erfunden. Korrupte Pinmaps sperren nativ schreibende
Wege; FIELD=ALL kann die fehlerhafte RAM-Policy explizit freigeben.

Pins sind RAM, KEINE neuen save_variables-Keys. Sie ueberleben normales
_LIVE_RESET/Start/Ende/Abbruch bis zur expliziten Freigabe oder Klipper-
Neustart. Bestehende direkte *_BASE-Administrationsbefehle sind kein
abfangbarer Nutzerpfad und keine zugesicherte Prioritaetsgrenze.
RELEASE_LIVE_RETRACTION FIELD=ALL|LENGTH|SPEED|UNRETRACT_SPEED|EXTRA loescht
nur die angegebene Prioritaet: kein nativer Setter, Save, G10/G11-Reset oder
sofortiger Profilapply. Der naechste gueltige Datei-/Profilaufruf entscheidet.
Fuenf neue LCD-/exportierte Webaktionen unter Live > Retraction; bestehende
vier Eingaben und alle sonstigen Menueknoten unveraendert. PARAM_SOURCES
zeigt Pins explizit, die Abfrage bleibt schreibfrei.

Praeferenzeditor und Drive-Profil speichern weiter den ANGEFORDERTEN Wert,
nicht den effektiv hoeher priorisierten LIVE-Wert. Material/Clear/Toggle
sind keine implizite Pinfreigabe. Saves und nativer Effekt bleiben nicht
transaktional; weder Native-nach-Effekt- noch RAM-/Speicherfehler werden
zurueckgerollt behauptet. Gueltige Calls ohne Pins behalten das alte Verhalten.

Die sechs SD-Kalibrierungen behalten ihre eingefrorene Policy; neue Freigabe
prueft auch native printing/paused-Prefixe vor BEGIN. Kein Force-Bypass,
kein Pinverlust durch Heizgates/Pause/Abbruch-/Cleanupfehler. 21 neue Methoden
mit echten gepinnten Klipper-Handlern und simuliertem Motor/Heiz/UI-Transport,
16 Pinmasken, alte gespeicherte Masken, Mode/Ignore-Matrix, echte Startketten,
G10/G11, Fehler vor/nach nativer Wirkung, Speicherfehler und Legacy-Gegenprobe.
Drei alte Erwartungen bewusst aktualisiert (der alte Menuehash bleibt nach exakt fuenf neuen Releaseknoten weiterhin bytegeprueft): ehrliche LIVE-Meldung und nach
Start nicht mehr durch Datei/Praeferenz ueberschriebenes LIVE. Alte .95-
Quelle reproduziert die rote Matrix; keine Orakel-/Geometrieaufweichung.

Feste Reviewgrenze unveraendert. Fuenf vollstaendige .91..94-XZ-Belege werden
verlustfrei als SHA-fixierte Shared-Base-Deltas gespeichert. Originale wurden
vor Ersatz mit Git und danach bytegleich inkl. urspruenglichem XZ rekonstruiert.
`tools/restore_evidence_delta.py DESCRIPTOR ORIGINALPFAD` stellt sie fuer die
UNVERAENDERTEN alten SHA256SUMS wieder her. Kein alter Beleginhalt und kein
historisches ZIP geht verloren. Neue .96-Belege analog .95 im verlustfreien
Container; Original-XZ-Bytes mit SHA rekonstruiert. Keine Payloadkuerzung.

Dieser Retract-Prioritaetsblock ist Software, KEINE Freigabe der globalen
anderen AS_SLICED-Parameter/Profilvalidierung oder MASTER/A38/C39/Botanicals/
32607/93061/physischer Druck-/Pass-/Montageabnahmen. Keine Geometriesubstitution.
