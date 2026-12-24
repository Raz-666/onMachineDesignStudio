# Quellenintegrität: Abgleich mit Git-Historie und Archiven

Arbeitsstand: nach Merge von PR #67 (`6ed7d4c31c69b487a8292da799a44f5de2d6ddfa`).
Dies ist ein Herkunfts- und Integritätsabgleich, keine Aussage zur Richtigkeit,
Gültigkeit oder aktuellen Anwendbarkeit historischer Anforderungen. Alte Dateien
nicht auf das Produkt oder einen Drucker zurückspielen. Die Konfigurationsdatei
kann sensible Maschineninformationen enthalten; ihren Inhalt nicht öffentlich
wiederholen und nicht als aktuelle Konfiguration verwenden.

## Ergebnis

Die Datei `analyse/uebergabe-quellen/SHA256SUMS` listet 17 historische Einträge.
An ihren dort angegebenen Pfaden sind aktuell fünf Prüfsummen korrekt, vier
abweichend und acht Dateien nicht vorhanden. Das historische Manifest wurde
**nicht** geändert und die aktuellen Fassungen wurden **nicht** überschrieben.

Für alle vier abweichenden Einträge sind bytegleiche historische Fassungen im
Commit `ca996b4d92ca54b6a2e7588b50e7299d8c56d899` unter denselben relativen
Pfaden wie im Manifest vorhanden; ihre SHA-256-Werte stimmen exakt mit dem
Manifest überein. Der Commit liegt in der Abstammung dieses Arbeitsstandes:

| Eintrag | Manifest-SHA-256 | SHA-256 der aktuellen Datei |
|---|---|---|
| `R2_Vollstaendiges_Startbriefing_Coding-KI_finalizedByGemini.txt` | `766a0bc274799c3d3891936ca2ed347acabc300d091ee80ea26e0486c704947a` | `fea924e244787953933874db000a235ad27d18010c7e5b121158a176e075dc07` |
| `R2-D2 – Gesamtbriefing für die Coding-GPT.md` | `926438ebe1d5cd67faca0840f4162b06ae7ea10a45855c7371c01f6967224d9c` | `87cfb57237da46a1645dc457be8400bf3258e5911cf82e2f46060955ac4f58e0` |
| `Potential performance& compatibility issues.md` | `9eeb66fd892506768bfaec2ca8b9116b05f9421bd0385294637fdcf21fe9a831` | `330bba23e72694dfe30a4570a8de9e3e51c53fd1c2ce77f0e90fc6ccac2d0765` |
| `my_printer.cfg.txt` | `f3b6e3d22610bf9677533e063ad9671f6f9c7e1177d76d58593547e59499bb50` | `3d479013ebb28064c25837ba4a672d6ca9510f60a1ff8fd1a167b0f1237921d3` |

Die hier untersuchten Pfadgeschichten zeigen den Übergang in Commit
`442e17db62405514be6110765c8ed822368cde2a` (Commit-Titel: LED-Entfernung).
Bei den drei Text-/Markdown-Dateien betreffen die sichtbaren Änderungen unter
anderem LED- und NeoPixel-Aussagen. Ein bloßer Git-Commit-Titel beweist weder
Nutzerabsicht noch sachliche Korrektheit jeder Änderung. Auch historische
Konfiguration und Textquellen sind keine Freigabe, alte Funktionen oder
Recovery-Mechanismen wieder einzubauen.

Von den acht am manifestierten Pfad fehlenden Einträgen ist ein weiterer
bytegleich in der Git-Historie gefunden: `UEBERGABE.md`, SHA-256
`1cee0674d8571c65dfbdd6db21954a30ac1a05640b4e07b4b1b23bca2d852f64`,
unter `docs-notes/UEBERGABE.md` im Commit
`75cc77e6afd31c12a0459242c2c9cd4eede3feaa`. Auch dieser Commit ist Vorfahr des
untersuchten Arbeitsstands. Die übrigen sieben fehlenden Einträge konnten mit
dem unten beschriebenen begrenzten Verfahren nicht bytegleich gefunden werden;
das ist kein Beweis, dass sie nirgendwo existieren.

## Reproduzierbarkeit und Grenzen

- Aktuellen Bestand prüfen: `cd analyse/uebergabe-quellen && sha256sum -c SHA256SUMS`.
  Die acht fehlenden Pfade werden weiterhin als fehlend gemeldet, auch wenn eine
  bytegleiche historische Fassung anderswo existiert.
- Beispiel für eine historische Fassung ohne Dateiänderung:
  `git show ca996b4d92ca54b6a2e7588b50e7299d8c56d899:analyse/uebergabe-quellen/R2_Vollstaendiges_Startbriefing_Coding-KI_finalizedByGemini.txt | sha256sum`.
  Die Übergabe analog mit `git show 75cc77e6afd31c12a0459242c2c9cd4eede3feaa:docs-notes/UEBERGABE.md | sha256sum` prüfen.
  Ein flacher Clone braucht unter Umständen zuerst die entsprechende Historie.
- Für die acht fehlenden Dateinamen wurden die lokal verfügbaren Git-Refs nach
  gleichnamigen historischen Objekten durchsucht; für die Übergabe wurden alle
  gefundenen gleichnamigen Blobfassungen verglichen. Zusätzlich wurden die
  Inhaltsverzeichnisse von 179 Git-geführten ZIPs gelesen und 106 gleichnamige
  ZIP-Mitglieder bis 32 MiB auf den Manifesthash geprüft. Keines dieser Mitglieder
  war bytegleich. Ferner wurden die zu diesem Zeitpunkt im temporären Upload-
  Verzeichnis vorhandenen regulären Dateien auf exakte Hashgleichheit geprüft.
  Keine Archive wurden entpackt oder verändert.
- Ergänzend wurden 6.620 eindeutige benannte `.txt`-, `.md`-, `.pdf`- und
  `.png`-Blobs der lokal verfügbaren Git-Refs (bis 16 MiB je Blob, zusammen
  1.417.173.005 dekomprimierte Bytes) unabhängig vom Dateinamen auf die sieben
  übrigen Manifesthashes geprüft. Kein Treffer. Andere Dateiendungen und nicht
  lokal verfügbare Refs sind nicht abgedeckt.
- Die Suche deckt weder umbenannte Dateien in Archiven, andere Git-Refs und
  lokale Arbeitskopien/Stashes noch verschachtelte Archive oder externe
  Sicherungen ab. Die oben gezählte Archivsuche betrifft einen festen Git-Stand,
  nicht künftige oder ignorierte Dateien. Hashgleichheit belegt Byteidentität zum
  Manifest, nicht Urheberschaft oder Authentizität des Manifests.

Die ausstehende Arbeit ist, die sieben nicht gefundenen Quellen bei Bedarf in
weiteren verfügbaren Sicherungen zu suchen und die inhaltlichen Unterschiede der
historischen und aktuellen Briefings gegen spätere Nutzerentscheidungen und den
aktuellen Code zu bewerten. Keine historische Änderung automatisch rückgängig
machen und keine fehlenden Dateien aus ähnlich benannten Inhalten erfinden.
