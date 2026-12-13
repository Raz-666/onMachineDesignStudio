# Generator-Queue: begrenzter Lifecycle-Block

CLEAR, STOP und SKIP entfernen weiterhin Queue-Eintraege und deren Dedup-
Schluessel. Der gemeinsame Helper markiert wartende Registereintraege nun
`cancelled` und entfernt die Key-Zuordnung, sodass derselbe Schluessel spaeter
wieder einen neuen Job bekommen kann. Ein geparkter, vor Ausfuehrung
abgebrochener Job wird ebenso im Register abgeschlossen. STOP leert die
Warteschlange auch dann, wenn gerade kein Build-Thread laeuft. Ein nach Timeout
noch laufender Thread behaelt den Busy-/Zombie-Schutz; erst nach Threadende
wird sein Eintrag als fehlgeschlagen abgeschlossen und ein altes Cancel-Signal
geloescht, bevor der naechste Job beginnt.

Elf bisher breit abfangende Callbacks (Litho, Stencil, Mold, Blank Mold,
ColorPic, Bricks, Kit, Figures, Plot, optimierte Kopie und OBJ) reichen
Generatorfehler und `_JobCancelled` zum Worker weiter. Cancel bleibt kooperativ:
er erfordert einen erreichten Safe-Point. Nicht jeder Generator hat nachweislich
einen. Ein Job, der bereits vor dem Cancel seine Ausgabe/Selektion veroeffentlicht
hat oder nie einen Safe-Point erreicht, ist nicht garantiert rueckgaengig.

Der Worker entfernt bei Cancel keine beliebig gemeldeten Ausgabe-Pfade mehr:
ein Pfad beweist weder, dass er vom Job erstellt wurde, noch dass er nicht vorher
existierte. Einzelne Generatoren koennen eigene, nachweislich private Tempdateien
bereinigen; ansonsten koennen Teildateien verbleiben. Vor Verwendung pruefen.

## Nicht geloest

- Zwischen Queue-Entnahme, Busy-Pruefung, Threadstart und STOP/CLEAR gibt es
  weiterhin Rennfenster; insbesondere kann ein bereits entnommener Eintrag
  beim Leeren der Warteschlange nicht erfasst sein. Busy-/Thread-Signale sind
  keine systemweite oder druckstartfeste Reservation.
- Der Registerstatus lebt nur im Prozess, ist keine dauerhafte Transaktion und
  beweist weder Ausgabequalitaet noch Zustellung. Ein Neustart kann wartende
  Jobs/Status verlieren. Veraltete externe Zustandsanzeige ist moeglich.
- Manche Callbacks melden/selektieren bereits vor der zentralen Validierung;
  leere Ausgabelisten, Multi-Output, Registrierung und Meldungszustellung sind
  nicht familienuebergreifend vollstaendig spezifiziert. Kein Auto-Start-Beweis
  fuer jeden Pfad. Externe Writer und parallele Dateiaustausche sind nicht
  reserviert; vorhandene Dateien koennen von einzelnen Generatoren anderweitig
  beeinflusst werden.
- Kein Hardware-, Moonraker-, Netz- oder Neustarttest. Die Offline-Tests fuehren
  die tatsaechlichen Worker-/Watcher-/Callback-ASTs mit Stubs, kontrollierten
  Threads und temp. Dateien aus und beweisen nur die getesteten Zweige.
