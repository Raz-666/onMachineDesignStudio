> Gesamtstatus: [AKTUELLE-AUFGABEN.md](AKTUELLE-AUFGABEN.md). Aeltere Staende sind Historie.

## Aktueller Teilschritt .105: Duesen und Display implementiert

Bricks/Blocks0.2/0.4/0.6-Vertrag, echte LCD-Konfigduese/Feinteileempfehlung,
Blocks-Z-/Wand-/Loch-/Kettenkorrekturen und sicherer Offline-STL/ZIP-Intake.
Nicht bloss neue Tests. Uploads analysiert;32607/93061 noch kein Druckjob.
Botanicals1 erzeugtes Komplettpaket/61 Katalogeintraege;20 bekannte Inventare
mit diesen Teilen,13 fehlende Inventare. Vollstaendige Profilvalidierung,
MASTER/A38/C39, restliche Botanicals und physische Feldabnahme bleiben offen.
Details/konkrete Restarbeit: [PARTS-NOZZLE-DISPLAY-26.105.md](PARTS-NOZZLE-DISPLAY-26.105.md).
Nachfolgende alte Staende sind Historie, nicht neu als abgeschlossen melden.

> Aktueller konsolidierter Status nach .96: [AKTUELLE-AUFGABEN.md](AKTUELLE-AUFGABEN.md).
> Aeltere Staende unten sind Historie, keine erneute Offen-/Fertigmeldung.

## 26.91: Retractwerte erst nach Startentscheidung nativ anwenden

Kein gespeicherter Retract-Apply beim Dialogoeffnen/Abbruch. Gemeinsamer
_START_RETRACTION fuer markierten und Legacy-Start, explizites APPLY statt
altem Ignore-Flag, eigene konfigurierte Unretractgeschwindigkeit. Schreibfreier
Preflight vor Startwirkungen, native Annahme vor vier Spiegeln; keine erfundenen
Fallbacks oder synthetischen File-Captures. 20 native/SD-/Startkettenmethoden.
Vertrag RETRACTION-START-26.91.md. LIVE bleibt RAM/current-only, generischer
Save-vor-Apply und globale andere Parameterprioritaeten separat offen.
MASTER/A38/C39/Botanicals insgesamt offen, keine physische Freigabe.

## 26.90: Direct-/Bowden-Preset nativ und waehrend SD geschuetzt

SET_EXTRUDER_DRIVE: fruehe sechs SD-/Fehler-/Startfenstersperren, nur TYPE,
aktuelles Extra pruefen/erhalten, native Annahme vor RAM und Speicherung,
fehlendes Modul ohne falsche Zusage. Bestehende Konstanten/Z-Hop-Policy;
Caller-/AS_SLICED-/LIVE-Prioritaet offen, kein Geraete-/Save-Rollback.
15 native/SD- plus 3 semantische Exportproben. Nur generierter Menue-JSON-
Whitespace kompakt: alle Strukturen/Actions/Hashes/Quellen gleich, feste
Reviewlimits, historische Archive/Belege unveraendert. Vertrag DRIVE-PROFILE-26.90.md.
MASTER/A38/C39/Botanicals bleiben insgesamt offen, keine physische Freigabe.

## 26.89: gespeicherte Retract-Anwendung und verlustfreie Reviewreserve

_APPLY_OV_RETRACT: nur aktivierte gespeicherte Schluessel nativ, all-off echter
No-op, Gesamtvalidierung vor Writes, native Annahme vor vier RAM-Spiegeln,
SD-/Fehler-/Startfenster gesperrt. 18 neue native/SD-Methoden. Vorherige Saves
und native Wirkung sind kein Rollback; Caller-/AS_SLICED-/LIVE-Prioritaet offen.
Reviewmanifest nur whitespace-kompakt, selbes Schema/alle Dateien/Hashes,
128 MiB und 10000 Dateien unveraendert, alte Manifeste lesbar. Vier neue
Kapazitaetsproben, kein Beleg/Archiv geloescht. Vertrag APPLY-RETRACTION-26.89.md.
MASTER/A38/C39/Botanicals bleiben insgesamt offen, keine physische Freigabe.

## 26.88: SET_RETRACTION-Dateiinterceptor nativ repariert

Extra wirklich weitergeben, ausgelassene native Werte erhalten, gespeicherte
Overrides nur pro aktiviertem Schluessel. Roh-/effektive Werte vor Writes
pruefen; native Annahme vor File-/RAM-Spiegeln, reine Abfrage ohne Reset.
Gleiche sechs SD-/Fehler-/Startfenstersperren; 18 neue native/SD-Methoden.
Vertrag `RETRACTION-INTERCEPTOR-26.88.md`. Live-/Profil-/Printstart-Prioritaet,
_APPLY_OV_RETRACT und Gesamt-MASTER/A38/C39/Botanicals bleiben offen.
Keine physische Freigabe. Logs verlustfrei gegen unveraendertes .87 komprimiert.

## 26.87: separater Live-Retraction-Setter jetzt nativ geprueft

SET_LIVE_RETRACTION: nur gelieferte Felder nativ, alle vier Werte vor Writes
validiert, native Annahme vor RAM, Abfrage ohne Reset, fehlendes Modul ohne
Ersatzwerte. Gleiche sechs SD-/Fehler-/Startfenster-Sperren wie beim .86-
Extra-Setter. 20 neue native/SD-Testmethoden einschliesslich aller vier
unveraenderten LCD-Eingaben und historischer Gegenbeispiele. Nur aktueller
Firmware-/RAM-Zustand, KEINE persistente oder Printstart-Prioritaet; alte
falsche Erfolgsaussage entfernt. Vertrag: `LIVE-RETRACTION-26.87.md`.
Andere Override-/Datei-/Profilwege und MASTER/A38/C39/Botanicals/32607/93061
bleiben offen; keine physische Freigabe.

## 26.86: alter Extra-Unretract-Setter wirkt jetzt im nativen Handler

SET_UNRETRACT_EXTRA nutzte den falschen nativen Parameternamen und meldete
Erfolg trotz unveraendertem Firmwarewert. Korrekt UNRETRACT_EXTRA_LENGTH,
endliche/atomare Eingabepruefung, fehlendes Modul klar abweisen, aktuelle
Statusabfrage statt alter Praeferenz, nativer Aufruf vor Speichern/Spiegeln.
SD-active/beide Fehlersperren/natives Startfenster blockieren den alten Setter.
Echte gepinnte SET_RETRACTION/G10/G11-Handler offline geprueft, kein physischer
Extrusionsbeweis. Anderer Live-Setter nicht pauschal abgenommen. Details:
`UNRETRACT-EXTRA-26.86.md`. MASTER/A38/C39/Botanicals/32607/93061 offen.

## 26.85: falsche Layer-Pause-/Ende-Vormerkungen im SD-Test sperren

SET_STOP_AT_LAYER, PAUSE_NEXT_LAYER, PAUSE_AT_LAYER und interner _END_AT_LAYER
pruefen active/beide Fehlersperren/natives versioniertes SD-Startfenster vor
allen Parametern/Seiteneffekten. Keine wirkungslose Zusage oder Vormerkung fuer
spaetere Drucke, kein nackter nativer Cancel am gemeinsamen Stopp vorbei.
Direkte SD Pause/Weiter/Abbruch bleiben bedienbar. Vorhandene Normalplaene
werden nicht geloescht; ausserhalb der Sperre alte Bodies unveraendert.
Details: `CALIBRATION-LAYER-PLANS-26.85.md`. Keine Hardwarefreigabe;
MASTER/A38/C39/Botanicals und 32607/93061 bleiben offen.

## 26.84: alte Tower-/Layer-Steuerung waehrend SD-Kalibrierung sperren

TEMP_TOWER_START/STOP und LAYER_MARK duerfen weder Heizziele noch fremde
Layer-/L2-/Pause-/Ende- oder Praeferenzwerte in die sechs SD-Kalibrierungen
schreiben. Sperre vor allen Seiteneffekten bei active/beiden Fehlersperren
und im nativen versionierten SD-Startfenster vor _BEGIN. Eigene SD-Stufen,
Layerzaehler und Z/Fan bleiben getrennt wirksam, Normaldruck-Bodies identisch.
Vorher eingeschaltetes altes tt_active bleibt bewusst fuer Normaldrucke
bestehen (bei Bedarf dort Stop waehlen). Details: `CALIBRATION-TOWER-HOOKS-26.84.md`.
Keine Hardwarefreigabe; MASTER/A38/C39/Botanicals und 32607/93061 offen.

## 26.83: gefuehrter bewegungsloser Riemenrechner (C39-08-Teilpfad)

LCD: freie Laenge mm, bekannte Masse g/m inklusive Breite, optionales
Hersteller-Soll N und drei extern gemessene Grundtoene Hz. Separates Rechnen
zeigt Median, relative Spannweite, T~ sowie nur mit Soll fSoll~/Delta. Reines
Saitenmodell, keine Sensorwerte erfunden, keine automatische Riemenkorrektur,
keine Toleranzabnahme. Nur RAM, frische Messreihe nach Geometrie/Ergebnis-
Editierung; alte Luftrechteck-/Skalierungsdiagnose unveraendert getrennt.
Kein Universal-Soll und keine allgemeine 3-5mm-Daumenregel mehr im Kalibrier-
PDF. Herstellerverfahren und reale Messabnahme weiterhin offen. Details:
`BELT-TENSION-26.83.md`. Uebrige MASTER/A38/C39/Botanicals/32607/93061 offen.

## 26.82: alte LCD-Z-Tasten beachten die gemeinsame SD-Sperre

Vier BABYSTEP-Aliase delegieren bei active oder beiden Fehlersperren an
FLOW_SD_Z: Messphase/nativer Druckstatus/gehome-tes Z, max 0.05mm pro Schritt,
max 0.5mm Gesamtbetrag, MOVE_SPEED=2. Alte +/-0.12mm-Tasten im SD-Test bewusst
abgewiesen statt still verkleinert; +/-0.04mm und dedizierte +/-0.025mm bleiben
in erlaubter Phase wirksam. Heiz-/Fehlerphasen kein Z-Bypass, NaN/Inf abweisen.
Normale Bodies unveraendert. Details: `CALIBRATION-Z-26.82.md`. Kein globaler
C39-Abschluss, keine physische Freigabe; alle bisherigen Gesamtauftraege offen.

## 26.81: Live-Motion-/Flow-Setter vor allen Nebenwirkungen sperren

Zehn zentrale/historische Setter fuer Speed/Accel/Velocity/MCR/SCV/Flow/Infill
beachten active, abort_pending und cleanup_pending, bevor sie native Limits
oder Live-/Folgedruck-Einstellungen aendern. Zwei alte Umgehungen getrennt
nachgewiesen: direkte native Limitveraenderung und Statusschreiben vor dem
bereits gesperrten M220/M221. Normaldrucke, Z/Fan und interne Restore-Befehle
bleiben unveraendert. Details: `docs-notes/CALIBRATION-MOTION-26.81.md`.
Kein globaler Konsolen-/Vor-Druck-Override-Lock, keine Geometrie-/Toleranzaenderung.
Keine physische Freigabe; MASTER/A38/C39/Botanicals und 32607/93061 bleiben offen.

## 26.80: Freigabe erst nach vollstaendig erfolgreichem SD-Cleanup

Nach nativ bestaetigtem Cancel bleibt die Kalibrierung waehrend G-Code-/PA-/
Smooth-/Limit-Restore gesperrt. cleanup_pending und Wiederherstellung bleiben
bei Ausnahme gesetzt; saved bleibt fuer Retry erhalten. Der Zustandswatcher
wiederholt das nicht automatisch. Nach Ursachenbehebung Cancel erneut: erst
vollstaendige bewegungslose Wiederherstellung gibt frei, nie nachtraeglicher
Messerfolg. Details: `docs-notes/CALIBRATION-CLEANUP-26.80.md`; Belege separat.
Keine Geometrie/Toleranz geaendert, keine physische Hardware-/Druckfreigabe.
MASTER/A38/C39/Botanicals sowie 32607/93061 bleiben offen.

## 26.79: Heizer aus und Stopp-Sperre vor falliblem Cancel

Alle sechs SD-Kalibrierungen schalten vor dem nativen Cancel aus und halten
bei dessen Fehler einen gesperrten Stoppzustand. Weiter/M24 und Dateihilfen
koennen ihn nicht aufheben. Erst erfolgreiche Software-Rueckkehr des Cancel
loest die Sperre und gibt bewegungslosen Cleanup frei; keine MCU-Stoppquittung.
M24 respektiert jetzt auch die normalen Heizgates der Kalibrierungen.
Details: `docs-notes/CALIBRATION-STOP-26.79.md`. Belege separat nach Abschluss.
Keine Messgeometrie oder Toleranz geaendert, keine physische Druckabnahme.
MASTER/A38/C39/Botanicals sowie 32607/93061 bleiben offen.

## 26.78: gemeinsamer Temperaturschutz fuer sechs SD-Kalibrierungen

Live-Temperatursperre und Pruefung vor positiver Extrusion gelten jetzt auch
fuer Flow/Smooth/PA/Retract, nicht nur Temp/Iron. S0 bricht ab, native fremde
Ziele und ungueltiger Temperaturstatus duerfen keinen falsch beschrifteten
Messdruck fortsetzen. Z/Fan und Heiz-/Kuehlgates bleiben bedienbar, normale
Legacy-Drucke unveraendert. Keine Messgeometrie oder Toleranz geaendert.
Details: `docs-notes/CALIBRATION-HEAT-26.78.md`. Pruefbelege separat nach Abschluss.
Keine physische Druckabnahme; MASTER/A38/C39/Botanicals und 32607/93061 offen.

## 26.77: Ironing-Karten als echter SD-Druck

Ironing im LCD erzeugt eingefrorene, versionierte SD-Dateien ueber die globale
FIFO. Erstellen und Start separat doppelt bestaetigt; Pause/Weiter/Abbruch/Z/
Fan ueber Kalib SD Steuerung. Dichte schichtweise Basen, Kontaktbrims und
ausgeglichene Retracts ersetzen die unsichere Legacy-Basisfolge. Das originale
Messmuster bleibt ausdruecklich ein Streifen, keine vollflaechige Ironingkarte.
Best zeigt abgeschlossene SD-Snapshotwerte, ohne Overrides zu setzen.
Details: `docs-notes/IRON-SD-26.77.md`. Pruefbelege separat nach Abschluss.
Keine physische Druckabnahme; MASTER/A38/C39/Botanicals und 32607/93061 offen.

## 26.76: Temperatur-Tower als echter SD-Druck

Der eigenstaendige Temp-Tower nutzt jetzt die gemeinsame globale FIFO und
getrennte Doppelklicks fuer SD-Erstellung und Druckstart. Eingefrorene
Temperaturstufen, abbrechbare Heiz- UND Kuehlgates, 2mm Kontaktbrim, langsame
erste Schicht, Pause/Weiter/Abbruch/Z/Fan und Resultat aus abgeschlossenem
Snapshot. Legacy-XY/E/Dezimalfeeds und Blockhoehen bleiben erhalten.
Details: `docs-notes/TEMP-SD-26.76.md`. Keine physische Druckabnahme;
32607/93061 und MASTER/A38/C39/Botanicals bleiben global offen.

## 26.75: Retract Tower als echter SD-Druck

Der Retract-LCD-Pfad erzeugt jetzt eingefrorene, versionierte SD-Dateien ueber
die gemeinsame FIFO. Erstellen und Start jeweils zweimal bestaetigen, kein
Autostart. Zwei Masten mit 2mm Kontaktbrim, erste Schicht halber Messfeed,
frisches Mesh, Pause/Weiter/Abbruch/Z/Fan und Resultat aus abgeschlossenem
Snapshot. Legacy-XY/E/Dezimalfeeds und manuelle Retractfolge sind geprueft.
Details: `docs-notes/RETRACT-SD-26.75.md`. Historischer .69-Inventarbeleg
verlustfrei gzip-komprimiert, Originalhash erhalten; alte ZIPs unveraendert.
32607/93061 sowie MASTER/A38/C39/Botanicals bleiben global offen.
Keine physische Druck-, Haftungs- oder Montagefreigabe.

## 26.74: PA-Linien und Winkel als echter SD-Druck

PA im LCD erzeugt jetzt separat bestaetigte SD-Dateien fuer LINES und ANGLE.
Globale FIFO, mindestens eine geschlossene Haftbasisschicht, 2mm Kontaktbrim,
L1 maximal halber Messfeed, frisches Mesh und echte Pause/Weiter/Abbruch/Z/Fan.
Messkoordinaten, E-Rundung und Feeds sind gegen den bisherigen Makroausdruck
geprueft. Unpassende Bereiche werden abgelehnt, nicht automatisch verkleinert.
Resultate stammen aus dem vollstaendig beendeten Snapshot. Kein Autostart,
keine Hardwareabnahme. Details: `docs-notes/PA-SD-26.74.md`.
32607/93061 und der vollstaendige Botanicals-/MASTER-/A38-/C39-Auftrag bleiben
offen. Dies ist ein Funktionsfortschritt, keine Gesamtfertigmeldung.

## 26.67: Smooth als echter SD-Druck

Lokaler Abschluss: 42 Gates schließlich grün / 477 unittest, Makro 2078/2078,
Golden 23/23, Gen Sweep 481/481, Audit 82/0 FAIL, alle 28 PDFs .67.
20 neue Smooth-Tests plus Shapely1.8; echter Default19-Reader complete/331Moves.
Initialfehler und Nachläufe erhalten, kein erfundener fehlerfreier Erstlauf.
.66 nach PR61 bei zwei grünen CI-Läufen gemergt, main-Neubau bytegleich.
Inventar-Freeze: 25 BLOCKED, 23 NOT_VERIFIED, 13 MISSING_INVENTORY; 0 Freigaben.
Weitere Ergebnisse bis main-Vergleich getrennt sichern, ZIP nicht überschreiben.
C39-09..12 global und Register #67 bleiben offen. Details verification-26.67.


Smooth-LCD startet jetzt eine separat erzeugte, bestaetigte Virtual-SD-Datei:
Haftbasis mit 2mm Brim auf L1 (maximal halber Testfeed), unveraenderte Messlinien
auf L2. Echte Pause/Weiter/Abbruch sowie Z/Fan im Hauptmenue Kalib SD Steuerung.
Gemeinsamer Fehlerhook `_FLOW_SD_ERROR` im eigenen virtual_sdcard bleibt Pflicht.
Ergebnis rechnet mit dem erfolgreich abgeschlossenen Snapshot, nicht spaeteren
Menueaenderungen. Kein Autostart und keine Hardwareabnahme. Allgemeiner Umbau
von PA/Temperatur/Retract/weiteren Kalibriermustern und ALLE Botanicals offen.
Details: `docs-notes/SMOOTH-SD-26.67.md`. Vollstaendig freigegebene Originalsets: 0.

## 26.66 – konkreter PA-Smooth-Fehler behoben, Gesamtauftrag offen

Nach jeder Leerfahrt zur naechsten Smooth-Messlinie jetzt 2mm Rueckzug
wieder ausgleichen; erste Linie nicht doppelt primen. E-Bilanz mit bewusstem
Altfehler-Gegenversuch in 6 Regressionstests, CI ergaenzt. Kein fertiger
allgemeiner Kalibrierungs-SD-/Brim-/Live-Regler-Umbau; C39-09..12 offen.
ALLE Original-Botanicals weiter Auftrag, vollstaendig fertig/freigegeben 0.
Eingefrorene Inventarqueue laeuft weiter; eingefrorener Zwischenstand:
61 Eintraege, 18 BLOCKED, 30 NOT_VERIFIED, 13 MISSING_INVENTORY.
26.65-main-Neubau hat dieselben bisherigen Dateibytes/-modi, aber 9 spaetere
Belegdokumente zusaetzlich: NICHT bytegleich, historische ZIP unveraendert.
Ab jetzt erst alle Quelldokumente einfrieren, dann nur ZIP/Sidecar committen;
spaetere Inventarbelege bis zum main-Vergleich getrennt unter releases/ sichern.
Details: docs-notes/KALIBRIERUNG-26.66.md; keine Hardwareabnahme.

## 26.65 – Originalplatte 3031 und gesicherte Arbeitsstand-Kontinuität

Exakte native Schnitte vorhandener disjunkter Stützmasken-Komponenten, keine
Quellvereinfachung und unveränderte native Paar-/Gesamtbudgets. 3031 Farbe71 x1
wirklich als G-Code gebaut und unabhängig gegen Rohquell-Mittelpunkte geprüft.
Bambus jetzt 24 statt 25 gesperrte Positionen; vollständig fertige Sets weiter 0.
ALLE Botanicals und alle übrigen offenen MASTER-/A38-/C39-Pakete bleiben Auftrag.
R76-Testfixture von realer Runnerlast isoliert, echte Hostwarnungen unverändert:
Makronachlauf 2078/2078, 34 lokale Suiten/Gates, 345 unittest-Fälle. Initialfehler
bleiben dokumentiert; Register #67 nicht pauschal abgeschlossen. Alle 28 PDFs65.
Stand/Remote/Vorfahren geprüft; Inventarprüfer auf 317 Git-Blobs eingefroren.
Details: `BRICKS-PAKETSTAND-26.65.md`, keine Hardwareabnahme.

## 26.64 – vollständiges Update-Paket; ALLE Originalsets weiter offen

Normaler UPDATE-Paketprozess wiederhergestellt, keine weiteren Diffcheckpoints
als Ersatz. Versionen/alle 28 PDFs konsistent, unveränderlicher Git-Snapshot,
CRC/SHA256-Sidecar. Native Stützmasken-Overlays begrenzt, keine Quellvereinfachung.
32 lokale Suiten/Gates; Makro 2078/2078, Golden 23/23, Audit 82/0 FAIL.
Drei alte Inventare unverändert 7/12/11 gesperrt; Feldblumen jetzt vollständiger
Bericht mit 10/20 gesperrten Positionen statt Signal 9. ALLE Botanicals bleiben
Auftrag; vollständig fertig/freigegeben weiterhin 0. Andere offene MASTER-/
A38-/C39-Aufgaben bleiben Implementierungsarbeit, keine bloße Hardwareabnahme.
Details: `BRICKS-PAKETSTAND-26.64.md` und Paketregeln dort.

## 26.63 – ALLE Botanicals; null vollständige Freigaben

