# Bricks 26.62 – Stützanker abgesichert, kein weiteres Original freigegeben

**Entwicklungsstand, kein installierbares Update. Produktversion bleibt 26.54.**
Der Auftrag ist weiterhin nicht fertig. Diese Runde hat trotz zusätzlicher
Originaldiagnosen **keine weitere Originalposition** freigegeben und kein
vollständiges Set erzeugt. Die bereits in 26.61 erreichten zehn Exemplare sind
nur erneut rückgeprüft, nicht nochmals als Fortschritt gezählt.

## Übernommene Implementierung

Auch erzeugte Modellstützen dürfen ihre bereits gedruckten Stützwände als
reale Anker für die nachfolgende Stützfüllung nutzen. Dafür müssen zuerst die
Wände unabhängig auf vorherigen Stützbeads bzw. der zulässigen realen
Modellbasis bestehen. Die spätere Füllung trägt niemals die frühere Wand.
Gleichschichtanker erhalten keinen Höhen-/45°-Puffer. Der Emitter bleibt
unverändert: Stützwände vor Stützfüllung.

Nur bei drei bekannten Anker-/Brückenfehlern erfolgt eine gezielte Wiederholung.
Falls notwendig nutzt sie die bereits begrenzte Winkel-/Endverlängerungssuche
innerhalb derselben freigegebenen Stützmaske. Tatsächliche Bahnen werden erneut
auf Tragfähigkeit, Fläche und Quellabstand geprüft; Änderungen und verwendete
Wandanker werden im Manifest protokolliert. Jede durch Quellfüllungsänderungen
betroffene reale Modellbasis wird abschließend neu belegt. Luftschichten,
Entnahmeweg, Mengen, Farben, Bauraum, Arbeitsbudgets und Originaldaten bleiben
unverändert.

Code und 14 neue Tests sind committed und gepusht unter **`bf52b89`**.

## Tatsächliche Ergebnisse

- **279 Tests / 17 Suiten bestanden**, einschließlich der 14 neuen Tests.
- Suiten 53/58/59/60/61/62 zusätzlich unter **Shapely 1.8.5.post1** bestanden.
- 1941 hellgrau × 8 und 4733 lime × 2 nochmals wirklich als G-Code erzeugt:
  **47.568 Quellsegmente / 39.270 Stützsegmente**, zehn tatsächliche Objekte.
  Kein geprüfter Quellsegment-Mittelpunkt außerhalb der 0,002-mm-Toleranz zum
  rohen, starr transformierten Originalschnitt. Identische Quellen, Mengen und
  Segmentzahlen gegenüber 26.61. Das ist nur Regressionsevidenz, keine neue
  Zulassung, keine lückenlose Volumenprüfung oder physische Abnahme.
- Alle **56 Originalpositionen / 447 Exemplare** erneut angefordert:

| Set | Positionen / Exemplare | Gesperrt 26.61 → 26.62 | Ergebnis |
|---|---:|---:|---|
| 40646-1 Narzissen | 16 / 216 | 7 → 7 | BLOCKED |
| 40461-1 Tulpen | 19 / 111 | 12 → 12 | BLOCKED |
| 40460-1 Rosen | 21 / 120 | 11 → 11 | BLOCKED |

Keine neu gesperrte Position, keine neue Freigabe. **256 Original-Dateihashes
unverändert**. Exakte IDs/Farben/Mengen aus dem bisherigen CSV-Snapshot, keine
behauptete aktuelle Live-API-Abnahme. Keine Teil-G-Codes als vollständige Sets
veröffentlicht. Keine Drucker-Verbindung, kein automatischer Druckstart.

Die neue Code-CI (Run 47058834395) war beim Belegabschluss noch `in_progress`;
die genannten Tests sind erfolgreiche lokale Läufe. Die ältere 26.61-Code-CI
47055464572 und die 26.61-Paket-CI 47056288097 sind inzwischen erfolgreich.

## Erfolglose Ansätze ausdrücklich zurückgenommen

Für 27262 wurden neben den sechs Standardlagen weitere 18 starre Schräglagen
geprüft: weiter gesperrt. Auch 3-mm-Stützrand, Füllung-vor-Wand und ein alternatives
Stützraster brachten keine Freigabe; diese Produktivexperimente wurden entfernt.
Kein größerer Rand, keine geänderte Reihenfolge und kein Raster-Trimmer in dieser
Änderung. Die bloße Verfügbarkeit einer alternativen Strategie ist kein Erfolg.

Zusätzliche kurze/lange Randkanten-Korrekturen wurden isoliert untersucht; auch
damit kein zulässiges neues Original. Diese unvollständigen Reparaturkandidaten
sind **nicht integriert**, die gepinnten DAT-Dateien unverändert. Bei 32123b und
42195 bleiben reale Loch-/Detailverluste beim Bahnversatz sichtbar. Dafür wurden
weder Originalflächen erfunden noch Schutzgrenzen gelockert.

## Verbleibende Arbeit und Wiederaufnahme

27262 braucht eine tatsächlich tragfähige, quellenabstands- und entnahmegeprüfte
Stützlösung; die neue geordnete Prüfung allein liefert sie nicht. Weitere Teile
scheitern an belegbaren Naht-/Schnittfällen, fehlender Quellflächenabdeckung oder
an erhaltener druckbarer Loch-/Kleindetailgeometrie. Konkrete Original- und
Lagenfehler stehen in den drei vollständigen `*-proof.json` unter
`verification-26.62-work/`. Keine pauschale Schuldzuweisung an die Quellen und
keine Freigabe allein durch Entfernen einer Ablehnungsprüfung.

Die getestete Produktivänderung ist von den erfolglosen Diagnoseskripten getrennt.
Prüfskripte, echte Exitcodes, Rohquellenbindung, Experimentergebnisse und Hinweise
zur Reproduktion stehen in `verification-26.62-work/README.md`; `SHA256.json`
bindet die Belegdateien. Entwicklungs-G-Codes bleiben ausschließlich im
ignorierten `releases/actual62/`.

`Bricks-26.62-ARBEITSSTAND.zip` ist nur ein kumulativer Quell-/Prüfcheckpoint seit
26.54, **kein Installer, kein fertiger Drucksatz**. Größe, Hash und Quellcommit
stehen in `BRICKS-ARBEITSSTAND-26.62-PAKET.json`. Keine Originalbibliothek,
Zugangsdaten, Caches oder Druckdateien im Paket.
