# Pruefbelege 26.83: bewegungsloser LCD-Riemenrechner

Vertrag: `docs-notes/BELT-TENSION-26.83.md`. C39-08-Teilpfad, keine globale
Hersteller-/Sensor-/Hardwareabnahme. Drei extern gemessene Grundtoene plus
bekannte freie Laenge und lineare Masse; optionales Hersteller-Soll. Hier
wurden ausschliesslich synthetische Zahlen eingegeben, KEINE Sensorwerte
am Drucker erhoben. Reine RAM-Operationen/RESPOND, keine Motor-/Heizerbefehle,
keine SAVE_VARIABLE-/SAVE_CONFIG-, Offset-/Skalierungs-/Profilkorrekturen.

Die neue Suite hat 16 Methoden: unabhaengiges Decimal-Orakel in SI,
Permutationen/Median/Spannweite, quadratische Skalierung und Rechengrenzen,
fehlende Daten/Sollwerte, atomare Ablehnung von Text/NaN/Inf/Unbekanntem,
frische Messreihen/Snapshotinvalidierung, erneut validierter RAM-Zustand,
komplette LCD-Eingabefolge ohne Webzwang und leere/20-Spalten-Templates.
Zwei falsche Einheitenfaktoren und Mittelwert-statt-Median als Gegenmutationen
weichen vom unabhängigen Orakel ab. Alle sechs gepinnten SD-Reader koennen
nach reiner Rechnerbedienung ohne Frozen-/Praeferenzaenderung fertig werden.
Geraete/Displaykontext sind Status-/Recordingdoppelgaenger, keine physischen
Mess-/Kraft-/Display-/Motorbelege. Normale standby/printing/paused-Zustaende
im RAM-Nebenwirkungstest sind ausdrueckliche Statusdoppelgaenger.

Baseline: fehlender Rechner im alten Paketstand (KeyError) vor Implementierung.
Erster 14-Test-Lauf schlug wegen als Literal statt Jinja-Ausdruck geschriebener
leerer Dicts fehl; korrekt auf VALUE="{ {} }" umgebaut. Zweiter Lauf deckte
ein Semikolon in RESPOND auf (Klipper schneidet dort ab), entfernt. Dritter
14-Test-Lauf gruen. Danach zwei zusaetzliche LCD-/Gegenmutationsmethoden:
erster 16-Test-Lauf fand fehlenden menu-Templatekontext im Testhelper; auf
wirklichen ENV-Kontext umgestellt, 16/16 gruen. Maximalbreiten der sechs
Eingabefelder anschliessend explizit ergaenzt/geprueft. Keine Betriebsgrenze
oder Produktassertion abgeschwaecht. Configvalidator fand zusaetzlich einen
fehlenden expliziten lower-Filter beim bereits kleingeschriebenen Resetkey
und einen Semikolonrest in alter erweiterter Menuehilfe; korrigiert, 0 Fehler.

Ein alter Arbeitsablauf nannte ein nicht existentes embed_menu_export.py.
Fehllauf erhalten, diesmal unter set -e abgebrochen; den wirklichen
menu_json_export.py --embed web/index.html ausgefuehrt und menu_sync_check.py
geprueft. Neue LCD-Struktur und Web-Fallbackexport sind tatsaechlich synchron.

Zusaetzlich 30 unabhaengige synthetische Decimal-Zahlenproben und zwoelf
strukturierte native Reader-Bedienablaeufe (paused und laufende G1-Grenze je
Werkzeug). Laufender Snapshotvergleich am tatsaechlichen Unterbrechungsrand,
nicht aufgrund angenommener vorheriger Zeilenfolge. Alle sechs Produzenten
bytegleich .82, CALIBRATE_BELT-Body parsergenau gleich .82. Keine Geometrie,
FIFO, Heizgrenze, Kalibrier-Ergebnisformel oder Bauteiltoleranz geaendert.
Beide Legacy-Engines nur Release-Stempel; 23 alte Goldens mit In-Memory-
Altstempel gegen .82 unabhaengig bewiesen, dann intentionaler Stamp-Refreeze.

Abschliessende Testergebnisse, Quell-CI und das reproduzierbare komplette ZIP
werden nach erfolgreichem Abschluss ergaenzt. Keine vorweggenommene Freigabe.
MASTER/A38/C39/Botanicals und 32607/93061 bleiben offen. Keine physische Druck-,
Haftungs-, Passungs-, Montage-, Kraft-/Frequenzsensor- oder Hardwarefreigabe.
