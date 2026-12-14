# Texture: Geometrie, Modalzustand und Veröffentlichung (.107ab)

Der Block verbessert A38-20 teilweise, schliesst die reale Wandstaerken- und
Kanalabnahme aber nicht. Die unabhängigen Geometrievorläufe verfolgen nun E
über M82/M83/G92 und werten positive absolute Rückzugswerte nicht mehr als
Extrusion. X- und Y-Einzelachsen beim nichttexturierten Verfahren aktualisieren
die Emissionsposition; unterteilte relative Bogen- und Linienextrusion hält die
Originalsumme innerhalb der Ausgaberundung. Bei Deep Relief wird E entsprechend
veränderter Sehnenlänge angepasst und darf sich ausdrücklich ändern.

Der Kollinear-Merger verschmilzt keine kommentierten und keine absoluten
E-Segmente; relative Extrusionssegmente nur bei übereinstimmender E/mm-Dichte.
Geometrie-Prüfungen decken synthetische Aussenwand und Loch entgegengesetzter
Materialseite sowie eine echte Scale→Texture-Dateikette ab. Sie beweisen keine
Mindestwandstärke, Kollisionsfreiheit, Haftung oder Kanaloffenheit auf dem Gerät.

Ein Streaming-Preflight weist relative XYZ-Bewegungen, non-E-G92, geänderte
Einheiten/Offsets/Tools, unbekannte G-Befehle, Bögen ohne beide Endkoordinaten
und einachsige Extrusion auf texturierten Pfaden ab. Bei unmarkierten Dateien
wird die All-Path-Fallback-Regel berücksichtigt; einachsige nichttexturierte
Infill-Bewegungen bleiben möglich, wenn ein Aussenwandmarker vorhanden ist.
Damit werden bewusst auch gültige Slicerdateien abgelehnt. Unbekannte Makros
werden nicht simuliert. Quelle vor Analyse und vor Veröffentlichung auf
Dateiidentität und SHA-256 geprüft; kein exklusives Lock, kein Stromausfalltest.
Die zusätzlichen Lese- und Hash-Durchläufe wurden nicht auf dem Pi vermessen.

Offline: Parser-/Ablehnungs-, Absolut-E-/Wipe-, Loch-Normalen-, Flow-/Kommentar-,
Bogen-E-, Race- und Kombinationstests, bestehende Texture-/Scale-/Twist- und
Dateijob-Regressionen. Kein Testdruck, keine mechanische Feldfreigabe.
