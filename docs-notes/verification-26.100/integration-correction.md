# Initialer .100-Integrationslauf und Korrektur

Quelle ad1f9cb: erster Quell-CI-Lauf47624133656/Versuch1 failure;
Metadaten/Annotationen gesichert. API-Logdownload leitet an hier nicht
erreichbare Results-Hosts weiter; kein genauer Remote-Trace behauptet.
Lokaler kompletter Workflowblock2 reproduziert 5 FAIL/1 ERROR in17 alten
Override-/Flow-Tests (vollstaendiger Fehlerlog first-workflow-02-failure.txt.xz).
Der alte Test rendert nur FLOW_CAL und erwartet dort direkte SAVE-Kommandos;
seit .100 delegiert die echte Makrokette an _FLOW_CAL_CONTEXT. Ein zweiter
Remoteversuch wurde nach dieser lokalen Diagnose abgebrochen, nicht als
Erfolg gezaehlt. Vorlaeufige ZIPs aus ad1f9cb bleiben im ignorierten lokalen
Arbeitsbereich gesichert; sie wurden weder committet noch ausgeliefert.

Korrektur: alte Target-Prioritaets-/Mutationsorakel pruefen den tatsaechlichen
Helper mit explizitem gueltigem Kontext. Die Parser-Gegenprobe durchlaeuft
nun oeffentlichen Rechner/Helper/RAM-Zeugen/Setter im echten gepinnten
Dispatch statt manueller Extraktion direkter Kommandos. Ungueltige Messung
wird nicht bloss am Wrapper als trivial savefrei gezaehlt. Beide bestehenden
Makro-Renderchecks pruefen explizit reale SAVE-Ergebnisse87/80 im Helper.
Keine Produkt-/Geometrie-/Guardlockerung, keine Tests geloescht; 17 alte
Override-/Flow-Tests zusaetzlich in beiden Abhaengigkeitsumgebungen.
KALIBRIERUNG-PDF erklaert BASE und parameterloses FLOW_CAL_APPLY statt altem ON.
Neue vollstaendige Qualifikation/Voll-ZIPs auf eigenem korrigiertem Quellcommit.

Zweiter kompletter lokaler Lauf auf4311f49: Block2 inklusive17 alten Tests
PASS; Block6 meldet2083/2085, beide Fehler sind der statische repositoryweite
Klipper-Konventionscheck gegen doppelte geschweifte Klammern. Die neue
RAM-Invalidierung verwendete VALUE="{{}}" (im Dispatch als leeres Dict
ausgewertet); ersetzt durch das konforme VALUE="{ {} }" mit gleichem
ausgewertetem Wert. Keine Checkerlockerung, alle2085 bleiben aktiv.
Vollstaendiger Fehlermakrolog verlustfrei als first-workflow-06-failure.txt.delta.xz
gegen die hashfixierte .87-Workflow06-Basis; Containerstruktur entspricht
restore-log.py (abweichender Deskriptorname). Keine Logzeilen entfernt.
