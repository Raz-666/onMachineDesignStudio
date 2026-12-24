# .103 – sieben Profil-Ladeeinstiege waehrend SD eingefroren

## Geschlossene Umgehung

SET_MATERIAL/CLEAR_OVERRIDES waren bereits gesperrt, der gemeinsame
_PROFILE_APPLY dagegen nicht. Depot-/Datei-/Default-/Optimierungsprofile
konnten ueber ihn gespeicherte Temperaturen, Flow, PA, Retract, Features,
Material und weitere Pre-Print-Wuensche trotz laufender SD-Kalibrierung
ueberschreiben. Manche Wrapper armierten Bestaetigungen, setzten Timer,
loesten eine offene Rate-Print-Frage oder meldeten unzutreffend Erfolg.
Die SHA-fixierte originale .102-Fixture belegt alle sieben Einstiege mit
echtem gepinntem Dispatch; die neue Gegenprobe verlangt unveraenderten Zustand.

Guard vor JEDEM Lesen der Profil-/Saved-/State-Daten und jeder Wirkung in:
LOAD_DEFAULT_PRESET, LOAD_DEPOT_PRESET, FILE_PROFILE_LOAD, FILE_PROFILE_AUTO,
_PROFILE_APPLY (default/depot/file/opt), _OPT_BAKED, _OPT_APPLY_PICKED.
Active ODER abort_pending ODER cleanup_pending sperrt. Ebenso native
print_stats printing/paused mit versioniertem Flow/Smooth/PA/Retract/Temp/Iron-
Dateiprefix schon vor BEGIN. Kein FORCE-/CONFIRM-/AS_SLICED-Bypass. Ablehnung:
RESPOND + LCD, keine Saves, Nativewrites, RAM-/Arm-/Timer-/Prompt-Aenderung,
kein nachlaufender Erfolgston/-text. Auch Auto-load=off darf in diesem
Sperrfenster keine Dateikarten-RAMfelder aendern.

## Erhaltenes Verhalten / bewusste Grenze

Ausserhalb des Guards ist jeder bisherige Makrokoerper nur eingerueckt,
sonst bytegleich. Default/Depot/File(pre/post)/Opt-Quellwahl, Legacyprofile,
fehlende Felder, Defaults, Rundungen, Speicherreihenfolge, 2-Press-Arm/Timer,
Dateikartensync, opt_load_nonce, AS_SLICED und bestehende Feedbackfolgen bleiben.
Normale Nutzerdateien (auch Flow/user.gcode) erhalten keine neue Profilsperre.
Das ist KEINE neue globale Druck-/Pause-/AS_SLICED-Prioritaet.
Kein Profilvalidierungs-/Schema-/Native-Apply-Vertrag; nur Praeferenz-Ladegrenze.
Kein Reset, Heizen, Bewegen oder Freigeben nativer .96-Retract-LIVE-Pins.
Alle16 Pinmasken und G10/G11-Zustand bleiben erhalten.

Einzelne SAVE_VARIABLE sind keine Transaktion. Fehler vor/nach erstem,
mittlerem oder letztem Save hinterlassen die bereits gespeicherten Teilwerte;
kein spaeterer Profil-Erfolgstext. Ein bereits ausgegebener Ladehinweis/Ton
ist kein Rollback. Vor dem ersten Save bereits ausgeloeste alte Prompt-
Aufloesung wird ebenfalls NICHT zurueckgerollt versprochen.

Nicht abgedeckt: direkte Profil-Save/Delete- und Rate-Print-Restore-/Antwort-
Writer, korruptes Profilmaterial/numerische Profilvalidierung, fremde
Admin-/BASE-Befehle und die volle globale Parameter-/AS_SLICED-/LIVE-Hierarchie.
Andere Writer sind nicht als geschlossen erklaert. M01 bleibt offen.

## Nachweise

17 neue Methoden: alle sieben historische Bypaesse, alle vier internen
Quellen, unveraenderte unlocked Plaene/Dispatchfolgen, aktive/isolierte
Fehlerlatches, missing-context Guard-Reihenfolge, nativer pre-BEGIN-Yield,
beide Heizgates, alle sechs Familien pausiert/laufend, Cancel-/Cleanup-Fehler
und Retry, Force/Confirm/Auto-off/AS_SLICED, 2-Press-Verhalten, alle16 Pins,
G10/G11, optional fehlendes Retract-Modul und partielle Speicherfehler.
Gepinnte Klipperhandler; Motoren/Heizungen simuliert, keine Hardwarefreigabe.
Historische .74/.75-Logs verlustfrei samt originalen Gzipcontainern/alten
SHA-Ledgern; unveraenderte Reviewgrenzen/Filter. Keine historischen ZIPs
entfernt, keine Geometrie-/Toleranz-/Originalsetaenderung.
Gesamt-MASTER/Profilhierarchie/physische Druck-/Passungs-/Montageabnahme sowie
Botanicals/Orchid32607/93061 bleiben offen; nur53451 Sondernaht unveraendert.

Erster neuer Lauf: 16/17 bestanden; die Modulabwesenheits-Fixture hatte selbst
einen nativen Status-Refresh installiert, der das entfernte Modul wieder
eintrug. Diese Probe verwendet nun einen Rig ohne native Installation; keine
Produktlogik oder Erwartung gelockert. Vollstaendiger erster Fehlerlog bleibt
als context-first.txt.xz erhalten, der erneute Lauf separat.

Unerwarteter lokaler .30-Stand: alle71 Stash-Dateien gegen den vorhandenen
dauerhaften .93-Recoverynachweis bytegeprueft und aus Basis+Patch/Gzip bzw.
identischer Quelle tatsaechlich rekonstruiert. Keine Originalbytes verloren,
keine alte Dirty-Kopie auf den .102-Quellstand angewendet.
