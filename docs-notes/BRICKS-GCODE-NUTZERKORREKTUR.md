# Verbindliche Nutzerkorrektur: Bricks erzeugt G-Code

Wörtlicher Nutzerauftrag nach 26.48:

> ich weiß nicht was du die ganze Zeit mit 3mf willst, weil ich will dass der bricks Generator genauso wie alle anderen Generatoren auch gcode generiert.

## Korrektur der Arbeitsrichtung

Der Ausbau des OBJ-/3MF-Handoffs wurde am eigentlichen Ausgabeziel vorbei
priorisiert. Er erfüllt U46-01 nicht. Kein weiteres Export-/Texturpaket als
vermeintliche Fertigstellung. Der Nutzer soll nicht für den eigentlichen
Bricks-Generator auf manuelles externes Slicing verwiesen werden.

Alte ZIPs, Modelle, Audiodateien und bereits vorhandene Exportfunktionen bleiben
erhalten. Ihre Existenz darf aber nicht als Erfüllung des Druckgenerators gelten.

## Geprüfter Iststand (Code 26.48)

- `tools/r2_postproc.py:make_bricks` erzeugt bereits echten G-Code für den
  älteren nativen Codekatalog; `BRICK_CREATE`/`bricks_nonce` und die globale
  `_spawn_job`-Anbindung existieren. Dieser native Katalog ist im aktiven LCD
  deaktiviert und arbeitet nicht aus der neuen Originalteileliste.
- Die aktive Originalkatalog-Teileliste läuft über `CATALOG_ACTION` und
  `r2_catalog_service`. Deren Aktionen `export` und `plates` erzeugen aktuell
  ausschließlich Modelle/BOM, keinen G-Code. Das ist die zentrale offene Lücke.
- Die bloße Reaktivierung generischer nativer Codes oder ein Mapping von
  Originalnummern auf ähnliche B2x4-/Figurengeometrie würde frühere Anforderungen
  an Originaltreue verletzen. Das ist keine zulässige Abkürzung.

## Ziel / Abnahme

1. Aktive interne Bricks-Teileliste mit Original-ID, Farbe und Anzahl als
   unveränderliche Eingabe verwenden; geometrisch passende Extrusionsbahnen
   für die ausgewählten Teile erzeugen, keine Ersatzmodelle.
2. Hauptaktion **G-Code erzeugen**, nicht ein Modell als vermeintliche
   Druckausgabe. Originalteil-Mengen und Löcher/Hohlräume in den tatsächlichen
   Extrusionspfaden prüfen, nicht nur einen G-Code-Header oder Dateinamen.
3. Bettbelegung samt kontaktierendem 1–2-mm-Brim, langsame Erstlage, Material,
   Düse und Schichthöhe berücksichtigen. Farbe braucht einen tatsächlichen
   Druck-/Wechselplan, nicht nur RGB-/Texturmetadaten.
4. Dieselbe globale FIFO, RAM-/Idle-Grenzen, eingefrorene Einstellungen,
   Zwei-Betätigungs-Bestätigung und kooperatives STOP/SKIP nutzen.
5. G-Code muss über den normalen PRINT_START-/Mesh-/Virtual-SD-/Pause-/Z-/Fan-/
   Cancel-/Cleanup-Pfad nutzbar sein. Erzeugen oder Auswählen ist kein
   automatischer Druckstart. Kein Druckertest ohne separate Hardwarefreigabe.
6. Fehlende oder ungeeignete Quellgeometrie, nicht behandelbare Überhänge und
   verlorene Details klar melden statt einen scheinbar erfolgreichen,
   unvollständigen Druckjob auszugeben. Die allgemeine Umsetzung nicht allein
   deshalb als erledigt markieren, weil ein enger Sonderfall funktioniert.
7. Fehler/Cancel hinterlässt keine veröffentlichte Teilausgabe; alte Dateien
   bleiben unverändert. Tests bis zu tatsächlich extrudierter Originalgeometrie,
   Mengen/Farben, Start-/Abbruchpfaden und Druckraumgrenzen erforderlich.

**Status 26.49:** Ein begrenzter direkter Originalkatalog-G-Code-Pfad ist
implementiert und offline an echten Extrusionsbewegungen geprüft. Bedienung,
Nachweis und offene Grenzen: `BRICKS-GCODE-26.49.md`. Die vollständige allgemeine
Abnahme bleibt offen (insbesondere Supports, Dekor-Farbseparation, komplexe
Original-/Botanicals-Sätze und physische Passung). Die früheren
26.47-/26.48-Exporttests allein beweisen diesen Pfad ausdrücklich nicht.
