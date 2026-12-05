# 26.89: gespeicherte Retractwerte vor nativer Anwendung pruefen

## Begrenzter _APPLY_OV_RETRACT-Vertrag

.88 rief den nativen Setter auch ohne aktivierten Override auf. Das setzte den
nativen is_retracted-Zustand zurueck und schrieb RAM, obwohl nichts anzuwenden
war. Text in Praeferenzen wurde still zu 0; ein spaeter ungueltiges Feld konnte
im originalen Handler bereits Laenge/Geschwindigkeit veraendern. Fehlender
Status wurde mit erfundenen Defaults ersetzt. Die .88-Fixture bleibt SHA-fixiert;
die neue No-op-Probe scheitert vor Fix am echten nativen Retract-Status.

Jetzt nur die drei tatsaechlich aktivierten gespeicherten Schluessel anwenden:
RETRACT_LENGTH, RETRACT_SPEED, UNRETRACT_SPEED. Sonst aktuellen nativen Wert
erhalten; Extra bleibt IMMER aktuell nativ, kein neuer Extra-On-Schalter und
kein Lesen eines gespeicherten Extra-Ersatzwerts. Kein aktivierter Schluessel:
echter schreibfreier No-op, ohne nativen Aufruf oder Retract-Reset, auch ohne
optionales Modul. Der interne Helfer akzeptiert keine Parameter.

Vor erster nativer/RAM-Aenderung ALLE effektiven Werte pruefen: endlich,
Laenge/Extra >=0, Geschwindigkeiten >=1 und endliche Laenge-plus-Extra-Summe.
Originale native Minima, keine neuen Softwaremaxima/Maschinenempfehlungen.
Deaktivierte veraltete Praeferenzen werden nicht benutzt. Fehlendes benoetigtes
Modul/Status: erklaerte Ablehnung ohne Ersatzwerte und ohne falsche Speicher-
oder File-Fix-Erfolgsmeldung. Erst native Annahme, dann vier ret_*-RAM-Spiegel.
Keine File-/Live-Spiegel/Praeferenzen schreiben, kein SAVE_VARIABLE.

Gleicher frueher Guard wie .86-.88: _FLOW_SD.active, abort_pending,
cleanup_pending und natives printing-Startfenster vor BEGIN der sechs
reservierten versionierten Dateiprefixe. Nur Console/LCD-Sperrmeldung, vor
Parametern/fehlendem Kontext. Reservierung ist kein kryptografisches Siegel.
Normaler idle/printing/paused-Zustand und normale Dateien bleiben kompatibel.

## Bewusst NICHT als globale Prioritaetsreparatur ausgegeben

Der interne explizite Apply-Helfer behaelt seine bisherige Mode-/Ignore-Policy:
aktivierte Praeferenzen werden ausserhalb der SD-Sperre angewendet, auch wenn
_STATE.ignore_overrides gesetzt ist. PRINT_START ruft ihn bereits vor der
spaeteren Startentscheidung auf; hier einen naiven Ignore-Guard einzusetzen
wuerde bei einem veralteten Flag sogar legitime Starts blockieren. Reihenfolge
der Startentscheidung, AS_SLICED-Gesamtvertrag und LIVE-/Datei-/Profilprioritaet
bleiben separat offen. Kein Umbau von PRINT_START/SET_OVERRIDE_VALUE in .89.

Der aufrufende generische Setter kann Praeferenzen schon VOR dem Helfer
speichern. Ablehnung hier macht diese Speicherung NICHT rueckgaengig. Ein
konkreter SAVE-dann-Apply-Test zeigt: ungueltige Praeferenz bleibt gespeichert,
Firmware und RAM bleiben alt. Auch native Ausnahme NACH Wirkung kann neuen
nativen Wert bei alten Spiegeln hinterlassen. Kein behaupteter uebergreifender
Rollback; folgende aktuelle Abfrage liest den wirklichen Firmwarezustand.

## Vollstaendige Quellpruefung ohne Limittrick

.88 liess nur 303 Bytes Reserve unter dem festen 128-MiB-Reviewlimit. .89
serialisiert ausschliesslich MANIFEST.json kompakt statt eingerueckt. Schema
r2-review-source/1, alle Quelldateien/Bytes, SHA256, Laengen, Warnung und Basis-
Commit bleiben erhalten. Eine zentrale Encodingfunktion wird fuer exakte
Budgetvorhersage UND geschriebenes Manifest verwendet. Validator liest auch
alte eingerueckte Manifeste weiter. Kein Limit angehoben, kein Dateifilter
geaendert, keine historischen Archive/Belege geloescht oder komprimiert ersetzt.
Vier neue Kapazitaetsproben pruefen Semantik/Unicode, Abwaertskompatibilitaet,
vollstaendige Nutzlast und exakt ein Byte Ueberlauf; bestehende Sicherheits-
proben fuer Symlinks, Manipulation, Anzahl, Geheimnisse und Nicht-Ueberschreiben
bleiben aktiv. Das kompakte Reviewarchiv ist weiterhin KEIN Updatepaket.

## Offlinebeleg und verbleibende Grenzen

18 neue Methoden in test_release91_apply_retraction.py: acht Masken in drei
normalen Modi mit beiden Ignore-Zustaenden, No-op bei Retract=True, native
G10/G11-E-/Feed-Emissionen mit State-Restore, Roh-/Status-/Praeferenzfehler,
Minima/Summenueberlauf, getrennte native Ausnahmen, vorgelagerte Speicherung,
historische Gegenbeispiele. Sechs echte gepinnte SD-Reader: Pause/laufende
positive Extrusionsgrenze/initiale Heizgates/erste native Reactorfreigabe vor
BEGIN/Cancel- und Cleanupfehler mit Retry/isolierte Latches vor fehlendem Kontext.

Originale GPLv3-Handler aus Klipper e6c3e65fd583f2759f60dbec20a559e45d08fbd3,
SHA256 87d9ad3fe69bf5e563b5e1a68fad6d9346b4e128d3eb08b233347d757e4d4010.
Dispatcher/SD-Reader gepinnte Originale; Konfigurations-/Status-/Motortransport
sind Doubles, keine installierte Firmware oder physische Extrusionsmenge
behauptet. Kein kompletter normaler Printstart-/Slicerstream als akzeptiert
behauptet. Sechs Produzenten/Menuequellen unveraendert, Legacy-Engines nur
Versionsstempel. Keine Geometrie-/Toleranz-/Planformel-Aenderung.

MASTER/A38/C39/Botanicals insgesamt sowie 32607/93061 bleiben offen. Bestehende
.3-mm-Duese und ausschliesslich 53451-Sondernahtzugabe unveraendert. Keine
physische Druck-/Haftungs-/Passungs-/Montage-/Heiz-/Motor-/Hardwarefreigabe.
Abschlussbelege verification-26.89, Commit und vollstaendiges reproduzierbares ZIP.
