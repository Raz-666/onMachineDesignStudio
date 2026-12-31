# Endanwender-Paket R2-2026-12-27.118 (ca. 15 MB)

Datei: `releases/klipper-e3-r2d2-UPDATE-R2-2026-12-27.118.zip` (Quelle origin/main cfa65556).
Baubefehl: `python3 tools/build_release_zip.py 2026-12-27.118 --ref origin/main --endanwender`

Enthalten: Drucker-Laufzeit (alle Module, die der Drucker ueber Makros, Weboberflaeche,
Setup, Update und lego.py tatsaechlich ausfuehrt, per Import-Analyse), Makros, Weboberflaeche,
Menues, Slicer-Profile, Setup/Update, Beispiel-Konfiguration, Handbuecher als Wurzel-PDFs (einmal),
Rebrickable-CSV-Tabellen fuer lego.py (offline Suche/Liste), die eine Botanicals-Herkunftsnotiz.

Nicht enthalten: Testdateien, Fixtures, Entwicklerberichte (docs-notes/ ausser der einen Notiz),
Auswertungen (analyse/), Messdaten (testfixtures/), alte Release-ZIPs, Sicherungen, Prueftools,
das 14-MB-Teile-Inventar (lego.py laedt es bei Bedarf selbst).

Pruefung: alle Module importieren ohne Fehler; lego.py suche 10313 offline findet das Set;
Tests aus dem Paket gruen (test_lego, test_bricks_ldraw_mirror, test_catalog_offline_cache,
test_queue_lifecycle_block, test_durable_queue_recovery, test_bricks_empty_job,
test_botanicals_integration, test_release52_bricks_whole_job); R199 ZIP CHECK 0 FAIL.
Hinweis: lego.py braucht fuer das vollstaendige Teile-Inventar einmalig Internet (Rebrickable).

## Installation ohne Umbenennen (Runde 22)

Das Endanwender-Paket trägt jetzt den Namen `klipper-e3-r2d2-UPDATE-R2-2026-12-27.118.zip`,
damit das installierte Update (`update.sh`, Muster `klipper-e3-r2d2-UPDATE-R2-*.zip`) es findet.
Ursache des vorherigen Fehlers: Die Datei hieß `…ENDANWENDER-…`, wurde nicht erkannt, und
die 107x-Version blieb aktiv. Die volle UPDATE-ZIP `.118` liegt unverändert unter
`releases/archiv/update-pakete/`.

Nachtest in der Nachstellung (Fake-Home, Ausgangsstand 107x): `update.sh` erkennt die ZIP,
sichert Backup 1:1, entpackt, verknüpft SD-Guard, setzt `variable_version` auf
`R2-2026-12-27.118`, rc=0.
