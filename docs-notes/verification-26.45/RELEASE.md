# Sicherungs- und Prüfstand 26.45

Teilabschluss S45-01..03/05, kein Gesamtabschluss. Details und fortbestehende
Implementierungsaufträge: ../ACHSEN-UND-QUELLEN-26.45.md.

- Echte XYZ-Konfigurationssektionen statt M92/steps_per_mm; ausschließlich
  Soll-/Ist-Diagnose, keine XYZ-Messdruckkorrektur.
- LCD-Eingabe ohne Achsbewegung und ohne verzögertes SAVE_CONFIG;
  separates Ergebnis/konfigurierte RD, eigenständiger Web/Jinja-Paritätsbeleg.
- Erweiterter Quellenindex /2: 403 öffentliche Quellendateien im Suchumfang,
  2227 überlappende Quelleneinheiten, keine Anzahl eindeutiger Aufgaben.
  Ursprüngliche 81/A38/C39/MASTER-Aufträge bleiben einzeln maßgeblich.
- 9 neue Testmethoden erfolgreich, einschließlich Fehler-/Zustandsmatrizen,
  echter Makrorenders, Negativmutation, Privacy/Nested/Deduplizierung und Node.
- Vollständige Makrosimulation: 2078/2078 erfolgreich (macro-final.txt).
- 11 gezielte Programme und komplette Review erfolgreich (test-results.json).
- Alle 28 PDF-Builder erfolgreich; alle 28 Ausgaben mit aktuellem Stempel,
  MANUAL/KALIBRIERUNG zusätzlich auf tatsächlichen Achsendiagnose-/FLOW-Inhalt
  geprüft (pdf-inspection.json). Nicht nur Versionsnummern ausgetauscht.
- Beide Engines bytegleich; gegen HEAD nur Release-Stempel verändert.
  Alle 23 vorherigen Goldens vor dem Stempelwechsel bytegleich bestanden,
  ausschließlich Stempel-Re-Freeze. Motor-/Heiz-/FLOW-Lifecycle nicht verändert.
- Alle 44 älteren ZIPs und 11 WAVs bytegleich zu HEAD erhalten (Hashreceipts).
- Initiale Fehler und unterbrochene Vorprüfungen ausdrücklich erhalten,
  nicht als Freigabe gewertet. Falschsektionen- und Web-Paritätsorakel bleiben.

Der erste R197-Lauf meldete drei Fehler: neues Statusobjekt fehlte in der
Live-Fixture und die alte Polling-Grenze erlaubte maximal 24 statt nun 25
Objekte. Fixture um dieselben vier deklarierten Skalare ergänzt; Grenze gezielt
auf 25 angepasst, zusätzlich exakte Übereinstimmung mit den Menüreferenzen
gefordert. Keine Umgehung/Entfernung der Vollabdeckungs- oder Rohlabeltests.
Fehlerlauf erhalten, erneute Gesamtprüfung separat.

Generatorgesamtprüfung erneut erfolgreich: 481/481, 0 FAIL (r197-final.txt).
Paket-CRC/Bytevergleich vor Commit, GitHub-CI vor Merge separat abschließen;
zugehöriger PR enthält den finalen externen Freigabestatus.
Keine Hardware-, Mechanik-, Haftsitz- oder Original-Kit-Abnahme behauptet.
