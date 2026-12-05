# .94: Globalen Clear-Schreibweg waehrend SD-Kalibrierung sperren

CLEAR_OVERRIDES umging die .92-Werteditor- und .93-Einzelschalter-Sperren:
es schrieb auch im eingefrorenen SD-Lauf dutzende gespeicherte Werte und
Feature-RAM-Spiegel um. Die SHA-fixierte .93-Quelle und der rote Vorabtest
reproduzieren diesen Bypass fuer alle sechs Familien.

Jetzt werden active/abort_pending/cleanup_pending und versionierte native
SD-Dateiprefixe in printing ODER paused geprueft, bevor irgendein Save,
Feature-Sync, Erfolgshinweis oder Ton ausgefuehrt wird. Auch das native
pre-BEGIN-Startfenster ist abgedeckt. Diese zusaetzliche paused-Prefixregel
gilt hier fuer CLEAR_OVERRIDES; andere Writer werden nicht still umgedeutet.
Keine Parameter erlaubt, insbesondere kein erfundener FORCE-/CONFIRM-Bypass.
Eine isolierte Sperre braucht weder _STATE noch save_variables.

Ausserhalb der Sperre bleibt der historische Schreibplan unveraendert:
66 Saves in exakt derselben Reihenfolge, anschliessend derselbe Feature-Sync
und ein ehrlicher Hinweis statt 'file prints 1:1'. Scalarwerte bleiben liegen;
die bisherigen 25 Feature-Flowfaktoren werden wie zuvor auf 100 gesetzt.
Die bisherige Zielliste wird NICHT heimlich erweitert: etwa travel und seine
bestehenden Werte/Schalter bleiben unveraendert. Daher bewusst 'Overwrite-
Auswahl OFF', keine globale Alles-aus-/AS_SLICED-/1:1-Freigabe.

Kein nativer Setter, keine Retract-RAM-Spiegel, File-Captures, Live-Flags oder
G10/G11-Latch-Resets. Der Feature-Sync wirkt wie bisher auf nachfolgende
Featuregrenzen; bereits gesetzte native Werte werden nicht rueckgesetzt.
Ein fehlendes optionales firmware_retraction wird nicht erfunden und hindert
reine Praeferenzbearbeitung nicht. LIVE bleibt current-only, nicht prioritaets-
gesperrt. Alle .93-Einzelschalter/.92-Werteditor-/Start-/Datei-/Profilpolicies
bleiben unveraendert. Andere Praeferenzwriter und vollstaendiger globaler
Clear-/Prioritaetsentwurf bleiben getrennt offen.

Die Saves sind keine Transaktion. Fehler beim 1., 18., 43. oder letzten
(66.) Save, jeweils vor/nach moeglicher Speicherwirkung, unterbrechen vor
Sync und Erfolg. Teilweise gespeicherte Aenderungen werden nicht erfunden
zurueckgerollt. Nach einem Fehler gespeicherte Werte und Feature-Spiegel
pruefen, Ursache beheben und gewuenschte Aktion wiederholen.

14 neue Methoden mit echten gepinnten Klipper-GCode-/VirtualSD-/PauseResume-
und FirmwareRetraction-Handlern, simuliertem Motor-/Heiz-/UI-Transport:
Schreibplan-/Reihenfolgegleichheit, native Unveraendertheit und G10/G11,
fehlendes Modul, Parameterfehler, 8 Speicherfehlerpunkte, alle sechs echten
SD-Reader in Pause/Heizgates/Extrusionsgrenze/pre-BEGIN und Fehlersperren.
Paused-Prefixstatus separat geprueft, nicht als physischer Pausetimingbeweis.
MASTER/A38/C39/Botanicals/32607/93061 und physische Druck-/Pass-/Montageabnahmen
offen. Keine Geometrie ersetzt, keine Toleranzen erweitert.
