# Ausgabe-/Queue-Abgleich – Arbeitsstand

Teilblock zu A38-04/A38-06 und Register 20/67/68. Dies ist keine
Gesamtabnahme aller Quellen oder Writer und keine Hardwarefreigabe.

## Diesmal geprüft und korrigiert

`r2_output_group.publish_group` veröffentlicht Gruppen durch einzelne
Hardlinks, bei Kollision optional mit gemeinsamem B-Suffix; sie sind nicht
atomar als Gruppe sichtbar. Bei einem Folgefehler werden nur noch als eigene
Inodes erkannte Links entfernt. Neu: Wenn ein anderer Writer einen bereits
publizierten Zielnamen ersetzt hat oder die private Datei verschwindet,
wird der Rücklauf als unvollständig gemeldet. Ein kooperativer
Gruppen-Suffix-Neuversuch darf dann nicht unbemerkt weiterlaufen. Die fremde
Datei bleibt unberührt. Tests simulieren beide Situationen sowie Kollision,
Abbruch, Cake- und Mold-Fehler.

Die gezielte Matrix umfasst Gruppen- und dauerhafte Einzelpublikation sowie
Rahmen, Geschenkbox, Parts, Mold, Kalibrierung, BrickKit, Bild-, Stencil- und
Label-Writer: 64 Tests offline erfolgreich. Das belegt die ausgeführten
Fälle, nicht alle Einstiege, Dateisysteme oder Fremdprozesse.

## Was weiterhin offen ist

- Ein Prozessabsturz während der nicht-dauerhaften Gruppenpublikation kann
  weiterhin eine Teilgruppe hinterlassen. Die Queue verwendet für passende
  Jobs zusätzlich ein gespeichertes Receipt/Replay; nicht jeder direkte Aufruf
  ist dadurch transaktional.
- Zwischen Identitätsprüfung und Entfernen liegt weiterhin ein Zeitfenster;
  ohne gemeinsame Sperre lässt sich ein beliebiger, nicht kooperierender
  Fremdwriter dadurch nicht vollständig beherrschen. Keine allgemeine
  Race-Freiheit behaupten.
- Nicht jeder verbleibende direkte Generator, jede Seiten-Datei und jeder
  Crash-/STOP-/Wiederanlauffall ist einzeln geprüft. Die offene
  Quellen-Einzelabnahme und finale Releaseprüfung bleiben bestehen.
