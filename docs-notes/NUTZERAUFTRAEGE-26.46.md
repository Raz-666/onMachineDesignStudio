# Aktiver Zusatzauftrag 26.46 – Reihenfolge und Abnahme

Dieser Auftrag ergänzt REGISTER-81/A38/C39/MASTER und ersetzt nichts.

| ID | Auftrag | Abnahmekriterium / aktuelle Grenze |
|---|---|---|
| U46-01 | Bricks zuerst fertigstellen und vollständig integrieren | Originalkatalog/Teilelisten/FIFO erhalten; tatsächliche Mengen auf Platten, geometrisch passende Anordnung, Herkunft/BOM/Farben; keine generischen Ersatzteile. Originalmontagen und reale Passung/Slicing nicht aus Metadaten behaupten. |
| U46-02 | Blocks fertigstellen, unter Pre-Print > Tools | Aktuelle Datei übernehmen, Modell und sinnvoll sicherer Druckpfad, verständliche Grenzen, FIFO/Bestätigung/kein Neustart-Replay; Quellgeometrie nicht erfinden. |
| U46-03 | Mold ebenfalls unter Pre-Print > Tools, Offset eine Ebene höher | Tatsächliche Menüwege/Export/Web und alte Console-APIs erhalten; kein versehentliches Starten durch Parametereditieren. |
| U46-04 | Alle Pre-Print-Tools als Toolchain-Jobs | Echter Adapter statt totem Add-Knopf, eingefrorene Einstellungen, korrekter typisierter Handoff, Mehrfachausgaben nicht still verlieren; Offset ausgenommen. |
| U46-05 | Schablonen reparieren, zusätzliche Ein-Ebenen-Schablone | Materialflächen statt nur Umrisse; ausgesparte Motivbereiche bleiben wirklich frei, unterscheidbare Tonbereiche/Platten; echte Extrusionsabdeckung gegen Masken prüfen. Eine Schablone ist nicht bloß eine Druckschicht. |
| U46-06 | Weitere sinnvolle Kalibrierdrucke auf echtes SD-Streaming | Vorhandenen Lifecycle/FIFO/LCD-Steuerung verwenden, eigenständiges Geometrieorakel und Fehler-/Pause-/Z-/Fan-/Cancel-Nachweise. Kein printing-Flag als Ersatz. |
| U46-07 | Erste Schicht generell langsamer und 1–2mm Brim für Generatoren | Extrusion der ersten Schicht tatsächlich 25–30mm/s oder 40–50% des Normaltempos, auch nach Normalisierung; Kontaktbrim je Objekt, Platzprüfung inklusive Brim. Plotter-/Modellausgaben nicht mit Extrusionsbefehlen beschädigen. |
| U46-08 | Frame-Jobliste analog Labels/Bricks | Mehrere kleine Frames inkl. zugehöriger Teile auf einer Platte, echte kollisionsfreie Belegung; Add atomar abweisen wenn voll, Zustand unverändert, alle Einstellungen pro Job einfrieren. |

Status und konkrete Prüfnachweise werden bei der Umsetzung ergänzt. Alte
Erledigt-Häkchen sind keine Abnahme dieser neuen Anforderungen. Hardware-/
Originalquellen-Abhängigkeiten bleiben ausdrücklich von Offline-Implementierung
getrennt. Kein Test-Go für reale Drucker-Konfiguration oder Bewegungen erteilt.

## Teilstand 26.46

- U46-01 **teilweise**: Originalmengen-OBJ-Plattenexport/FIFO implementiert;
  Originalmontage, Printability/Slicing, Botanicals-Komplettsets bleiben offen.
- U46-02 **teilweise**: Menü, STL und konservativer unterstützter Voxel-Druck;
  freie Überhänge werden verweigert, keine allgemeine Solid-/Supportrekonstruktion.
- U46-03 **umgesetzt/offline geprüft**: gewünschte Menüverschiebungen und Webexport.
- U46-04 **teilweise**: zehn echte G-Code-Adapter, zusätzliche Add-Knöpfe;
  Cut/Mold nur explizite Einzelhälfte, Plot nur terminale Pen-Datei. Allgemeine
  Modell-/Multifile-Ketten und vollständige Mold-Settingsvererbung weiter offen.
- U46-05 **Offline-Geometrie geprüft**: tatsächliche Füllung gleich Materialmaske,
  freie Cutouts, vier verschiedene Tonflächen, zusätzliche Ein-Ton-Option.
- U46-06 **offen, in dieser Version nicht migriert**. FLOW-SD bleibt erhalten.
- U46-07 **teilweise**: Normalisierer-L1 je Objekt und mehrere Kontaktbrims;
  globale Pflichtbrims/allumfassende Geometrie-/Kalibrierungsabnahme noch offen.
- U46-08 **implementiert/offline geprüft** für komplette Single-Plate-Frames:
  persistente Liste, Originalpfad-Preflight, Schichtdruck, echte Voll-Ablehnung.
  Split-Kits bleiben bewusst auf dem separaten bisherigen Generatorpfad.

Bedienung/Grenzen: `TOOLS-UND-PLATTEN-26.46.md`.

## Teilstand 26.47

U46-01 weiterhin **teilweise**: zusätzlich farbgetrennte Originalmengen-3MF,
einzelne Build-Instanzen, feste Flächenfarben/BFC und ehrliche Topologiebefunde.
Originalquelle 3001 unabhängig mit lib3mf gelesen, aber nicht geschlossen;
keine vollständige Originalmontage-/Botanicals-/Slicing-/Passungsabnahme.
Andere U46-Status unverändert. Details: `BRICKS-3MF-26.47.md`.

