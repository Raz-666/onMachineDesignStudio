# Quality-/Speed-Dateifix: abgesicherter Teilblock .107aa

Die beiden Dateifixes pruefen vor dem Schreiben Modi, Befehle und kritische
Retract-/Ironing-Folgen. Nicht modellierte Folgen werden mit Zeilennummer
abgewiesen; die Datei bleibt unveraendert. Der Filter ist bewusst enger als
Klipper (u. a. bei unbekannten Makros und Quality mit M82). Einen Start-Makro
wertet der Filter nicht aus; danach muessen G90 und M82/M83 explizit folgen.

Rewrites nutzen gleichverzeichnisige Temporaerdateien und vor der Publikation
Dateiidentitaet und SHA-256. Rechte bleiben erhalten. Es gibt kein exklusives
Lock gegen fremde Writer und kein fsync-/Stromausfallversprechen. Bediener
muessen konkurrierende Writer und Druckstart verhindern.

Quality zaehlt auch Endpunkt- und kollineare Beruehrungen, behaelt dann die
Schutzsequenz und stellt beim Entfernen von Retract/Hop das modale F in der
richtigen Reihenfolge wieder her. Naked-Injection nutzt nur bekannte Werte,
stellt das Travel-F wieder her und meldet ungeschuetzte Restfaelle ehrlich.
Die Geometrie bleibt eine Linien-Heuristik, keine Kollisionssimulation fuer
Duesenkoerper, Materialbreite oder Hindernisse. Speed kann Umwege entfernen;
der verantwortliche Bediener muss Hindernisse beurteilen. Ironing wird nur
mit anschliessender expliziter XY-/F-Positionierung entfernt; absolute E-Werte
werden gestitcht. Dieses Gate lehnt bisher akzeptierte unsichere Faelle ab.

Offlinepruefungen: gezielte Modal-, Ablehnungs-, Geometrie-, Feed-, Ironing-,
Dateirevisions- und Regressionsfaelle sowie Generator-Kreuzungspruefung. Das
Generator-Orakel erkennt nur ausgewaehlte Kreuzungen; kein Testdruck, keine
Drucker-/Hardware- oder Stromausfallvalidierung. A38-19 ist damit nicht als
vollstaendige reale Geometrieabnahme geschlossen.
