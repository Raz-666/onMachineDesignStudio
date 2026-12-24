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

## Dauerhafte Verzeichnisjobs – Integritätsnacharbeit

Bei Blocks-/Botanicals-Verzeichnisjobs wird das private Ausgabeverzeichnis
vor seiner atomaren Veröffentlichung nach Neustart nun vollständig mit dem
Receipt abgeglichen: nicht verzeichnete Dateien, nachträglich eingefügte
Symlinks und nicht lesbare Verzeichnisse verhindern die Veröffentlichung.
Fremde Inhalte werden dabei nicht gelöscht. Nach Entfernung eines zusätzlichen
privaten Fremdinhalts kann der vorhandene Auftrag erneut aufgenommen werden.
Bereits veröffentlichte Verzeichnisse bleiben Nutzereigentum: dort später vom
Nutzer ergänzte Dateien werden beim Replay weder gelöscht noch als fremder
Spool-Inhalt abgewiesen.

Gezielte Tests decken den simulierten Stopp vor dem Umbenennen, zusätzliche
Datei, Symlink, Lesefehler und spätere Nutzerergänzungen ab. Ein kombinierter
Queue-/Mold-/Botanicals-/Receipt-/Neustartlauf bestand 204 Tests; danach kam
noch der separat bestandene Lesefehler-Test hinzu. Das ist keine Garantie
gegen einen unkooperativen Fremdprozess, der zwischen Prüfung und Umbenennung
modifiziert, und keine vollständige Stromausfall- oder Hardwareabnahme.

## Lange Namen bei wiederholten Kollisionen

Am aktuellen Code war ein Fehler reproduzierbar: Ein 238 Byte langer Name aus
Bearbeitungsmarkern konnte nach 18 kollidierenden Ausgaben die Grenze von 255
Bytes überschreiten. Bestehende Dateien blieben erhalten. `b_suffix` verdichtet
nun bei Bedarf die ältere Historie mit dem bestehenden `Hist`-Digest und hält
für reguläre G-code-Namen das 240-Byte-Budget ein; der jüngste Marker und die
B-Kollisionskennzeichnung bleiben erhalten. Kurze bestehende Namen ändern ihr
Verhalten nicht. Ist der jüngste Marker selbst nicht mehr innerhalb des Budgets
mit Historien-Digest darstellbar, wird mit Fehler abgebrochen statt dieser
Marker stillschweigend gekürzt. Eine unbegrenzte Zahl von Varianten ist nicht
zugesichert; kleinere Dateisystem-Limits können ebenfalls früher scheitern.

Tests umfassen 60 echte aufeinanderfolgende Ausgaben, 32 konkurrierende Writer,
fehlersicheren Abbruch bei überlangem jüngsten Marker sowie dauerhafte Ausgabe
mit zugehöriger PNG-Seitendatei nach 24 Kollisionen und Replay. 90 betroffene
Tests bestanden vor Ergänzung des parallelen Tests, anschließend 16 direkte
Publikations- und Replaytests einschließlich des neuen Tests. Die oben
beschriebenen Gruppen-, Crash- und Fremdwritergrenzen bleiben bestehen; der
Digest ersetzt keine vollständige lesbare Historie und ist kein Identitätsbeweis.
