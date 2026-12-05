# .95: Materialauswahl und Preset-Capture waehrend SD schreibfrei sperren

SET_MATERIAL (auch APPLY_PRESET=0) und SAVE_MATERIAL_TEMPS konnten die
.92/.93/.94-Sperren umgehen: Auswahl, Temperatur-/PA-/Flow-/Retractwerte,
Aktivierungsschalter, Material-Presets und der Feature-Sync waren trotz
laufender SD-Kalibrierung veraenderbar. Die komprimierte SHA-fixierte .94-
Originalquelle reproduziert beide Bypaesse; der unveraenderte neue Pausentest
schlug vor der Implementierung fuer alle sechs Familien fehl.

Beide Makros pruefen jetzt vor dem Lesen von save_variables/Materialdatenbank
und vor JEDEM Save/PACE/Sync/Erfolg/Ton dieselben aktiven, abort_pending- und
cleanup_pending-Sperren wie CLEAR_OVERRIDES. Auch versionierte native
Flow/Smooth/PA/Retract/Temp/Iron-Dateiprefixe in printing ODER paused sperren
schon vor BEGIN. Ablehnung: RESPOND + LCD, keine Nebenwirkungen. Unbekannte
Parameter wie FORCE, unbekanntes Material oder APPLY_PRESET=0 umgehen die
Sperre nicht. Es gibt keinen privilegierten Parameterpfad.

AUSSERHALB der Sperre bleibt der vollstaendige alte Makroinhalt bytegleich
(nur um vier Leerzeichen eingerueckt). Insbesondere Default APPLY_PRESET=1,
APPLY_PRESET=0 nur Auswahl, Materialnormalisierung, gespeicherte Werte vor
Defaults, Rundungen, bestehende Params-Behandlung, Saves und PACE-Reihenfolge,
Feature-Sync und Erfolgstexte sind unveraendert. Auswahl+Preset: 23 Saves;
nur Auswahl: 1; Preset-Capture: 11. Expliziter Capture waehlt das Material
nicht aus. SAVE_MATERIAL_TEMPS validiert ausserhalb der Sperre Materialnamen
weiterhin nicht gegen die Datenbank; das wird hier NICHT als behoben verkauft.
Der historische Kommentar 'just select it' ohne APPLY_PRESET=0 ist keine neue
Semantik: der wirkliche Default bleibt bewusst 1 und ist explizit getestet.

Das sind Praeferenzwriter, kein nativer Apply/Reset. Bereits aktive Heiz-,
Bewegungs-,Firmware-Retract-/G10-G11-Zustaende werden nicht ersetzt. Auch
bisherige Dateicaptures/Liveflags und andere Makros bleiben unveraendert.
Der vorhandene Feature-Sync gilt weiterhin fuer spaetere Featuregrenzen.
Andere Writer, native Validierung von gespeicherten Materialprofilen und
dauerhafte per-key-LIVE-/globale AS_SLICED-Prioritaet bleiben getrennt offen.

Speicherung ist keine Transaktion: Fehler vor/nach erstem, mittlerem und
letztem Save lassen die bereits gespeicherten Teilwerte stehen. Kein
nachfolgender Sync/Erfolg; kein erfundener Rollback. Gespeicherte Werte und
Feature-Spiegel pruefen, Ursache beheben und gewuenschte Aktion wiederholen.

14 neue Methoden: echte gepinnte Klipper-Dispatch-/VirtualSD-/PauseResume-
und FirmwareRetraction-Handler mit simuliertem Motor-/Heiz-/UI-Transport.
Alle sechs Familien pausiert, laufend an echter Extrusionsgrenze, beide
Heizgates, erster pre-BEGIN-Reaktoryield, Abbruch-/Cleanupfehler und Retry;
Statusprefixe printing/paused separat. Unveraenderte Render-/Dispatchplaene,
alle fuenf Materialien, Parameterformen, gespeicherte Werte, 14 Speicher-
fehlerpositionen vor/nach Wirkung, G10/G11 und fehlendes optionales Modul.
Harness-Erstlauf korrigiert: Renderhelper liefert schon Listen; ein absichtlich
installierter native Status-Refresh darf nicht als Modulabwesenheit dienen.
Keine Produktlogik fuer diese Testkorrekturen geaendert.

Keine Geometriesubstitution/Toleranzerweiterung. MASTER/A38/C39/Botanicals/
32607/93061 und physische Druck-/Pass-/Montageabnahmen bleiben offen.