Verbindlicher Umfang: ALLE Botanicals, nicht nur drei Inventare. Snapshot plus
beibehaltene Referenzen: 61 Einträge, 48 direkte Inventare, 2.883 Positionen /
21.039 Exemplare. Keine aktuelle Live-Katalog-Vollständigkeitszusage.
4 vollständige BLOCKED-Nachweise (3 alt + 1 neu), 2 neue Läufe Signal 9 und
unvollständig, 13 ohne direktes Inventar, 42 noch nicht vollständig geprüft.
Kein Nullteile-/Bundle-/Teilsatz-PASS. Vollständig fertig/freigegeben: 0.
Konservativer räumlicher Nahtindex; bei 39 echten Originalteilen exakt gleiche
korrigierte Dreiecke/Nahtstreifen, erheblich weniger sinnlose Kantenvergleiche.
299 Tests / 19 Suiten, daraus KEINE neue Originalfreigabe ableiten.
Code e518e8e / c43936b gepusht. Version bleibt 26.54. ZIP zusätzlich über
GitHub-Prerelease verlinken. Andere offene A38-/C39-/MASTER-Aufgaben bleiben
unerledigte Implementierungsarbeit, nicht nur Hardwareabnahme.
Details: `BRICKS-ARBEITSSTAND-26.63.md`.

## Bricks-Arbeitsstand 26.62 – Stützanker geprüft, keine neue Originalfreigabe

Stützwände zuerst unabhängig belegen, nur deren echte bereits gedruckte Beads
als Füllanker zulassen; unveränderte Luft-/Seitenabstände und Endreproof auf
endgültigen Modellbasen. Gezielte begrenzte Stützfüllungssuche mit Manifestbeleg.
279 Tests (17 Suiten), sechs Shapely-1.8-Gegenproben und zehn bisher zugelassene
Originalexemplare erneut rückgeprüft; letztere sind KEINE neuen Zulassungen.
Alle 56 Positionen / 447 Exemplare nochmals angefordert, 256 Quellhashes identisch.
Weiterhin 7/12/11 gesperrt, keine neuen Sperren und keine neuen Freigaben.
Erfolglose Rand-/Raster-/Reihenfolgeexperimente entfernt; numerische zusätzliche
Reparaturkandidaten nicht integriert. Kein vollständiges Set, kein Installer,
Version bleibt 26.54. Details: `BRICKS-ARBEITSSTAND-26.62.md`.

## Bricks-Arbeitsstand 26.61 – zehn weitere Originale rückgeprüft

Bereits gedruckte, zuvor unabhängig belegte Quellwände als reale Füllanker
nutzen, ohne Höhenpuffer. Nur ankerlose Füllenden innerhalb derselben Original-
kontur begrenzt verlängern; voller Beadsweep, Löcher, Grenzen und Pfaderhalt
geprüft. Alte Stützanforderung nach erfolgreicher Endprüfung nicht als fiktiven
Kopfkontakt behalten; alle endgültigen Modellbasen/Entnahmewege neu prüfen.
1941 hellgrau × 8 und 4733 lime × 2 wirklich als G-Code erzeugt/rückgeprüft:
47.568 Quellsegmente, null getestete Mittelpunkte außerhalb 0,002 mm.
265 Tests (16 Suiten) und zusätzliche Shapely-1.8-Gegenproben bestanden.
**Gesamtauftrag bleibt offen:** Narzissen/Tulpen/Rosen noch 7/12/11 Positionen
gesperrt; keine neuen Sperren. Kein Installationsupdate, Version bleibt 26.54.
Details: `BRICKS-ARBEITSSTAND-26.61.md`.

## Bricks-Arbeitsstand 26.60 – acht weitere Originale 49668 rückgeprüft

MODEL-Füllrichtung bei ankerlosen Füllbahnen begrenzt innerhalb desselben
Originalkerns neu wählen, freie Wände weiterhin ablehnen. Tatsächliche
Quell-Beads aktualisieren, alle Stützstarts und ggf. Gesamt-Abzug endgültig
neu prüfen. 49668 rot × 8 aus dem Rosen-Inventar wirklich als G-Code erzeugt:
10.440 Quellsegmente rückgeprüft, null getestete Mittelpunkte außerhalb 0,002 mm.
251 Tests (15 Suiten) und zusätzliche Shapely-1.8-Gegenproben bestanden.
**Gesamtauftrag bleibt offen:** Narzissen/Tulpen/Rosen noch 8/12/12 Positionen
gesperrt; keine neuen Sperren. Kein Installationsupdate, Version bleibt 26.54.
Details: `BRICKS-ARBEITSSTAND-26.60.md`.

## Bricks-Arbeitsstand 26.59 – Stützstarts und konkrete Original-Fehlerstellen

Neue Stützstarts nach echten Bahnen statt allein neuer Beadfläche erkannt;
Zwei-Anker-Stützbrücken behalten das PLA-Brücken-Kühlprofil. Leere
Vorgängerschicht liefert auch bei Shapely-2-NaN-Abständen keine Anker.
Begrenzte numerische Fehlerstellen für Quellkappen/Linienbreite/Offset bis in
atomare Originalsatzberichte erhalten. 239 Tests (14 Suiten) und zusätzliche
Shapely-1.8-Gegenproben bestanden. **Kein neues Originalteil freigegeben,
kein vollständiger Satz fertig.** Kein Installationsupdate, Version 26.54.
Details: `BRICKS-ARBEITSSTAND-26.59.md`.

## Bricks-Arbeitsstand 26.58 – 74 weitere Originalexemplare rückgeprüft

MODEL-Stützen zusätzlich mit nachgewiesenem Gesamt-Abzugsweg nach unten nach
Bett-/Brimfreigabe; Druckabstände unverändert. Abstandsflächenkonstruktion und
arithmetische Schnitt-Ereignisse korrigiert, Farbprüfung auf gleicher Ebene.
59443 × 69 und 87580 × 5 in den vier Original-Inventarpositionen tatsächlich
als G-Code erzeugt und gegen rohe Originaldreiecke rückgeprüft. **Gesamtauftrag
weiter offen:** Narzissen/Tulpen/Rosen noch 8/12/13 Positionen gesperrt, kein
vollständiger Satz fertig. Kein installierbares Update, Version bleibt 26.54.
Details: `BRICKS-ARBEITSSTAND-26.58.md`.

## Bricks-Arbeitsstand 26.57 – Originalanschlüsse statt pauschaler Sperre

Eindeutige lange/kurze Quellkantenabschnitte und enge koplanare Eckanschlüsse
numerisch zugeordnet (max. 0,01 mm, vollständig protokolliert). 3941 × 2 rot
und 3942c × 4 orange jetzt tatsächlich als G-Code erzeugt und gegen unveränderte
Originaldreiecke rückgeprüft. **Gesamtauftrag nicht fertig:** vollständige Sets
40646-1 / 40461-1 / 40460-1 noch 9 / 14 / 14 Positionen gesperrt. Kein neues
installierbares Update, Produktversion bleibt 26.54. Details: `BRICKS-ARBEITSSTAND-26.57.md`.

## Bricks-Arbeitsstand 26.56 – Gesamtauftrag weiter offen

Freigegebene eindeutige numerische Nähte bis 0,01 mm mit Einzelnachweis,
geclippte reale Ereignisflächen und vollständig nachgeprüfte Modellstütz-
Kandidaten. Sechs zuvor gesperrte Inventarpositionen zusätzlich bahnfähig;
15 ausgewählte Originalobjekte tatsächlich als G-Code rückgeprüft. **Kein
vollständiger Satz fertig:** 40646-1 noch 10/16, 40461-1 14/19 und 40460-1
15/21 Positionen gesperrt. Kein installierbares Update, Version bleibt 26.54.
Details: `BRICKS-ARBEITSSTAND-26.56.md`.

## 26.54: Exakte Farbgrenzen und vollständige Originalsatz-Prüfung

Direkte Farbextrusion schneidet jetzt an berechneten Quellflächen-/PNG-Grenzen;
kleine gleichpalettige Farbinseln gehen nicht zwischen Abtastpunkten verloren.
Gegenläufige innere Nullkanten nur bei belegter Richtungsbilanz aufgehoben,
keine offenen Quellen repariert. Konkrete Lagen-/Quellhash-Diagnosen im Bericht.
Reale vollständige Inventare 40646-1 / 40461-1 / 40460-1 (447 Teile, 56 Positionen)
geprüft, weiterhin BLOCKED statt unvollständiger Druckausgabe. **Gesamtauftrag
Bricks/Botanicals bleibt offen**, einschließlich weiterer Startauflagen/Supports,
Originalgeometrie-/Detailfälle und Komplettabnahme; nicht nur Hardwaretests.
Details: `BRICKS-ORIGINALPRUEFUNG-26.54.md`.

## 26.53: Modellstützen und manuelle Quellfarben im direkten G-Code

Zusätzlich zu Bettstützen: senkrechte PLA-Modellstützen mit echten oberen und
unteren Luftschichten, nachgewiesener extrudierter Basis und seitlichem Zugang.
Zuschaltbare feste Quellfarben/PLANAR-PNG als tatsächlich getrennte Extrusionen;
normaler PAUSE-Parkweg, manuell laden/primen, bewusst RESUME. Kein automatisches
Entladen/Purgen oder Werkzeug-Raten. Farbhaut nur begrenzt abgetastet, nicht
pixelgenau. FIFO/Zweifachbindung/atomare Ausgabe erhalten. **Bricks insgesamt
bleibt offen:** allgemeine Originalgeometrie, weitergehende Supports/Dekors und
vollständige originalgetreue Botanicals-Sätze sind nicht durch diese Profile
abgenommen. Physische Abnahme separat, kein Test-Go.
Bedienung/Grenzen: `BRICKS-STUETZEN-FARBEN-26.53.md`.

## 26.52: Ganze Originalteilelisten als atomarer G-Code-Auftrag

32 Exemplare sind nur noch interne Chargengrenze. Gesamte bestaetigte Liste
wird begrenzt abgearbeitet und Teil/Farbe/Kopienzahl gegen echte G-Code-Objekte
abgeglichen. Gemeinsame Freigabe aller Platten mit BOM/Druckplan; bei gesperrten
Positionen Diagnosebericht statt scheinbar fertigem Teilsatz. Quellenrevision
ueber Chargen gebunden. Geschlossene orientierte Schnittueberlagerungen werden
ohne erfundene Kontur vereinigt. Kein Druckstart. **Gesamtauftrag noch offen:**
allgemeine Supports/Geometrie, Dekor-Filamentseparation, alle Botanicals-Saetze
und physische Abnahme fehlen weiter. `BRICKS-GESAMTAUFTRAG-26.52.md`.

## 26.51: Zuschaltbare Bettstützen im direkten Original-G-Code

Bricks-Teileliste: Stuetzen Aus (Standard) / Nur vom Bett. Begrenzte dichte
PLA-Stuetzen mit freiem senkrechtem Korridor, echtem XY-Abstand und einer
Luftschicht; keine Stuetzen auf dem Modell. Eigene SUPPORT-Extrusionen,
Kontaktbrim/Erstlage, gemeinsame Budgets, FIFO/STOP und Zweifachbindung.
AUTO bevorzugt geeignete Lagen ohne Stuetzen. Originalgeometrie unveraendert;
3001 Z_NEG jetzt mit zwei Originalinstanzen direkt als G-Code. Allgemeine
Supports/Dekorfarbseparation/Komplettsaetze und physische Abnahme bleiben offen.
Bedienung/Grenzen: `BRICKS-BETTSTUETZEN-26.51.md`.

## 26.50: Direkter Original-G-Code mit wählbarer starrer Drucklage

Bricks-Teileliste bekommt Original/Auto-sechs-Lagen und explizite Achslagen.
Nur echte Drehung, keine Skalierung/Spiegelung/Ersatzformen. Jeder Kandidat
braucht tatsächliche Bahn-/Druckraum-/Materialprüfung; neue Lagen zusätzlich
belegte ebene Quell-Auflage. Matrix/Instanztransformation im Manifest,
Lage in FIFO-Snapshot und LCD-Zweifachbestätigung, kein Auto-Start.
Gepinntes Original 3068b: aus zuvor abgelehnter Quelllage direkt ausführbare
umgedrehte Mengen-G-Codes. Supports/Dekorfarbseparation/Komplettsätze bleiben
offen. Bedienung/Grenzen: `BRICKS-DRUCKLAGE-26.50.md`.

## Verbindliche Nutzerkorrektur: Bricks muss G-Code erzeugen

Der Nutzer hat den 3MF-Fokus ausdrücklich korrigiert: Der Bricks-Generator
soll wie die anderen Generatoren direkt G-Code erzeugen. OBJ/3MF-Export und
der Verweis auf externes manuelles Slicing erfüllen diesen Auftrag NICHT.
Keine weiteren Export-/Textur-Zwischenreleases als Ersatz für diesen Druckpfad.

Der vorhandene native `make_bricks`-G-Code-Pfad ist nicht an die aktive
Originalkatalog-Teileliste angebunden. Diese Lücke ist Implementierungsarbeit,
nicht allein Feldabnahme. Original-IDs dürfen nicht auf generische alte
B2x4-/Figuren-Ersatzgeometrie umgedeutet werden. Quellteile müssen echte,
geometrisch passende Extrusionspfade ergeben; Mengen/Farben, gemeinsame FIFO,
Bestätigung, Abbruch, Brim/langsame Erstlage und normaler Druckjob-Lifecycle
gehören dazu. Kein Auto-Druckstart. Alte Ausgaben/Exportfunktionen erhalten,
aber nicht als erfüllten Bricks-Generator präsentieren.

Konkreter Auftrag und Abnahmekriterien: `docs-notes/BRICKS-GCODE-NUTZERKORREKTUR.md`
(von docs-notes aus `BRICKS-GCODE-NUTZERKORREKTUR.md`).
26.49 implementiert einen begrenzten direkten Original-G-Code-Pfad; allgemeine
Support-/Dekorfarbseparation und volle Botanicals-Saetze bleiben offen.
Bedienung/Grenzen: `docs-notes/BRICKS-GCODE-26.49.md` bzw. `BRICKS-GCODE-26.49.md`.

## 26.48: Planare Bricks-Originaldekoration (Teilstand)

Der gleiche 3MF-Platten-/FIFO-Pfad erhält jetzt unterstützte PLANAR-PNG-TEXMAP-
Dekorationen einschließlich BFC-/Unterteil-UV, Alpha über belegtem Grund-RGB,
ICC nach sRGB und separaten Quell-/Ableitungshashes. Keine Filamentseparation,
kein Repair/Slicing/Auto-Start. Andere Projektionen, Glossmaps, unbekannter
Alpha-Untergrund und unsichere/übergroße Quellen blockieren weiterhin.
Bedienung/Grenzen: `docs-notes/BRICKS-TEXTUREN-26.48.md` (von docs-notes aus
`BRICKS-TEXTUREN-26.48.md`). U46-01 und der übrige Backlog bleiben teilweise/offen.

## 26.47: Bricks-3MF und Oberflächendiagnose (Teilstand)

Originalmengen jetzt zusätzlich als farbgetrennte 3MF-Platten mit einzelnen
Build-Instanzen, belegten festen Flächenfarben und BFC-Quellorientierung.
LCD: Teileliste > 3MF Platten > 2x; README/Manifest mit Oberflächenbefunden.
Kein Solid-Repair, Slicing oder fertiger Original-/Botanicals-Komplettsatz.
U46-01 bleibt teilweise, übrige Aufträge unverändert. Bedienung, Grenzen und
Originalquellenbeleg: `docs-notes/BRICKS-3MF-26.47.md` (von docs-notes aus
`BRICKS-3MF-26.47.md`). 26.46 und alle älteren ZIPs/Audio bleiben erhalten.

## 26.45: Achsen-Diagnose und erweiterte Quellenprüfung

CALIBRATE_STEPS-Laufzeitfehler (falsche Sektionen/steps_per_mm/M92) repariert.
XYZ ist jetzt bewusst read-only: Abweichung und vorhandene rotation_distance,
keine Messdruck-Autokorrektur. LCD-Referenzeditor bewegt nichts mehr und plant
kein SAVE_CONFIG; Ergebnis/Hardwarehinweis auf dem Display. Quellensuche
rekursiv auf neuere Register/Codekommentare/Stubs erweitert, keine Kandidaten
pauschal erledigt. Neu geprüfte Befunde S45-01..05 samt Akzeptanz/Resten:
`docs-notes/ACHSEN-UND-QUELLEN-26.45.md` bzw. `ACHSEN-UND-QUELLEN-26.45.md`.
Alle REGISTER-/A38-/C39-/Analyse-Aufträge bleiben aktiv; weitere SD-Muster,
Settings/Resultatgültigkeit und Originalmontagen sind weiter Implementierung,
nicht nur Feldabnahme. 26.44 und ältere ZIPs unverändert erhalten.

## 26.44: FLOW-Startfenster gegen Legacy-Eingriff reserviert

Zusaetzlicher Schutz vor dem ersten _FLOW_SD_BEGIN: der native SD-Reader setzt
print_stats bereits vor der ersten Dateizeile auf printing und gibt den Reactor
frei. _STATE_WATCHER reserviert nun auch dieses kurze Fenster fuer FLOW, ohne
Legacy-Dialog/Heiz-/Homepfad einzuschieben. Eigener Negativmutationsnachweis;
aktive FLOW-SD-Suite jetzt 20 Methoden. 26.43 bleibt unveraendert archiviert,
26.44 ist das empfohlene Paket. Alle Grenzen/offenen Aufgaben aus 26.43 bleiben.
Details: `docs-notes/FLOW-START-26.44.md` bzw. `FLOW-START-26.44.md`.

## Stand 26.43: erster echter FLOW-SD-Stream, Abnahme bleibt geteilt

FLOW_PRINT_CREATE baut ueber dieselbe globale FIFO eine ausfuehrbare, versiegelte
SD-Datei mit eingefrorenen Werten. Expliziter LCD-Start (2x), frisches Mesh,
kooperatives Heizen, normaler print_stats/Layer/SD-Fortschritt sowie echte
Pause/Weiter/Z/Fan/Cancel-Routen und Cleanup implementiert. Die .42-Vorpruefung
und alle alten Muster bleiben erhalten. Details: `docs-notes/FLOW-SD-26.43.md`
(bzw. `FLOW-SD-26.43.md` innerhalb docs-notes).
**Keine volle C39-09..13-/Hardwareabnahme:** Homing/Mesh nur an nativen
Befehlsgrenzen abbrechbar, kein sofortiger physischer MCU-Stopp. Stationaere
Pause ohne Parken, Haftung/Probe/MCU-Nachlauf am Zielgeraet noch zu pruefen.
Andere Kalibriermuster weiterhin mit eigenem Altgeometrieorakel zu migrieren;
Material-/Hardwarevererbung und Resultatgueltigkeit separat. Alle aelteren
Analyse-/REGISTER-/Botanicals-/RC-/Audio-Auftraege bleiben offen.

## Aktueller Sicherungsstand 26.42: FLOW-Vorpruefung in der globalen Queue

Workspace unveraendert .41 vorgefunden, sauber auf dessen Main-Merge gefast-forwarded.
Neue FLOW_PLAN_CREATE-Anbindung beider Engines an echte FIFO/Idle/RAM/STOP samt
atomarem, nicht druckbarem Pruefpaket. LCD: Plan erstellen + Status/Entsperren,
Doppelklick bindet Parameter UND Hardware. Alter FLOW_TEST unveraendert per
Konsole erhalten, nicht mehr versehentlich direkter LCD-Druckstart.
**Noch kein Virtual-SD-Druckjob!** C39-09..13, Start/Mesh/Overrides, Z/Fan/Pause/
Cancel/Cleanup und alle alten Register-/Analyse-/Botanicals-/RC-/Audio-Reste
bleiben Implementierungsauftraege, nicht still auf Feldtests verschoben.
Details: `docs-notes/FLOW-QUEUE-26.42.md` bzw. `FLOW-QUEUE-26.42.md` in docs-notes.

## Sicherungsstand 26.41: Wiederherstellung und FLOW-Geometriepilot

Workspace erneut alt vorgefunden; zuerst gesichert, dann sicher auf .40/Main-Merge
fast-forwarded. Originaldateien dauerhaft unter `docs-notes/recovery-26.41/` und
Hashinventar erhalten, nicht blind zurueckspielen. Kein Reset/Force-Push.

`tools/r2_flow_plan.py` liefert eingefrorenen Parametersnapshot, gleiches hohles
FLOW-Messmuster plus kontaktierenden 2mm-Brim/50%-Erstschicht und Grenzpruefung.
**Nur Offline-Bibliothek, BLOCKED_INTEGRATION, keine druckbare Datei.** Aktiver
FLOW_TEST und beide Engines rufen sie noch nicht auf. Queue, sicherer Start/Mesh,
LCD- und echte Virtual-SD-Pause/Z/Fan/Cancel samt Cleanup bleiben zu implementieren.
C39-09..13 und der gesamte alte Backlog bleiben offen. Keine Hardwareabnahme.
Details: `docs-notes/FLOW-PILOT-26.41.md` (von docs-notes aus `FLOW-PILOT-26.41.md`).

## Verbindlicher Fortschrittszusatz 26.40 (historische Aufgaben bleiben)

Neue Katalogskripte sind ein zusätzlicher Auftrag und helfen der offenen
Originalteile-Beschaffung. Kein vorhandenes Häkchen/keine offene Position wird
dadurch automatisch umgestuft. Aktiver Umfang und verbleibende Einzelaufträge:
`KATALOGE-26.40.md`, `GENERATOR-GRUNDREGELN.md`, A38-Register und C39-Matrix.
A38-06-Teilpfad STOP/SKIP im Busy-Yield jetzt mit Gegenprobe repariert; übrige
Queue-/Lifecycle-/Druckkalibrier-Verträge weiter offen.

## Aktueller Ergänzungsstand 26.38 — 2026-11-30

Nutzerauftrag: auch unfertige/versteckte Aufträge unter `analyse/` nachverfolgen;
Botanicals **originalgetreu mit denselben Teilen und Montageergebnis**, keine
vereinfachte Ersatzversion. Der reguläre Export erzeugt deshalb nur explizite
BLOCKED_REFERENCE-Prüfberichte, solange Originalidentität/Teile/Montage fehlen.
Alte native Modelle und Daten bleiben erhalten, erfüllen diesen Auftrag nicht.

