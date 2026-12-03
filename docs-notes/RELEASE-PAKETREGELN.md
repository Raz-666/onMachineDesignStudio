# Verbindlicher ZIP-Prozess – Nutzerkorrektur 26.64

Die neuere Nutzerforderung nach fortlaufenden, versionierten Update-ZIPs im
Repository (REGISTER-81, Punkte 69/71; HANDOVER-TASKS Punkt 61) gilt weiterhin.
Der ältere AGENTS-Satz „ZIP niemals im Repo committen“ war damit überholt.
Bricks-Differenzcheckpoints 26.55–26.63 erfüllen den Update-Paketauftrag nicht;
vorhandene historische Dateien werden trotzdem nicht gelöscht/überschrieben.

1. Volles Paket `klipper-e3-r2d2-UPDATE-R2-2026-11-26.NN.zip`, nächste freie
   Nummer; jeder Eintrag unter `klipper-e3-r2d2/`. Kein bloßer Patch/Diff.
2. Alle Produktdateien aus einem **committeten Git-Stand** (`git archive`),
   keine Arbeitsbaum-/ungetrackten Bytes. Keine `analyse/`, Caches, Geheimnisse,
   fremden heruntergeladenen Bibliotheken, alten ZIPs in der neuen ZIP.
   Bestehende Produkt-/Audio-Dateien bleiben Bestandteil; Altarchive im Repo
   unverändert erhalten.
3. Macro, beide Engines, Web, Handbuch/Inventar und alle 28 generierten PDFs
   auf demselben Versionsstand. Historische Versionsangaben nicht umschreiben.
4. Serielle Gates einschließlich Makro-Volltest, r81, Dokument-/Template-/
   Rechtschreibprüfung, Generator-/Preset-Sweep; ZIP zusätzlich r199/CRC prüfen.
   Versionsbedingte Golden-Änderungen nur mit getrenntem Stamp-Nachweis.
5. SHA256 in `<ZIP>.sha256` und PR-Kommentar, nicht als neue Hash-Zeile in
   committed Fließtext-Dokumentation. Archiv und Sidecar nie überschreiben.
6. Commit/Push auf Session-Branch, PR; kein direkter main-Push. Merge erst bei
   grünen Checks und bestehendem Nutzer-Go. Danach main fetchen und das
   vollständige Paket aus `origin/main` separat in `releases/` neu bauen;
   bytegleichen Inhalt gegen das vorab geprüfte Branch-Paket bestätigen.
7. ZIP wie beauftragt versionieren/auf GitHub verlinken und dem Nutzer mit
   present_file öffnen. Ein vor Merge gebautes Branch-Paket ist kein angeblich
   aus main gebautes finales Paket. Keine laufende CI als grün ausgeben.
8. Paketkonformität ist KEINE Freigabe aller Generator-/Botanicals-Funktionen
   und keine Drucker-/Hardwareabnahme. Grenzen im Handbuch/Releasebericht nennen.

Werkzeug:

```
.venv/bin/python tools/build_release_zip.py 2026-11-26.NN --prepare
# PDFs neu bauen, Prüfungen, Quelldateien committen
.venv/bin/python tools/build_release_zip.py 2026-11-26.NN --ref HEAD
# nach grünem Merge und git fetch origin main:
.venv/bin/python tools/build_release_zip.py 2026-11-26.NN --ref origin/main --output-dir releases
```

## Präzisierung ab 26.66: Branch-/main-Paket wirklich bytegleich halten

Alle Produkt-/Handbuch-/Prüfberichtänderungen VOR dem Quell-Freeze committen.
Danach darf der Paketcommit ausschließlich die ZIP und deren Sidecar hinzufügen
(beide werden vom nächsten Vollpaket ausgeschlossen). Nachträgliche Buildlogs,
Paketprüfprotokolle und neue Inventarbelege vor dem Merge NICHT als neue
Produktdateien auf denselben Release-Stand committen; lokal unter releases/
behalten und im PR kommentieren. Nach grünem Merge main fetchen, getrennt neu
bauen und Bytegleichheit nachweisen. So enthält der main-Neubau keine erst
nach dem Quell-Freeze eingefügten Dokumente.

Bei .65 hinzugekommene neun Belegdokumente wurden beim main-Neubau ausdrücklich
als zusätzliche Einträge festgestellt, keine bestehenden Produktbytes geändert.
Die veröffentlichte .65-ZIP wurde NICHT heimlich ersetzt, um Gleichheit zu
behaupten. Dieses Problem wird nicht durch Datenverlust oder Überschreiben
historischer ZIPs kaschiert. Spätere Inventararbeit erhält getrennte Belege.