## Teilstand 26.48

U46-01 **weiterhin teilweise**: PLANAR-PNG-Dekorationen werden im 3MF erhalten,
inklusive Original-/Ableitungsnachweisen, keine unbedruckten Ersatzteile bei
Fehlern. Nicht mit Filamentseparation, vollständiger Originalmontage oder
Botanicals-/Slicing-/Passungsabnahme verwechseln. Übrige U46-Status unverändert.
Details: `BRICKS-TEXTUREN-26.48.md`.

## Teilstand 26.49 – Nutzerkorrektur direkt umgesetzt, allgemeine Abnahme offen

U46-01 weiterhin **teilweise**, aber erstmals aktive Originalteileliste direkt
zu echtem G-Code: ID/Menge/Farbe, echte Quellschnitte und Innenloecher,
Farbplatten, Kontaktbrim/Erstlage, eingefrorene Hardware/Druckwerte,
Zweifach-LCD, globale FIFO/STOP und atomare Gesamtausgabe. Kein externes
Slicing als Ergebnis, keine nativen Ersatzformen. Tatsächlicher gepinnter
3001-Originalnachweis mit zwei Exemplaren und Hohlraumpruefung vorhanden.
Supports, Dekor-Filamentseparation und allgemeine Botanicals-/Passungsabnahme
bleiben offen; andere U46-Auftraege unveraendert. Details: `BRICKS-GCODE-26.49.md`.

## Teilstand 26.50 – Drucklage ohne Ersatzgeometrie

U46-01 weiterhin **teilweise**: direkte Original-G-Code-Erstellung jetzt mit
wählbarer, belegter starrer Achsausrichtung. AUTO prüft bis zu sechs echte
Bahnpläne samt Bett/Z/Brim, Material, Quell-Auflage und Suchbudget. Echte
Originalquelle 3068b ergibt umgedreht erstmals den zuvor verweigerten Druckpfad.
ORIGINAL bleibt mit 26.49 kompatibel. Keine allgemeinen Supports oder Dekor-
Filamentseparation; weitere U46-Punkte unverändert. `BRICKS-DRUCKLAGE-26.50.md`.

## Teilstand 26.51 – Bettstützen, keine allgemeine Support-Fertigstellung

U46-01 weiterhin **teilweise**: opt-in geradlinige PLA-Bettstützen mit echter
Extrusion, freiem Quellkorridor, XY-/Z-Trennung, Brim, Budget und unverändertem
FIFO-/LCD-Auftrag. Original 3001 umgedreht mit zwei Exemplaren nachgewiesen.
Keine auf dem Modell startenden Stützen, keine Dekor-Filamentseparation oder
Botanicals-Komplettsatz-/Hardwareabnahme. Andere U46-Status unverändert.
Details: `BRICKS-BETTSTUETZEN-26.51.md`.

## Gesamtauftrag nach erneutem Nutzerhinweis – 26.52

U46-01 bleibt **offen/teilweise, nicht fertig**. Mehr als 32 Originalexemplare
jetzt als ein begrenzter atomarer Auftrag: reale G-Code-Platten, exakter
Teile-/Mengen-/Farbabgleich und Quellenbindung, BOM/Druckplan, bei gesperrten
Positionen vollstaendige Diagnose statt Teilfreigabe. Orientierte geschlossene
Schnittueberlagerungen ohne erfundene Loecher. Dies ersetzt NICHT die offenen
allgemeinen Supports, Dekor-Filamentseparation oder den Nachweis aller
originalgetreuen Botanicals-Saetze. Hardwareabnahme separat. Andere Auftraege
unveraendert. Details: `BRICKS-GESAMTAUFTRAG-26.52.md`.

## Teilstand 26.53 – begrenzte Modellstützen und manuelle Farbextrusion

U46-01 **weiterhin teilweise/offen**: zusätzlich senkrechte Modellstützen mit
realen Luftinterfaces/Quellbead-Untergrund und begrenzte feste Flächenfarben/
PLANAR-PNG als echte getrennte G-Code-Extrusion. Normale PAUSE, manuell
laden/primen, bewusst RESUME; kein Werkzeug-Raten/Auto-Purge. Kein pixelgenauer
Dekorbeweis, keine vollständigen Original-Botanicals-Sätze. Allgemeine
Geometrie-/Support-/Dekorlücken sind weiter Implementierungsarbeit.
Andere U46-Aufträge unverändert. `BRICKS-STUETZEN-FARBEN-26.53.md`.

## Teilstand 26.54 – echte Komplettlistenprüfung, weiterhin nicht fertig

U46-01 bleibt **teilweise/offen**. Berechnete Quellflächen-/PNG-Grenzen im echten
Farb-G-Code, interne gegenläufige Nullschnittkanten ohne Kanten-/Kappenergänzung,
konkrete AUTO-Lagen-/Quellhash-Diagnose. Drei vollständige reale Satzinventare,
447 Teile / 56 Positionen, tatsächlich geprüft, aber weiter BLOCKED, ohne
G-Code-Teilsatz. Weitere Startauflagen/Supports, Originalgeometrie-/Detailfälle
und vollständige originalgetreue Botanicals-Abnahme bleiben Implementierung.
Andere U46-Aufträge unverändert. `BRICKS-ORIGINALPRUEFUNG-26.54.md`.
