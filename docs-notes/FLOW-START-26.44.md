# 26.44 – FLOW-Startfenster gegen Legacy-Eingriff reserviert

**Empfohlenes Paket ist 26.44.** Die zuvor gebaute/committete 26.43-ZIP wird
nicht überschrieben oder gelöscht, ist aber durch diese Korrektur überholt.
Beide gehören zum selben FLOW-SD-Arbeitspaket. Bedienung/Fehlerhook und alle
verbleibenden Grenzen stehen weiterhin in `FLOW-SD-26.43.md`.

## Konkreter Befund und Korrektur

Der gepinnte echte VirtualSD.work_handler ruft zuerst print_stats.note_start()
und gibt nach dem Lesen des ersten Dateichunks den Reactor frei, **bevor** die
erste G-Code-Zeile `_FLOW_SD_BEGIN` läuft. In diesem kurzen Fenster ist unser
FLOW-active-Flag noch false und _STATE.mode noch idle. Der allgemeine
_STATE_WATCHER könnte darin fälschlich einen Legacy-Druck erkennen und dessen
Startdialog oder Vorbereitungs-/Heizpfad einschieben. Der vorhandene Active-
Guard allein genügt deshalb nicht.

Ein zusätzlicher exklusiver Zweig reserviert den Zustand printing mit der
vom eigenen Start gesetzten `Flow/Flow-V...`-Datei auch vor BEGIN für FLOW.
Er heizt/homt/startet/pausiert **nichts** und setzt keinen Druckstatus künstlich;
er verhindert nur den fremden Legacy-Eingriff. Der eigentliche validierte
Dateistart und alle aktiven Steuerungen bleiben unverändert. Normale Dateien
und ihr bisheriger Startdialog bleiben unverändert.

Das neue Testorakel setzt exakt den Zustand nach note_start()/vor erster
Dateizeile mit active=false. Die echte Watchervorlage darf weder Legacy-Dialog,
Legacy-Vorbereitung, Moduswechsel noch Heizbefehl ausgeben. Eine Negativmutation
entfernt **nur** den neuen pre-BEGIN-Zweig und erzeugt wieder _LEGACY_DIALOG.
Die vorhandenen wirklichen SD-/PauseResume-/Parser-Integrationstests bleiben
Bestandteil derselben ausführbaren Testdatei, jetzt **20 Methoden**.

## Prüfungen und Versionshygiene

- 26.43 davor vollständig lokal geprüft: 57 Programme plus Review,
  2078/2078 Makroprüfungen, R197 481/481, 28 PDFs und 19 neue Integrationsmethoden.
  Unveränderliche Nachweise bleiben unter `verification-26.43/`.
- 26.44 ist ein enger Nachtrag: Watcher-Guard und Mutationstest, Versionsstempel,
  dazu aktuelle Dokument-/PDF-Ausgaben. Kein Umbau der FLOW-Geometrie, Queue,
  Bewegungs-/Heiz-/Pause-/Cancel-/Cleanup-Makros oder übrigen Muster.
- Erneut ausführen: alle jetzt 20 FLOW-SD-Methoden, alle .42-/ .41-Verträge,
  Konfigurations-/Template-/Web-/Handbuch-/Golden-Checks, volle Review.
  Separate Endprotokolle unter `verification-26.44/`; vollständige GitHub-
  Suite muss vor Merge für den endgültigen Commit erfolgreich sein.
- 23 .43-Goldens VOR Stempelwechsel bytegleich geprüft, danach ausschließlich
  Stempel-Re-Freeze. Beide Engines bleiben bytegleich.
- Alle 28 PDF-Builder erneut ausführen, tatsächliche Texte auf .44-Stempel
  prüfen; MANUAL/KALIBRIERUNG müssen den neuen Startfenster-Hinweis UND den
  bisherigen Fehlerhook-/Hauptmenüvertrag enthalten.
- Alle **43** älteren ZIPs einschließlich .43 gegen Git-Bytes geprüft und
  gehasht, keine ersetzt. Jede der beiden Sicherungs-Commits hat ihre eigene
  vorher gebaute ZIP. Paketbyte-/CRC-/Manifestcheck separat nach Bau.
- Der erste neue Negativtest verwendete vier führende Leerzeichen im
  Suchmuster, die ConfigParser bereits entfernt hatte. Nur Testsuchmuster
  korrigiert; anfänglicher Fehlerlauf erhalten. Danach alle 20 erfolgreich.

## Nicht still erledigt

Keine Hardwareabnahme, kein Druckerzugriff. Normaler Homing-/Mesh-Abbruch
weiter erst an nativen Befehlsgrenzen; aktiver Probevorgang nicht mitten im
Befehl geregelt unterbrechbar. Bereits an MCU übergebene Bewegung nicht
rückwirkend gelöscht; stationäre Pause kann oozen. Diese Grenzen und nötige
weitere Firmware-/Messablaufarbeit bleiben offen. Weitere Kalibriermuster mit
Altgeometrieorakeln, Settings-/Resultatgültigkeit, Analyse-/REGISTER-Aufgaben,
originalgetreue Botanicals/Bricks/RC und Audio/Intro bleiben auf dem Backlog.
