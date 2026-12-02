# Bricks 26.54 – genaue Farbgrenzen und vollständige Originalsatz-Prüfung

**Keine Fertigmeldung für den Gesamtauftrag.** Die drei nun vollständig mit
realen Inventardaten geprüften Botanicals-Aufträge sind noch BLOCKED, nicht
als fertige Sätze ausgegeben. Die übrigen U46-Aufträge bleiben verbindlich.

## Behobene Druckpfadfehler

### Kleine Farbinseln nicht zwischen Abtastpunkten verlieren

Im bisherigen Profil konnte eine schmale Farbinsel zwischen zwei gleichfarbigen
Abtastpunkten liegen. Wenn dieselbe Farbe anderswo im PNG vorkam, genügte der
reine Palettennachweis nicht zum Erkennen dieser Auslassung.

Der direkte G-Code-Pfad schneidet jetzt innerhalb der bisherigen begrenzten
Arbeitssegmente an berechneten Dreiecks-/Hautgrenzen, PLANAR-PNG-Texelgrenzen und
Wechseln der nächstliegenden Quellfläche. Klassifikation erfolgt erst zwischen
diesen Grenzen. Es wird keine Ersatzfarbe gewählt und kein RGB auf ein ähnlich
erscheinendes Filament umgedeutet. Ein mit XY auf drei und E auf fünf
Nachkommastellen nicht ausführbarer kompletter Farblauf wird abgelehnt, nicht
mit `E0.00000` als angeblicher Farbdruck freigegeben.

Für horizontale feste Farbflächen kann alternativ die vollständige kleine
Quell-Dreiecksfläche durch tatsächlich geplante gleichfarbige Bead-Fußabdrücke
belegt werden. Nur numerische Toleranz 0,0000001 mm, keine Verbreiterung um eine
halbe Düse zum Überdecken fehlender Farbe. Andere 3-D-Flächen/TEXMAPs erhalten
diesen Ersatznachweis nicht. Nicht erreichte Dekorflächen bleiben gesperrt.

**Keine pixelgenaue physische Druckzusage:** Düsen-/Beadbreite, Schichtraster und
Oberflächenhaut bleiben physische Auflösungsgrenzen. `pixel_exact=false` bleibt
im Manifest. `analytic_color_boundaries=true` kennzeichnet die präzisere
Bahnaufteilung; `samples` zählt weiterhin Klassifikationsabfragen, nicht eine
vermeintliche optische Druckauflösung. Die bisherige PAUSE-/manuelle Lade-/
Priming-/RESUME-Route bleibt unverändert; kein automatisches Purgen/Entladen.

Neue gemeinsame Arbeitsbudgets pro Teil: 2 Mio. Flächentests, 1 Mio.
Oberflächenpaarvergleiche, 500000 Grenzschnitte und insgesamt 20000 Bead-
Nachweissegmente. Auch in diesen inneren Schleifen kooperatives STOP. Die
bisherigen Paletten-/Index-/Abtastungs-/Swap-/Bewegungs-/Auftragsbudgets gelten
zusätzlich. Parameteränderungen, zweite Queue oder Druckstart gibt es nicht.

### Doppelt gegenläufige innere Schnittkanten

Ein geschlossener, richtungsbilanzierter Quellschnitt kann eine innere Fläche
zweimal gegenläufig durchlaufen. GEOS meldete deren Nullbeitrag als Dangle und
verweigerte auch sonst eindeutige Konturen. Nun werden nur durch vorhandene
Quellsegmente belegte, exakt gegenläufige genodete Teilstücke aufgehoben.
Keine neue Kante, kein offener Pfad geschlossen, kein `buffer(0)`-Repair und
keine Kappe erfunden. Richtungsbilanz, Winding und Quellrandprüfung bleiben.
Außerhalb geschlossener Quell-Außenringe liegende Nullstärken werden weiterhin
abgewiesen. Hohlräume werden durch diese reine Prüf-Hülle **nicht gefüllt**.
Sonderfall nur retrazierter Nullflächen ohne ursprünglich eingeschlossene
Fläche: leerer Schnitt statt erfundenem Material. Entgegengesetzt doppelte
vollständige Festkörper bleiben gesperrt. Maximal 1 Mio. Knotentests, mit STOP.

## Konkrete Fehler statt pauschal ungeeigneter Drucklage

`Bricks/Pruefberichte/Pruefung-Vnnnn/pruefung.json` enthält bei fehlgeschlagener
AUTO-Lagensuche jetzt jede geprüfte Lage und ihre konkrete Ursache, dazu
Teil-ID, LDraw-Datei und gebundene Quellhashes. Höchstens 32 Dependency-
Beispiele; Hash über alle Dependencies und Gesamtzahl bleiben erhalten.
`PRUEFUNG.md` nennt die untersuchten Lagen. Keine beliebigen Quelltexte als
Klipper-Befehle oder LCD-Fehler ausgeführt. Gesamtliste bleibt atomar:
keine scheinbar erfolgreiche Teil-G-Code-Ausgabe bei gesperrten Positionen.

