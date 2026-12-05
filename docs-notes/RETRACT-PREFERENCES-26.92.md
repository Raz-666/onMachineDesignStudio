# 26.92: Generischer Retract-Setter ohne vorzeitiges Speichern

SET_OVERRIDE_VALUE NAME=retract_len|retract_speed|unretract_speed VALUE=n
speicherte zuvor Wert und ON, bevor _APPLY_OV_RETRACT die Anfrage ablehnen
konnte. So blieb auch bei negativer Laenge, fehlendem Modul oder SD-Sperre
eine aktivierte, ungueltige oder unerlaubt geaenderte Praeferenz zurueck.
Die SHA-fixierte .91-Setterkopie reproduziert diese Fehler in der Testsuite.

## Reihenfolge und unveraenderte Grenzen

Der oeffentliche Setter delegiert diese drei Namen samt Originalparametern
an _SET_OV_RETRACT. Der interne Helfer prueft zuerst die SD-Sperre: sechs
Kalibrierfamilien, active/abort_pending/cleanup_pending und native pre-BEGIN-
Dateiprefixe. Danach genau NAME und VALUE, vorhandenes firmware_retraction,
endliche Laenge/Extra >=0, Geschwindigkeiten >=1 und endliche Summe aus
Retract+Extra. Keine stille Text-zu-Null-Konvertierung, kein Clamping und
keine erfundenen Firmware-Defaults. Fehlendes Modul: nichts speichern/armen.

Die angefragte Praeferenz wird fuer die Pruefung nur lokal aktiviert; andere
bereits eingeschaltete Retractpraeferenzen nehmen wie bisher am effektiven
Satz teil. Deaktivierte alte Werte bleiben ignoriert. Extra stammt aus dem
aktuellen nativen Status; keine zusaetzliche Extra-Praeferenz wird aktiviert.
Erst nach kompletter Pruefung: SET_RETRACTION_BASE mit ausgewaehlten Feldern,
vier aktuelle RAM-Spiegel, SAVE_VARIABLE fuer den angefragten Wert, separater
Save fuer ON, Feature-Sync und Erfolgsmeldung. Die anderen Praeferenzen,
Datei-Captures, ignore_overrides und live_retract_on werden nicht umgedeutet.
Andere generische Setter, TOGGLE_OVERRIDE, Start-, Datei-, Profil- und
Live-Setter behalten ihre bisherigen Policies. Dies ist KEIN dauerhafter
per-Key-LIVE-Lock und KEINE globale AS_SLICED-Prioritaetsfreigabe.

## Fehler sind keine Transaktion

Native Ausnahme vor oder nach einer Geraetewirkung unterbricht die Kette:
keine RAM-/Save-/Erfolgskommandos danach; moegliche native Nachwirkung ist
nicht rueckgaengig. Bei spaeterem RAM-/Speicherfehler ist der native Wert
bereits angenommen. Die beiden Saves sind nicht atomar: scheitert der zweite,
kann der Wert gespeichert sein, waehrend das alte ON bleibt. Kein Rollback-
Versprechen, kein falsches Erfolgsecho. Nach einem Speicherfehler Status und
Preferences pruefen, Ursache beheben und die gewuenschte Eingabe wiederholen.

## Verlustlose Build-Quellen statt Kapazitaetslockerung

Drei originale Fontquellen (Caveat, RobotoCondensed, Oswald) liegen als TTF.XZ
mit Original-/Pack-SHA und Laengenmanifest in tools/fonts_src. Standard-LZMA
liefert die identischen Original-TTFs; keine Ersatzschrift und keine Aenderung
der eingebetteten Runtime-Glyphtabellen. make_label_fonts.py liest rohe TTFs
wie bisher oder prueft und entpackt die gepinnten Quellen in den Speicher.
Grenzen fuer Laenge und Decoder-Speicher, Hash-/EOF-/Trailing-Pruefung; keine
Downloads, Runtime-Abhaengigkeit oder unbemerkter Skip gepackter Quellen.
Dies schafft Platz fuer neue Belege im unveraenderten 128-MiB-/10000-Dateien-
Reviewlimit. Historische Belege, Vollarchive und Quellen bleiben erhalten.

14 neue Settertests mit echten gepinnten Klipper-SET_RETRACTION/G10/G11-
Handlern, GCode-/VirtualSD-/PauseResume-Dispatch; Motor-/Heizhardware simuliert.
Drei Fonttests einschliesslich aller Charset-Raster und korrupten Archiven;
zusaetzlich voller Roh-/Pack-Generatorvergleich und Git-Originalbytevergleich.
Keine physische Druck-/Pass-/Montagefreigabe. MASTER/A38/C39/Botanicals und
fehlende Originalteile 32607/93061 bleiben offen; keine erfundene Geometrie.

Paket-Gate: alle vier committed Macro-/Engine-/Web-Anzeigestempel muessen zum
ZIP-Namen passen. Ein korrekt vorbereiteter Worktree kaschiert keinen alten
committed Webstempel. Zwei neue Repo-Regressionsfaelle pruefen diesen Gate.
