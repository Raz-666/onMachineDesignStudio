# 26.51 – Zuschaltbare Bettstützen für direkte Original-G-Codes

## Bedienung

Bricks > Originalkatalog > Teileliste > **Stuetzen: Aus / Nur vom Bett**.
Standard **Aus** erhält den bisherigen Druckpfad. Die Eingabe startet nichts.
Mit **Nur vom Bett** anschließend wie bisher **G-Code erzeugen 2x** wählen.
Material muss PLA sein; tatsächliche Schichthöhe höchstens 0,24 mm.
Material, Lage, Stützmodus und reale Hardwaregrenzen sind Teil des eingefrorenen
Auftrags. Ändern des Stützmodus entwertet die erste LCD-Bestätigung.

Keine zweite Queue, kein automatisches Auswählen, Heizen oder Starten. Vor
jedem später bewusst gestarteten Plattendruck die angegebene Farbe laden.
Die Stützen bestehen aus demselben Filament wie das Teil. Nach dem Abkühlen
von Hand entfernen; **Ablösbarkeit, Haftung und Klemmmaß sind nicht physisch
geprüft**. Dies ist ein begrenztes experimentelles Profil, keine Druckfreigabe.

## Tatsächliche Bahnen und Trennung

- Originaldreiecke bleiben unverändert; kein Repair, Skalieren, Spiegeln,
  native Ersatzform oder externer Slicer. Originalkonturen und Hohlräume bleiben
  Quellschnitte; Stützen sind separat als `SUPPORT` getaggte Extrusionen.
- Nur bislang nicht hinreichend gestützte Schichten fordern zusätzliche
  senkrechte Säulen an. Bereits mit belegten Ankern druckbare kurze Brücken
  bleiben ohne unnötige Stützen. AUTO bevorzugt geeignete Lagen ohne Stützen,
  danach gelten die bisherigen Brücken-/Auflage-/Höhenkriterien.
- Säulen dürfen nur auf dem Bett beginnen, nicht auf einem Quellteil. Der
  komplette senkrechte Korridor bleibt gegenüber allen darunter abgetasteten
  Quellflächen frei. Keine Trees, Verzweigungen, schrägen Ausleger oder auf
  dem Modell beginnenden Stützen. XY-Freiraum mindestens max(0,4 mm,
  tatsächlicher Linienbreite) im nominalen Plan; G-Code-Koordinaten werden auf
  0,001 mm gerundet (Byteprüfung mit 0,002 mm Toleranz). Stützen bleiben innerhalb der Quell-XY-Grenzen;
  damit gelten bestehende Platten-/Brim-/Z-/Mengenprüfungen unverändert.
- Genau eine tatsächliche Schichthöhe Luft zwischen letzter Stützoberseite und
  nominaler Unterseite der angeforderten Quellschicht. Nicht mit dem Abstand
  der beiden G-Code-Z-Werte verwechseln: diese liegen zwei Schichthöhen auseinander.
- Dichte Wand-/Füllbahnen, kein nur im Manifest behauptetes Stützvolumen.
  Erst die tatsächlich geplanten nominalen Extrusions-Fußabdrücke dürfen als
  Auflage dienen; leere oder lückenhafte Masken werden nicht als Material
  gezählt. Quellbahnen werden gegen diese Auflage erneut geprüft.
- Kontaktbrim umfasst auch Stützfüße. Erste Schicht und SUPPORT-/abgestützte
  Quellbahnen höchstens 20 mm/s (ggf. reale kleinere Geschwindigkeitsgrenze).
  Abgestützte Quellbahnen erhalten das vorhandene PLA-Brückenprofil. Der
  Außenbrim um den gemeinsamen Fußabdruck ersetzt keine separate Haftungsabnahme
  jeder innenliegenden Kontaktinsel (z.B. umgedrehte Noppen); U46-07 bleibt offen.
- Flächenbudget 1.600 mm² je Stützschicht, höchstens 16.000 rückwärtsgerichtete
  Maskenupdates; alle zusätzlichen Segmente zählen ins gemeinsame 350.000-
  Auftragsbudget einschließlich Mengen. Abbruch-Safepoints auch bei Stützbau.

Geometrieprüfung bleibt schichtbasiert. Keine vollständige kontinuierliche
3D-Kollisions-/Solid-Zertifizierung zwischen Abtastebenen, keine bestätigte
mechanische Tragfähigkeit oder reale Entfernbarkeit. GEOS-Operationen selbst
haben keinen unterbrechbaren MCU-Echtzeitpfad; es ist ein Offline-Dateibaujob.

## Nachweise und bewusst offene Aufgaben

`tools/test_release51_bricks_support.py` prüft reale G0/G1/E-Bytes für Mengen,
Seitenabstand, Luftschicht, Erstlage/Tempo, Brim, Quellpfade, Hash, Fail-closed,
Budget, STOP, FIFO-Snapshot und LCD-Zweifachbindung. Generierte Testkörper sind
klar als Testgeometrie gekennzeichnet und nie Ersatz für Original-IDs.

Zusätzlich gepinntes historisches Original **3001.dat**, umgedreht (`Z_NEG`):
Ohne Stützen verweigert, mit Bettstützen zwei Exemplare direkt als G-Code.
Quellnachweis, unabhängige Byteprüfungen und Grenzen stehen unter
`verification-26.51/`. Kein aktueller Live-Rebrickable-/offizieller
Bibliotheksabnahmetest; Produktionsquellen bleiben unverändert.

U46-01 bleibt **teilweise/offen**: allgemeine Supports, Dekor-/TEXMAP-
Filamentseparation, vollständige Original-/Botanicals-Sätze und physische
Abnahme fehlen weiterhin. Andere U46-/REGISTER-/Analyseaufträge bleiben aktiv.
Alle älteren ZIPs und Audiodateien erhalten. Kein Drucker angesprochen und
keine Druckerkonfiguration verändert.
