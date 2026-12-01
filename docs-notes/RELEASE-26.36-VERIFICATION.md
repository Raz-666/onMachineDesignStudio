# R2-2026-11-26.36 — aktive Dateinamen-Pilotmigration

Stand: 2026-11-30. **Zwischenstand, kein Gesamtabschluss des 81er-Registers.**

## Sicherer Ausgangspunkt

Arbeitsbaum sauber auf .35 `cb752511bd054fba7ff2a7715d40abfe7d85ef59`, keine
erneute Rücksetzung festgestellt. Der erfolgreich gemergte PR #41 lag auf Main
`98a2be38d6d47a3d0389ce044711b374ed467d83`; aktueller Arbeitsbranch ausschließlich
per Fast-forward dorthin synchronisiert. Keine Branchwechsel, kein Reset,
kein Force-Push, keine alten Archive oder Originaldaten entfernt.

## Register #20: zwei aktive Writer, nicht nur ein Vorschlag

**Direkte Range- und Texture-Exporte** verwenden ab jetzt:

- `Range-V03a-Grosser-Rahmen--L2-8--TX.gcode`
- `Texture-V04a-Grosser-Rahmen--L2-8.gcode`

Werkzeug zuerst, keine Unterstriche, ursprüngliche Objektbezeichnung vollständig
statt der bisherigen 10-Zeichen-Range-Kürzung. Umlaute werden transliteriert,
zu lange Namen ausdrücklich abgewiesen, nicht kollisionsgefährlich gekürzt.
Doppelte Bindestriche trennen aktuelle Parameter von älteren Bearbeitungstags;
ein Objekt namens `Part-L2-5` wird nicht versehentlich zur alten Range-Historie.
Nur bekannte alte Suffixe (`TX`, `Lx-y`, `CUT-U/L`) werden interpretiert;
unbekannter Namenstext bleibt Teil des Objektnamens.

`r2_output_names.py` stellt Grammatik, Alt-/Neu-Erkennung, Versionszählung,
Historienzerlegung und Veröffentlichung gemeinsam bereit. Die beiden Writer
verwenden diese Implementierung tatsächlich, nicht nur als ungenutztes Modul.
Die sequentielle Dateinummer zählt bestehende generierte Gcode-Namen im selben Ordner
(einschließlich alter `Vnn_`, `00_Vnn_`, `00_Name_Vnn` und Varianten).
Verzeichnis-Lesefehler werden für die neuen Writer nicht als Version 1 geraten.

`a` bezeichnet die erste Variante derselben Nummer/desselben Namens. Bei
Kollision folgen `b` bis `z`, dann `aa`, `ab` usw. Die Suche verweigert nach
10.000 belegten Varianten ausdrücklich, statt irgendeine vorhandene Datei zu
überschreiben. Alte Dateien, Verzeichnisse und auch tote Symlinks sperren ihren
jeweiligen Namensplatz. Die Erkennung bestehender `V05b_...`-Dateien wurde
zugleich um den bisher nicht erfassten Variantenbuchstaben ergänzt.

### Tatsächlich atomarer Kollisionsschutz für diese beiden Writer

Bisherige Auswahlhelfer prüften nur `exists()` und schrieben später mit `w`;
das allein reserviert keinen Namen gegen einen zweiten Prozess. Die beiden
migrierten Writer bauen nun in einer eigenen verborgenen `.r2tmp`-Datei,
niemals in einer auswählbaren halbfertigen `.gcode`. Nach vollständigem Schreiben
wird der Inhalt synchronisiert und per **atomarem Hardlink ohne Replace**
veröffentlicht. Existiert der Zielname inzwischen, wird die nächste Variante
versucht. Andere Dateisystemfehler werden nicht mit Überschreiben umgangen.

- Bei normalen Python-Exceptions wird die private Datei entfernt. Bei SIGKILL
  oder Stromausfall kann eine verborgene Tempdatei zurückbleiben, aber keine
  auswählbare halbe Druckdatei. Keine automatische Löschung fremder Dateien.