Aktive Aufgabenführung gemeinsam lesen:
`docs-notes/REGISTER-81-26.31.md` (ursprüngliche 81 Positionen),
`docs-notes/ANALYSE-RESTAUFTRAEGE-26.38.md` (24 Zusatz-/Restpakete),
`docs-notes/MASTER-TODO.md` (historische Detailforderungen/Entscheidungen).
Der neue Quellenindex erhält 1259 überlappende Belegdatensätze; das sind weder
1259 neue Aufgaben noch eine Einzelabnahme. Kein altes E/Checkbox-Häkchen
wird automatisch zum aktuellen Vollständigkeitsbeweis. Hardware-/D-Sperren
bleiben wirksam. ZIP/Commit/Push/Merge bleiben Pflicht bei jedem Sicherungsstand.
Nachweis: `docs-notes/RELEASE-26.38-VERIFICATION.md`.

---

# MASTER-TODO — alles, was der User verlangt hat (Stand: R2-2026-11-19.3 / V7, gemergt PR #26)

**Erledigt 2026-11-25 (PR #26 → main):** R284 Setup-Retry-Pfad · R285 Toolchain-Jobliste als LCD-State · R286–R288 Feldreport 17.11. (Textur-Label, Vase-E, Brick-Öffnungen — `r288_brick_openings_check.py`) · R289 Brick-Katalog 90 Codes (Baseplates/Gears/Achsen/Dome — `r289_brick_families_check.py`, `macros/19_bricks.cfg` synchron zu `BRICK_CATALOG`) · R290 vertikale Standing-Molds mit Auto-Split (`r290_vsplit_check.py`). Engine R2.85/R285 auf main; r81-Goldens V7-re-frozen (Stamp-Klasse, A/B bewiesen); alle 28 PDFs gegen .3 neu gebaut; macro_render 2141/2141.

**Diese Datei ist ab jetzt der einzige Ort, an dem Aufgaben stehen.** Wenn etwas
nicht hier steht, existiert es für die Arbeit nicht. Jede erledigte Zeile wird
abgehakt und mit dem Commit genannt, der sie erledigt hat.

**Befund 2026-11-18 (Quellen-Ordnung, vom Nutzer geklärt):** Maßgebliche Quelle ist `R2-D2 – Gesamtbriefing für die Coding-GPT.md` (STL-Export-Ergänzung §24 + Ergänzungen 20–31), Vorgängerfassung = `R2_Vollstaendiges_Startbriefing_Coding-KI_finalizedByGemini.txt` (STL dort §5.21), Masterkonzept = Grundgedanke, „Reverse Engineering von G-Code Geometrien.md“ = Detaildokument. `Master_Spezifikation.md` liegt nicht vor. `slicer-families.md` / `Potential performance& compatibility issues.md` bleiben ungeprüfte AI-Notizen — ohne Einzelverifikation kein Beleg. Alle sechs Uploads SHA256-geprüft; Gesamtbriefing-GPT neu ins Manifest aufzunehmen (Release-/Doku-Schritt, kein Produktcode).

**Erledigt 2026-11-18 (Fortsetzung, Branch `arena/4ea70100-...`):** **Gesamtumbau-Analyse fertiggestellt und als Release `R2-2026-11-18.2` / `V3` ausgeliefert** — `tools/gcode_re.py` (Unified Masterkonzept Pass 0–11, Schema `r2-re/2`): Vektor-Pass-6 (Online-Loop-Extraktion, Nesting per Point-in-Polygon, Hatch-Spacing), Pass-8 Feature-Scores v2 (Top-3, UNKNOWN/AMBIGUOUS, `calibrated: false`), Pass-10-Konservation (Zeilen + Filament Shadow↔Tracker, Ratio 1,0 am rose-Fixture), Pass-11 atomares Sidecar (read-only Quelle, SHA-256, kein Überschreiben ohne `--force`). `tools/test_gcode_re.py` 10/10. Gates: Makro 2103/2103, megatest 190/190, review_checks PASS, r91 PASS, r81 23/23 (stamp-class, A/B), r199 12/12. Kein Eingriff in den Druckpfad; Feldabnahme steht aus (Drucker nicht testbereit). Dazu `docs-notes/PRINTER-CFG-AUDIT-2026-11-18.md` (E1/E4 zu `position_min`/Probe — NUR Vorschläge, nicht angewendet). Report: `docs/RELEASE_R2-2026-11-18.2_REPORT.md`.

**Erledigt 2026-11-18:** Release **`R2-2026-11-18.1` / `V2`** gebaut und belegt
(Nutzer-Go 18.11.): R258 Option B (Kommentarzeilen-unabhängige TOTAL_LAYERS,
gemergt `ce0015a`), Versionsstempel in Code/Makro/Web/`GENERATORS_TOOLS.pdf`,
r81-Re-Freeze (mr01–13 stamp-only A/B, pr03/pr08 je 1 Zeile), Gates grün,
ZIP nur aus getrackten Dateien (ohne `analyse/`), SHA256 + r199 12/12 —
siehe `docs/RELEASE_R2-2026-11-18.1_REPORT.md`. Feldabnahme am Drucker steht aus.

---

## A. Blocker (ohne die ist das System für den User unbedienbar)

- [x] **A1 — Ordner-Zugriff vom LCD.** *(erledigt R249)* Klippers `vsdlist` zeigt nur das
      gcodes-Root, flach. Beim Antippen einer Datei aus `generated/`,
      `optimized/` usw. tut sich nichts. Der User MUSS alle Dateien und Ordner
      am Drucker erreichen können (gesetzte Anforderung seit .114).
      **Lösung (entschieden):** Symlinks im gcodes-Root auf die Generator- und
      Optimized-Ausgaben → Klippers Liste zeigt sie als normale Einträge,
      antippbar und startbar. Kein Dienst-Stopp, Rückweg = Symlinks löschen.
      *(Wichtig: `.gcode`-Ziel, nicht das Verzeichnis — `get_file_list()` prüft
      die Erweiterung des Symlink-NAMENS.)*
- [x] **A2 — Ironing-Flow zeigt 100 % statt des echten Werts.** *(erledigt R249)* `IR:` liest
      `ovf_ironing_flw|default(100)`. Der User will den Wert, der bei Ironing
      tatsächlich wirkt — nicht eine 100 %, die er erst überschreiben müsste.
      Dazu: im Ironing-Untermenü stehen ZWEI Flow-Werte (einer davon sinnlos) —
      einer fliegt raus.
- [x] **A3 — Quality-Fix / Speed-Fix sind invertiert.** *(erledigt R249)*
      Richtig ist: **Quality** = Oberflächen und Außenwände NIE kreuzen,
      dort Z-Hop UND Retract, quer durch Infill ist erlaubt/nur dort kein
      Z-Hop nötig. **Speed** = Travels direkt verbinden, kein Zickzack,
      Ironing überspringen, Düse darf über alles fahren.
      Umgesetzt ist derzeit das Gegenteil (Z-Hop aus + quer über die Fläche).

## B. Menü (Anweisungen, die ich nicht ausgeführt habe)

- [x] **B1 — Die vier Schnellzugriffe (Spd/Acc/PA/Flw per feat) eine Ebene
      HOCH.** Sie liegen jetzt in `Live > Motion > Velocity` bzw. `> Extruder`.
      Der User will alle vier direkt unter `Live Tuning` übereinander sehen,
      ohne die zwei Zwischenebenen. (Bisher habe ich nur Titelzeilen
      hinzugefügt — das ist NICHT die Anweisung.)
- [x] **B2 — Live > Features ausdünnen/entfernen.** *(erledigt R250: 175 Sektionen gelöscht, alle Pfade im Inventar-Test dokumentiert; die vier Schnellzugriffe decken alles ab)* Der User benutzt es nicht
      (nur als Notgroschen für den versteckten Ironing-Wert). Inhalt in die
      Schnellzugriffe konsolidieren, dann das Menü raus. 176 Sektionen stehen
      unverändert.
- [x] **B3 — Titel in den vier Schnellzugriffen** (`== SPEED ==`, `== ACCEL ==`,
      `== PA ==`, `== FLOW ==`). Erledigt in R248.
- [x] **B4 — FeatSpd/FeatAcc-Duplikate entfernt** (Wert steht in der
      Feature-Zeile der Liste). Erledigt in R248.
- [ ] **B5 — Feature per Wert 0 abschalten:** geprüft und ABGELEHNT, weil
      `M220 S0` den Drucker anhält bzw. PA/Flow-0 Sonderfälle sind.
      Stattdessen `FeatOn` neben dem Wert. (Dem User so erklärt.)


## G. TEXTUREN — der große offene Block (User-Befund 13.11., mit Beweis)

**Der Befund des Users, wörtlich:** „fast alle Texturen, die ich durchprobiert
habe, haben mich überhaupt nicht überzeugt … es sind einfach nur waagerechte
Linien in unterschiedlichen Abständen, die teilweise nicht mal die Geometrie
richtig halten … keine einzige Variation sieht auch nur annähernd wie
Baumrinde aus oder wie Holzdiele oder Parkett … irgendwas hast du verhauen."

**Er hat recht, und hier ist der Beweis** (alles in diesem Lauf gerechnet):
- Bild `docs/textur-matrix-ist.png`: alle 26 Muster, gezeichnet aus der
  Funktion `_build_patterns()` selbst (nicht aus einer Beschreibung). Ergebnis:
  RIDGES / FLUTED / BARK / PLANKS / FABRIC sind **senkrechte Streifen**, die sich
  nur in der Amplituden-Modulation unterscheiden. WAVES / HATCH / ROPE sind
  **diagonale Streifen** — dieselbe Familie. HEX / SCALES / FACETS / MACRAME /
  HONEYCOMB / BRICKS sind **Punktgitter-Varianten**. GLITCH ist kaputt (flaue
  Fläche mit einem harten Band). BARK ist „vertikale Streifen mit Rauschen" —
  keine Rinde. PLANKS ist „vertikale Streifen mit Stufen" — keine Diele.
- Messung am echten Objekt (Achteck-Zylinder aus dem Shape-Tool, Ihr V52-Fall):
  Textur auf **8 Vertices pro Lage** (Vase-Modus) = eine Sägezahn-Welle zwischen
  den 8 Ecken. Deshalb sieht der 3D-Viewer bei allen Presets „Wellen" statt
  Material. Mit dichterer Abtastung (1-mm-Segmente, 207 Punkte/Lage) kommen die
  Muster heraus — aber sie bleiben Streifen.
- Der R238-„AUTO TILT" macht es **schlimmer**: er kippt jede Streifen-Familie um
  2° und schiebt sie damit optisch in **eine** Diagonale. Genau die Beobachtung
  „die unterscheiden sich fast gar nicht".
- R224 hat mehrere Muster umgebaut, R238 den Tilt eingeführt — das sind die
  Kandidaten für „verschlimmbessert".

> **Evidenzhinweis 17.11.2026:** Die genannten `2102/2102`, `2101/2101` und
> `190/190`-Makro-/Megatestzahlen unten stammen aus früheren Branch-Ständen.
> Nach den späteren Paketen #9/#10 bestand `run_review_checks.sh` auf
> `8ea17fc`, aber der neu gestartete vollständige Makrotest brach in R175d vor
> Abschluss ab (kein PASS). Aktueller Nachweis-/Gap-Stand: `analyse/RELEASE-GAP-MATRIX.md`.

- [x] **G1 — 10 unterscheidbare, codebasierte Materialreliefs.** BARK wurde
      zu wandernden Rindenfissuren/Rippen, PLANKS zu Längsbrettern mit
      versetzten Stoßfugen, BRICKS zu klaren Mauerfugen, HONEYCOMB zu echten
      sechseckigen Zellen überarbeitet. Die Soll-Matrix
      `docs/textur-matrix-soll.png` wird reproduzierbar aus den echten
      Pattern-Funktionen durch `tools/texture_matrix_preview.py` gerendert;
      Kennzahlentest prüft zehn Materialfelder auf Unterscheidbarkeit und
      Seams. Belege: `tools/r238_field_check.py` (30 Checks), Makro-Batterie
      (2102/2102). **Grenze:** algorithmische Vorschau/offline; noch kein
      gedruckter Musterstreifen oder Hardware-Freigabe.
- [x] **G2 — AUTO TILT aus und optional schaltbar.** *(opt-in umgesetzt)*
      Textur-Engine startet mit 0°; `tilt=True` aktiviert die expliziten
      Musterwinkel (für alle 27 Muster explizit festgelegt). LCD-Schalter
      `Tilt: OFF/ON` speichert die Wahl, der Watcher reicht sie an beide
      bytegleichen Engines durch. Beleg: `tools/r238_field_check.py` 30/30;
      Makro-Batterie 2102/2102;
      `tools/run_review_checks.sh` PASS (Offline, keine Hardwareabnahme).
- [x] **G3 — 27 Material-Presets an die 27 Muster gekoppelt.** Jeder Look
      verwendet genau ein eindeutiges `texture_pattern` mit dafür gesetzter
      Größe, Z-Teilung, Tiefe und Seed; die sechs zuletzt ergänzten Muster
      `KNIT/FLUTED/BARK/SCALES/FACETS/MACRAME` haben eigene Presets erhalten.
      Doppelte Varianten wurden entfernt; die separaten FUZZY-Festpresets
      bleiben erhalten. Beleg: Makro-Batterie (Library-Coverage-Prüfung).
- [x] **G4 — Wandabtastung verdichten.** BUMPS unterteilt lange lineare
      Außenwandzüge vor dem Versatz auf max. 1,5-mm-Schritte; relative E wird
      restfehlerfrei verteilt, absolute E endet am Originalwert. Belege:
      `tools/r238_field_check.py` G4 (M82/M83), `macro_render_test.py`
      2102/2102, `megatest.py` 190/190. Hinweis: G-code wird absichtlich länger.
- [x] **G5 — Geometrie-Generatoren regressiv geprüft.** Die vorhandene Form-
      Prüfung bestätigt die Generator-Geometrie; frische Matrix über Generator ×
      Düsengröße × Bett × Parameter: `tools/r217_gen_matrix.py` 1423 Checks,
      0 Fehler. Offline-Beleg, kein Druck auf Hardware.

## H. RANGE / CAKE (Ursache gefunden, Beweis geliefert)

- [x] **H1 — „Range error" nach dem Cake-Tool.** *(erledigt V1)* Ursache belegt:
      `r2_cake.py` baut die Datei aus Bewegungssegmenten neu zusammen, reicht
      aber alle **Nicht-Bewegungs-Zeilen** unverändert in BEIDE Hälften durch —
      auch den `;LAYER_CHANGE / LAYER_MARK / ;Z:`-Block. In der U-File des Users:
      **5 Marker**, Kopf behauptet `TOTAL_LAYERS=700`, Körper läuft bis Z=116.5.
      Der Layer-Zähler und die Range-Liste beschreiben also eine Datei, die es
      nicht mehr gibt → jeder Bereich landet außerhalb → „Range error".
      **Fix:** `make_range` liest den R177-Kopf und lehnt eine Schnitt-Hälfte mit
      Marker/Klausel-Widerspruch ab — **mit** Ursache und Abhilfe im Text.
      **Prüfung:** `tools/v1_range_cause_check.py` (8 Prüfungen, 3 Fixpunkte +
      Gegenprobe: ohne die Sperre rutscht die Cake-Hälfte durch).
- [x] **H2 — Cake-Tool erhält die Schichtstruktur.** *(umgesetzt V1; offline
      verifiziert)* Schnitt-Marker und `_FILE_INFO TOTAL_LAYERS` werden pro
      Hälfte aus positiven Extrusionsschichten neu aufgebaut; geneigte Z-Züge
      und G17-Helices werden exakt geteilt. Beleg: `tools/test_cake_layers_h2.py`
      sowie `tools/megatest.py` (190 Läufe, 0 Fehler).
- [x] **H3 — Cake-Ausgabe nach Nutzerklärung umgesetzt (offline geprüft).**
      `PART=BOTH` erzeugt zwei eigenständige G-code-Dateien im `Cake/`-Ordner:
      `*_CUT-U.gcode` und `*_CUT-L.gcode`; jede Datei enthält genau eine
      Hälfte. Die obere Hälfte wird standardmäßig mit der Schnittfläche aufs
      Bett reorientiert (`REORIENT=1` als Default, weiterhin explizit
      abschaltbar). Die untere Hälfte wird nicht transformiert und bleibt an
      ihrer ursprünglichen Position. Ausgabe bleibt atomar und überschreibt
      keine vorhandenen Dateien. Belege: `tools/test_cake_layers_h2.py`
      (7 Tests; H3 ergänzt: obere Reorientierung, untere Originalkoordinaten,
      separate U/L-Dateien) und `tools/macro_render_test.py` (2101/2101).
      Offline-Codeprüfung; keine Drucker-/Hardwareabnahme.

## C. Feature-Erkennung / Tagging (Paket 4 umgesetzt; offline geprüft)

- [x] **C1 — Getaggte Dateien werden weiter geprüft.** Die optionale Vollstrom-
      Tag-Geometrie-Prüfung vergleicht Marker und beobachtete Bewegungen ohne
      frühes `APPLY_TYPE`-Abbrechen oder Dateiänderung.
- [x] **C2 — Schicht-Folge-Audit pro Druckeinheit.** Prüft S1–S5 und vermeidet
      Fehlalarme bei mehrlagigem Brim, sequentiellen Teilen und umwandeten Tops.
- [x] **C3 — Brim/Skirt pro Einheit.** Erste Extrusionsschicht der Einheit ist
      maßgeblich; durchgehende bettverankerte Brims sind erlaubt.
- [x] **C4 — Slicer-Aliase und Ausschlüsse.** Cross-slicer-Vokabular und
      Nichtdruck-Annotationen sind in der Klassifizierung erfasst.
- [x] **C5 — Tag ↔ Geometrie-Gegenprüfung.** Audit meldet G1–G6 nicht-destruktiv;
      die drei Feld-Fixtures und Generator-Beispiele laufen ohne Fehlalarm.
      Belege: `tools/test_postproc_c1_c5_and_jobs.py`,
      `tools/test_shadow_analysis_audit_v2.py`, `tools/run_review_checks.sh`.
      Offline-Checks, keine Live-Watcher-/Hardwareabnahme.

## D. Dokumentation (Handbücher + PDFs)

- [x] **D1 — MANUAL.md gegen den CODE prüfen, nicht fortschreiben.** *(erledigt 29.08., Werkzeug + Bericht)*
      `tools/r265_manual_check.py` prüft Index/Zahlen/Menüpfade/Variablen/Befehle,
      `tools/r266_manual_index.py` baut Kap. 25 aus den .cfg-Dateien neu.
      Befund + Behebung: `docs-notes/MANUAL-CODE-ABGLEICH.md`.
      Behoben: Index war 4 Releases alt (194/239/100 → **409 Einträge, 265 + 114
      + 30 Hooks**), 3 LCD-Anzeigenamen falsch (`ColorPicture`,
      `ArtisticStrings`, `PI SHUTDOWN NOW`), 5 r165-Verstöße in meinen neuen
      PDF-Bauern (handgetippter Versionsstempel) → r165 wieder `clean`.
      **Freigegeben und ergänzt:** Kap. 14 LIVE-Lüfterbedienung. Die frühere
      Behauptung „kennt LIVE nicht“ war überholt: eine Kurzbeschreibung
      stand bereits dort. Jetzt zusätzlich zeilenweise Bedienreferenz.

- [x] **D7 — Die vier großen PDFs auf ein gemeinsames Fundament.** *(erledigt V1, Commit folgt)*
      `tools/r2_pdf_kit.py` = ein Stilsatz für alle Hefte (DejaVu, Palette,
      `Doc` mit Versionskopf + Seitenzahl, `TBL/BOX/FORMULA/IMG`,
      `toolpath_fig/bar_fig/ladder_fig`). Darauf gebaut und **fertig**:
      - **D7a** `KALIBRIERUNG.pdf` — 14 S., 13-Sprossen-Leiter, Fehlerbudget-
        Formel, Materialtabelle aus `05_materials.cfg`, drei Wege, Prüfliste.
        `tools/make_calibration_pdf.py`. Alle Zahlen gegen den Code geprüft
        (u. a. Bett-Schrauben: Klipper-Kriterium `00:00`, **keine** eigene
        mm-Toleranz im Code → die frühere „0,1 mm"-Behauptung ist raus).
      - **D7b** `PREPRINT_LIVETUNING.pdf` — 22 S., Pre-Print (13 Zweige),
        Fixes mit Mathematik, Feature-Tagging **mit Messwerten aus einem
        echten Postprozessor-Lauf**, Live (17 Zweige), Ketten (Speed/Accel/
        Flow/PA/Lüfter/Temp), Profile, Ranking inkl. Toleranzen.
        `tools/make_preprint_pdf.py`.
      - **D7c** `POSTPROCESSING.pdf` — 15 S., Marker-Grammatik, `_FILE_INFO`,
        147 Feature-Namen, Zustandsmaschine, MCU-Budget-Mathematik,
        Fixes als Python, Nicht-Zähler-Brücke (45 Kanäle), Cake/Range-Regel,
        Messwerte. `tools/make_postproc_pdf.py`.
      - Reproduzierbarer Messkörper: `tools/samples/make_statprobe.py` →
        `statprobe.gcode` → echter Lauf → `statprobe_tagged.gcode`
        (104 Marker, 30 Schichten, MAXRATE 7,2 mm³/s).
      **Teilstand D7d (17.11.2026, späte Fortsetzung):** `GENERATORS_TOOLS.pdf` aus dem
      aktuellen Code neu gebaut — Versionskopf jetzt `R2-2026-11-13.1` (vorher
      handgepflegter Stempel `R2-2026-11-12.142j`, 12×), Textur-Zeile auf
      „27 Muster, 27 fertige Vorlagen“ (Codestand G1–G5). Inhalte/Umfänge
      unverändert (12 Seiten, 11 Generatoren, 14 Datei-Werkzeuge).
      Weiter offen: Modifier einzeln tief dokumentieren (Mathematik pro
      Modifier) — Umfang von D4, nicht mit diesem Rebuild erledigt.
      Offizieller D7d-Abschluss braucht noch die User-Durchsicht des PDFs.
- [x] **D2 — Textur-PDF erneuert.** `tools/make_texture_pdf.py` wurde nach
      G1–G4 neu gebaut; `TEXTURING.pdf` enthält 35 Seiten, Vorschauen aus den
      aktuellen echten Pattern-Funktionen und 27 materialgebundene Presets.
      Vorschaubilder sind ausdrücklich als Algorithmus-Simulationen markiert,
      nicht als Druckergebnis.
- [x] **D3 — Pro Generator eine wissenschaftliche PDF** (Vorbild:
      `TEXTURING.pdf`, `CUTSPLIT.pdf`): Funktionsweise, Parameter, Abläufe,
      Presets, Beispiel-Parametersätze mit erwartetem Ergebnis.
      **KOMPLETT ERLEDIGT R275 / R277 / R278 / R279 (alle 13 von 13 Einzel-
      Generator-PDFs fertiggestellt, D6-geprüft per Seiten-Render & mit
      Pure-Stdlib-Gates abgesichert):**
      - **R275 (1/13):** `MOLDS.pdf` (`tools/make_molds_pdf.py`, 11 S.) + Sammel-/
        Handbuch-Parität (`GENERATORS_TOOLS.pdf` 15 S., `MANUAL.md` §5.22 +
        416er Index, `MANUAL.pdf` 113 S.; Gate `r275_docs_mold_pdf_check.py` 15/15).
      - **R277 (Paket 1 — Bild-/Kunst-Generatoren, 5/13):**
        `STENCIL.pdf` (6 S.), `LITHOPHANE.pdf` (7 S.), `COLORPIC.pdf` (5 S.),
        `STRINGART.pdf` (6 S.) — Beleg: `tools/r277_d3_image_pdfs_check.py` 22/22.
      - **R278 (Paket 2 — Konstruktions- & Alltags-Generatoren, 9/13):**
        `BRICKS.pdf` (7 S.), `LABELS.pdf` (6 S.), `FRAMES.pdf` (5 S.),
        `PLOTTER.pdf` (5 S.) — Beleg: `tools/r278_d3_craft_pdfs_check.py` 25/25.
      - **R279 (Paket 3 — Werkstatt- & Grundkörper-Generatoren, 13/13 komplett):**
        1. `ANGLES.pdf` (`tools/make_angles_pdf.py`, 6 S.): Konkaves 6-Eck-Winkelpolygon
           (`30°..170°`) vs. `FLAT`-Stoßverbinder (`180°`, gespiegeltes Lochbild),
           `>= 3,0-mm`-Randgarantie (`d_max = min(width - 6, 10)`) + automatische
           Lochzahl-/Wandring-Reduktion, 2-Stufen-Senkung `CS` (`1,5×d / 2,0×d`) +
           R95-Bohrungs-Sperrkreise, ein-/zweistufige Eckrippen (`Gusset` / `Stepped`),
           `_poly_hatch()` (`max_conn <= 3,0 mm`), 5 gemessene Läufe.
        2. `CABLETIES.pdf` (`tools/make_cableties_pdf.py`, 6 S.): Band-Biegedehnung
           `ε_max = t_strap / (2·R_min)`, selbstskalierender `CLASSIC`-Kopf
           (`slot_w = width + 0,50 mm`, `+0,6 mm` versetzte 2-Lagen-Sägezähne,
           Decken-Sperrklinke `Pawl`) vs. wiederlösbare `LOOP`-Schlaufe + seitliche
           45°-Rastperlen (`+0,5 mm/Seite`), selektiver Kopf-Brim, R96-Schlitzwächter,
           R197-ehrliche `TYPES=` & `TIE_1..TIE_n`-Einzelobjekte, 5 gemessene Läufe.
        3. `GASKETS.pdf` (`tools/make_gaskets_pdf.py`, 5 S.): Nahtlose archimedische
           Spirale `band_pts()` (`Δr = 0,95·wid`, alternierender Schichtaufstieg,
           0 Radialnähte), `FLAT` vs. `NUT`-Doppellippe (`2× 30 %` Lippen + `40 %`
           Nut -> exakt `A_NUT = 0,60·A_FLAT`, `+66,7 %` Flächenpressung), Stegbreiten-
           Wächter + ehrlicher `NUT->FLAT`-Fallback, R96-Nutsperrscheibe, 15-%-Fluss-
           Spiral-Ironing, 5 gemessene Läufe.
        4. `GEOMETRY.pdf` (`tools/make_geometry_pdf.py`, 5 S.): `TRIANGLE`, `SQUARE`,
           `POLY` (`3..12`) & `CYLINDER` (`48` rund / `3..64` Seg.) mit kippfreier
           Startphase `a_0`, affinem `_ngon_inset()`, echter 3D-Spiralvase (`Walls = 1`,
           stetiger Z-Anstieg, 0 Retracts, R217-ehrliche `TYPES=`) sowie zweistufigem
           45°-Diagonal-Brückentest `make_bridge()` (`L_max = min(u_w-t, u_h-t)·√2`,
           erzwungener `>= 10-mm`-Luftspalt zwischen `BRIDGE_LONG` und `BRIDGE_SHORT`),
           6 gemessene Läufe.
        Beleg: `tools/r279_d3_workshop_pdfs_check.py` 25/25.
- [x] **D4 — Pro Modifikator (Pre-Print-Geometrie-Tools) eine PDF** mit der
      Mathematik dahinter — so erklärt, dass man blind am Drucker arbeiten kann.
      **ERLEDIGT R276:** Alle fünf bisher fehlenden Pre-Print-Geometrie-Modifikatoren
      unter `Pre-Print > Tools` besitzen nun neben `TEXTURING.pdf` und
      `CUTSPLIT.pdf` jeweils ihr eigenes Mathematik- & Blindbedienungs-Fachheft
      auf Basis von `r2_pdf_kit.py` (dynamischer `R2VER`-Stempel, live aus
      `menus/lcd_menues.cfg` gelesene Menüzeilen, sämtliche Abbildungen und
      Referenztabellen zur Bauzeit aus echten Engine-Läufen berechnet):
      1. `SCALE.pdf` (6 S., `tools/make_scale_pdf.py`) — anisotrope XY-Skalierung,
         lineare Z-Taper-Interpolation auf `[ezmin, ezmax]`, Richtungsfaktor
         `k_E(θ, z) = (L'/L)·(w'/w)`, G2/G3-Ellipsensehnen, physikalische
         0,4-mm-Düsengrenzen, Rasten- & Kopfrechenregeln.
      2. `TWIST.pdf` (6 S., `tools/make_twist_pdf.py`) — `SO(2)`-Helixrotation,
         Isometrie-Beweis (`det R = +1 -> E verbatim`), Umkreis-Bettwächter
         `2·R_circ`, Überhang-Nomogramm & Kopfrechenformel `|DEG|_sicher ≈ 63·H/r`.
      3. `MIRROR.pdf` (5 S., `tools/make_mirror_pdf.py`) — In-Place-Spiegelung
         um eigenes Zentrum `(c_x, c_y)`, BBox-Selbstinvarianzbeweis, G2/G3-
         Chiralitätswechsel, R239-KAMP-`POLYGON=`-Regel & R224 `OBJ=<Name>`.
      4. `RANGE.pdf` (6 S., `tools/make_range_pdf.py`) — `Stop@` vs.
         `make_range()`, globale `Δz`-Bettankerung, höhentreue R224-In-Window-
         Ersetzung (`inside=1`) zum nahtlosen Stapeln, `FOOTPRINT` vs. `OUTLINE`
         + Nabenloch, `O(1 Layer)`-Streaming & Messschieber-zu-Schicht-Kopfrechnen.
      5. `TOOLCHAIN.pdf` (6 S., `tools/make_toolchain_pdf.py`) — Operator-
         Komposition `(T_n ∘ ... ∘ T_1)(G_0)`, Kommutatorbeweis `[R(α), S] != 0`
         (`Scale -> Twist != Twist -> Scale`), kanonische 5er-Reihenfolge,
         `r2-toolchain/1` & §22.4 atomare `Vnn_`-Übergabe sowie Abgrenzung zur
         Laufzeit-Translation `Offset X/Y/Z` (`SET_GCODE_OFFSET`).
      Zusatzfund & Fix durch die D6-Echtlauf-Messung in R276: In `apply_twist()`
      und `apply_mirror()` (`tools/r2_postproc.py` + `r2_postproc_next.py`)
      wurden `last_e`/`new_e` auf `M82`-`G1`-Zügen vor `G2/G3`-Bögen nicht
      nachgeführt (E-Sprung am Bogen), einachsige `G1 X...`-Züge in `apply_twist`
      sowie das Header-`EXCLUDE_OBJECT_DEFINE` bei `apply_mirror(..., obj=...)`
      abgesichert — jetzt `ΔE = 0,00000 mm` exakt. Beleg:
      `tools/r276_d4_modifier_pdfs_check.py` 22/22.
- [x] **D5 — Kreativ-PDF „On-Machine Design Studio for Creative Freedom"** *(erledigt
      2026-11-18, Commit `9468051`)*: Titel gesetzt, neue Kapitel Modellbau
      (Toleranzen, Doppel-Durchgang ehrlich), Deko-Sets (Varianten-Strategie),
      Doppel-Durchgänge (geht / geht bewusst nicht), Fehlersuche und
      Optimierung (Symptom → Ursache → Werkzeug), plus bisherige Zwölf
      Rezepte / Material-Licht-Wandstärke / Bewusst-nicht-tut. Schlusssatz
      verbatim: *kein PC, kein 3D-Programm, keine KI — nur ein Drehrad.*
      `CREATIVE_POSSIBILITIES.pdf`, 10 Seiten (vorher 7), TOOLS_INVENTORY
      nachgezogen.
- [x] **D6 — Bilder-Regel (verbindlich):** keine Fantasie-Grafiken. Jede
      Anschauung muss aus den tatsächlichen Parametern und dem echten
      Algorithmus abgeleitet sein, Rechtschreibung im Bild korrekt.
      *(Laufende Dauerregel; in R275–R279 für sämtliche 13 D3-Generator-PDFs
      und sämtliche 5 neuen D4-Modifikator-PDFs zu 100 % eingehalten, aus
      echten Engine-Läufen erzeugt und Seite für Seite visuell per PNG-Render
      gegengeprüft.)*

## E. Crash / MCU-Shutdown (offen)

- [ ] **E1 — Shutdown: NEUE BEWEISE aus dem .142g-Feldlog (12.11., 01:36).**
      Der Shutdown kam diesmal **beim Homing des Print-Starts**, nicht am
      PRINT_END: `G28` → Z-Homing über den Probe → **4× „No trigger on probe
      after full movement"** (Probe hat NICHT ausgelöst, Düse lief auf Z=-6.0
      — Position steht im Log) → 0,47 s Reactor-Block (Stack: Output-Effekt
      `_pollProgress`/`_getFrames`, Menu-Dispatch, TMC-Enable, delayed_gcode)
      → `MCU 'mcu' shutdown: Timer too close`. Der MCU war dabei **nicht**
      ausgelastet (`mcu_awake=0.015`, `sysload≈0.5`) — der Host hat in
      Schüben gequeued (`buffer_time` bis 3,667 s). Zwei getrennte Baustellen:
      (a) **Probe/Hardware** (PC14 mit `^!`, Deploy über PA1 + `G4 P750`) —
      ohne Trigger ist kein Druckstart möglich; (b) die Host-Seite
      (Output-Effekt + Menü im selben Fenster). Auto-Recovery hat gegriffen
      (94 s). Nächstes: Probe-Zweig im Print-Start sauber abbrechen und die
      Output-Last während Homing weiter senken.
