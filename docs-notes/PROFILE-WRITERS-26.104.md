# .104 – Profil-Save/Delete/Restore waehrend SD eingefroren

Nach den sieben Ladeeinstiegen in .103 sind jetzt 15 weitere Einstiege vor
allen Saves/RAM-/Arm-/Timer-/Prompt-/Nonce-/Erfolgseffekten gesperrt:
SAVE_DEFAULT_PRESET, DELETE_DEFAULT_PRESET, SAVE_DEPOT_PRESET,
DELETE_DEPOT_PRESET, SAVE_FILE_PROFILE, FILE_PROFILE_DELETE, _PROFILE_SAVE,
_PROFILE_WRITE, _OPT_RESTORE_BASELINE, _OPT_PROMPT_RESOLVE, _OPT_PROMPT_NO,
_OPT_PROMPT_YES, _OPT_SAVE_LATER, _OPT_QUEUE_JOB, _PROF_ARM.

Active ODER abort_pending ODER cleanup_pending sowie native print_stats
printing/paused mit versioniertem Flow/Smooth/PA/Retract/Temp/Iron-Prefix
sperren schon vor BEGIN. Kein Force/Confirm/Quiet/AS_SLICED-Bypass.
RESPOND+LCD statt Save/Arm/Timer/Promptdisarm/Nonce oder Erfolgsnachlauf.
Die .103-Loader behalten ihren eigenen Guard. Zweistufiges Snapshot/Write
ist auf BEIDEN Seiten gesperrt; alte pending_snap-Daten erlauben keinen Bypass.

Ausserhalb exakt alte Makrokoerper (nur eingerueckt), alle bisherigen
Defaults, Quellen, Speicherreihenfolge, Rundungen, bestaetigte Aktionen und
alten Meldungen. Kein generelles Verbot fuer normale Nutzerdateien. Kein
Heizen/Bewegen/Reset oder Freigeben der vier .96-LIVE-Pins. Alle16 Masken
und bestehender G10/G11-Retractzustand bleiben erhalten.
Speicherung ist weiterhin keine Transaktion: Vor-/Nach-Effekt-Fehler lassen
bereits erfolgte Saves stehen. Ein vorher geloeschtes opt_pending oder ein
bereits bestaetigter Arm wird nicht zurueckgerollt. Kein spaeterer Erfolgstext.

Bewusste Grenze: interne Lifecycle-Snapshot-/End-Ask-Pfade _OPT_SNAP_WRITE
und _OPT_END_ASK sind hier NICHT pauschal gesperrt, weil sie Abschlussdaten
legitimer Druck-Lifecycles erfassen. Korruptes Profilmaterial/numerische
Profilvalidierung, generische Setter und globale Parameter-/AS_SLICED-/LIVE-
Hierarchie bleiben getrennt offen. Kein Gesamt-M01-/MASTER-Abschluss.

15 neue Methoden mit echten gepinnten GCode-/VirtualSD-/PauseResume-/Retract-
Handlern, simulierten Motoren/Heizungen: historische SHA-fixierte .103-Fixture
belegt die 15 bisher erreichbaren Writes/Promptaenderungen. Neu: aktive und
isolierte Fehlerlatches, Missing-State-Reihenfolge, nativer pre-BEGIN-Yield,
beide Heizgates, alle sechs Familien laufend/pausiert, Cancel-/Cleanupfehler
und Retry, unveraenderte unlocked Plaene/Dispatchfolge, 2-Press-Bestaetigung,
alle16 Pins/G10/G11 und partielle Speicherfehler. Keine Hardwarefreigabe.

Nutzerauftrag .104: Blocks/Bricks/Botanicals sowie 0,2-mm-Duese separat im
Teilebericht; keine fehlende Geometrie ersetzt und kein Teilsatz freigegeben.

Neue Test-Fixture anfangs fehlerhaft: der gemeinsame SD-Rig schnitt alle
Semikolons ab, auch in Jinja replace(';', '') der alten Profile. Fuer diese
15 Templates wird jetzt die echte gepinnte Klipper-Konfigsemantik benutzt:
# vorher abschneiden, ConfigParser-Inlinekommentare nur an Wortgrenzen.
Produkt/Jinja unveraendert, echter Dispatcher bleibt; Originalparserquelle
mit Commit/Hash in template-config-source.json dokumentiert. Zweiter Lauf
14/15: historisches _PROFILE_WRITE speicherte dieselben Werte und der
Zustandsvergleich konnte die Schreibwirkung nicht unterscheiden. pending_snap
jetzt bewusst anderer Flow als Depot; keine Erwartungslockerung. Beide
vollstaendigen Erstlogs bleiben erhalten, finaler Lauf separat.