- Range schließt auch die Metadaten vor Veröffentlichung ab; Fehler blockieren
  die Veröffentlichung. Bestehende Metadaten-Idempotenz bleibt geprüft.
- Texture veröffentlicht den fertigen ausführbaren Body; sein bisheriger
  Metadaten-/Ready-Gate des Watchers bleibt danach zuständig.
- Speicher ohne Hardlink-Unterstützung wird ausdrücklich abgewiesen. Kein
  unsicherer Copy-/Replace-Fallback. Das ist keine Zertifizierung aller USB-/
  Netzdateisysteme und keine umfassende Stromausfallgarantie.
- Quell- und Altdateien werden nie umbenannt, umgeschrieben oder gelöscht.

**Bewusst noch offen (#20 bleibt V/O):** Labels, Rahmen, Bricks/Kits, andere
Generatoren, Cake, PIC/Previews und Toolchain-Endnamen verwenden weiter ihr
bisheriges Schema. Die Toolchain kann die neuen temporären Tool-Ausgaben
konsumieren, ihre eigenen geplanten Endnamen sind aber noch nicht migriert.
Die atomare Garantie betrifft komplette **Zielpfade**. Eine globale atomare
Reservierung von Versions-/Variantenplätzen zwischen gleichzeitig gestarteten
**verschieden benannten** Projekten ist nicht implementiert (deren Namen
kollidieren nicht); dies bleibt Teil des weiteren Naming-Abgleichs.
Der alte `_dedupe_gen_fname` bleibt für diese Writer erhalten; sein Kommentar
behauptet nicht mehr fälschlich eine atomare Reservierung. Keine automatische
Umbenennung gespeicherter Nutzerdateien/Selektionen/Presets.

## Weitere konkrete Korrekturen: #73 und Testhygiene

- MANUAL.md-Versionskopf hing noch auf .31: aktualisiert. Der ZIP-Builder
  aktualisiert künftig die primären MANUAL-/Inventar-Versionsköpfe automatisch,
  lässt historische Versionen im Text dagegen unverändert. Eigener Test mit
  isoliertem Mini-Repository, keine echten Paketdateien im Test überschrieben.
- Die aktuelle Schlusssektion der MANUAL-PDF behauptete noch fälschlich,
  Botanicals habe überhaupt keine Meshes. Sie trennt jetzt die vorhandenen
  nativen R2-Modelle/Platten von weiterhin fehlenden Original-Clip-/Gelenkteilen,
  verlangt Re-Slicing/Supports/Fit-/Standtest und beschreibt die Naming-Pilotgrenze.
- 226 Texturpresets und 113 Muster jetzt auch in der aktuellen MANUAL-PDF-
  Sektion ausdrücklich genannt. Range-Handbuch erhält das neue Namensschema.
- `gcode_meta._src_thumb_lines` schließt seine Quelldatei zuverlässig. Auch die
  getesteten Version-Bump-Dateizugriffe nutzen schließende Path-/With-Operationen.
- Neue Namens-/Parallel-/Fehlersuite in CI; bestehende Namenserwartungen wurden
  gezielt angepasst, nicht die Geometrie-/Sicherheitsprüfungen gelockert.

## Nachweise und Grenzen

`test_release36_names.py`: 13 gezielte Tests, darunter 32 gleich geplante
Ausgaben auf acht parallelen Threads, Alt-/Neuverzeichnisse, Varianten bis aa,
Sonderzeichen/Trennzeichen, vorhandene Dateien/Verzeichnisse/tote Symlinks,
I/O-Verweigerung, abgebrochener Texture-Write, Range-Metadatenfehler und echte
Texture→Range-Kette mit unverändertem Quellhash.

Golden-Rebase ist für die 23 Fixtures nur der Versionsstempel: mit ausschließlich
auf .35 zurückgesetztem `POSTPROC_RELEASE` sind sämtliche Inhalte und Summaries
bytegleich zur alten Referenz. Die neuen Ausgabepfade unterscheiden sich bewusst;
Bewegungen/Extrusion/Metadateninhalt nicht. Beleg in
`verification-26.36/golden-stamp-proof.txt`.

Erster serieller Durchlauf: 46 Prüfprogramme, dabei zwei noch rote Suiten.
Makrorender hatte 2075/2078: zwei veraltete Naming-Erwartungen und eine
Namensfixture mit M82/konstantem E1 (ab Lage 2 tatsächlich keine Extrusion).
Letztere nutzt jetzt korrekt M83. Die neue Metadaten-Verweigerung für leere
Ausgaben bleibt aktiv. R91-Simulation enthielt zusätzlich ihren alten Vnn_-
Parser und TX-Suffixerwartungen; auf das neue Format umgestellt, Bewegungs-/
Extrusions-/Performanceasserts unverändert. Keine dieser Fehler verschwiegen.

Finaler Nachlauf der betroffenen Suiten am vollständigen Quellstand vor
Paketfreigabe; erste Fehlversuche bleiben als `initial_attempt` im Ergebnis-JSON.
Detaillierte tatsächliche Resultate unter `verification-26.36/`.

**Finaler lokaler Abschluss:** 46/46 Prüfprogramme grün, nach vollständigem
Nachlauf der zuvor roten Suiten; keine Hardware-Endfreigabe.

- Makrorender **2078/2078**; Naming-/Publikationssuite **13/13**.
- R91-Simulation vollständig grün, einschließlich 120 Ausgaben über V99,
  Verkettung, Extrusions-/Bewegungserhalt und Performancefällen.
- Megatest **224 Läufe / 237 Dateien / 0 Fehler**; Audit **82 Dateien / 0 Fehler**.
- R197 **481/481**, Golden **23/23**, .34-Integration **13/13**,
  .35-Geometrie **10/10**, Audio **6/6**, Release-Regressionssuiten **5/5 + 11/11**.
- Öffnungen/Familien **6/6 + 12/12**, Texture/Scale **16/16**, Konfiguration,
  Web-/LCD-Parität und strikte r165/r265-Dokumentationsprüfungen grün.
- **28/28 PDF-Builder**, alle Handbücher mit .36 auf Seite 1; MANUAL-PDF-Inhalt
  zusätzlich auf native Botanicals, 226/113, Pilotgrenze und korrekten
  TEXTURING.pdf-Verweis geprüft (`manual-content.json`).
- Golden-Beweis am finalen Quellstand erneut bestätigt, Quellhashes gespeichert.
  Betroffene Nachläufe ebenfalls seriell; erste Fehlversuche bleiben lesbar.
Nicht aus diesen Checks einen Gesamtabschluss aller historischen Tests oder der
verbleibenden O-Aufgaben ableiten. Botanicals-Originalgeometrie/Finnenstützen,
übrige Naming-Writer und physische Druck-/Passungs-/Pi-Abnahme bleiben offen.

## Auslieferung

Neue ZIP `klipper-e3-r2d2-UPDATE-R2-2026-11-26.36.zip`; alle bisherigen 35
nummerierten ZIPs unverändert erhalten. Nur getrackter/gestagter Produktstand,
keine verschachtelten ZIPs. Paketinhalt/Bytes/Versionsstempel werden vor
Veröffentlichung geprüft; der nachträgliche Selbsthash-Prüfbeleg liegt bewusst
außerhalb der ZIP als `verification-26.36-package.json` im Repository.

Commit/Push ausschließlich auf dem festen Arbeitsbranch, danach expliziter
PR-Merge nach erfolgreichen Checks. Tatsächliche Commit-/PR-/Merge-IDs und
feste Downloadlinks im Chatabschluss, nicht selbstreferenziell im Archiv.
