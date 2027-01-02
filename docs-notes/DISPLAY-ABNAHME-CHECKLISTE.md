# Display-Abnahme am Drucker – Checkliste

Zweck: Die Funktionen, die bisher nur per Code und Test geprüft sind, einmal am
echten 12864-Display durchgehen. Jede Zeile hat eine erwartete Anzeige. Weicht
etwas ab, genügt eine Notiz mit Nummer und dem tatsächlich gelesenen Text (Foto
ist hilfreich).

Die Anzeigetexte stammen aus dem Projektstand `7f9a4d0`. Die Menüpfade sind aus
`menus/lcd_menues.cfg` abgeleitet. Falls ein Eintrag nicht auffindbar ist, ist
das selbst ein Befund und wird notiert.

## 1. Set-Platten (Katalog)

| # | Schritt | Erwartete Anzeige |
|---|---------|-------------------|
| 1.1 | Hauptmenü > Tools > Bricks > Online > „Set-Platten (Katalog)“ | Liste der Sets, erste Zeile ist der Listenkopf |
| 1.2 | Ein Set antippen | Zeile zeigt „> NOCHMAL = Start“ |
| 1.3 | Dasselbe Set ein zweites Mal antippen (innerhalb 10 s) | Menü verlässt sich selbst |
| 1.4 | Sofort danach im Display lesen | Statuszeile „Set 10280-1 holen“ (Setnummer wechselt je nach Set) |
| 1.5 | Warten (Prüfung dauert mehrere Minuten) | Statuszeile „14 Platten bereit“ oder „14 Pl. Teile fehlen“ |
| 1.6 | Hauptmenü öffnen, solange die Arbeit läuft | Eintrag „Gen queue: …“ sichtbar, mit Zeilen wie „Laeuft Bricks 3/14“ |

## 2. Warteschlange mit Ursache

Wird sichtbar, wenn mindestens ein Auftrag wartet oder läuft.

| # | Situation | Erwartete Zeile |
|---|-----------|-----------------|
| 2.1 | Ein Auftrag läuft, Platten werden gebaut | „Laeuft <Name> <Stand>“, z. B. „Laeuft Bricks 3/14“ |
| 2.2 | Ein zweiter Auftrag wartet dahinter | „<Name>: Job laeuft“ |
| 2.3 | Der Drucker druckt gerade | Vorderster Eintrag „<Name>: Drucker“ |
| 2.4 | Wenig Arbeitsspeicher | Vorderster Eintrag „<Name>: RAM <frei>/<nötig>“ |
| 2.5 | Weitere Aufträge | „2. <Name> wartet“ usw. |

## 3. Giftbox

| # | Schritt | Erwartete Anzeige |
|---|---------|-------------------|
| 3.1 | Hauptmenü > Tools > Gift packages > Build blank | „> AGAIN = start“ |
| 3.2 | Erneut drücken | Menü verlässt sich, Statuszeile erscheint |

## 4. Zeitnahme (Uhren-Sets)

| # | Schritt | Erwartete Anzeige |
|---|---------|-------------------|
| 4.1 | Katalog Bricks > Online > „Zeitnahme (Uhren-Sets)“ | Liste mit Uhren-Sets; vor „Quelle laden“ eventuell leer |
| 4.2 | Bestätigen, ob es sich um Uhren/Armbanduhren handelt | Nutzerentscheidung, siehe Übersicht Abschnitt A.3 |

## 5. Botanicals

| # | Schritt | Erwartete Anzeige |
|---|---------|-------------------|
| 5.1 | Bricks > Online > „Botanicals-Sets“ | Auswahl ohne Zusatzschritt |
| 5.2 | Ein Set wählen und starten | Kein zusätzlicher Auswahlschritt, direkter Start |

## 6. Allgemein

| # | Prüfung | Erwartung |
|---|---------|-----------|
| 6.1 | Jede Anzeige lesbar | Keine abgeschnittenen Wörter (Texte sind auf höchstens 20 Zeichen begrenzt) |
| 6.2 | Menü-Austritt | Nach dem zweiten Druck kehrt der Drucker nicht in ein Untermenü zurück |

## Rückmeldung

Pro Zeile: „OK“ oder „Abweichung“ mit Nummer und tatsächlich gelesenem Text.
Bei Abweichungen bitte auch das Datum und, falls möglich, den Zustand des Druckers
(Drucken läuft, Leerlauf).