## Reale Originaldaten, kein synthetischer Botanicals-Ersatz

Der gepinnte öffentliche Rebrickable-CSV-Spiegel enthält Inventare für **37
von 46 hartcodierten Referenz-IDs**, insgesamt **2470 Positionen / 19448
Nicht-Ersatzteile**. Neun IDs sind in diesem Spiegel nicht belegt. Das ist
weder Live-API-Abnahme noch Aussage über die Veröffentlichung dieser neun
Modelle. Insbesondere keine erfundenen Mengen für fehlende Referenzen.

Drei vollständige Listen wurden tatsächlich durch den G-Code-Auftragsbauer
geprüft: **40646-1 Narzissen: 216**, **40461-1 Tulpen: 111**, **40460-1 Rosen:
120** Teile. Genau **56 Listenpositionen / 447 Exemplare** angefordert und
alle Positionen geprüft. Ergebnis weiterhin BLOCKED; kein Komplettsatz und
keine veröffentlichte G-Code-Teilausgabe. Die Berichte unterscheiden fehlenden
exakten Dateilookup, offene/inkonsistente Geometrie, Detail-/Supportgrenzen.
Der Offline-Prüfer besitzt bewusst keine geratenen LDraw-Aliaszuordnungen;
ein fehlender exakter Dateiname beweist daher nicht, dass eine Live-
Rebrickable-Zuordnung ebenfalls fehlt.

Aktuelle Bibliothek: `kulits/ldraw-parts`, Revision
`7445329b39b9f28d23e0b4ee8121e9faddddc8fb`. CSV-Spiegel:
`Zeka3535/LEGO-Part-Catalog`, Revision
`5a2a3610276326d8e140764b339048a2f3ed5f59`. Hashes, Original-Inputs,
Fehler und ausführbare Reproduktionsanleitung: `verification-26.54/`.
Keine fremden CSV/DAT/PNG oder erzeugten Druckdateien im Updatepaket.

Die aktuelle Originalquelle 3039 hat ein 2024 vollständig überarbeitetes
Unterteil. Sie funktioniert bereits ohne Absenken einer Schutzprüfung;
der ältere 2022-Mirrorbefund war nicht auf diese Quelle übertragbar. Sechs
reale Originalexemplare (3039, 3068bp04, 3068bp05 je zweimal) als tatsächlicher
Mengen-/Farb-G-Code unabhängig geprüft. Kein Satzinventar und keine Behauptung
über offizielle Verfügbarkeit der gewählten Grundfarben.

## Wiederholbar selbst prüfen (Entwickler, kein Druckertest)

`tools/verify_bricks_sets.py --help`: lokale Inventories-/Colors-/geteilte
Inventory-parts-CSV, lokale Originalbibliothek und **neues** Ausgabeverzeichnis
angeben. Liest höchste Inventarversion, ignoriert Spares, lehnt doppelte Zeilen/
Dateien ab und benutzt den echten Auftragsbauer. Kein Netzwerk, Druckerzugriff,
Auto-Start oder automatischer Alias. Referenzhülle 220×220×250 mm, PLA, 0,4-mm-
Düse / 0,2-mm-Schichten; keine Änderung einer realen Druckerkonfiguration.
Exit 0 nur bei Erzeugung aller gewählten Listen; bei BLOCKED/MISSING_INVENTORY
Exit 2 mit konkreten JSON-Nachweisen. CSV maximal 200 MiB / 3 Mio. Zeilen.

## Noch offene Implementierung – ausdrücklich nicht nur Hardware

- Allgemeinere druckbare Startauflagen/abtrennbare Anfangsstützen und weitere
  Stützstrategien; vorhandene Ein-Luftschicht-Profile können nicht jeden
  schrägen oder gerundeten Anfang sicher tragen. Keine Freigabe nur wegen
  gesetztem Support-Modus.
- Weitere konsistente Quellschnitt-/Detailfälle und verifizierte Original-
  Zuordnungen. Tatsächlich fehlende Kappen/offene Außenflächen dürfen nicht
  still geschlossen werden.
- Vollständige originalgetreue Erzeugung der geforderten Botanicals-Listen und
  ihrer Dekorationen. Die 75 Varianten der hochgeladenen adaptierten Vorlage
  haben außerdem weiterhin keine belegte Originalmontage-/Verbindungsreferenz;
  CSV-Satzlisten ersetzen diesen Nachweis nicht.
- Reale Passung, Farbwirkung, Stützfestigkeit/-trennung zusätzlich ungeprüft.
  Kein Test-Go und keine Bewegung an einem Drucker durchgeführt.
