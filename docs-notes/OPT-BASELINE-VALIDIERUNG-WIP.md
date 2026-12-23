# Ausgangszustand nach Tuning: begrenzter Preflight

Der Restore-Pfad validiert konsumierte Baselinefelder vor nativen Befehlen und
`SAVE_VARIABLE`: Struktur, endliche Zahlen, Schalter, Feature-Listen,
Fanbereich, PA-Smoothing, vorhandene Heizgrenzen und native Limit-Domänen.
Alte vierstellige Feature-Listen, fehlende optionale Maschinenwerte und leere
Baselines bleiben unterstützt. Material, Drive und Z-Hop werden hier weiterhin
nicht restauriert. Feature-PA wird vor dem Einfügen numerisch formatiert.

Die Antwort NO bzw. das automatische Auflösen räumt Frage und Timer erst nach
erfolgreichem Restore ab. Ungültige Daten lassen sie unverändert; auch ein
nachfolgendes Profil-Laden/Dateiauswählen kann dadurch abgewiesen werden.
Während einer SD-Kalibrierung bleiben die bisherigen Sperren wirksam.

Wichtig: Einzelne Speicher-/native Befehle sind nicht transaktional. Nach einem
Fehler während gültiger Restaurierung können bereits Änderungen wirksam sein;
die Frage bleibt offen und Wiederholung ist keine automatische Rückabwicklung.
Im Abbruch-/Leer-PRINT_END wird eine als ungültig erkannte Baseline mit Warnung
übersprungen, damit der restliche Endablauf inklusive Heizer-Aus weiterlaufen
kann. Ein späterer Geräte-/Speicherfehler ist davon nicht abgefangen. Kein
Hardware-, Stromausfall- oder globaler Profil-/M01-Abschluss behauptet.

Offline: gepinnter Dispatcher mit simulierten Geräten, ungültige Felder und
Promptzustand, altes/vierwertiges Profil, gültiger Vergleich, injizierte
Speicherfehler sowie tatsächlicher PRINT_END-Pfad mit simulierten Heizer-Aus-
Befehlen. Die statische Feldlisten-Gegenprobe begrenzt zukünftige Drift zwischen
Profil- und Baseline-Prüfung; sie beweist keine identische Semantik.

Prüfverlauf: Ein erster gemeinsamer Lauf meldete vier erwartungsbedingte
Abweichungen zur alten Prompt-Reihenfolge; die historischen Tests vergleichen
nun den unveränderten Endzustand bzw. Speicherreihenfolge und prüfen die neue
Reihenfolge separat. Der erste neue Negativlauf deckte ein fehlendes
`action_raise_error` im Test-Renderer auf; dieses wurde wie im Standard-Rig
ergänzt. Der Konfigurationsvalidator beanstandete zunächst ein Semikolon im
Warntext; nach dessen Entfernung bestanden Validator und gezielte Nachtests.
Die Kontext-Feldlisten sind bewusst separat implementiert; die Gegenprobe ersetzt
keine vollständige Semantikprüfung. Die Behandlung späterer Laufzeitfehler im
PRINT_END (z. B. fehlgeschlagener SAVE_VARIABLE) bleibt unverändert und offen.


## Expliziter Ausweg bei abgelehnter Wiederherstellung

Unter „Rate print?“ bietet „Keep current 2x“ nun zwei Bestätigungen im
bestehenden 10-Sekunden-Fenster. Nur im Idle-Zustand, bei inaktivem SD ohne gehaltenen Reader und
ohne aktive/fehlgeschlagene Kalibrierung schließt die Aktion die Frage und
verwirft die RAM-Baseline. Sie übernimmt ausdrücklich den aktuellen Zustand,
auch etwaige zuvor teilweise gespeicherte Werte; sie restauriert und speichert
keine Profile, erstellt keine Datei und startet keinen Druck. Vor dem nächsten
Druck Einstellungen prüfen. Jede neue Frage erhöht eine RAM-Generation, an die
das Bestätigungs-Arm gebunden ist; Neustart löscht Frage und Arm ohnehin. Die
Bestätigung ist kein Schutz gegen beliebige Fremdschreiber oder direkte interne
Kommandos, und einzelne RAM-/Timer-Aktionen sind nicht transaktional.

Offline geprüft: echte gepinnte G-Code-Ausführung mit simulierten Geräten,
fehlende Bestätigung, zwei Bestätigungen, Ablauf, neue Frage zwischen den
Tasten, Druck-/SD-/gehaltener-Reader-/Kalibriersperren, Ablehnung gefolgt vom Ausweg und späterem
ausdrücklichen Profilladen sowie LCD-/Web-Menüexport. Kein Hardwaretest.
