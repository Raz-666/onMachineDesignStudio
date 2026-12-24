# 26.93: Geschuetzte Retract-Praeferenzschalter

TOGGLE_OVERRIDE NAME=retract_len|retract_speed|unretract_speed speicherte
bisher auch waehrend SD-Kalibrierungen neue ON/OFF-Flags. Ausserdem liessen
sich fehlende, negative, nichtnumerische oder nichtendliche Werte aktivieren.
Die unveraenderte SHA-fixierte .92-Kopie reproduziert beide Fehler. Der rote
Vorabtest zeigt alle sechs betroffenen Familien, bevor der Fix eingespielt wird.

## Vertrag

Nur diese drei Namen delegieren samt unveraenderten Originalparametern an
_TOGGLE_OV_RETRACT. Zuerst prueft der Helfer active, abort_pending und
cleanup_pending sowie das native pre-BEGIN-Fenster aller sechs versionierten
SD-Dateifamilien. Ablehnung vor Praeferenzzugriff/Schreiben/Sync/Erfolgston.
Danach genau ein gueltiger NAME und ein vorhandenes boolesches oder 0/1-Flag.
Beim Einschalten muss der eigene gespeicherte Wert endlich und numerisch
sein: Laenge >=0, beide Geschwindigkeiten >=1. Kein stilles Nullsetzen oder
Clamping. Andere gespeicherte Felder werden nicht mitangewendet.
Ausschalten bleibt bei defektem/fehlendem Wert moeglich, damit eine alte
ungueltige Praeferenz ausserhalb einer SD-Sperre deaktiviert werden kann.

Der Schalter bleibt absichtlich nur eine Praeferenz: ein Flag-Save, bisheriger
Feature-Sync, ausdruecklicher Praeferenzhinweis, Klick. Kein nativer Setter,
keine ret_*-Spiegel, keine File-Captures und kein Reset des nativen G10/G11-
Retraktionslatch. Auch ohne optionales firmware_retraction darf eine gueltige
Praeferenz vorbereitet werden; es werden weder Modul noch aktuelle Werte
erfunden. Das unterscheidet den Schalter vom .92-Werteditor, der bewusst
sofort nativ anwendet und deshalb ein echtes Modul benoetigt. Der Schalter
meldet nun explizit, dass die aktuelle Firmware unveraendert bleibt.

Ein Savefehler unterbricht vor Sync/Ton/Erfolg. Hat der Speicherdienst vor
seiner Ausnahme bereits geschrieben, bleibt diese moegliche Wirkung bestehen;
kein erfundenes Rollback. Andere generische Schalter rendern weiterhin exakt
wie .92. CLEAR_OVERRIDES, Material-/Profilwege, alle bisherigen Retract-
Start-/Datei-/Live-/Apply-/Werteditor-Policies bleiben unveraendert. Dies ist
kein dauerhafter LIVE-Prioritaetslock und keine globale AS_SLICED-Abnahme.

## Nachweise und Grenzen

15 neue Methoden: 144 Name/Masken/Modus/Ignore-Kombinationen; ungueltige Werte,
Parameter/Flags, fehlende Module, OFF-Reparatur, echte gepinnte G10/G11- und
SET_RETRACTION-Handler (kein Native-Aufruf beim Toggle), Savefehler vor/nach
Wirkung, alle anderen generischen Renderzweige. Sechs echte VirtualSD-Familien
in Pause, Heizgates, positiver Extrusionsgrenze, nativem pre-BEGIN-Yield und
beiden Cancel-/Restore-Fehlersperren. Nur Tontransport wird aufgezeichnet,
keine Wiedergabe auf dem Host; Motor-/Heiztransport simuliert.

Wiederherstellung des unerwartet alten lokalen .30-Worktrees vor Arbeitsbeginn:
alle 71 Originaldateien bytegesichert; derselbe Remote-Branchkopf .92 wieder-
hergestellt. Verlustfreie Wiederherstellungsdaten unter recovery-26.93,
unveraenderter bereits vorhandener .33-Binarypatch wiederverwendet, kein
Doppeln historischer ZIPs. 128-MiB-/10000-Dateien-Reviewgrenzen unveraendert.
Keine fehlende Originalgeometrie ersetzt oder Toleranz ausgeweitet. MASTER/
A38/C39/Botanicals/32607/93061 und physische Druck-/Pass-/Montageabnahme offen.
