# C39-13/A38-13 – Ergebnisse: erste konkrete Einstiegsmatrix nach .96

Status: **Quellinventar umgesetzt; .97/.98/.99 schliessen begrenzte deklarierte Smooth-/PA-/Retract-Kontextvertraege.**
 .100 ergaenzt manuellen Flow-Rechenkontext, keinen SD-Sweep-Nachweis.
.101 ergaenzt Temp-SD-Kontext, .102 begrenzten Iron-Berichtskontext; .103 sperrt sieben Profil-Ladeeinstiege waehrend SD/Fehlersperre/pre-BEGIN; Gesamt-M01 bleibt offen. Aktueller Gesamtstatus:
[AKTUELLE-AUFGABEN.md](AKTUELLE-AUFGABEN.md).

`python3 tools/audit_calibration_results.py` liest die echten Makrokoerper,
sechs Producer und LCD-Quelle, erzeugt deterministisches JSON mit Quell-SHAs.
Kein Generatorimport, keine Jinjaausfuehrung und kein Druckerzugriff. Die
gefundenen Literalfelder/Befehle sind Beobachtungen, keine transitive Analyse
aller Helfer, Sicherheits- oder Hardwareabnahme. Fehlende Sektion/Datei bricht
ab, statt ein vollstaendiges Inventar zu erfinden.

| Werkzeug | Erzeugen / Begin | Ergebnis-Einstieg | Gespeicherte Grundlage / Wirkung |
|---|---|---|---|
| Flow | FLOW_PRINT_CREATE / _FLOW_SD_BEGIN | FLOW_CAL_APPLY | flow_cal_result plus flow_cal_context/RAM-Rechenzeuge aus manueller Wandmessung; kein SD-Sweep-Snapshot. BASE ist manuell deklariert; SET_OVERRIDE_VALUE fuer gespeicherten Flow. |
| Smooth | SMOOTH_PRINT_CREATE / _SMOOTH_SD_BEGIN | SMOOTH_SD_RESULT | smooth_sd_result: start, step, lines, job, schema/context/test und RAM-Zeuge; delegiert an PA_SMOOTH_RESULT. |
| PA | PA_PRINT_CREATE / _PA_SD_BEGIN | PA_SD_RESULT | pa_sd_result: start, step, lines, job, schema/context/test und RAM-Zeuge; delegiert an PA_RESULT. |
| Retract | RETRACT_PRINT_CREATE / _RETRACT_SD_BEGIN | RETRACT_SD_RESULT | retract_sd_result: start, step, blocks, job, schema/context/test und RAM-Zeuge; setzt gespeicherten Retract-Wunsch ueber SET_OVERRIDE_VALUE. .96-LIVE-Prioritaet bleibt hoeher. |
| Temp | TEMP_PRINT_CREATE / _TEMP_SD_BEGIN | TEMP_SD_RESULT | temp_sd_result: start, step, blocks, lpb, job, schema/context/test und RAM-Zeuge; setzt Hotend-first/after getrennt ohne Heizen, keine behauptete Speichertransaktion. |
| Iron | IRON_PRINT_CREATE / _IRON_SD_BEGIN | IRON_SD_RESULT | iron_sd_result: cards, values, job, schema/context/test und RAM-Zeuge; nur absolute Kartenwerte melden, NICHT automatisch relative Featurewerte anwenden. |

## Bisher belegter Vertrag und verbleibende Luecke

Gemeinsamer `_FLOW_SD_BEGIN` prueft gefrorene Maschinen-/Temperaturparameter
vor Startwirkungen. Die fuenf Sweep-Ergebniswege lesen gespeicherte Daten des
abgeschlossenen Tests statt nachtraeglich geaenderter Sweep-Editorwerte.
Vorhandene SD-/Cleanup-/Settertests bleiben massgeblich. Flow-Wandmessung ist
ein anderer Resultattyp und darf nicht als sechster gleicher Sweep behandelt
werden. PID/Probe/Resonanz sind wiederum eigene Mess-, keine SD-Druckjobs.

