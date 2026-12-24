# Scale, Twist und Mirror – zusammenhängender Offline-Block .107ac

* Gemeinsamer konservativer Vorlauf für explizite XYZ/E-Modi, G92 E bei
  absoluter Extrusion, lineare Fahrten, auflösbare nicht-helikale XY-Bögen,
  Objektblöcke und bekannte unerlaubte Koordinatenzustände. Nicht unterstützte
  Fälle veröffentlichen keine Datei. Makros werden nicht simuliert; der Filter
  beweist deshalb nicht die Wirkung beliebiger Makros.
* Scale: einachsige XY-Boundingbox, Feed/Kommentare, relative und absolute
  E-Deltas, Retracts und E-only sowie Bogenverteilung korrigiert. Die lokale
  Flächenabschätzung ist X·Y (Determinante), auch bei diagonalen Segmenten;
  die alte Multiplikation zweier schräg transformierter Vektorlängen war dort
  zu groß. Bei Taper/variablem Z ist die lokale Rechnung eine Näherung.
* Twist/Mirror: Feed/Kommentare und E-Modalzustand bleiben erhalten; Bogen-E
  wird kumulativ gerundet, sodass relative Teilwerte nicht durch unabhängige
  Rundung wegdriften. Twist teilt lange lineare Z-wechselnde Fahrten nicht
  in eine kontinuierliche Raumkurve auf.
* Objektdefinitionen behalten Name und Zusatzfelder. Mirror transformiert
  die ausgewählte Definition, Scale/Twist nutzen bei variabler Transformation
  konservative Polygon-Hüllen. Selektives Mirror verlangt explizite XY-Travel
  an Übergängen, damit ein modaler Startpunkt nicht stillschweigend springt.
* Eingabe-Stat/SHA und private temporäre Ausgabedatei mit Hardlink-No-Clobber;
  kooperative Prüf- und Generierungspunkte für Cancel/Druckpriorität. Es gibt
  keine exklusive Sperre gegen externe Writer im Restfenster zwischen Prüfung
  und Veröffentlichung und keinen Power-Loss-/Dateisystem-Dauertest.
* Tests decken u.a. diagonales Volumen, Y-only/Taper, relativen und absoluten
  E-Modus, Bögen, Polygonhüllen, selektive Objekte, Kette, Cancel, Kollision
  und Quelländerung ab. Es sind synthetische Offline-Tests, keine Prüfung von
  realer Wandstärke, Düse, Kollisionen, Firmware oder Drucker. Auch unveränderte
  unbekannte Makros können Bewegungen oder Koordinatenzustände beeinflussen.
