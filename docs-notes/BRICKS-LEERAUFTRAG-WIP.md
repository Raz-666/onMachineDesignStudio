# Expliziter Bricks-Leerauftrag (WIP)

Ein gesonderter Menüpunkt bestätigt zweimal die Erzeugung einer Datei ohne Teile.
Die Queue akzeptiert dafür ausschließlich einen vorhandenen, hashgeprüften,
leeren Bricks-Snapshot; normale Praxis-/Strengaufträge lehnen leere Listen weiter
ab. Fehlende/ungültige Snapshots oder gefüllte Listen werden nicht als Zustimmung
umgedeutet. Der Worker validiert die eingefrorenen Druckparameter und nutzt den
bestehenden langlebigen Ausgabe-Receipt. Kein Druck wird automatisch gestartet.
Die Datei enthält normales PRINT_START und PRINT_END: ein späterer manueller
Start kann heizen, homen, bewegen und purgen. Keine Hardwareprüfung erfolgt.

Gezielt geprüft: leere/gefüllte/fehlende Snapshots, gesonderte Aktion,
zweifache Bestätigung inklusive Bindung an Snapshot und Druckparameter,
dauerhafte Queue samt Worker sowie vorhandene Leerdatei-Regressionen. Kein
umfassender Testlauf. Ein simulierter Verlust der Veröffentlichungsbestätigung
nach erfolgreichem Link samt Namenskollision wurde mit dem echten Receipt-Pfad
geprüft: Replay verwendet dieselbe Datei, ohne eine Fremddatei zu ändern.
Das ist kein vollständiger Stromausfalltest und kein Klipper-/Pi-Hardwaretest.
Die fertig erzeugte Datei wird wie andere Ausgaben gemeldet, nicht ausgewählt.