Vor .97 speicherten die sichtbaren Sweep-Resultat-Dictionaries Job und Sweepwerte,
aber nicht den vollstaendigen Material-/Duesen-/Hardware-/Temperatur-/Luefter-
kontext des damaligen Laufs. Das Inventar allein behauptet keine Kontextgueltigkeit. .97 belegt Smooth, .98 PA mit echten Dispatchtests; Grenzen und aktueller Vertrag: [SMOOTH-CONTEXT-26.97.md](SMOOTH-CONTEXT-26.97.md). Ob Helfer/Legacy-Einstiege weitere Sicherungen
haben, muss mit realer Dispatch-Gegenprobe geprueft werden. Fehlende direkte
Pruefung im Resultatmakro allein ist kein Beweis eines erreichbaren Bypasses.

PA-Teil und Grenzen: [PA-CONTEXT-26.98.md](PA-CONTEXT-26.98.md).

Retract-Teil/Grenzen: [RETRACT-CONTEXT-26.99.md](RETRACT-CONTEXT-26.99.md).

Flow-Teil/Grenzen: [FLOW-CONTEXT-26.100.md](FLOW-CONTEXT-26.100.md).

Temp-Teil/Grenzen: [TEMP-CONTEXT-26.101.md](TEMP-CONTEXT-26.101.md).

Iron-Teil/Grenzen: [IRON-CONTEXT-26.102.md](IRON-CONTEXT-26.102.md).

## Breiter Softwareabschluss M01 (deklarierte Smooth-/PA-/Retract-/Temp-Teile und manueller Flow-Rechenkontext sowie Iron-Berichtskontext umgesetzt)

1. Typen trennen: manuelle Flowmessung, SD-Sweep, Hardwaremessung und
   informatives Ironing. Nicht pauschal alle Werte bei Menueedits loeschen.
2. Herkunft/Kontext einfrieren: Job/Schema, wirkliche Hardware-/Duesen-/
   Materialdaten und Testparameter. Materialname allein reicht nicht;
   erlaubte Live-Fan-Aenderungen beruecksichtigen. Keine Default-Provenienz.
3. Echte Dispatch-Gegenproben: erfolgreicher Lauf -> relevanter Duesen-/
   Material-/Temperatur-/Fanwechsel -> Auswahl. Sweepeditor darf den alten
   Messwert nicht neu berechnen. Alte/defekte Daten und Neustart separat.
4. Veraltete/unpruefbare Uebernahme vor Save/native Wirkung ablehnen oder nur
   historisch anzeigen; keine heimliche Heizung. .96-Pins und SD-/Fehlersperren
   erhalten, kein versprochener Rollback nichttransaktionaler Writes.
5. Gepinnte Dispatchtests, Fehler vor/nach Wirkung, LCD/Web/Handbuch/PDF und
   beide Umgebungen; erst dann begrenzten M01-Teilstatus aendern.

Inventarisierung und begrenzte Smooth-/PA-/Retract-/Temp-Vertraege und manueller Flow-Rechenkontext sowie Iron-Berichtskontext sind umgesetzt, Gesamt-M01/Profilhierarchie nicht. Spaeteres
Produktpaket braucht eigene Nummer, Vollregression und Voll-ZIP/SHA; .96 bleibt.

Profil-Ladegrenze/Restwriter: [PROFILE-LOAD-26.103.md](PROFILE-LOAD-26.103.md). Keine allgemeine Profilvalidierung.

Nachtrag: `_PROFILE_APPLY` und Materialübernahme haben inzwischen den begrenzten
Preflight aus [PROFILE-VALIDATION-107y.md](PROFILE-VALIDATION-107y.md). Der
separate Rate-Print-Baseline-Restore besitzt nun ebenfalls einen begrenzten
Preflight; Fehler-/PRINT_END-Grenzen und Tests stehen in
[OPT-BASELINE-VALIDIERUNG-WIP.md](OPT-BASELINE-VALIDIERUNG-WIP.md). Daraus folgt
weder eine vollständige globale Profilvalidierung noch ein Gesamt-M01-Abschluss.
