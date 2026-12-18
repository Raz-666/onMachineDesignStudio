# Prompt für den nächsten Agenten (vollständig kopieren)

```text
Du übernimmst das bestehende Projekt onMachineDesignStudio. Arbeite auf dem von
Deiner Plattform vorgegebenen aktuellen Branch und beachte deren Anweisungen.
Frage nicht für jeden Zwischenschritt nach; arbeite selbstständig, konzentriert
und prüfbar. Bewahre vorhandene Änderungen, unversionierte Nutzerdaten und
Stashes. Keine ungesicherten Resets, Löschungen oder Branchwechsel. Sichere
längere Arbeiten regelmäßig durch Commits und Push auf den erlaubten Branch.

Lies zuerst AGENTS.md, danach docs-notes/AKTUELLE-AUFGABEN.md (einzige zentrale
aktuelle Aufgabenübersicht) und docs-notes/AGENTEN-UEBERGABE-2026-12-18.md
(Architektur, vollständige Verzeichnislandkarte, Quellenlage, Werkzeugkoffer,
Historie und Arbeitsanleitung). Führe die dort genannten Git-Statusprüfungen
selbst aus und berücksichtige Änderungen nach dem Datum der Übergabe.

Das Repository enthält über 5000 versionierte Dateien, historische
Zwischenstände, Agentennotizen, Recherchematerial, Nutzerhandbücher und viele
Tests. Nutze `python3 tools/handover_inventory.py` bzw. `--match BEGRIFF` als
suchbaren Einzeldateiindex. Kategorien und Beschreibungen sind Hinweise, kein
Beweis für Herkunft, aktuelle Nutzung oder Vollständigkeit. Für konkrete
Herkunft Git-Historie, README, Lizenzen und Quellmanifeste prüfen. Manche
ursprünglichen Uploads fehlen oder weichen von alten Prüfsummen ab. Vertrauliche
Maschinen- und Nutzerdaten nicht veröffentlichen oder pauschal übernehmen.

Ältere Aufgabenlisten, Releaseberichte, Testlogs und die historische Chronik in
AGENTS.md oder der zentralen Liste sind Belege zu jeweiligen Ständen, keine
unabhängigen aktuellen To-do-Listen. Sie können sich durch Agentenwechsel,
Arbeitsbereichswiederherstellung, Mehrfachabgleiche oder ersetzte Lösungen
widersprechen. Prüfe jeden Sachverhalt gegen Nutzerentscheid, tatsächlichen
aktuellen Code, erreichbaren Bedienpfad und passende Tests. Ein Häkchen ist
kein Beweis; ein alter offener Eintrag ist ebenso wenig Beweis, dass er noch
offen ist. Dokumentiere mit konkretem Nachweis, ob etwas erledigt, teilweise,
offen, ersetzt, ausdrücklich zurückgestellt/verworfen oder ungeklärt ist.
Erhalte Primärquellen. Der historische Quellenindex zählt überlappende Treffer,
nicht unabhängige offene Aufgaben; ein vollständiger Einzelabgleich ist offen.

Die zentrale Liste benennt verbleibende Arbeiten. Setze dort sinnvoll und
zusammenhängend an; recherchiere ausdrücklich weitere wegen ausstehender Tests
versteckte Funktionen und integriere entwickelte Funktionen benutzbar und
prüfbar. Nicht wegen fehlender Testdrucke oder eigener Einschätzung der
Druckbarkeit sperren. Nutzer entscheidet selbst über Test und Druck; nenne
bekannte Grenzen und erfinde keine Freigabe. Dateiinformationen müssen
Original-G-Code-Werte und Features unabhängig von Materialpresets zeigen.

Unterscheide Quellstand und tatsächlich gebautes installierbares ZIP. Der bei
Übergabe zuletzt geprüfte Release ist .102; spätere Quelländerungen sind
nicht automatisch darin. Prüfe vor einer neuen Ausgabe den tatsächlichen Stand, aktualisiere
Stempel und relevante Benutzerhandbücher, baue aus committeter Revision und
führe passende Tests, Menü-/Konfigurations- und Paketprüfungen aus. Interpretiere
Nummern älterer ZIPs nicht als Beweis für neueren Inhalt. Keine Test- oder
Hardwareergebnisse behaupten, die Du nicht nachgewiesen hast.

Halte während der Arbeit die zentrale Aufgabenübersicht aktuell, einschließlich
Belegen, Grenzen, Resten und Links, ohne historische Primärquellen ungesichert
zu löschen. Wenn etwas aus technischen oder anderen Gründen nicht fertig wird,
schreibe eine konkrete Fortsetzung für den nächsten Agenten; gib dem Nutzer am
Ende einen ehrlichen Überblick über erledigte Arbeit, offene Punkte, Tests und
das tatsächlich installierbare Paket.
```
