# .98 – begrenzter Kontextschutz abgeschlossener PA-SD-Ergebnisse

Nur `PA_SD_RESULT SEG=<ganze Linie>`; kein Gesamt-M01-/MASTER-Abschluss.
.97-Smooth und .96-Retract-LIVE bleiben unveraendert. Andere vier Werkzeuge
(Flow, Retract, Temp, Iron) behalten ihre getrennten offenen Kontextvertraege.

## Gespeicherte Herkunft und Annahme

BEGIN erfasst Schema 1, Sweep/Job, deklariertes Material, Nozzle-/Filament-
durchmesser, rotation_distance/gear_ratio aus Klippers Konfiguration sowie
relevante Temperatur-, Fan-, Flow- und Smoothing-Praeferenzen samt ausgewaehlten
Materialvorgaben. `test` haelt wirkliche Hotend-/Bettziele, initialen Fan und
Smoothing-Zeit der Messlinien getrennt fest. Keine geratenen Pflichtdaten:
fehlende/defekte Angaben schaffen keinen vertrauenswuerdigen Datensatz.

Nur normaler FINISH nach allen Linien publiziert das Ergebnis. Zur Auswahl
muessen Save-Datensatz und RAM-Abschlusszeuge identisch und der aktuelle
deklarierte Kontext gleich sein. Der Capture-Helfer akzeptiert nur einmalig
den frischen aktiven PA-Start, nicht eine spaetere Neubenennung des Resultats.
Der oeffentliche Befehl akzeptiert ausschliesslich SEG und nur ganze Linien.

Wirksame Aenderungen ueber `FLOW_SD_FAN` sowie unterschiedliche Smoothing-
Zeiten zwischen `_PA_SD_VALUE`-Messlinien verriegeln die Uebernahme, auch nach
Rueckstellen. Ein wirkungsloser Fanbefehl bleibt unschaedlich. Die native
PA-Messlinienfolge/Range bleibt unveraendert geprueft. Abkuehlen und Editieren
des naechsten Sweeps rechnen den alten Wert nicht um. Mehrere Linien desselben
abgeschlossenen gueltigen Laufs koennen nacheinander ausgewaehlt werden.

Neustart ohne RAM-Zeuge, Legacy/defekte/geaenderte Daten, Kontextabweichung,
ungueltige Linie, aktive/pausierte/native/VirtualSD-Drucke sowie Abbruch- und
Cleanup-Sperren lehnen vor Save/nativer Wirkung/Bewegung/Erfolgsmeldung ab.
Keine heimliche Heizung. Gueltige Werte gehen weiterhin an `PA_RESULT VALUE`.
Native Fehler vor/nach Wirkung speichern kein Erfolgsergebnis; ein Fehler
nach Wirkung kann den nativen Wert bereits geaendert haben. Keine neue
Storage-Transaktion und kein Rollback-Versprechen.

## Nachweis und Grenzen

`tools/test_release100_pa_context.py`: echter gepinnter GCode-/VirtualSD-
Dispatch, simulierte Thermik/Motoren. Historische SHA-fixierte .97-Fixture
belegt die alte Uebernahme nach `SET_MATERIAL ... APPLY_PRESET=0`; aktueller
Dispatch lehnt sie write-frei ab. 20 neue Methoden einschliesslich Native-
Fehlern und exakter historischer Evidenzwiederherstellung. Die 21 vorhandenen
PA-Tests bleiben; deren erfolgreicher Uebernahmefall bekommt jetzt explizit
bekanntes Material und rotation_distance statt erfundener Produktionsdefaults.
Vollregression/Umgebungen/PDFs/CI: `verification-26.98/summary.json` nach Abschluss.

Keine physische Spulen-/Duesen-/Extrudererkennung, keine vollstaendige
physikalische Provenienz aller Bedingungen. Vergleich aktueller Deklarationen,
nicht jedes vergangenen zwischenzeitlichen Profilwechsels. Fan-Latch nur fuer
den unterstuetzten SD-Fanpfad, Smoothing-Latch fuer Messlinien; kein beliebiger
*_BASE-/Adminschutz. Der explizite manuelle Rechner `PA_RESULT VALUE/SEG` wird
hiermit NICHT zu einem kontextgeprueften SD-Resultatweg umdefiniert. Keine neue
allgemeine Profilvalidierung und keine physische Druck-/Passungsfreigabe.

## Historische Evidenz ohne Datenverlust

.84 und .85 `workflow-06.txt.gz` liegen verlustfrei als `.gz.delta.xz` vor; exakter alter
Git-Blobs/alte SHA256SUMS bleiben pruefbar, keine ZIP-Loeschung/Logkuerzung:
`python tools/restore_evidence_delta.py docs-notes/verification-26.85/workflow-06.txt.gz.delta.xz NEUE_DATEI`.
Reviewlimits und Quellfilter sind unveraendert.

Fuer .84 dieselbe Wiederherstellung mit `verification-26.84` im Pfad.
