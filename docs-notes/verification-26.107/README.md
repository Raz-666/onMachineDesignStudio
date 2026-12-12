## .107 – geprüfter Teilschritt, keine Gesamtfreigabe

- Eingefrorene Stücklisten:56/61 statt48/61. Acht echte Ergänzungen,
  darunter drei Bundles über belegte Kindsets; fünf bleiben unbekannt.
- Praktisches Druckarchiv:15 vollständige Jobs/136 G-Code-Dateien.
  Die elf .106-Jobs bleiben bytegleich. Neu40461-1(111 Teile/11 Platten),
  6557637-1(30/9),40460-1(120/18),11514-1 Cosmos Flowers(171/27).
- Gepinntes CC-BY-LDraw-Paket mit604 DATs, Autoren/Lizenzen und Dateihashes.
  Gegen alle56 Inventare593/601 verschiedene IDs auflösbar; acht Geometrie-
  lücken bleiben. Quelle auflösen ist keine Druck-/Montagefreigabe.
- Kleinere neue Farbplatten(max8), Geometriecache, sichere Job-Wiederaufnahme,
  privater exakter Rohslice-Cache. Vollständigkeit/Mengen weiterhin vor Publikation.
-57 gezielte Tests bestanden(11 neue Fortsetzungs-/Quell-/Bundleverträge,
  16 Praxis-/UI-Verträge,30 Katalogtests), Konfigurationsparser fehlerfrei,
  sechs Aufgabenverträge,23 Goldenfälle nach belegter reiner Stempeländerung.
- Alle28 PDF-Handbücher neu gebaut; .107-Stempel aus Text zurückgelesen.
  BRICKS/MANUAL enthalten den neuen Abschnitt.
- CI48997194097 auf .106 ist fehlgeschlagen im Host-Vertragsschritt.
  Logs hier durch Netzwerk-EOF nicht zugänglich, Annotationen ohne eindeutige
  Ursache. Zusätzliche Fehlerannotation für nächste CI, keine erfundene Behebung.
- Weitere Produktion im Hintergrund ist kein Bestandteil dieses eingefrorenen
  Lieferbelegs. Keine physische Passungs-/Montageprüfung; kein Autostart.

Benutzung/Quellen: [Praxis .107](../PRACTICAL-PRINTING-26.107.md).
actual-production.json bezeichnet nur ganze Jobs. actual-move-scan.json.xz
enthält den erneuten Bewegungsnachweis. print-archive.json nennt separaten
Druck-ZIP-Pfad, SHA, Größe und Byte-/CRC-Prüfung. Vollständiges Software-UPDATE
wird aus dem nachfolgenden Quellcommit gebaut und exakt gegen Git validiert;
keine Verschachtelung der alten ZIP-Sammlung, alte Archive bleiben unverändert.
