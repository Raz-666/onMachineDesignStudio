# A38-04: OBJ-Ausgabepfad – Arbeitsstand

Der direkte/ältere OBJ-Export schrieb bisher zwar zunächst in eine private
Datei, ersetzte dann aber ein gleichnamiges Ziel mit `os.replace` und prüfte
Struktur erst nach der Veröffentlichung. Der persistente Queuepfad erzeugt
seine Ausgabe separat und hatte bereits eine No-Clobber-Veröffentlichung; bei
Kollisionen einer Namenskette wurde dort das `B` allerdings ans Ende der
Kette gesetzt statt an den neuesten `Obj`-Marker.

Änderung im Arbeitsbaum (gezielte Prüfung im 187-Test-Block bestanden;
die vollständige Wiederholung nach den späteren Watcher-/Menükorrekturen steht aus):

- Direkte/alte Exporte prüfen den privaten OBJ auf lesbare, endliche
  Vertexkoordinaten und gültige Dreiecksindizes, bevor er über einen
  No-Clobber-Hardlink sichtbar wird. Fehler/Abbruch räumen die private Datei
  auf; auf nicht unterstützten Dateisystemen wird nicht überschrieben.
- Direkte Ausgabe und Queue verwenden `Basis-Obj-<ältere Marker>.obj.gcode`;
  Kollisionen ergänzen `B` am neuesten `Obj`-Marker. Eine zum persistierten
  Ergebnis gehörende Vorschau bleibt bei derselben Kollisionsgeneration.
  Bereits vorhandene Dateien werden nicht umbenannt oder ersetzt.
- Der direkte/alte Quellenpfad muss innerhalb des G-Code-Wurzelverzeichnisses
  aufgelöst werden; interne Aliase bleiben möglich. Eine Quellenänderung
  während des Lesens soll die Ausgabe verhindern. Persistente Jobs verwenden
  weiterhin ihre beim Annehmen gespeicherte private Kopie.
- Ergänzte Tests erfassen u. a. Namenskette, wiederholte Kollision, Symlink,
  fehlerhaftes Zwischenprodukt, Quellenänderung und Queue-Vorschau. Sie sind
  dem Abschlusslauf vorbehalten; der CI-Eintrag ist ergänzt.

Grenzen: Der Export liest weiterhin die ganze Quelldatei in den Speicher;
ein Pi-Leistungsnachweis fehlt. Pfadprüfung und Source-Stat sind kein exklusiver
Schutz gegen fremde Writer oder austauschbare Verzeichnisse. Die Strukturprüfung
ist kein wasserdichtes Mesh-Orakel: bekannte überlappende bzw. gestapelte
Ribbon-Boxen können nichtmannigfaltig sein. Es entsteht Modelldaten-OBJ, kein
G-Code-Druckauftrag und keine physische Druckfreigabe.
