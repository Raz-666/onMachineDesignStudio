# .104 – Profil-Save/Delete/Restore waehrend SD schreibfrei sperren

Vertrag: ../PROFILE-WRITERS-26.104.md. Zusaetzlich neue Nutzerfreigabe und
Empfehlung feiner 0,2-mm-Teiledruck: ../PARTS-NOZZLE-BLOCKS-26.104.md.
15 Writer-Einstiege; keine globale Profilvalidierung oder M01-Vollabnahme.
prepare: 23 alte Goldens/stamp-only, 28 PDFs/Quelltreue. dual: 603 Methoden
je Umgebung/68 vollstaendige Logs, jedes Byte verglichen. workflow: acht
CI-Bloecke, gehashte komplette .87-Deltas. watch-ci: exaktes Quell-HEAD.
package: zwei immutable-source Voll-ZIPs. review: zwei komplette Reviewarchive
unter unveraenderten Grenzen. finalize: Abschlussassertionen/SHA256SUMS.
Erst summary.json bestaetigt Erfolg. Historische .84/.85/.86-Gzipcontainer exakt
rekonstruierbar samt unveraenderten alten SHA-Ledgern. Alle alten ZIPs bleiben.

Zwei initiale Fixturefehler und deren komplette Logs bleiben erhalten:
Semikolonstrip vor Jinja, dann identischer staged/depot-Wert im Bypassbeweis.
Produktlogik nicht fuer diese Testkorrekturen geaendert.

Abschluss: 603 Methoden je Umgebung, 68 vollstaendige Logs; alle acht lokalen
Bloecke exit 0, exakte Quell-CI completed/success, 2085 Makros, 23 Goldens,
28 PDFs. Zahlen/Hashes: summary.json und SHA256SUMS. Kein Gesamtabschluss.