- [x] **E2 — Input Shaper ohne Beschleunigungssensor.** *(erledigt R251)*
      `CALIBRATE_SHAPER` verlangt `[resonance_tester]` + Sensor; `[input_shaper]`
      allein reicht nicht. Der manuelle Override (`ishaper_ov_*`, überlebt
      Neustarts) hatte KEINE Menüzeile → für den User unerreichbar.
      **Gelöst:** Maintenance > Vibration Cal. > **Manual** — Statuszeile (was
      Klipper JETZT fährt + Override-Zustand), pro Achse `Override: ON/off`,
      `Shaper` (ZV/MZV/EI/2HUMP_EI/3HUMP_EI oder `printer.cfg`), `Freq`
      (5–200 Hz, Schritt 0,5). Neues Makro `SHAPER_MANUAL` (live setzen +
      Boot-Override speichern, `TYPE=CONFIG` holt Typ+Freq+Damping aus
      printer.cfg zurück, `ON=0` = Override aus, ohne `[input_shaper]` klare
      Meldung). Dazu **ShpOff** wieder am LCD: Live Tuning > Spd per feat,
      Zeile direkt unter FeatOn — schaltet den Shaper für das Feature, das
      GERADE druckt (B2 hatte dem Schalter das Zuhause genommen).

- [x] **E3 — Stummschaltung im Sondenfenster.** *(erledigt V1/`.142m`-Code)*
      6 von 8 Shutdowns lagen auf dem `[safe_z_home]`-XY (115,115) mitten in der
      Sondenabfahrt; im Send-Queue-Dump derselben Sekunde die Ausgangsübertragung 3x in
      12 ms, dazu `tmcuart` und `st7920`; davor `Neopixel update did not
      succeed`, `bytes_retransmit=85`, `buffer_time=0`. Quiet-Schaltungen schalten die
      Animation für die Dauer der Bewegung stumm (G28, Mesh, Schrauben,
      PROBE_CALIBRATE), `_STATE_WATCHER` heilt eine hängende Stummschaltung.
      Prüfung: `tools/r257_crash_guard_check.py` (15 + 7 Gegenproben) und
      7 Funktionstests in der Batterie. **Am Drucker noch nicht bestätigt.**
- [ ] **E4 — Sonde löst nicht aus, Düse fährt auf Z = −6.** `[stepper_z]
      position_min = -6` in der Feld-`printer.cfg`; Vorschlag `-2`. Nicht ohne
      den User geändert (seine Datei).



## I. STL-Export (Nutzer-Go 2026-11-18 — zuerst Bestandsaufnahme, dann Tests, dann Fix)

- [ ] **I1 — STL-Export funktionsfähig machen (Briefing §24).**
      Reihenfolge verbindlich: (1) Bestandsaufnahme erledigt —
      `analyse/STL-EXPORT-AUDIT.md` (Ablauf, Risiken, Testlücken,
      Orakel-Testplan Phase 2–4); (2) Phase 2: Orakel-Kit
      (`analyse/stl_oracle.py`: STL-Parser, bbox, Volumen, Winding,
      Degenerate/Duplikate, Komponenten) mit synthetischen Fixtures
      (Quader, Vase, by-layer) — **offline möglich, kein Drucker nötig**;
      (3) Phase 3: Root Cause in `_stl_export` belegen, minimale Fixes,
      Regression über `rose_215c_pla` + synthetische Fälle;
      (4) Phase 4: Feldabnahme nur mit Nutzer (2 Programme, Reimport,
      Reslice) — Ergebnis `docs/STL-EXPORT-ABNAHME.md`.
      Verboten vor Phase-3-Evidenz: Refactor/Ersatz des Exporters.
- [x] **I2 — Nahtlose Agenten-Übergabe.** `AGENTS.md` (Repo-Root) als
      verbindlicher Einstieg (Aktueller Stand, Regeln, Quellen-Hierarchie,
      Release-Prozess); `analyse/uebergabe-quellen/` mit `.gitignore`
      (Quellen lokal, nur SHA256SUMS getrackt) + Manifest aktualisiert
      (Gesamtbriefing-GPT, my_printer.cfg.txt); `UEBERGABE.md` §6 zeigt auf
      `AGENTS.md`; UEBERGABE-Historie bleibt als datierter Verlauf.
      V1-UPDATE-ZIP gefunden (Nutzer), verifiziert (167 Einträge, kein
      analyse/, interner Versionsstempel R2-2026-11-13.1) — Ablage
      `releases/klipper-e3-r2d2-UPDATE-R2-2026-11-13.1.zip` (6234496e…),
      nicht im Repo.

## G. Feld-Abnahme-Checkliste (Drucker im Umbau — bei Bereitschaft vortragen)

*(User-Direktive 2026-11-18: Punkte merken, erst liefern, wenn der Drucker
wieder bereit ist. Nichts hiervon ohne Go.)*

- [ ] **Release-Feldabnahme:** Layer-Anzeige nach Update (R258 Option B —
      kommentarlose Dateien zählen `rises + big_rises + 1 + bed_returns`;
      kommentierte Dateien behalten die Slicer-Anzahl).
- [ ] **3× Z-Homing + 1× Mesh 5×5 + SCREWS_TILT_CALCULATE** — Vorbedingung
      für E1/E4.
- [ ] **E1/E4:** `printer.cfg`-Vorschläge (`position_min = -2`,
      `G4 P750`, speed 100) NUR nach separatem Go + Test-Fenster.
- [ ] **E3 bestätigen:** Stummschaltung im Sondenfenster am realen Druck.
- [ ] **Textur-Streifen** drucken (BARK / PLANKS / BRICKS / HONEYCOMB /
      27 Vorlagen) und Muster sichtbar prüfen.
- [ ] **Erster echter Cake-Schnitt** (reorient: Schnittfläche auf Bett) +
      Ausschnitt-Range-Test des Ergebnisses.
- [ ] **Live-Watcher / Feature-Erkennung** auf einer echten Datei.
- [ ] **Shutdown-Feldlog** prüfen, falls E1 sich wiederholt (.142g, 12.11.).
- [ ] G/H/C-Sektionen: alle „offline geprüft“-Vermerke am Drucker nachholen.

## F. Erledigt (mit Beleg)

