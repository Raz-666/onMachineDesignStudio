# 26.85: alte Layer-Pause-/Ende-Plaene von SD-Kalibrierung trennen

## Konkreter Restfehler C39-10/11/13

Die sechs SD-Kalibrierungen verwenden eigene Stufen/Layer und direkte
Pause-/Abbruchsteuerung. Alter LAYER_MARK und _STATE_WATCHER duerfen dort
bereits keine fremde Schichtlogik ausfuehren. SET_STOP_AT_LAYER,
PAUSE_NEXT_LAYER und PAUSE_AT_LAYER schrieben trotzdem Status/Praeferenzen
und meldeten dem Nutzer eine kommende Pause/ein Ende, ohne dass der eigene
SD-Layerpfad diese Vormerkungen konsumiert. Besonders die persistenten
Pause-Schluessel konnten in einen spaeteren Normaldruck hineinreichen.

Der alte interne _END_AT_LAYER setzte zusaetzlich stop_at_layer zurueck und
rief direkt CANCEL_PRINT_BASE, dann PRINT_END auf. Bei injiziertem Fehler
im nativen Cancel waren Duese/Bett dabei noch eingeschaltet und die gemeinsame
abort_pending-Sperre nicht angefordert. Die Probe ist ein Software-/Status-
Gegenzeugnis, keine Aussage ueber einen physischen MCU-Stopp. Ein direkt
angesprochener alter interner Helfer ist kein globales Zugriffsrechtssystem;
wir sichern hier einen bekannten konkreten Einstieg, nicht beliebige Konsolen-
oder interne native Befehle.

## Neuer Vertrag fuer vier alte Befehle

SET_STOP_AT_LAYER (einschliesslich LAYER=0), PAUSE_NEXT_LAYER, PAUSE_AT_LAYER
und _END_AT_LAYER pruefen vor ALLEN Parametern und Seiteneffekten:

- _FLOW_SD.active ODER abort_pending ODER cleanup_pending;
- oder nativer print_stats.state=printing mit einem versionierten Dateiprefix
  Flow/Flow-V, Smooth/Smooth-V, PA/PA-V, Retract/Retract-V, Temp/Temp-V,
  Iron/Iron-V. Das reserviert die echte erste Reader-Reactorfreigabe vor
  _BEGIN wie bereits in .84. Fehlende optionale Statusobjekte sind kompatibel.

Dann nur erklaerende RESPOND-Meldung und kurze LCD-Zeile (SD: Pause/Abbruch):
direkte SD Pause/Abbruch verwenden.
KEIN Schreiben, kein Cancel/PRINT_END, keine Heizung/Motorbewegung, keine
Aenderung an einer Sperre oder Erfolgsmeldung einer geplanten Aktion.
Auch LAYER=0 aendert waehrend der Sperre keinen Altplan. Bestehende alte
Vormerkungen werden bewusst NICHT geloescht. Fuer spaetere Normaldrucke
gegebenenfalls die dortigen Layerplaene vorab ausdruecklich kontrollieren.

Die direkten SD-Pause-/Weiter-/Abbruchaktionen bleiben nutzbar. Abbruch ist
weiter Abbruch, kein fiktiv erfolgreich abgeschlossenes Messergebnis.
Die .79/.80-Stopp-/Cleanup-Reihenfolge wird nicht durch eine zweite Variante
ersetzt. Beide isolierten Fehlersperren wirken auch ohne active/printing.
Temp-Zwischenstufen-Heizen/Kuehlen und alle sechs SD-Dateien bleiben intakt.

Ohne SD-Kalibrierung sind die Ausgaben aller vier Bodies parsergenau gegen
SHA-gepinnte .84-Testdaten gleich, einschliesslich normaler alter Cancel-
vor-PRINT_END-Reihenfolge. Fuer normale Drucke kein stiller Verhaltensumbau.
Normale Flow/user.gcode-/Temp/Temp-not-versioned.gcode-Dateien werden nicht
wegen ihres Verzeichnisses reserviert. Prefixerkennung ist kein Siegelnachweis.

## Belege und Grenzen

`tools/test_release87_calibration_layer_plans.py`: 13 Methoden; gepinnter
echter Klipper-Dispatcher/VirtualSD/PauseResume, Status-/Recordinggeraete.
Alle sechs paused und laufend an nativer positiver Extrusionsgrenze,
initiale Bett-/Hotendgates, echte erste Reactorfreigabe, Temp-Heiz-/Kuehl-
Zwischenstufe, Cancel-/Cleanupausnahme mit Retry, isolierte Sperren,
frueher Guard ohne alte Status-/Parameterdaten, Normal-/fehlender-Status-
Ausgabeparitaet und weiterhin wirksame direkte SD-Bedienung. Zwei bleibende
Altcode-Gegenproben fuer Planleck und nackten nativen Cancel bei heissen Zielen.
Vor Produktfix faellt der neue Ablehnungstest bei allen sechs Werkzeugen durch.
Die erste Vollsuite brauchte 41s, der Bash-Aufruf meldete vorher Timeout;
der laufende Prozess wurde nicht parallel dupliziert, sein Ergebnis war 13/13.
Die abschliessende duale Matrix laeuft ueber einen verwalteten Hintergrundjob.

Kein neues Menue/kein Webzwang, sechs Produzenten und Menuequellen unveraendert.
Keine Aenderung an Messgeometrie, Haftbasis, Materialparametern, FIFO,
Ergebnisformeln, Skalierung oder Bauteiltoleranzen. Release-Stempel/PDFs
separat aktualisiert. Abschlussbelege: `verification-26.85/`.

Der Workspace war zum Turnstart unerwartet wieder .29/.30 auf altem lokalem
HEAD. 71 Dateien zuerst unveraendert als SHA-erfasstes Backup unter releases/
und separatem Git-Stash gesichert. Danach wegen flacher History erst fetch
vertieft und nur fast-forward auf gepushtes .84; kein reset/kein Anwenden der
Altdaten. Recoveryidentitaet separat protokolliert, nichts davon Produktdaten.

Keine physische Heiz-/Motor-/MCU-Stoppzeit-/Druck-/Haftungs-/Passungs-/Montage-
oder Hardwarefreigabe. MASTER/A38/C39 insgesamt, alle Botanicals sowie
32607/93061 bleiben offen; alte direkte Kalibrierungsdruckmakros nicht global
migriert. Keine Vollerledigung durch diese begrenzte Sicherheitskorrektur.
