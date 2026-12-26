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

## FIFO-Sonderdateien bei Annahme und Wiederaufnahme

Auf dem integrierten Stand war reproduzierbar, dass eine FIFO ohne Schreiber an
Stelle einer erwarteten regulären Datei vor der Typprüfung blockieren konnte:
beim Kopieren einer dauerhaften Einzel-/Gruppenausgabe, beim Lesen ihres
Receipts, beim Hashen von Baumdateien/-assets, beim Replay strenger Bricks-
Manifeste und Platten sowie beim Laden einer Queue-Snapshot-Prüfsumme oder der
Rahmenliste. Auch ein Austausch der Quelle gegen eine FIFO zwischen
Revisionsprüfung und Öffnen blockierte die Queue-Annahme. Neun echte
Unterprozess-Gegenproben mit Zeitlimit reproduzierten die Fälle vor der Korrektur.

Die betroffenen Pfade öffnen nichtblockierend und prüfen den geöffneten
Dateityp vor dem Lesen; die Quelle wird weiterhin auf ihre Revision geprüft.
Das Gruppen-Receipt wird zusätzlich begrenzt über den geprüften Deskriptor
mit Revisionsvergleich gelesen. Unerwartete Dateien werden abgelehnt und nicht
als Ausgabe veröffentlicht. Dies ist keine Garantie gegen langsame oder
hängende reguläre Dateisystemzugriffe und keine vollständige Prüfung aller
anderen Dateizugriffe; insbesondere bleiben die oben beschriebenen Grenzen
bei konkurrierenden Fremdprozessen und Hardware bestehen.

Ein vorhandener Snapshot-Aufräumtest wartete noch auf `shutil.copyfileobj`,
obwohl der Kopierpfad inzwischen `_snapshot_chunks` verwendet. Der Test wurde
auf den aktuellen Kopierpunkt umgestellt; er prüft weiterhin echte parallele
Annahme/Aufräumung. Zunächst schlug der alte Test im 115-Test-Lauf fehl;
nach Korrektur bestanden der gezielte gemeinsame Lauf mit 43 Tests und die
FIFO-Unterprozesse. Ein früherer Wiederaufnahme-/Queue-Block bestand 133 Tests.
Die neuen Fälle und die zugehörigen Integritätstests sind explizit in CI.

### Ergänzung: Katalog- und Berichtswege

Der anschließende Abgleich fand denselben Hänger auch bei Katalogberichten,
Zeigern und Manifesten der Seitenansicht, beim strikten Berichtsupdate und bei
Katalog-Snapshot-Dateien. Vier FIFO-Gegenproben schlugen vor der Korrektur per
Zeitlimit fehl. Die noch betroffenen `O_NOFOLLOW`-Lesezugriffe der
Queue-Annahme/Anzeige öffnen nun ebenfalls nichtblockierend und prüfen den
geöffneten Dateityp; beim bereits vorhandenen privaten Korb wird zusätzlich
seine Größe und Eigentumsform geprüft. Tests enthalten auch einen simulierten
Austausch nach der Pfadprüfung. 143 kombinierte FIFO-, Queue-, Katalog-,
Snapshot-, Anzeige- und Integritätstests bestanden; die FIFO- und betroffenen
Katalogtests sind in CI ausgewählt. Andere Module und Zugriffe sind damit
nicht pauschal abgedeckt, ebenso keine beliebigen blockierenden Dateisysteme.

Der vollständige GitHub-CI-Lauf 51662259691 für den vorherigen PR-Head
`f518f443` war erfolgreich; für den ergänzten Stand ist ein neuer vollständiger
Lauf erforderlich. Keine Geräteänderung oder Hardwareprüfung.

### Ergänzung: Wiederanlauf-Zeiger und Vorschau-Spool

Auch die Wiederherstellung des aktuellen Katalogzeigers konnte bei einer FIFO
anstelle des Zeigers warten; beim Kollisionswechsel einer dauerhaften Gruppe
konnte dies nach Austausch der privaten Vorschau-Spooldatei geschehen. Beide
Fälle wurden mit zeitbegrenzten echten FIFOs vor der Korrektur reproduziert.
Die Öffnung erfolgt jetzt nichtblockierend mit Prüfung der geöffneten regulären
Datei und ihrer Revision. Ein Test ersetzt den Zeiger während des Lesens und
prüft, dass er erhalten bleibt. Normale Wiederherstellung, Kollisionen,
Gruppen, Queue und Seitenanzeige bestanden zusammen 93 Tests; nach Ergänzung
des Zeiger-Renntests bestanden weitere 48 gezielte Tests. Die Tests sind in
CI ausgewählt.

Die Prüfung macht den gesamten Lese-/Schreibablauf nicht atomar: insbesondere
kann ein unkooperativer Fremdprozess einen Zeiger nach seiner Prüfung und vor
`os.replace` austauschen. Für Dateisystemhänger, alle übrigen Lesewege und
Hardwareverhalten wird keine pauschale Garantie behauptet.