- [x] **R264 — PDF-Pflege V4 (19.11.2026).** Die drei versions-/inhaltstragenden
      PDFs nachgebaut: `MANUAL.pdf` (stempelaktuell R2-2026-11-18.3, Kap. 5.21
      Toolchain drin), `GENERATORS_TOOLS.pdf` (13 Seiten, 15 File-Tools:
      Toolchain-Block neu; alle LCD-Pfade von „Mods" auf den echten
      Anzeigenamen „Tools" berichtigt — 14 Stellen), `CREATIVE_POSSIBILITIES.pdf`
      (11 Seiten, 13 Rezepte: „Die Effektkette — ein Preset, ein Guss" neu,
      V4-Stempel, 9 Pfad-Fixes). TEXTURING/FEATURE_TAGGING/DISPLAYS/CUTSPLIT
      unverändert (keine Versionsstempel, kein Inhaltsdrift). Beleg:
      Builder-Läufe `[ok] … 13 pages/11 generators/15 tools` bzw. `11 pages,
      13 recipes`; TOOLS_INVENTORY-Zeilen aktualisiert.

- [x] **R252 (.142h) — Postprozessor-Umschalter + Log-Paket.** Auf Anweisung:
      den laufenden Postprozessor NICHT umbauen, sondern kopieren
      (`tools/r2_postproc_next.py`, byte-gleich) und einen Schalter ins
      Systemmenü (`System > PP engine`, `pp_engine` in der variables-DATEI,
      Handover über runpy, Fallback + 15-min-Bremse, `--engine=stable`).
      Dazu `tools/r2_collect.py` (Beweispaket) mit LCD-Zeile
      `System > Diagnostics > Log pack`, Ablage in `crash_archive/` als
      `.txt` + `.txt.gcode` (Mainsail listet nur „druckbare" Dateien),
      Scan-Guard im Postprozessor, Doku (Symlink-Kapitel, 19a2, 19a3).

- [x] SD-Browser geparkt (`SD_BROWSER_ON = False`), Klippers `vsdlist` zurück;
      live geprüft: 0 `_SDM`-Queries, 0 `sd_*`-Pushes. → **aber A1/A2 offen,
      die Ersatzlösung ist noch nicht bedienbar.**
- [x] Optimized + Generated als Untermenüs unter SD Card.
- [x] B3, B4 (Titel + Duplikate).
- [x] Gates: macro_render 2052/2052, r166 OK, r142 142/0, r165 clean,
      r81 23/23, r199 18/0.
- [x] R250: Gates macro_render 2070/2070, r166 OK, r142 142/0, r165 clean,
      r81 23/23 (neu gefroren), r199 30/0.
- [x] R251: Gates macro_render 2080/2080, r166 OK (2722 Sektionen), r142 142/0,
      r165 clean, r81 23/23 (neu gefroren).
- [x] R252: Gates macro_render 2092/2092, r166 OK (2732 Sektionen), r142 142/0,
      r165 clean, r81 23/23 (neu gefroren, A/B bewiesen).

### Fortsetzungsstand: Gesamtprüfung B/C

- [x] **Gesamtbriefing §20–28 einzeln gegen Implementierung und Tests abgeglichen (erledigt R280, Beleg: `analyse/GESAMTBRIEFING-ABGLEICH-20-28.md`).**
      Paragraf-für-Paragraf-Matrix für **§§ 20–29** (`R2-D2 – Gesamtbriefing für die Coding-GPT.md`, Zeilen `1155–2444`) sowie Einzelprüfung von `GCode_Reverse_Engineering_Masterkonzept.md`, `Reverse Engineering von G-Code Geometrien.md`, `slicer-families.md` und `Potential performance& compatibility issues.md` gegen aktuellen Produktcode und Batterien:
      - **§20 Toolchain:** `r2-toolchain/1`, `plan_chain`/`run_chain`, §20.2 Eingabeverbot, §20.3/§22.4 Temp-Handoff und 7 kettbare Tools (`range/scale/twist/mirror/texture/mold/mold_blank`) erfüllt (`E`); interaktiver LCD-Ketteneditor gemäß Nutzerentscheid K3 bewusst dateibasiert (`D`).
      - **§21–§22 Ausgabemodi & Queue:** `SAVE/PREVIEW/QUEUE`, nicht-destruktive `Vnn_`-Ableitungen für alle Generatoren/Modifikatoren/Ketten, `validate_job_output`, `gen_busy`-Sperre an allen 4 Druckstart-Einstiegen (K4), `ram_min_mb=60` und alle 50 `NONCE_KEYS` geprimet & im Druck eingefroren (`E`); historisches In-Place-Tagging von `process()` als bewusste Bestandsregel (`r81`) separat dokumentiert.
      - **§23 Objektmodell:** `apply_mirror(..., obj=...)` beherrscht Einzelobjekt-Spiegelung ums eigene Objektzentrum (`E`); `Scale`/`Twist`/`Texture` wirken aktuell noch plattenweit ohne `OBJ=`-Auswahl (`G`/`DEFER`).
      - **§24 STL-/OBJ-Export:** 16 Offline-Module mit 172 CI-Tests + geschlossene Rose-Vase (`22.266` Dreiecke, `0` Selbstschnitte, `4.810,105 mm³`); Umbau des aktiven `_stl_export` gemäß Nutzerentscheid **J1** zurückgestellt (neue Richtung: Punktwolke + Haut spannen).
      - **§25–§27 Extrusionskompensation, Texture & Range:** Richtungs-/Breitenfaktor `k_E(θ, z)` in `Scale`, `SO(2)`/`O(2)`-Isometrie + R276-`M82`-Bogen-Fix in `Twist`/`Mirror`, `R266`-Deep-Relief-`L_neu/L_alt` + R224-Innenwandführung + 55 Muster in `Texture` sowie H1–H3 Cake/Range-Reparatur vollständig verifiziert (`E`).
      - **§28 Reverse Engineering & Slicer-Familien:** `gcode_re.py` (`r2-re/2`, Pass 0–11, read-only Sidecar, `calibrated: false`, `UNKNOWN/AMBIGUOUS`) + `TYPE_MAP` (217 Aliase → 17 Rollen) + 4 Feld-Fixtures (`Orca`, `SliceBeam`, `Kiri:Moto`) + 13 synthetische Dialekt-Familien verifiziert; exotische Slicer ohne echte Voll-Fixtures ehrlich auf `VERIFY` belassen. Alle 8 Risikogruppen aus `Potential performance& compatibility issues.md` einzeln gegengeprüft.
- [ ] STL: bestehende Regressionstests ausführen, Mesh-Prüfung ergänzen;
      Offline-Prüfer `tools/stl_audit.py` umgesetzt, 5 Mesh-Tests und 3
      E-State-Tests bestanden. Zwei gestapelte Bahnen reproduzieren 2 doppelte
      Flächen / 5 nichtmannigfaltige Kanten. Noch kein Exporter-Fix.
      Vorherige Aussage „keine Regression-Fixtures“ ist zu pauschal:
      `tools/test_stl_extrusion_state.py` enthält synthetische Regressionen.
- [x] Quellen-Verfügbarkeit: sieben vorliegende Originaldokumente inklusive
      printer.cfg ins Repo aufgenommen, Manifestgleichheit geprüft und nach
      Zugangsdaten-Schlüsselwörtern durchsucht (keine Zugangsdaten gefunden).
      Ältere nur im Manifest genannte, fehlende Dateien bleiben als fehlend erkennbar.

MANUAL.md aktualisiert; PDF-Ausbau zurückgestellt. r142 mit installiertem
Wörterbuch: Exit 0, 0 Verdachtsfälle. Keine neue Hardware-Abnahme.

- [x] **I1 Teilbaustein Kontur-Oberfläche:** `tools/contour_mesh.py` +
      `tools/test_contour_mesh.py` (Commit mit Betreff
      `feat: add bounded contour surface foundation with analytic mesh tests`).
      6/6 Tests; Quader, konkaves L, Orientierung, ungültige Konturen,
      Float32-Kollaps. Experimentell, kein Eingriff in aktiven Exporter.
- [ ] **I1 Integration:** wechselnde Layerkonturen und
      Linienbreitenkorrektur; erst danach G-Code-Anbindung. Nicht mit einem
      fertigen STL-Export verwechseln. Belege/Grenzen im STL-Audit.

- [x] **I1 Durchgangslöcher:** explizite, getrennte Lochkonturen im
      experimentellen Prisma-Baustein (Commit-Betreff `feat: preserve through-holes in contour surfaces`).
      Sichtbare Brücken nur zur Deckeltriangulierung, Innenwandnormalen ins
      Loch; Flächenerhaltung geprüft. 11 Konturtests inklusive drei Löchern
      in neun Parameterkombinationen, Euler-Topologie und Fehlereingaben.
      Dazu 5 Mesh- und 3 E-State-Tests bestanden. Aktiver Export unverändert.

- [x] **I1 eingeschränkter Schicht-Loft:** `loft_mesh` verbindet positiv
      gleichförmig skalierte/verschobene Konturen über 2–64 Höhen, inklusive
      Durchgangslöchern, ohne interne Deckflächen. Commit-Betreff
      `feat: loft scaled contour sections without internal caps`.
      16 Konturtests + 5 Mesh- + 3 aktive E-State-Tests bestanden.
      Kein allgemeines Layer-Matching und keine produktive G-Code-Anbindung.

- [x] **I1 normalisierte G-Code-Kandidaten:** `tools/gcode_contours.py`
      liest über `r2_shadow.Shadow`, hält Konturpunkte, Z, Quellenzeilen,
      Tool und kommandiertes Filament fest. 7 Integrationstests bestanden.
      Commit-Betreff `feat: extract provenance-bearing contour candidates from shadow moves`.
      Keine physische Kontur-/Feature-/Lochbehauptung, keine STL-Ausgabe.
- [ ] **I1 Feldintegration:** Rose liefert im strikten Parsermodus 0 Konturen
      und 148529 unbekannte Records. Gründe/Modalzustände belegen; nicht mit
      pauschalen Annahmen freischalten. Linienbreitenkorrektur und Zuordnung
      von Modell/Hilfsgeometrie weiterhin offen.

- [x] **I1 Rose-Parserdiagnose:** optionales, im Bericht ausgewiesenes
      `--klipper-passive` nutzt den bestehenden Shadow-Klipper-Modus.
      Unbekannte Records 148529 → 1 (START_PRINT); 45285 nichtplanare
      Extrusionsbewegungen, weiterhin 0 exakte Konturen. Keine Startzustände
      geraten. Feed-only/identische Positionsbefehle trennen Ketten nicht mehr.
      12 Integrationstests inklusive unveränderter Rose-Datei bestanden.
      Commit-Betreff `fix: diagnose Klipper contour state and preserve feed-only continuity`.
- [ ] **I1 nichtplanare/offene Pfade:** für Rose belegte Strategie entwickeln;
      keine stillschweigende Z-Quantisierung oder Nahtschließung.

- [x] **I1 Bahnevidenz:** begrenzter Streaming-Sammler für vollständige
      planare/nichtplanare Extrusionsketten ohne Punktwolke. Rose: 708 Pfade,
      137975 Segmente, 228 nichtplanar, 336 kleine XY-Endlücken ohne 3D-Schluss.
      5 neue Tests und 36 bestehende bestanden; reale Zahlen regressiv geprüft.
      Commit-Betreff `feat: measure nonplanar extrusion paths without geometry repair`.
- [ ] **I1 Naht-/Spiralrekonstruktion:** explizites Fehlerbudget und Herkunft
      für jede geometrische Annäherung; Brim/Support/Modell getrennt behandeln.

- [x] **I1 begrenzte planare Nahtvorschläge:** `seam_reconstruction.py`,
      CLI `--seam-gap-mm`, nur explizite Schlusskante; vorhandene Punkte
      unverändert. Nichtplanare/ungültige Pfade abgelehnt. 6 neue Tests,
      41 bestehende plus 10 RE-Tests bestanden. Rose bei 0,1 mm: 55
      Vorschläge inklusive Brim, höchstens 32 gespeichert; kein STL.
      Commit-Betreff `feat: propose planar seam closure within explicit distance budgets`.

- [x] **I1 Marker-Provenienz:** `contour_context.py`, dateilokale
      EXCLUDE_OBJECT_START/END-Zuordnung inklusive Quellenzeile. Fehler/
      unbekannte Befehle löschen Zugehörigkeit; Features nicht über Objektgrenzen
      übernehmen. Hilfsgeometrie-Hinweise ausdrücklich ausgeschlossen,
      Außenwandhinweise bleiben unverifiziert. 5 neue Tests + 57 bestehende
      lokal bestanden. Commit-Betreff `feat: retain conservative object and feature provenance for contour proposals`.

- [x] **I1 physischer Konturbaustein:** `physical_contours.py`, konvexe
      konstantbreite Konturen mit expliziter Außen-/Lochrolle. Gehrungslimit
      und Kollapsprüfung; keine stillen Konkavitäts-/Breitenannahmen.
      Stadium-Querschnittsformel getrennt von Geometrie. 7 neue Tests,
      einschließlich Offset→Loch-Prisma→STL→Volumenprüfung, plus 62 bestehende
      bestanden. Commit-Betreff `feat: add explicit bead-width and convex physical contour estimates`.
- [ ] **I1 physische Integration:** reale effektive Extrusion, Schichthöhen,
      variable/konkave Breiten, Objektgeometrie belegen; neue API bleibt
      experimentell und ersetzt keinen aktiven Export.

- [x] **I1 durchgängige Offline-Prismavorschau:** `contour_preview.py`,
      G-Code→Vorschläge→explizite Auswahl/Breite/Z→Offset→Prisma→STL-Prüfer.
      Pflicht-Provenienz .stl.json, keine Überschreibung. Hilfsgeometrie,
      unklare/abweichende Objekte, falsche Ebenen und Tools abgelehnt.
      6 neue Tests, 75 gesamt lokal bestanden. Commit-Betreff
      `feat: connect G-code contour proposals to audited experimental prism previews`.
      Nicht als automatische Modellrekonstruktion oder fertiger Export bezeichnen.

- [x] **I1 konkave topologieerhaltende Offsets:** L-/U-förmige Ringe
      zulässig, solange Gehrungslimit, Eckorientierung und einfache
      Polygonform erhalten bleiben. Zusammenfallende Kerben/Arme, Umkehr- und
      Durchdringungsfälle werden abgelehnt statt repariert. 5 neue Tests
      (analytische Flächen, L-Loch-Mesh, G-Code→Prismavorschau, CLI-lose
      Kompabilität), 80 gesamt lokal bestanden. Commit-Betreff
      `feat: support concave centreline offsets that preserve ring topology`.

- [x] **I1 Mehrfachinseln:** `prism_set_preview` + CLI `--group` für mehrere
      Ringgruppen in einer STL. Getrennte Schalen, paarweise disjunkte XY-
      Boundingboxen, Komponentenzahl = Gruppenzahl. Gruppenintern gleicher
      Objektmarker/Ebene/Tool; gruppenübergreifend verschiedene Objektnamen
      erlaubt und protokolliert. 7 neue Tests, 87 gesamt lokal bestanden.
      Commit-Betreff `feat: preview multiple disjoint prism islands from one report`.

- [x] **I1 Ebenenstapel (identische Outlines):** `stacked_prism_preview`,
      Schichten mit exakt gleichen Offsets über kontiguierliche Bänder zu
      einem Prisma über die Gesamthöhe. Quellzeilen jeder Schicht bleiben im
      Bericht. Abweichende Outlines/Lücken/Überlappungen/nicht steigende
      Ebenen/Toolwechsel abgelehnt. 5 neue Tests, 92 gesamt lokal bestanden.
      Commit-Betreff `feat: stack identical layer outlines into single prisms`.
      Weiter offen: Outline-Übergänge zwischen Schichten (Bool-Operationen),
      CLI-Stapel, reale Breiten-/Höhenherkunft.

- [x] **I1 Ebenen-/Breitenevidenz:** `plane_statistics` pro Objekt aus
      gemessenen Extrusions-Z-Ebenen (Abstände sind Evidenz, keine verifizierte
      Schichthöhe/Erste-Schicht-Versatz); `--assume-layer-height-mm` liefert
      Stadion-Breitenschätzungen mit measured=false und Rollen-Min/Max.
      Rose-Regression: 7 Ebenen je Objekt, Abstände {0,2:5, 22,8:1},
      Außenwandbreite 0,322–0,910 mm unter Annahme 0,2; Vase-Modus bestätigt.
      5 neue Tests, 97 gesamt lokal bestanden. Commit-Betreff
      `feat: measure layer plane spacing and explicit-assumption widths`.

- [x] **I1 Spiralringe (expliziter Vertrag):** `spiral_rings.py`, Ring je
      voller Umdrehung aus N Sehnenproben bei fortlaufenden Höhen; Pitch ist
      Aufruferangabe (eine volle XY-Umdrehung), Ringpunkte mischen Höhen im
      Band. Kollineare/ungültige Ringe, nichtmonotone Höhen, Budgetüberschreitung
      abgelehnt; unvollständige Schlussumdrehung wird verworfen und gezählt.
      6 neue Tests mit synthetischen Helix-Orakeln (binär-exakte Abtastung,
      Radien-/Bandprüfungen), 103 gesamt lokal bestanden. Commit-Betreff
      `feat: sample monotonic spiral walls into per-revolution rings`.
      Weiter offen: Punktretention langer realer Spiralpfade (Rose: längster
      Pfad 602 Punkte übersteigt die 257er-Nahtretention), Breitenanwendung,
      Mesh aus nichtplanaren Ringen.

- [x] **I1 nichtplanare Punktretention + Rose-Ring:** opt-in Retention
      (max 4 längste nichtplanare Pfade, je max 1024 Punkte, Eviction der
      kürzesten, Overflow-Zähler). spiral_rings erlaubt jetzt flache Segmente
      (Höhe darf nie zurückkehren, muss nicht strikt steigen). Rose-Regression:
      4 Pfade 599/599/602/602 Punkte; längster (Zeilen 39269–39869, Z 10,2→10,4,
      XY-Schlusslücke 0,036 mm) liefert mit Pitch 0,2 und 64 Proben einen Ring
      (Band [10,2; 10,396875]); 32 Proben werden als selbstschneidend
      abgelehnt — Untertastung wird nicht repariert. 4 neue Tests, 107 gesamt
      lokal bestanden. Commit-Betreff `feat: retain longest nonplanar paths and sample real rose ring`.
      Weiter offen: Ring-zu-Mesh-Vertrag, Breitenanwendung, Pitch-Verifikation.

- [x] **I1 Ring-zu-Mesh (offene Wandfläche):** `ring_wall.py`, Kontraktnähte
      aufeinanderfolgender Ringe (gleiche Probenzahl, aufsteigende, disjunkte
      Bänder, CCW normalisiert) zu einer offenen Mittellinien-Wand.\      Erwartung: genau 2N offene Randkanten, deren Richtungsdifferenz im
      Prüfer entspricht, sonst 0 Fehler, 1 Komponente. Entartete Dreiecke
      und Regelverletzungen abgelehnt. 4 neue Zylinder-/Vase-Tests,
      111 gesamt lokal bestanden. Commit-Betreff
      `feat: stitch per-revolution rings into open wall surfaces`.
      Weiter offen: Phasenfortsetzung über Pfadgrenzen (Rose: 1 Umdrehung je
      Pfad), Deckel/Breite/Festkörper, Selbstschnittprüfung der Quadrate.

- [x] **I1 Pfadfortsetzung + echte Rose-Wand:** `path_continuation.py`
      (Lagekontinuität mit explizitem Brückenbudget, Höhenmonotonie über
      Fügungen). Rose: 228 exakt fortlaufende Paare, 4 kleine Lücken
      (0,004–0,078 mm), längster Wandlauf 115 Pfade. Fenster 13350–15390
      (5 Pfade: eine 0,0769-mm-Brücke, 3 gemeinsame Punkte) → Pitch 0,2/64
      Proben → 4 Ringe → offene Wand (384 Dreiecke, 128 Randkanten, sauber).
      spiral_rings-Punktbudget 8192 (linear), Abtastung mit
      Deckungs-Sicherung. 3 neue Tests, 114 gesamt lokal bestanden.
      Commit-Betreff `feat: join continuous vase paths into real rose wall windows`.
      Weiter offen: ganze Wandläufe über Budgetfenster, Deckel/Breite,
      Selbstschnittprüfung, Slicer-Reimport.

- [x] **I1 Breite an Spiralringen:** `vertex_normal_offset` in
      `physical_contours.py` (1:1, Ecknormal, dokumentierte Abweichung) und
      `wall_surfaces.py` (offset_wall_rings/wall_surface, Außen-/Innenseite,
      gesamte Spanne oder Ablehnung). Rose-Fenster: bis 0,24 mm alle Ringe
      beidseitig topologyerhaltend; ab 0,3 mm Ablehnungen an Blütenkerben
      (0,4 mm: außen 1/4, innen 0/4). Außenfläche bei 0,24 mm: 384 Dreiecke,
      128 offene Randkanten, keine nichtmannigfaltigen Kanten.
      WICHTIG: Breite bleibt unverifiziert; Stadium-Schätzung 0,32–0,91 mm
      übersteigt die Topologieschwelle — kein Messwert, keine Abnahme.
      5 neue Tests, 119 gesamt lokal bestanden. Commit-Betreff
      `feat: apply explicit bead width to spiral wall rings`.
      Weiter offen: ganze Wandläufe, Deckel/Festkörper, Selbstschnittprüfung.

- [x] **I1 kompletter Rose-Wandlauf:** `wall_run.py` (Streaming-Sampler mit
      gleitendem 4096-Punkte-Puffer, Ring je Pitch-Band, Ablehnungen
      protokolliert, `wall_run_surface` nur ohne Ablehnung). Rose: 115 Pfade
      (114 exakte Fügungen + flacher Abschlussring Z 24,0), 62916 Punkte,
      114 Ringe über Z 1,2–24,0. Bei 96 Proben: vollständige offene Wand mit
      21696 Dreiecken, 192 Randkanten, 0 nichtmannigfaltig, 1 Komponente.
      Bei 64 Proben: 5 abgelehnte Bänder (66,68,78,82,83) — Untertastung
      wird nicht repariert. 5 neue Tests, 124 gesamt lokal bestanden.
      Commit-Betreff `feat: stream the complete rose vase wall into one mesh`.
      Weiter offen: Deckel/Boden, Breite über ganze Wand, Selbstschnitt,
      Pitch-Verifikation, Slicer-Reimport.

- [x] **I1 geschlossene Vase-Oberfläche:** `vase_closure.py` — vertikale
      Projektionsstreifen (Vertex bewegt sich nur in Z, Abweichung ≤ Pitch,
      dokumentiert) plus Ohr-Clipping-Deckel; zusammengebrochene Streifen-
      dreiecke werden gezählt. Zylinder-Orakel: Volumen = Fläche·Höhe exakt
      (Cavalieri). Rose komplett geschlossen: 22266 Dreiecke, 0 offene
      Randkanten, 0 nichtmannigfaltig, 0 Windungsfehler, 1 Komponente,
      Volumen 4810,105 mm³; Rand-Abgleich: geflätteter Ring liegt exakt auf
      der aufgezeichneten Abschlusskontur (max < 1e-9 mm, Flächendifferenz
      2,59 mm²). 4 neue Tests, 128 gesamt lokal bestanden. Commit-Betreff
      `feat: close the complete rose vase surface with documented caps`.
      Weiter offen: Breite/physikalische Außenfläche, Selbstschnittprüfung,
      Slicer-Reimport, zweites Objekt.
- [x] **I2 Selbstschnittprüfung:** `self_intersect.py` — Dreieck-Dreieck-
      Test (konservativ, Berührung zählt) für alle nicht-adjazenten Paare,
      räumlicher Hash, koplanare Fälle per Projektion; Degeneraten werden
      abgelehnt. `close_vase_surface(check_self_intersection=True)` prüft
      die verschickten float32-Dreiecke und wirft bei Durchdringung
      (Stern-Verdreh-Orakel: 8 Paare). Rose: 0 Selbstschnitte, 63194
      Paartests, 134021 adjazent übersprungen, 1,6 s — Volumen 4810,105 mm³
      ist gemessen, nicht angenommen. 15 neue Tests, 143 gesamt lokal
      bestanden. Commit `feat: audit the closed rose surface for self-
      intersection`. Weiter offen: Breite/physikalische Außenfläche,
      Slicer-Reimport, zweites Objekt.
- [x] **I3 Bead-Breite aus G-Code-Evidenz:** `bead_evidence.py` — verein-
      helligter Kollektor (`collect_chained_run`, rose_run delegiert,
      identische 115/62916-Kette verifiziert), Stadium-Breite je Pfad
      (`run_width_evidence`), Volllauf-Audit beidseitig (`wall_width_audit`).
      Rose: Wand uniform 0,6 mm (113 Pfade 0,5998–0,6001), Boden-/Randloop
      0,322/0,321, Material 3607,43 mm³. Audit: 0,6 außen 54/114, innen
      0/114; 0,02 lehnt bereits 3+2 Ringe ab (Ecken nahe 0,001° kollinear)
      → keine uniforme Breite > 0 volllauffähig; alte ≤0,24-Aussage war
      4-Ring-Fenster-Artefakt (Volllauf 86/114 bzw. 69/114). Physische
      Schale bei Evidenzbreite mit Vertex-Normal-Offset NICHT darstellbar.
      11 neue Tests, 154 gesamt lokal bestanden. Commit `feat: measure the
      rose wall bead width from g-code evidence`. Weiter offen: Schalen-
      modell (Miter mit Verschmelzung/Stadium-Sweep), Slicer-Reimport,
      zweites Objekt.
- [x] **I4 Fremd-Datei-Härtetest:** drei ältere Nutzer-Uploads (keine
      Vasen, mit Stützen/Brim) als Fixtures + `test_field_gcode.py`.
      MAN_V3 (Slice Beam 0.3.0): ;TYPE:-Rollen, 0 Unknowns mit
      assume_klipper_defaults, 5333/9190 Helper-Pfade (Support, Skirt/Brim,
      Ironing, Custom). Pumpkin (Kiri:Moto 4.3.2): kein G90 in der Datei,
      G28 W/G80-Startblock, ;feature-Grammatik, 192 nichtplanare Pfade
      (Deckenrampe), 415 Helper/6664 Modell. vwbus (Kiri:Moto 4.3.1):
      31144/39243 Pfade Support (~79 %), 8099 Modell. Fixes: G28-Semantik
      (nur Achsen invalidieren, Modi erhalten; Record-Typ ‚home‘),
      FEATURE-Regex + Kiri `; feature`, HELPER_HINTS + skirt/brim, ironing,
      custom. 10 neue Tests, 164 gesamt lokal bestanden. Commit `feat:
      ingest three foreign field files with full feature tagging`. Weiter
      offen: Modell-STL ohne Stützen/Brim aus diesen Dateien, Kiri-Objekt-
      marker, Schalenmodell, Slicer-Reimport.
- [x] **I5 Modell-STL aus Fremd-Dateien:** *(Fenster-Export erledigt, siehe unten; Fertigstellung zurückgestellt → J1)* `model_export.py` — Wand-Rollen-
      Filter (Helper/Infill/unmarkiert nie Kontur), Nahtbudget, Inseln per
      Enthaltensein, Run-Merging, Prismen über disjunkte Z-Bänder (Volumen-
      summe exakt). Orakel exakt (112/88 mm³, Helper-Ausschluss, Vertex-
      budget). Fremd-Dateien [0,4]: MAN_V3 18 Schalen/64,987 mm³, vwbus
      18/348,308, Pumpkin 21/334,337; alle Selbstschnitte nur auf Über-
      gangsebenen (0 Durchdringungen); audit == Konstruktion. Beweis-STLs
      in analyse/stl-exports/. 8 neue Tests, 172 gesamt. Commit `feat:
      export model-only shells from foreign g-code files`. Weiter offen:
      volle Spanne + Loft, Löcher-Inferenz, Kiri-Objektmarker, Breiten-
      schalenmodell, Slicer-Reimport.

## J. Vorgemerkte Aufgaben und Nutzer-Entscheidungen (Sitzung nach `bdb8b03`)

- [ ] **J1 — STL-§24-Fertigstellung ZURÜCKGESTELLT (Nutzer-Entscheidung).**
      Feldbefund des Nutzers an den Fenster-Exporten (z∈[0,4] mm): vwbus
      zeigt nur das Heckstück (Fahrzeug steht ~30–45° geneigt mit der Heck-
      stoßstange auf dem Bett), MAN nur den Anfang der Frontstoßstange
      (Stoßstange auf der Druckplatte) — beides ist die korrekte Fenster-
      Erklärung, kein Exportfehler, aber kein brauchbares Gesamtergebnis.
      Pumpkin wird vom Nutzer als unbefriedigend beschrieben: zu wenige,
      zu hohe Ringe, „platt gedrückt“, Brim-/Überhang-Verdacht, große
      flache 90°-Fläche in Brim-Größe. Diagnose-Kandidaten bei Wieder-
      aufnahme (ungeprüft): (a) interne Übergangskappen — 21 Schalen über
      18 Level mit unterschiedlichen Outlines erzeugen viele große hori-
      zontale Kapp-Ebenen (dokumentierte Grenze), (b) 50 Wand-Loops
      > 256 Vertices wurden gezählt und NICHT exportiert → feine Umrisse
      fehlen, (c) reine Fenster-Ansicht (4 mm eines hohen Körpers),
      (d) Brim-Verdacht ist unwahrscheinlich (skirt/brim-Hints sind
      gefiltert und 15 Brim-Pfade klassifiziert) — gegenprüfen.
      NEUE Nutzer-Richtung für die Rekonstruktion: statt Layer-/Prismen-
      Extraktion über **weniger Punkte eine 3D-Punktfolke** erzeugen und
      damit eine **Haut spannen** (Surface Reconstruction), um auch
      organische Formen zu erhalten. Als verbindliche Forschungsrichtung
      für §24 notiert. Bleibt zusätzlich offen: volle z-Spanne (Dreiecks-
      budget), Loft zwischen Outlines, Loch-Inferenz, Kiri-`; start object
      id:`-Marker, Breiten-Schalenmodell, Slicer-Reimport; aktiver
      Exporter (Box-Soup) unverändert defekt.
- [~] **J2 — GIESAFORMEN-GENERATOR — FREIGEGEGEBEN 19.11.2026 (vier
      Nutzer-Entscheidungen im Arena-Dialog), Bau läuft (R270+).**
      **Verbindliche Spezifikation (Lastenheft):**
      (1) **Modellquelle gestaffelt:** Häppchen 1 = Form um eine fertige
      G-Code-Datei (SD-Browser-Auswahl, Kavität aus per-Z-Band-Silhouetten,
      gefüllt + Toleranz-Aufweitung); Häppchen 2 = parametrische Grundkörper
      (Medaillon, Plaque, Bar) mit Relief-Einbettungsplatz.
      (2) **Teilung VOLL ab Tag 1 (Nutzer-Entscheidung gegen die Staffel-
      Empfehlung):** 2-teilig (Trennebene Z-Mid/Auto-Äquator/eine Z-Versatz,
      Pitch-Roll-Pläne mit der 3/4-Stufe), 3-teilig (Ebene + 1 Sektor-
      schnitt), 4-teilig (2 Sektorenschnitte). Interne Beweisstufen mit
      eigener Batterie pro Stufe, ein Release-Zyklus.
      (3) **Ausgabe-Modus am LCD wählbar:** Both / Top / Bottom / je Sektor /
      Positiv-Master (Silikon-Abform-Referenz).
      (4) **Heimat beides:** LCD-Menüzweig UND toolchain-Schritt (wie
      Stencil R267).
      **Parameter (Defaults aus der Recherche-Notiz):** Wand 3–15 mm (5) ·
      Toleranzspalt 0,05–0,30 mm (0,15) · Einguss 5–15 mm (8) + Trichter
      None/Konisch · Entlüftung 1,5–4 mm (2,5) · Passung Stifte Ø 3–8 mm (5)
      · Formschräge 0–3° (0) · Oberfläche Standard/Fein/Fuzzy (Textur-
      Anbindung später).
      **Architektur (fix):** DIREKTE G-Code-Erzeugung (Labels/Plotter/
      StringArt-Muster), KEIN trimesh-Boolean (Pi Zero 2 W) · Job über
      Makro → SAVE_VARIABLE → Watcher → `_spawn_job` · RAM-Floor 60 ·
      Web-UI-Spiegelung automatisch · Versionierung `Vnn_Form…_…`.
      **STAND R270 (19.11., Häppchen 1 Stage A FERTIG):** Engine
      `make_mold()` in r2_postproc.py — Source-Scan (G90/G91/M82/M83/
      G92, ;TYPE:-Filter mit der R253-Regel „keine TYPE-Zeilen = nichts
      ausschließen", Arkten grob gesampelt), gefüllte Silhouetten pro
      Z-Fenster, Äquator-Split (AUTO/MID/OFF), BEIDE Hälften Parting-
      Fläche-nach-oben (klassischer flat-face-up-Trick: beide Passflächen
      werden Top-Surfaces, keine Kavitätswand druckt über Leere; das
      Oberteil ist Y-gespiegelt gedruckt, der Nutzer wendet es beim
      Zusammenbau wie einen Deckel), Boden/Deckel = Wandstärke, Einguss-
      kanal + konischer Trichter + adaptive Entlüftungen (nur wo sie
      PHYSISCH passen: ≥2mm Steg zwischen Einguss und Lüfter, sonst
      ehrliche Notiz), Dübellöcher an identischen Bett-Koordinaten
      (Stencil-Registratur-Muster, auf Zellzentren gesnappt, D3-Default
      = Filamentstab, Dübel-vs-Wand-Validierung), Entlüftungsrillen auf
      BEIDEN Trennflächen, Formschräge als echte Zell-Erosion (der
      Radius-Trick wurde von der Silhouetten-Füllung geschluckt — Batterie
      bewies 3904==3904 Zellen, jetzt messbar weniger), Master (Positiv)
      mit. All-or-nothing: jede Verweigerung (Hintersneidung mit Layer-
      und Zellzahl, Bett, Draft schließt die Kavität, Dübel passt nicht)
      hinterlässt KEIN File. Batterie `r270_mold_check.py` 33/0 (dynamisch:
      Layer-Mathematik analytisch, Geometrie aus dem G-Code gemessen,
      Draft/Gap über Kavitäts-Zellzähler). Gates: macro_render 2133/2133
      (R162-Pin ehrlich auf 3 Vollumfang-Hatch-Aufrufe erweitert — der
      Pin fing vorher einen ECHTEN Nullhöhen-Bug im Mold-Fill), megatest
      224/0, systemtest 214/0, r81 23/23, r142 142/0, audit 82/0,
      toolchain OK.
      **STAND R270 STAGE B (19.11., VERDRAHTET):** LCD-Generator-Menü
      `__gen __mold` (Wand/Spalt/Einguss+Trichter/Entlüftung/Dübel/
      Formschräge + Split & part [AUTO/MID/OFF+Z, BOTH/TOP/BOTTOM,
      Master-Toggle] + 2-Druck-Build), Makros MOLD_INFO/MOLD_CREATE
      (Datei aus SD-Browser-Auswahl wie Cake, Nonce + _GEN_ARM/_GEN_GO),
      Watcher mold_nonce-Block (ValueError-Verweigerungen erreichen das
      LCD MIT Grund), GEN_SUBDIRS 'molds'->Molds + 'stencil'->Stencil
      nachgetragen (V5-Latenzbug: der R267-Watcher rief einen nie
      registrierten Key - jede Schablonen-Anfrage waere am Geraet mit
      KeyError gestorben; Batterien umgehen den Watcher, deshalb sahen
      es alle Gates gruen), Toolchain: TOOL_REGISTRY['mold'] (Ketten
      einseitig: part-Enum nur TOP/BOTTOM, BOTH lehnt Validierung UND
      Adapter ab) + Adapter + 3 neue Ketten-Tests. Daneben 2 ehrliche
      Altfund-Fixes: LCD-Anzeigebug Cake 'and 0 or'-Muster (UPPER zeigte
      BOTH an - 'True and 0' ist falsy, '0 or 2' nimmt 2; durch
      Konditionalausdruck ersetzt) und Fixture-E in test_toolchain_steps
      (konstantes E0.20 nach G90-ueber-M83 extrudiert unter Klipper nur
      den ersten Zug - E jetzt kumulativ wie bei echten Slicern).
      Pins ehrlich fortgeschrieben: NONCE_KEYS 49, Guards 9, _gensub-
      Call-Sites 23, CONFIRM-Zeilen 59, R135-Pfadliste +17, R162-Pin 3.
      Gates: r270 33/0, macro_render 2133/2133, megatest 224/0,
      systemtest 214/0, r81 23/23, r142 142/0, audit 82/0,
      test_toolchain 49 OK, test_toolchain_steps 25 OK, r165/r166 clean.
      **STAND R271 (19.11., SEKTORSTUFE FERTIG):** `make_mold(sectors=0,
      sec_half='AUTO')` — sectors=1 = 3-teilig (Trennebene + 1 Sektor-
      schnitt), sectors=2 = 4-teilig (2 Schnitte). Design im Docstring
      verankert: achsparallele VERTIKALE Cuts durch die KAVITAET (Achse =
      laengere Kavitaet-bbox-Seite, Schnitte an den bbox-Dritteln, ge-
      messen ueber _scan270-Vorab-Scan); die sektorierte Haelfte emitiert
      EIN FILE PRO STUECK (`Vnn_FormOben_S1_…`), Brim/EXCLUDE-Polygon/
      Center folgen dem STUECK-Rechteck (Brim greift ueber die Schnitt-
      kante - Stueck-lokal statt block-lokal). Abzieh-Beweise streaming
      pro Layer: aeussere Stuecke muessen entlang der Cut-Achse SLIDEN
      (pro Zeile darf Kavitaet nur an der Cut-Flaeche anliegen - Gehooktes
      verweigert mit Layer+Zellzahl; der 2-Blobs-Fall beweist: liegt der
      Schnitt im Leerraum, blockiert der Rahmen das Wegschieben EHRLICH),
      Mittelstueck (4-teilig) LIFTET vertikal nach Entfernen der aeusseren
      (geclippter Equator-Check). Preis der Untercut-Abformung: die
      Kavitatendecke BRIDGEd ueber den Untercut - gezaehlt, max Spanne
      notiert, >25mm = Verweigerung (Decke sackt sonst in den Guss).
      Registrierung der Sektorflaechen: horizontale DUEBEL-TUNNEL (2 pro
      Cut-Flaeche, in den Rahmenbaendern unterhalb der Pin-Zone, Kreis-
      querschnitt ueber dz/sh, gemessene freie Oeffnung ~5mm bei D3-Pin).
      AUTO waehlt die Undercut-Haelfte (TOP vor BOTTOM); beide Undercut =
      ehrliche Verweigerung (Silikon/Modell splitten). Sektorierte Non-
      Output-Haelfte oder unpassende Sektoren = Note + Fallback plain.
      Einguss/Entlueftung/Trichter gehoist (einmal berechnet, Sektor- und
      Einzel-Emission identische Werte); Fuell/Carry-Zaehler nur ueber
      die GESCHRIEBENEN Sektionen (Pre-Scan-Stroeme verfaelschen sie
      nicht mehr). info['sectors'/'sec_half'/'sec_axis'/'sec_cuts'/
      'bridges'] als Beweis. Batterie `r271_mold_check.py` 25/25: Signatur
      + Clamp (sectors=9→2, -3→0), 2-part-Regression BYTE-IDENTISCH zum
      Default-Aufruf, Pilz 3-teilig (Dateien/Achse/Cut/Bruecken/Notizen/
      Kopf + C7 Stueckkoerper bleiben auf ihrer Cut-Seite ab Layer 2),
      Schale AUTO→BOTTOM, Tunnel (Kern leer, ausserhalb der Spanne solid,
      freie Hoehe 3.4-7mm), EXCLUDE-Polygon endet exakt am Cut, ehrliche
      Verweigerungen (Sanduhr beide-Undercut, Baum 4-teilig Mittelstueck-
      Lift, 2-Blobs-Rahmen-Block, Disc-Bruecke >25mm). WICHTIGE Lektion:
      das Bett ist (0,-3,244,238) - X-Zentrum 122, Y-Zentrum 117.5; wer
      117.5 fuer beide annimmt, misst 4.5mm daneben. Verdrahtung: LCD
      `__cut __sec` (Sektoren 0/1/2) + `__cut __shlf` (AUTO/TOP/BOTTOM),
      MOLD_INFO/MOLD_CREATE mit SECTORS=/HALF=, Watcher mold_sectors/
      mold_sec_half (robust geklemmt), Erfolgs-RESPOND mit Stueck-Hand-
      habung, `__how` aktualisiert (Seiten-Untercuts jetzt giessbar).
      Toolchain: mold-sectors als eigener Param mit is-0-Regel (3/4-part
      = Stueck-Set = Mehrfach-Output = Cake-Regel → LCD-only, Adapter-
      Guard als zweite Schicht); Rule-Sprache um op 'is' (fester Wert)
      erweitert. Pins: R135-Pfadliste +2 (`__sec`, `__shlf`), r166 2787
      Sections (+2). Gates: r271 25/25, r270 33/0, macro_render 2133/2133,
      megatest 224/0, systemtest 214/0, r81 23/23, r142 142/0,
      test_toolchain 49 OK, test_toolchain_steps 25 OK, r165/r166 clean.
      **STAND R272 (19.11., OBERFLAECHEN-PARAM FERTIG):** `make_mold(
      surface='STANDARD')` - STANDARD = wie gedruckt (60mm/s-Feldspeed,
      byte-identisch zum alten Aufruf). FINE = IRONING-Glaettpaese ueber
      der TRENEBENE (oberster Layer: dichte duenne Linien quer zum Fill,
      15% Flow; die Trennebene ist die DICHTFLAECHE - die Maske des
      letzten Layers traegt die Pinloecher + Rillen, der Pass umgeht
      sie automatisch) + das GANZE File druckt mit 20mm/s statt 60
      (print_f=1200 am _gen_normalize_speeds-Aufruf - die EINE Stelle,
      an der eine Speed-Aenderung das R159-Speed-Image ueberlebt; die
      historischen 900/1800/1200/2400-Feeds in _write270 sind seit R159
      wirkungslos, normalize ueberschreibt jeden Druckzug - deshalb kein
      toter Drossel-Code). FUZZY = deterministisches Zittern auf den
      KAVITAET-Wandloops (Hash aus Layer+quantisiertem Punkt, max
      0.12mm, NUR INS MATERIAL - die Konturregel von _cell_contours
      haelt Material links der Laufrichtung, also ist die Versatz-
      richtung exakt; wie die Draft-Erosion darf Fuzzy die Kavitaet nur
      OEFFNEN, nie schrumpfen; die Maske bleibt unberuehrt: cells_top
      identisch zu STANDARD, gemessen). Guss wird matt/rau, entformt
      leichter. info['surface']. Batterie r272_mold_check.py 20/20:
      STANDARD byte-identisch, IRONING nur im letzten Layer + TYPES-
      Token + SPEED_INNER 60->20 + kein F3600 + Kavitaet identisch,
      FUZZY: STANDARD-Wandpunkte EXAKT auf Zellkanten (0/352 >0.02mm),
      FUZZY versetzt 272/352, max 0.085mm, Determinismus, Kavitaet
      identisch, Sektorkombi (beide Stuecke geironed). Verdrahtung:
      LCD `__set __srf`, MOLD_INFO/MOLD_CREATE SURFACE=, Watcher
      mold_surface (robust geklemmt), Toolchain surface-Enum (ketten-
      freundlich, kein Output-Problem). Gates: r272 20/20, r270 33/0,
      r271 25/25, macro_render 2133/2133 (R135 +1), megatest 224/0,
      systemtest 214/0, r81 23/23, r142 142/0, audit 68/0, toolchain
      49+25 OK, r165/r166 clean (2788 sections). _next synced.
      J2-Haeppchen-1-Engine damit KOMPLETT (alle Lastenheft-Parameter
      umgesetzt).
      **STAND R273 (19.11., Haeppchen 2 FERTIG - J2 DAMIT KOMPLETT):**
      Parametrische Grundkoerper OHNE Quelldatei: `make_mold_blank()`
      (MEDALLION dia x thick / PLAQUE width x height x thick + Ecken-
      radius / BAR length x bar_w x bar_h + Taper zum Kopf) generiert
      die Silhouetten-Referenz selbst und stellt den R270-R272-Apparat
      drumherum. **Relief-Einbettungsplatz (Boss):** Die Tasche geht
      NICHT durch die Silhouetten-Fuellung (Flood-Fill soldiert jede
      eingeschlossene Oeffnung - die ehrliche Through-Hole-Regel),
      sondern ist ein explizites Form-Feature: konstanter Querschnitt,
      in die rueckwärtigen Layer der Top-Kavität gestanzt (NACH der
      Formschraegen-Erosion - Taschenwaende bleiben senkrecht, nur die
      Aussenkavitaet kriegt Schraege), haengt am Ruecken = waechst beim
      Druck vom Boden (kein Bridging), oeffnet zur Trennflaeche =
      entformt senkrecht. Fit-Check mit echten Sektionen: Boss + 2
      Zellen Freiraum muessen auf JEDER Boss-Layer in der Kavitaet
      liegen (sonst ValueError mit mm-Angabe); Rim >= 4mm und Boden
      >= 2mm unter der Tasche werden vorab verweigert; Sektoren + Boss
      verweigern ehrlich (der Boss blockiert das Abgleiten der Stuecke).
      Taschen-Defaults pro Form (Medaillon D-10, Plaque/Breite-12),
      Tiefe 2mm, 0 = aus. Verdrahtung: LCD `__mold __blank` (Form, 10
      Masze, Sitztiefe; Build-Doppelklick), MOLD_BLANK_INFO/
      MOLD_BLANK_CREATE (SHAPE=/DIA=/THICK=/WIDTH=/HEIGHT=/CORNER=/
      LENGTH=/BARW=/BARH=/TAPER=/POCKET_T=/POCKET_D|W|H=, PLANE
      defaultet auf OFF), Watcher `mold_blank_nonce` (gethreadet wie
      mold, _gensub 'mold', Nonce-Prime + Busy-Guard), Toolchain-
      Schritt `mold_blank` (16 Params = Cap, part=BOTH + Sektoren in
      Ketten gesperrt wie beim mold, Chain-Input wird ignoriert - der
      Grundkoerper ist seine eigene Quelle). Evidenz:
      `r273_mold_check.py` 22/22 (Boss-Zellen analytisch pi*r^2 pro
      Layer, Boss-Wand zentral in der ersten Kavitaeets-Layer, nichts
      Zentrales in der letzten, Taper 34->40 gemessen vs taper=1.0
      gleich breit, Rim/Boden/Form-Verweigerungen, BOTH/Master/BOTTOM/
      FINE-Kombis). Gates: r273 22/22, r270 33/0, r271 25/25, r272
      20/20, macro_render 2133/2133 (R135 +15 Pfade, R160 60 Zeilen,
      NONCE 50, R146 24), megatest 224/0, systemtest 214/0, r81 23/23,
      r142 142/0, audit 82/0, toolchain 49+27 OK,
      r165/r166 clean (2805 sections). _next synced.
      **J2 DAMIT KOMPLETT (beide Haeppchen umgesetzt).**
      **STAND R290 (17.11.2026, VERTIKALE STEHFORM - das Werkzeug
      entscheidet die Teilung selbst):** `layout=` ('AUTO'|'VSPLIT'|
      'FLAT', Default AUTO) an `make_mold()`. Die STEHENDE Figurenform:
      die Figur bleibt in Druckorientierung (steht), die Trennebene
      liegt vertikal (senkrecht zu X), die zwei Platten
      **FormLinks/FormRechts** oeffnen seitlich wie Profi-Figurenformen.
      Eingusskanal + bis zu 2 Entlueftungskanaele liegen als
      Halbrund-Rillen IN der Trennflaeche und muenden an der OBERKANTE
      (Trichter weitet die Oeffnung); Dübel-Register (4x Pin D +0.3) und
      Trennflaechen-Rillen wie beim Flachen. **Teilung exakt berechnet,
      nicht geraten:** das Objekt rastert in x-Scheiben (eine pro
      Drucklayer, aus den pro-z-Band gefuellten XY-Silhouetten
      projiziert); jeder (y,z)-Spalten-Solidrun muss die Trennflaeche
      seiner Platte beruehren - der Schnitt ueber alle Spalten ist das
      exakte Release-Fenster [max Run-Start, min Run-Ende+1]; darin
      waehlt der Silhouetten-Aequator (max Fuellung, Mitte bei
      Gleichstand). Kein Fenster (Haken-Silhouette, z.B. Hantel) ->
      ehrliche Verweigerung; AUTO faellt dann automatisch auf die flache
      Aequatorform zurueck (master/pocket/sectors/part!=BOTH routen
      genauso - AUTO landet immer auf den Fuessen). VSPLIT erzwingt
      (Verweigerung bleibt Verweigerung, mit Grund), FLAT pinnt den
      Bestand. PLANE/z_off wirken in VSPLIT auf die X-Achse (MID =
      x-Mitte, OFF = z_off mm ab x_min); ausserhalb des Fensters ->
      Verweigerung mit Fenster-Angabe. Draft = Zell-Erosion pro Scheibe
      + Re-Proof am Split. Waechter liest `mold_layout` (MOLD_CREATE
      LAYOUT=), Erfolgsmeldung layout-bewusst; Blank-Pfad pinnt FLAT.
      Evidenz: `r290_vsplit_check.py` 25/25 (Routing, Layer-Math aus dem
      G-code, Einguss offen an der Oberkante, Dübelscheiben leer,
      Fenster-Math MID/OFF, Fallbacks, Byte-Determinismus), r270 33/0
      (Batterie auf FLAT gepinnt), r271 25/25, r272 20/20, r273 22/22,
      r274 24/24, r275 14/15 (A3 pre-existing), megatest 224/0, r217
      1423/0, macro_render 2133/2140 (7 FAILs pre-existing, belegt).
      **Ehrlichkeitsregeln:** Hinterschneidungs-Check pro Hälfte (Kavität
      darf zur Öffnung nicht schrumpfen — Guss löst sich nicht, Druck
      bridgt), Formschräge als Raster-Radius-Approximation (dokumentiert),
      D6: Preview nur aus echtem Code. Evidenz: `r270_mold_check` +
      Folgestufen-Batterien mit DYNAMISCHEN Pins (V5-Lektion).
      **Original-Begründung (Historie):**
      Nutzer-Ergänzung (Sitzung nach `fecf500`): nicht nur zweiteilige
      Hälften — je nach Modellkomplexität auch **Dreitelung oder Vierteilung**;
      **Negativform** ausdrücklich ebenfalls gewünscht. Recherche-Datei des
      Nutzers ingestiert: `analyse/uebergabe-quellen/Giessformen generieren.md`
      (SHA256 ff780b3e…, AI-Notiz — ungeprüft). Kernpunkte daraus:
      Parameterstruktur (Wandstärke 3–15 mm, Trennebene Z-Mid/Auto-Bounding/
      Pitch-Roll, Toleranzspalt, Einguss 5–15 mm + Trichter, Entlüftung
      1,5–4 mm, Passung Stifte/Nut&Feder/Flansch, Formschräge 0–3°, Oberfläche,
      Ausgabe Both/Top/Bottom), trimesh-Prototyp, Empfehlung zur DIREKTEN
      G-Code-Erzeugung ohne Slicer-CLI (wie Labels/Plotter/StringArt).
      Kritische Bewertung (Agent, vor jeder Umsetzung prüfen): Das
      `RUN_SHELL_COMMAND`-Beispiel der Notiz passt NICHT zur echten Job-
      Architektur (echter Weg: Makro → SAVE_VARIABLE → Watcher →
      `_spawn_job` in die bestehende Queue); trimesh + Boolean-Backends sind
      auf dem Pi Zero 2 W ein RAM-/Zeitproblem (die Notiz warnt selbst);
      Multi-Part (3/4) braucht einen allgemeinen Ebenen-/Sektor-Schnitt,
      nicht nur Z-Mid. natürliche Heimat: ein Werkzeug in der Toolchain
      (Abschnitt K). Details/Go beim Nutzer.
- [ ] **J3 — UI-/Display-Gesamtkonzept klären (Gesamtbriefing §10).**
      Ist-Stand (gebaut, zwei Feldrunden überlebt): LCD-Kern + Web-LCD-
      Brücke R196–R217 — `tools/menu_json_export.py` → `web/r2_menu.py`
      (Moonraker-Extension, Endpoints tree/status/live/pistats) →
      `web/index.html` (LCD-artige Navigation, eigener Jinja-Evaluator);
      Installation über `web/install_web.sh` als separater nginx-Port
      (Mainsail-Konfiguration unberührt), Origin/CSRF-Fix R206.
      MCU-/Host-Schonung aus der Performance-Recherche ist eingebaut:
      Live-Poll fragt nur die ~12 referenzierten Objekte ab statt ~300
      Makros (R204), pistats liest /proc statt klippy zu belasten (R216).
      iframe-in-Mainsail — Antwort präzisiert (Sitzung nach `fecf500`):
      ein Panel-iframe gibt es nicht, ABER Mainsail unterstützt offiziell
      **eigene Sidebar-Menüpunkte via `.theme/navi.json`** (Felder
      title/href/icon/target/position) — verifiziert gegen den Mainsail-
      Quelltext `src/components/mixins/navigation.ts` (mainsail-crew/
      mainsail); Quelle: Nutzer-Recherche „KI in Klipper integrieren.md"
      (Randnotiz „GEHT DAS AUCH MIT UNSERER WEBUI????") + eigene Verifikation.
      Die Web-LCD lässt sich damit als eigener Menüpunkt in Mainsail
      eintragen. Offene Entscheidung: (a) eigener Port wie heute,
      (b) Pfad (`/r2lcd/`) im Mainsail-vhost, (c) navi.json-Menüpunkt —
      kombinierbar. Wartet auf Nutzer-Entscheidung.
- [ ] **J4 — Audio-Feedback-Konzept (Gesamtbriefing §11; Nutzerideen waren
      bisher in KEINER Aufgabenliste vermerkt — jetzt nachgetragen).**
      Ist-Stand: `M300`-Makro mit Guard (`'pwm_cycle_time beeper' in
      printer`), 19 Tunes (`_SOUND_LIB`), M117/RESPOND-Fallbacks,
      R95-Regel (keine Beeps während des Drucks), `TOGGLE_SOUNDS`.
      Nutzerideen (Sitzung nach bdb8b03): (a) Soundausgabe über die
      3,5-mm-Klinke eines Raspberry Pi 3B+, (b) eigenes Piezo-Element an
      Pi-GPIO-Pins — beides umgeht die Drucker-MCU komplett (kein
      M300/SET_PIN-Sturm auf die MCU, kein Beitrag zu „Timer too close“;
      die Performance-Recherche dokumentiert Output-/Sound-Traffic als
      historische MCU-Last, und das Shutdown-Register zeigt die Ursache
      in Host-Schüben). Grenzen: Der eigene Drucker läuft auf Pi Zero 2 W —
      der hat KEINE Klinke und kein Analog-Audio; Pi-Analog-Audio ist
      modellabhängig (3B+ ja, Zero 2 W nein). GPIO-Piezo braucht einen
      Treiber (Lautsprecher nie direkt an GPIO — Briefing §11).
      Optionsmenü laut Briefing §11: Board-Piezo (heute) / externer
      Buzzer / Pi-GPIO+Treiber / Pi-Analog-/HDMI-Audio / WebAudio im
      Browser / stiller Betrieb. Nichts entschieden, nichts umgesetzt.
- [ ] **J5 — Verstreute vorgemerkte Ideen einsammeln (Inventur-Befund:
      standen nur in Fachdokumenten, nicht in dieser Liste).**
      - `docs/frame_design.md`: Dreieck- + Stern-Rahmenformen sowie
        Linie/Welle/Diamant/Honigwabe als Rahmen-Oberflächenstrukturen —
        ausdrücklich „later backlog (user decision, NOT dropped)“.
      - `docs/STRINGART_DESIGN.md`: zweifarbige Stringart (Bänder 1–3
        Farbe A, 4–6 Farbe B) — zurückgestellt.
      - `docs/PORTABILITY_SOUND_DISPLAY.md` §2.4 + `WEBUI_MOONRAKER.md`:
        Browser-Sound-Spiegel (WebAudio mit identischer Tune-Tabelle) —
        Konzept, ungebaut (Teil von J4).
- [ ] **J6 — KI-3D-Generierung + Sprachsteuerung (NEU, große Nutzeridee —
      ausdrücklich für SPÄTER vorgemerkt, nicht verloren geben!).**
      Vision des Nutzers: mit dem Drucker FREI sprechen (Spracheingabe,
      im besten Fall Sprach-Feedback und Rückfragen wie „wie möchtest du
      das gerne / soll ich das noch aufteilen"); die KI erstellt oder
      wandelt 3D-Modelle (auch aus hochgeladenen Fotos), bereitet sie vor
      und macht sie zu G-Code, um sie direkt zu drucken. Nutzer-Anweisung:
      zwischendurch immer mal wieder Ideen/Informationen dazu einstreuen,
      damit die Idee auf dem Schirm bleibt. Recherche-Datei ingestiert:
      `analyse/uebergabe-quellen/KI in Klipper integrieren.md` (SHA256
      90907f56…, AI-Notiz — ungeprüft). Kernpunkte daraus: Hugging-Face-
      Spaces-API statt eigener GPU (Hunyuan3D-2/Trellis/TripoSR; Pipeline
      Text→Bild (Flux/SD) → Bild→3D), Sprache über Browser-Web-Speech
      (zuverlässig nur localhost/HTTPS) oder Whisper-Space, kleiner
      Flask-Dienst + systemd auf dem Pi, Ausgabe in den gcodes-Ordner,
      ZeroGPU-Wartezeiten 30–90 s, KI-Modelle haben oft keine flache
      Unterseite (Nachbearbeitung nötig), Mainsail-Menüpunkt via
      `.theme/navi.json`. Erste Agent-Ideen (zu prüfen, nicht Wahrheit):
      (a) KI-Brücke architektonisch als weiterer „Generator" im Toolchain-/
      Queue-Verbund (Abschnitt K) — gleiche Busy-Gates, gleiche Ausgabe-
      modi; (b) JEDES KI-Modell durchläuft vor Slicing/Druck unsere
      Prüfer (stl_audit: Topologie/Maße; Bettcheck) — die Validierungs-
      Infrastruktur existiert schon; (c) physischer Druckstart bleibt
      beim Nutzer (Gesamtbriefing §31); (d) Slicing-Engpass auf dem
      Pi Zero 2 W: Optionen externer Slicing-Dienst/zweiter Rechner/
      leichter Host-Slicer — offen; (e) TTS-Antworten können über den
      J4-Audio-Weg laufen (Pi-Klinke/GPIO-Piezo statt MCU-Beeps — Synergie);
      (f) Sprach-UI in die Web-LCD integrieren (Browser macht STT/TTS,
      ein Funktionskern bleibt). Kein Baubeginn vor ausdrücklichem Go.
- [~] **J7 — Maschinenmodell-Kompatibilität auditieren (Gesamtbriefing §12).**
      Was ein FREMDER Drucker braucht, damit das System dort läuft: Bett/
      Grenzen, Düse, Probe, Display-Typ, Audio-Weg, Host-Modell
      (Pi Zero 2 W vs. 3B+ vs. …). Anknüpfung: `COMPATIBILITY.md`,
      STARTBRIEFING-ABGLEICH Reihe 12 (Status P — „Konfigurations-/
      Geräteabdeckung nicht bewiesen"), Generator-Matrix r217 (Bett/Düse
      parametrisch, 1423 Checks). Offline machbar als Audit + Tests
      (synthetische Fremddrucker-Konfigurationen gegen Generatoren/
      Maschinenmodell). Nächster Kandidat nach K2 bzw. nach Nutzerpriorität.
      **STAND R274 (19.11., OFFLINE-AUDIT FERTIG — Batterie
      `r274_compat_check.py` 24/24):** Konfigschicht: _R2_CONFIG-Bett
      gewinnt, r2_hardware.cfg ueberschreibt printer.cfg, Ender-3-Fallback
      + Hinweis, wahnsinnige Werte -> Fallback + Warnung, Legacy-
      [r2_postproc] -> HALTS-Warnung + Courtesy-Read, nozzle_diameter
      geparst/geklemmt (0.1–2.0, Fallback 0.6). Post-R217-Generatoren
      (die Matrix kannte sie noch NICHT): make_mold + make_mold_blank auf
      180/250/300mm-Betten — jede X/Y bleibt im Bett (I10-Beweis),
      uebergrosser Block verweigert mit mm-Angabe, Wand-/Brim-E/mm
      folgen nozzle*1.08 (0.4->0.8 gemessen 2.14x/2.00x), Block-Platz
      stabil; EHRLICH: Solid-Hatch snappt die Linienzahl an die
      Regionsbreite, Hatch-E/mm adaptiert (1.65x, kein Bug); Textur +
      Stencil klemmen genauso. Makro-Mathe mit Klipper-Jinja-Dialekt
      (Single-Brace!) gegen 4 synthetische Drucker: _PRIME_LINE-Fenster
      immer probe-sicher (Heim 244x238/-45/-10, CoreXY 300x300/+60/+10,
      ohne Probe, ohne _R2_CONFIG), PRINT_END-Lift <= z_max-2 (180mm-
      Maschine), Praesentation auf 150mm-Achsen geklemmt (Y 228->146).
      COMPATIBILITY.md um §9 (R274-Audit) + die neuen Generator-Zeilen
      erweitert. NICHT offline: echte Probe-Z-Qualitaet, Display-Typ,
      Audio-Weg, Host-Performance (J3/J4 beim Nutzer), §7-Bring-up an
      einem echten Fremddrucker — bleibt Feldabnahme.

- [~] **J8 — TEXTUREN-RUNDE II (Nutzer-Wunsch 19.11.2026, mit Lastenheft).**
      Nutzerbewertung: die zuletzt ergänzten Texturen „sehen wirklich
      schon sehr gut aus“ — GENAU in die Richtung, aber mehr Auswahl,
      mehr Variation. Verbindliche Regeln (alle aus der Nutzernachricht):
      (a) **IMMER passgenaue nahtlose endlos Texturen** (wie vorhanden);
      (b) **Name passt wirklich zum Ergebnis**; (c) **am 3D-Druck sichtbar**
      — Muster, die auf der Fläche kaum Unterschied zeigen oder bloß
      glatte Oberflächen ergeben würden, RAUS oder ersetzen
      (Kandidaten prüfen: nah beieinander liegende Rausch-Familien);
      (d) natürlich/organisch ODER akkurat/technisch, je nachdem was
      die Textur verlangt; (e) gleiche Sorgfalt wie bei der letzten Runde
      (R238: codebasiert, Matrix-Vorschau aus den echten Pattern-Funktionen,
      Kennzahlentest auf Unterscheidbarkeit, Presets 1:1 gekoppelt wie G3).
      **STAND R265 Häppchen 1 (19.11., 7 Muster FERTIG):** STONEWALL
      (8 Bettreihen, normierte Blockbreiten, Fensterung an Fugen),
      RUBBLE (gewrapptes Voronoi mit Mörtelbett), TILES (Fliese+Chamfer+
      Fuge, Ton nur auf Fliese), PARQUET (Chevron mit Spalten-Flip),
      LAMINATE (V-Fase+Längskörnung), HILBERT (NEU: ECHTE order-3-Kurve
      per Distanzfeld, ersetzt die Zickzack-Bänder), MAZE (Spannbaum-
      Irrgarten, alle Gänge verbunden, Phantom-Wand-Bug beim Grenz-Falten
      behoben). 33 Muster gesamt, je eine Vorlage (variable_texture_lib
      33 Looks). Verifiziert: r238_field_check 39/39 (neue R265-Sektion:
      Relief/Naht aller 7, Distinctness vs. 10 Klassiker, Wand-/Korridor-
      Konnektivität per Flood-Fill, STONEWALL-Bettlinien, TILES-Flächen-
      anteil, PARQUET-Flip 12/12, LAMINATE-Anisotropie, RUBBLE-Steinzahl),
      macro_render_test 2112/2112, megatest 196/0, r165 clean, r199 clean;
      textur-matrix-ist.png (32 prozedurale) + textur-matrix-soll.png
      (17 kuratierte) neu, TEXTURING.pdf 42 Seiten/33 Muster, MANUAL.md/
      MANUAL.pdf-Katalog auf 33.
      **R265.2 (Nutzer-Review 19.11., umgesetzt):** Bretter/Laminat/
      Parkett wirkten „wie quadratische Fliesen" — Formtreue-Fix:
      _build_patterns kennt jetzt **ar** (mm-Verhältnis t-Periode/
      s-Periode, aus apply_texture gereicht; Preview-Renderer
      übergeben ihr pixel-äquivalentes ar), LAMINATE = schmale
      Dielen (halbe Periodenbreite, ke=2k) über M ganze Perioden
      Länge (Zielaspekt ~1:6, M Teiler von n), PARQUET = echte
      45°-Fischgrät-Mathematik (P Stäbe/Höhe und Q Diagonal-Versatz
      ganzzahlig aus ar hergeleitet; Stäbe ~1:5, Winkel 30–75°),
      TILES bleibt bewusst quadratisch (Reihenzahl folgt ar).
      Fugen von der Körnung freigehalten (die TILES-Lektion), Preset
      Laminat auf scale 14/zsize 18. Checks: r238 **40/40** (neu:
      PARQUET Flip+Winkel+L/B per Fugen-Tracking, LAMINATE-länglich
      vs TILES-quadratisch per Fugenabstandsmessung), macro_render
      2112/2112, megatest 196/0, r165 + r199 clean.
      **OFFEN — Roadmap nach Nutzer-Wunschliste 19.11. (2. Review):**
      - **Häppchen 2 (technisch/modern):** Perforationsblech (rund +
        quadratisch versetzt — Dellen, keine echten Löcher!),
        Carbon/Twill-Gewebe, Pin-/Kugel-Matrix (halbkugelige Noppen,
        gerade + versetzt), Hexagon-/Oktagon-Zellmuster (variabler
        Zelldurchmesser), Maschendraht (Rauten-Drahtgitter),
        Netzgewebe (Fadengitter mit Knoten).
      - **Häppchen 3 (organisch/natürlich):** Holz QUER (Jahresringe)
        + Holzarten-Varianten (Eiche grob, Buche fein, astig),
        Baumrinden-Varianten (u.a. ALTER Baumstamm, rausgefressene
        Rinde, tiefe Rillen → Deep Relief, s. u.), Leder (Narben +
        gepolsterte Steppung), Orangenhaut (bewusst fein),
        Trockenrisse/Schlammplatten, grobe Knitterfalten.
      - **Häppchen 4 (Deko/Haptik/Kitsch):** Sterne, Herzen,
        Ringe/Bubbles (viele kleine Ringe AUF der Fläche, nicht um
        sie), Golfball-Dimples, Basketball (Noppen + Kanäle),
        Raufasertapete, Dachziegel (überlappend, mit Falz),
        Häkelstruktur (Strick existiert als KNIT).
      - **QUERSCHNITT DEEP RELIEF (vor Häppchen 3 bauen, Nutzer-
        Frage 19.11.):** starke Geometrie-Verformung (2–4 mm statt
        max 1 mm) für „echter alter Baumstamm". Dafür: (a) **E-
        Mitberechnung** — aktuell bleibt E je Move unverändert (nur
        X/Y der Außenwand wandern; Gesamtextrusion exakt, lokale
        Liniendichte weicht um den Pfadverlängerungsfaktor ab; bei
        sanften Texturen <5 % unsichtbar, bei tiefen Rillen relevant)
        → E_neu = E_alt · L_neu/L_alt pro Segment mit Summen-Erhalt;
        (b) **Subdivision** steiler Gradienten (Struktur auflösen,
        bevor die Düse sie glattbügelt); (c) **Steilheits-Cap**
        gegen Selbstschnitt/Löcher (Δrad ≤ Faktor × Segmentlänge);
        (d) Inner-Wall-Following + Flip-Realign greifen bereits
        (R224), für Deep-Relief erneut verifizieren.
      Vor jedem Häppchen: Nutzer-Preview/Zusage (bewährte Regel).
      **STAND R265.3 Häppchen 2 (19.11., 7 technische Muster FERTIG,
      Nutzer-Freigabe „mach weiter wie am sinnvollsten"):**
      PERFORATION (runde Dellen, versetztes Raster — bewusst keine
      Durchbrüche, Wand bleibt dicht), VENT (quadratische Aussparungen
      versetzt — Lüftungsgitter), CARBON (2/2-Köper mit diagonalem
      Glanzwechsel, Zell-/Bandperioden ×4-sicher), PINDOTS (echte
      Halbkugelkappen, Kappenprofil (1-d²)^0.62), OCTAGONS (4.3.8.4-
      Kachelung mit geseedeter Größenvariation), CHAINLINK (zwei 45°-
      Drahtfamilien, Über/Unter-Verwebung per Rauten-Parität),
      NETGRID (Fäden + Knoten + tiefe Maschen). 40 Muster gesamt,
      40 Vorlagen (bijektiv). Wrap-Sicherheit: Stagger-/Webe-Paritäten
      brauchen GERADE Periodenzahlen (rows += rows&1 etc.) — CARBON/
      NETGRID haben gewollte Zellstufen, ihr Nahtversprechen ist
      „Sprung an der Naht ≤ Sprung im Feld" (R175-Regel, so gemessen).
      Verifiziert: r238 48/48 (R265.3-Sektion: Relief+Naht fair,
      Distinctness 14 neue vs. 10 Klassiker, PERFORATION rund+versetzt
      per Richtungs-Sonden, VENT quadratisch per Sehnenmessung √2,
      CARBON Bandflip+Periodenschluss, PINDOTS Kappenprofil,
      OCTAGONS Füllfaktor ~0.53, CHAINLINK längs>quer, NETGRID
      Knoten hoch/Maschen tief), macro_render 2112/2112, megatest
      203/0, r165 + r199 clean; Matrix-Previews (39 prozedurale /
      24 kuratierte) + Nutzer-Preview + TEXTURING.pdf (49 Seiten,
      40 Muster) + MANUAL-Katalog neu.
      **STAND R266 DEEP RELIEF (19.11., IMPLEMENTIERT — Nutzer-Preview
      vorgelegt):** Tiefe jetzt 0.05–4.0 mm (BUMPS; >1.0 = Deep-Modus,
      toolchain-Range mitgezogen). (a) **E-Mitberechnung** umgesetzt:
      je Chord E_neu = E_alt·L_neu/L_alt auf relativen-E-Abschnitten
      (M83; Schreibposition wird getrackt inkl. Travels + Bett-Clamp),
      Steilheits-Clamp 0.45–1.8×, Summen-Erhalt per Restkorrektur am
      letzten Chord — gemessen am Uniform-Zylinder: rel. Fehler 4.6e-05
      (pure 5-Dezimalen-Rundung), 0 Clamp-Verletzungen; rose-Fixture:
      Quantil-Ratios 0.84–1.00. Absolut-E bleibt slicer-echt (Header
      sagt es). (b) **Subdivision** nach Steilheit: bis ~0.4 mm Höhen-
      schritt/Chord (cap 256 Teile). (c) **Steilheits-Cap** = der
      0.45–1.8×-E-Clamp (gegen Über-/Unterextrusion an Klippen);
      Wandkontinuität per Querschnitt gezeigt, Inner-Follow + Flip
      (R224) erneut verifiziert (arc_fallback 0, inner_shifted > 0).
      (d) Zwei FELDBUGS mitgefunden+gefixt: X-only-Purge-Zeilen
      („G1 X60 E9" ohne Y) ließen den Stats-Präpass crashen (vwbus-
      Fixture, TypeError ay+=None — Betrifft jede Orca/Purge-Datei!)
      und „M83 ; use relative…" (Kommentar) schaltete den E-Modus-
      Tracker nie um (rose-Fixture — betraf auch R95-Arc-Verteilung).
      Regression: Tiefe ≤1.0 mm byte-identik zum alten Motor (3
      Fixtures). Gates: macro_render **2120/2120** (+8 R266-Tests:
      Range, E-ride exakt, M83-Kommentar, Abs-E-Teilsequenz+Max,
      Purge-Überleben, Regressionswächter, 4.5mm-Refusal), megatest
      **205/0** (+2 Deep-Runs), r238 48/48, r165 clean, r199 ok.
      MANUAL 5.9 (Deep-Relief-Absatz, Depth-Range, E-Versprechen
      präzisiert, Pattern-Zeile 39+MAP/5 Seiten — war widersprüchlich),
      TEXTURING.pdf Tiefe 0.05–4. Preview: analyse/
      r266_deep_relief_preview.png (4 Panels feste mm-Skala,
      Querschnitt, E-Dichte aus echtem G-Code).
      **Späterer Abgleich:** PR #20 ist gemergt und enthält den V5-Quellcommit;
      der früher hier genannte Merge-Vorbehalt ist historisch überholt. Titel
      und Beschreibung des PR allein hatten zuvor zu einer falschen Einordnung
      geführt. Ein finales V5-ZIP und eine Feldabnahme sind dadurch nicht belegt.
      Einzelheiten: `docs-notes/BRANCH-ABGLEICH-UND-ORDNUNG.md`.
      **Historischer Stand vor dem Merge:** Merge-Go für PR #20
      (V5 `R2-2026-11-19.1`) + finales ZIP + Feldabnahme noch offen.
      Release-Vorbereitung
      IST FERTIG (19.11.): Stempel V5 überall, r81 Stamp-Re-Freeze
      (A/B), MANUAL/TESTANLEITUNG (Kap. 33)/INSTALL/README/AGENTS/
      TOOLS_INVENTORY gepflegt, Release-Bericht
      `docs/RELEASE_R2-2026-11-19.1_REPORT.md`, V4-Engine als
      Rollback-Anchor. DREI echte Funde der kompletten Serien-Batterie:
      (a) R268 RELEASE-BLOCKER — der Update-Odometer (Git- UND ZIP-Tor)
      war datenblind: V5 (…-19.1) galt als älter als V4 (…-18.3), Update
      wäre verweigert worden; beide Tore vergleichen jetzt Datum →
      Zähler → Suffix. (b) Sieben Feldpin-Batterien (r215/r226/r234/
      r237/r240/r242/r244) waren seit V4 unsichtbar rot (verrottete
      .142-Pins/Zähler, Mock ohne _SDM, PREV_VER hartcodiert) — alle
      grün, Pins jetzt DYNAMISCH. (c) stencil_nonce + doctor_nonce nie
      geprimet/gefroren (Replay-Klasse .108), LCD-Tiefenzeile der Textur
      hing bei 1 mm (Deep Relief am Gerät unerreichbar). KOMPLETT grün:
      macro_render 2133, megatest 224/0, review_checks, r81 23/23, r91,
      audit 82/0, r110 10/10, systemtest 214/0, r142 142/0, r143 68/0,
      r197 472/0, r212 20/0, r215 20/0, r226 14/0, r228 13/0, r234 38/0,
      r237 14/0, r240 29/0, r242 20/0, r244 26/0, r238 67/0, r267 34/0,
      r165/r265 clean, r168 19/0, r218 26/26, toolchain 49+22, gcode_re
      10/10. J9 (R267) FERTIG.**
      **STAND R266.3 Häppchen 4 (19.11., 6 Deko-/Haptikmuster FERTIG,
      55 Bibliotheksmuster — Nutzer-Auswahl „sechs ohne Sterne/Ringe"):
      HEARTS (implizites Herz (x²+y²−1)³−x²y³, Stagger-Raster,
      Inhalt fern der Zeilengrenze), GOLF (dichte Halbkugel-Dimples,
      versetzt, ohne Saum, r=0.49 — Stagger-Wrap-Grenze), BASKETBALL
      (schlängelnde Kanäle + Noppengrus, Wobble nur ganzzahlig),
      RAUFASER (flache Fläche + spärliche Faser-Chips in 2 Skalen,
      15 % Chip-Anteil, KEINE tiefen Werte), ROOFTILES (Lagerfugen-
      Schattental + durchgehender Seitenfalz mit Wulst — KEIN Versatz,
      der Unterschied zu Ziegelmauer), CROCHET (Knoten + Arme + TIEFE
      Maschenaugen, 1 Auge/Stitchzelle). Registrierung komplett:
      _TX_PATTERN 55/55/55, LCD 7 Seiten (dynamischer Cap trägt das),
      toolchain kongruent, 6 neue Looks (Bibliothek 55, bijektiv —
      dabei alten Zählfehler im MANUAL gefunden: „53 Looks" war falsch,
      korrekt war 49, jetzt 55). Evidenz: r238 67/67 GRÜN (8 neue
      R266.3-Checks inkl. Stagger-Nahtgesetz, Falz-Durchlauf,
      Maschenaugen-Zählung), macro_render_test 2129/2129 (4 neue
      R266.3-Tests), megatest 220 Runs 0 FAIL, r165 clean, r199 ok,
      TEXTURING.pdf 64 Seiten regeneriert, MANUAL 5.9 (54+MAP/7 Seiten,
      55 Looks), textur-matrix-ist/soll regeneriert. Preview:
      analyse/r2663_deko_preview.png (6 Panels, echte Preset-Tiefen).
      **STAND R266.2 Häppchen 3 (19.11., 9 organische Muster FERTIG,
      49 Bibliotheksmuster):** RINGS (Jahresringe, wandernde
      Ringgrenzen), OAK (Poren-Streaks über Flammenwellen), BEECH
      (feine dichte Faser), KNOT (Torus-Knotenaugen + Gauß-Swirl),
      OLDBARK (anisotrope wrapped Voronoi, Bibliotheks-Look „Alter
      Stamm" mit amp 2.8 — der Deep-Relief-Baumstamm), LEATHER
      (45°-Steppung mm-true via ar), ORANGE (Mikro-Dellen, amp 0.18),
      CRACKS (Voronoi-Netz, Schmalkern 0.07/0.17 + weite Schulter,
      Tiefe 1.25 — druckbar ~0.4 mm Kern bei 6 mm-Zelle), WRINKLE
      (two-octave ridged, längsgestreckt). Registrierung komplett:
      _TX_PATTERN 49/49/49, LCD-Cap DYNAMISCH (war hart auf 4 Seiten/
      27 Muster kodiert — PERFORATION..NETGRID seit R265 auf dem LCD
      unerreichbar, Feldbug gefixt), toolchain 27→49 kongruent, 9 neue
      Bibliotheks-Looks (53 gesamt). Evidenz: r238 59/59 GRÜN, r165
      clean, r199 ok, megatest 214 Runs 0 FAIL, macro_render_test
      2125/2125 (inkl. 5 neuer R266.2-Tests). MANUAL 5.9 Katalog +
      48+MAP/7 Seiten, TEXTURING.pdf 58 Seiten regeneriert,
      textur-matrix-ist/soll.png regeneriert. Preview: analyse/
      r2662_organics_preview.png (9 Panels, echte Preset-Tiefen).
      **Gewünschte neue Familien (Vorschlagsliste, vor Bau mit Nutzer
      abstimmen):** Wände/Mauerwerk — Natursteinmauer, Bruchstein-
      Rhändermauer (drei Sorten Fugenversatz), Fliesen (quadratisch +
      Rechteckversatz, mit Fase), Parkett (Fischgrät + Stabparkett mit
      Nut/Feder-Kerben), Laminat-Dielen (lange Planken, HF-geprägte
      Holzstruktur); Hölzer — Längs- UND Querholz (Jahresringe
      quer), verschiedene Holzarten (Eiche grobfaserig, Buche fein, astig
      mit Ästen); Labyrinth-artiges — **HILBERT ERSETZEN: echte
      Hilbert-Kurve (Distance-Field) statt Zickzack-Bändern**
      (Nutzerbefund: „müsste eher wie ein Labyrinth aussehen“
      — soll es auch sein), plus echte Labyrinth-/Maze-Struktur;
      technische/moderne Strukturen — Hexagon-/Oktagon-Zellmuster
      (variabler Zelldurchmesser), Perforationsblech (rund + quadratisch
      versetzt), Carbon-/Twill-Gewebe, Pin-/Noppen-Matrix; organisch —
      Wellblech diagonal, Ledernarben, Orangenhaut (bewusst fein),
      Trockenrisse/Schlammplatten.
      Orientierung erlaubt: klassische 3D-Programm-Texturbibliotheken
      (prozedurale wood/stone/brick/tiles/…), aber nur fürs
      Bump-Mapping interessante Ideen übernehmen.
      Lieferumfang je Muster: Pattern-Funktion + Preset + Kennzahlentest +
      Matrix-Preview-Zelle + TEXTURING.pdf-Katalogseite + r238-artiger
      Feldcheck. **Vor Baubeginn: verbindliche Musterliste dem Nutzer zur
      Bestätigung** (Umfang klären: wie viele neu, welche raus).
- [x] **J9 — SCHABLONEN-GENERATOR (R267, umgesetzt 19.11.2026 nach
      Nutzer-Design).** Bild → **Sprüh-Schablonen-Set** — LCD `Tools >
      Stencil` (nutzt die Lithophane-Bildliste): Quantisierung in
      **2–4 Tonbänder** (`stencil_steps`), **je Band eine flache
      Platte** — Sprühreihenfolge hell→dunkel, Platten auf Passstiften
      gestapelt. Nutzer-Design umgesetzt: **Stege automatisch 3× Düse**
      (`_stencil_bridges267`: Flood-Fill-Insel suche, horizontale
      Brückenstrips, max 80 Iterationen — das O-Innenstück bleibt
      angebunden), **Rechteckplatte mit durchgehendem 8-mm-Rand + 4
      Passlöcher D4.2 mm an IDENTISCHER Position in jeder Platte**
      (Ecken (FR/2, GR−FR/2), Stack auf M4-Pins), **optionale
      Negativ-Schablone** (`stencil_negative`: Motiv steht, Hintergrund
      sprüht durch). Ehrlich statt haarfein: ein Band < 2 % der Fläche
      wird weggekürzt (Schrittzahl reduziert sich mit Notiz) —
      Flächenaufdrucke füllen oft weniger Bänder als bestellt.
      Engine `make_stencil` + Watcher + Makros STENCIL_INFO/STENCIL_CREATE
      + LCD-Menü (Settings + 10 Bild-Slots mit Stern-Arming) komplett.
      Evidenz: r267_stencil_check **34/34** (Bänder, Masken-Partition,
      Loch-Kongruenz, Brücken-Flood, G-Code-Dichte, Determinismus),
      megatest **224/224** (+4 Stencil-Runs), macro_render_test
      **2133/2133** (5 neue R267-Checks + Inventory/Counter-Pflege),
      r265 Manual-Index sauber (268 public), r218 WebUI 26/26 (JSON+
      Embed aktualisiert), MANUAL.md/MANUAL.pdf (5.6 + Index) gepflegt.

## K. Toolchain-Architektur §20 („Effektkette") — begonnen (Sitzung nach `fecf500`)

- [x] **K1 — Konzept + Preset-Vertrag Phase 1.** `analyse/TOOLCHAIN-KONZEPT.md`
      (Ist-Stand belegt: `_spawn_job` r2_postproc.py:25949, `JobRegistry`
      r2_job_service.py:406 mit ram_min_mb-Gates R223, `_GEN_OUT_SET`-
      Ausgabemodi, Vnn_/Cake-Ordnernamen, make_range:1937 als Werkzeug-
      beispiel; Phasen 2–4 + Kompatibilitäts-/Host-Schutz-Kapitel).
      `tools/toolchain.py`: Preset-Schema `r2-toolchain/1`, Registry mit
      3 quellenbelegten Ankern (range/scale/texture mit LCD-Wertebereichen),
      §20.2 ERZWUNGEN (Eingabedatei-Schluessel in jeder Ebene verboten),
      reiner Plan mit temp-/Gate-Markierung je Stufe (§20.3/§22.4),
      Multi-Output-Werkzeuge (Cake) bewusst abgelehnt statt Semantik zu
      erfinden. 21 Orakel-Tests (`tools/test_toolchain.py`). Kein
      Ausführer, kein Queue-/Watcher-/LCD-Anschluss — experimentell.
- [x] **K2a — Registry aus Menü-Daten + Ausführungs-Engine (offline):**
      `build_registry()` leitet alle 8 Mods-Werkzeuge aus web/menu_
      structure.json ab (LCD-Bereiche + SAVE_VARIABLE-Namen — Quelle der
      Wahrheit); `registry_drift()` sichert die Anker-Registry dagegen ab
      (CI-Test schlägt bei LCD-Änderungen an). Anker an Menü-Wahrheit
      korrigiert (seed 1..999, floor/top/brim 0..10, start ab 2; start/end-
      Maximum dynamisch → Fallback 9999 dokumentiert). `run_chain()` setzt
      die §21/§22-Gates physisch durch: Validierung je Stufe (§22.1:
      existiert/lesbar/nicht leer), Temp-Löschung ERST nach Übernahme
      (§22.4-Orakel: Abbruch lässt unübernommene Zwischenstände liegen),
      Zustände queued/running/success/failed/cancelled, Ausgabemodi save/
      preview/queue mit Registrierungs-Hook (Hook-Fehler = FAILED), kein
      Überschreiben, Eingabeprüfung vor Start. 18 neue Tests, 39 gesamt.
      Commit `feat: derive toolchain registry from menus and enforce chain
      gates`.
- [x] **K2b/1 — echte Werkzeuge als step_runner (offline bewiesen):**
      `tools/toolchain_steps.py` — Adapter für range (make_range:1937),
      scale (apply_scale:23861, Prozent→Faktor, Taper, Bett-Zentrierung),
      twist (apply_twist:24186), mirror (apply_mirror:24442, LCD-Index
      0=X/1=Y), texture (r2_texture.apply_texture:672, BUMPS-Modus); Engines
      schreiben in den Schritt-Workspace, Adapter überführen auf die
      Plan-Namen Vnn_ (os.replace). Lazy-Import per importlib (Muster
      v1_range_cause_check). Anker-Registry auf 5 Werkzeuge erweitert
      (twist deg -720..720, mirror Achse x/y) mit Menü-Aliasen im
      Drift-Wächter. `tools/test_toolchain_steps.py` (11 Tests): echte
      Dreierkette range→scale→twist auf markierter Synthetik-Datei (alle
      Gates, Temps nach Übernahme gelöscht), Skalier-Orakel (50 % →
      X-Spanne halbiert), Spiegel-Orakel (Spanne bleibt), Textur auf
      Außenwänden, Engine-Guard-Fehler wird nachvollziehbarer Schritt-
      Fehlschlag. NEBENERKENNTNISSE (Verhalten wie geliefert): make_range
      KLEMMT end auf die echte Schichtzahl (2..99 auf 6 Schichten druckt
      2..6; nur leeres Fenster = Fehler mit Klartext), apply_scale lehnt
      No-Op (100 %/100 %) ab. Kein Watcher/Makro/LCD geändert.
- [x] **K2b/2 — Watcher-/Makro-/LCD-Anbindung (R259, erledigt):**
      `TOOLCHAIN_APPLY`-Makro (17_generator.cfg: R160-Doppelklick, Guard-
      Kette, `_GEN_GO KEY=toolchain`, Nonce-Increment) → Watcher-Dispatch
      (`toolchain_nonce` in NONCE_KEYS + Priming + _freeze133: Ketten-
      Schreibarbeit wartet auf Idle wie jeder Generator) → EIN
      `_spawn_job('Toolchain', …)` pro Kette. Preset-Auflösung als
      testbare Funktion `load_preset_file` (tools/toolchain.py: JSON-/
      Lesefehler/Vertragsverletzungen → Klartext, Watcher meldet per
      NOTIFY). Job-Innenleben: plan_chain mit first_version=
      _next_gen_version(Toolchain/) (kein Kollidieren mit früheren
      Endausgaben, §22), run_chain + plan_step_runner (gemischte
      Ketten; laufendes r2_postproc-Modul wird als _PP injiziert — kein
      zweifaches Laden, Pi Zero 2 W), on_output-Hook für queue/preview
      (_sel_line-Registrierung), _meta_finalize(force=True) auf der
      Endausgabe. Preset-Auswahl ALS DATEI: SD-Browser-Klick auf .json
      (SDNAV_GO in 13_system.cfg; .json neu in _SD_EXT151 sichtbar),
      Beispiel-Preset presets/toolchain/scale-twist.json wird beim
      ersten Watcher-Start in den Toolchain-Ordner geseedet (gelöschtes
      Beispiel bleibt gelöscht). LCD-Menü `Pre-Print > Mods >
      Toolchain` (Preset/File/How/Apply). Grenze dokumentiert: Ketten-
      Eingabe = Datei im Gcodes-WURZEL-Ordner (§20.2). Gates: macro_
      render 2110/2110 (7 neue R259-Tests: Makro rendert+guards,
      Nonce-/Freeze-/Folder-Registrierung, .json-Pick, Beispiel
      shippt), r81 23/23 ohne Re-Freeze (keine Engine-Änderung;
      Versions-Bump + r81-Re-Freeze gehören zum Release-Schritt),
      audit_sweep 82/0, megatest 190/0, test_toolchain 45 (load_
      preset_file + first_version), test_toolchain_steps 19 (Ende-zu-
      Ende-Kette von der DATEI, Zweitlauf-Versionshebung, Verdrahtungs-
      Guards). r2_postproc_next.py als Byte-Kopie synchron gehalten
      (R252-Regel). NEBENERKENNTNIS: Klipper-Jinja kennt keinen
      `endswith`-FILTER — Methodenaufruf `.lower().endswith()` nutzen,
      und Filter+Methodenaufruf lassen sich nicht mischen (erst `set`).
- [x] **K2b/3 — Benennung & Unterordner-Eingaben (R260, Nutzer-
      Entscheidung zu OFFENE-FRAGEN #19):** Ketten-Quelle aus Unter-
      ordnern erlaubt (§20.2 → relative Pfade, `..`/absolut unmöglich);
      Umlaut-Umschrift vor dem Sanitize in Engine-_gen_stem (ALLE
      Generatoren) und Plan-Stem (`Größer Rahmen` → `Groesser_Rahmen`
      statt `Gr_er_Rahmen`), Zwillings-Maps mit Drift-Wächter;
      ENDAUSGABE trägt den Preset-Namen als Wortkette
      (`V06_Mein_Teil_ScaleUpTwist.gcode`), Temps plain; ein führendes
      V<nn>_ einer Vorgänger-Ausgabe fällt aus dem Stem; Preset-Namen
      dürfen Umlaute tragen. Gates: macro_render 2112/2112, r81 23/23,
      audit_sweep 82/0, megatest 190/0, test_toolchain 47,
      test_toolchain_steps 21. Bestätigt für den Nutzer: Unterordner
      listen im LCD-Browser schon heute NEUESTE ZUERST (R187), Root
      bleibt A–Z; Gen-files-Browser (12 neueste) existiert.
- [x] **K3 — Phase 3 Bedienoberfläche (R259/R260/R261, erledigt):** LCD-
      Menü mit R259 geliefert; Web-Spiegel über den Menü-JSON-Export
      automatisch (Toolchain-Knoten enthalten); **Fortschritt je Stufe
      (R261):** `run_chain(on_step=…)` mit Start-Semantik (feuert, BEVOR
      der Schritt läuft), der Watcher-Job schreibt `M117 Chain n/N:
      <Werkzeug>` + Journal-Zeile — Hook-Fehler sind Kosmetik und werden
      geschluckt (asymmetrisch zu on_output: Registrierung ist Gate).
      Preset-Verwaltung bleibt **bewusst dateibasiert** (Mainsail/
      Dateisystem) — kein LCD-Submenü für speichern/laden/löschen.
      Tests: test_toolchain 49 (2 neue on_step-Orakel: Reihenfolge/
      Start-Semantik, Kosmetik-Regel), test_toolchain_steps 22
      (Verdrahtungs-Guard).
- [x] **K4 — Phase 4 (R262/R263, ERFÜLLT):** §22.3 verifiziert (Kette
      unter gen_busy, alle vier Startwege verweigern, kein Deadlock);
      MANUAL Kap. 5.21 + 14 + 25; TESTANLEITUNG Kap. 32 + aktueller
      Header/Boot-Check (standen noch auf .141/.142a); TOOLS_INVENTORY
      Stand V4 + Chain-Zeilen; test_review_bundle an getrackte
      Übergabe-Quellen angepasst (13. Auftrag); Presets im Paket
      (presets/toolchain/ im ZIP, r199 12/12); Version R2-2026-11-18.3/
      V4 überall gestempelt (inkl. Web-Badge + Page-State R263, r218-Pin);
      r81 stamp-class re-frozen über den echten Toolchain-Code (A/B:
      V4-Modul mit alten Stempeln == V3-Goldens byte-identisch, alle 23;
      pr01-pr10 unverändert); backups/r2_postproc_R2-2026-11-18.2_V3.py
      als Feld-Rollback; Release-Bericht
      docs/RELEASE_R2-2026-11-18.3_REPORT.md; ZIP gebaut aus getracktem
      Baum ohne analyse/ (256 Dateien) + .sha256-Sidecar in releases/.
      Gates: macro_render 2112/2112, megatest 190/0, review_checks PASS,
      r81 23/23, r91, audit 82/0, r110 13/13, r238 30/30, r168 19/19,
      r165 clean, r218 26, toolchain 49+22, gcode_re 10/10.
