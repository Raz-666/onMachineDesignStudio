# Bricks-Arbeitsstand 26.55 – keine neue Komplettsatzfreigabe

Dieser Stand ist Entwicklungsarbeit auf dem Arbeitszweig. Keine neue
Produktversion, kein installierbares Update und keine Hardwarefreigabe.
26.54 bleibt der letzte freigegebene Paketstand. Kein Gesamtabschluss behauptet.

## Tatsächlich behoben

- LDraw-Auflösung sucht erst in der offiziellen Bibliothek, danach beim
  Parts Tracker (unofficial), immer dieselbe eindeutige Teilekennung, keine
  ähnliche Ersatzgeometrie. Tatsächlicher URL, Tier und Hash je Dependency;
  `unofficial_dependencies` benennt diese Quellen ausdrücklich. Unofficial
  ist keine Zertifizierung: dieselben Geometrie-/Druckprüfungen bleiben nötig.
- TEXMAP eines Unofficial-Originals lädt auch dessen Unofficial-Bild und nicht
  ein zufällig gleich benanntes offizielles PNG. Dieselbe enge Host-/Pfadprüfung.
- Bei Kappenprüfungen wurden Schnitte 0,000001 mm neben einem Ereignis mit
  einem 0,0001-mm-Join bearbeitet. Das konnte echte, sehr schmale Rundungs-
  kontakte kollabieren lassen. Getrennte feinere Join-Toleranz nur für diese
  Diagnose; die normale Druckkontur bleibt bei 0,0001 mm. Änderungen am Ereignis
  dürfen innerhalb dieser bestehenden Toleranz um die tatsächliche Quell-
  Ebenenspur liegen; die Spur wird nicht zu einer gefüllten Kappe umgedeutet.
  Fehlende echte Kappen bleiben gesperrt. Vier statt zwei Ereignis-Durchläufe
  im Arbeitsbudget berücksichtigt.
- Auch der schnelle einfache Schnittpfad prüft jetzt Außen-/Lochorientierung;
  ein vollständig umgedrehter Festkörper darf nicht nur im komplexeren Pfad
  auffallen. Der synthetische Prismatesthelfer wurde entsprechend berichtigt:
  GEOS-Boolean-Polygone brauchen vor der Testkörperextrusion CCW-Außenringe.
  Keine Änderung von Originaldaten und kein Abschwächen der Negativtests.
- MODEL-Stützen können einen nicht ebenen Anfang mit einer getrennten
  Bettgründung tragen: Quelle starr um drei reale Schichten anheben, zwei
  tatsächlich extrudierte Stützschichten und lokal eine Luftschicht unter dem
  ersten Quellmaterial. Weitere seitliche Stützsäulen dürfen in derselben
  Höhenebene weiterlaufen, aber nicht in der freizuhaltenden Schnittstelle.
  Kein Abschneiden/Abplatten der Quelle. Kontakt, Stützbahnen, Seitenzugang,
  Luftabstand, Brim, Mengen und reale Z-Grenze einschließlich Anhebung geprüft.
  OFF/BED werden dadurch nicht still zu diesem Profil umgedeutet.
- Nominaler Bead-Fußabdruck benutzt gerundete statt unbegrenzter scharfer
  Miter-Ecken. Dies beseitigt erfundene Spitzen bei eng gekrümmten Stützbahnen;
  die realen Abstandsnachweise werden unverändert weiter verlangt.

## Belegte Originalausgabe

**32062 × 56 schwarz und 4519 × 4 hellgrau**, genau diese beiden Positionen
mit ihren realen Mengen/Farben aus dem Narzissen-Inventarsnapshot 40646-1,
als echter G-Code erzeugt. Unabhängig rückgelesen: 60 Quellobjekte,
66908 Quellsegmente, 33948 Stützsegmente; keine geprüften Quell-Mittelpunkte
außerhalb der starr transformierten Originalschnittfläche bei 0,002 mm
Ausgabetoleranz. **Das ist kein vollständiges Set.** Keine Druckdateien als
vermeintlich vollständige Narzissen veröffentlicht. Nachweis unter
`verification-26.55-work/original-axes-proof.json`.

Die drei vollständigen Listen erneut geprüft: 40646-1 16 Positionen/216 Teile
(noch 10 Positionen gesperrt), 40461-1 19/111 (17 gesperrt), 40460-1 21/120
(18 gesperrt). Alle Positionen geprüft, atomar keine Teilsatzveröffentlichung.
Weitere Geometrie-/Stütz-/Detailfälle sind noch nicht implementiert/abgenommen.

## Konkrete Quellen- und Nahtfrage

1941 ist tatsächlich in LDraw vorhanden, jedoch nicht im bisher verwendeten
Official-Pack. Gefunden als Parts-Tracker-Original mit zwei Unofficial-
Subdateien, öffentlich gespiegelt unter
`https://github.com/shangaslammi/ldraw-parts/blob/6f7e653882f19734f988c77032491021ed7a4e9a/parts/1941.dat`.
Der Spiegel dokumentiert eine zusätzliche HISTORY-Zeile; daher keine Behauptung
bytegleicher kanonischer Tracker-Dateien. Gitblob- und SHA256-Nachweis der
verwendeten Spiegeldateien unter `verification-26.55-work/`. Die Geometrie
wird nun geladen, scheitert aber noch an offenen/inkonsistenten Schnitten.

Bei weiteren Originalen sind konkrete gegenüberliegende Nahtenden nicht
identisch, etwa 0,00073 mm bei 2586, 0,00176 mm bei 3941 und 0,00879 mm bei
59443 an den untersuchten Schnitten. Diese Befunde rechtfertigen nicht, beliebige
Löcher zu schließen oder die Freigabeprüfung auszuschalten. Für einen allgemeinen
Nahtalgorithmus muss geklärt werden, ob eindeutige numerische Nähte innerhalb
einer ausdrücklich dokumentierten Grenze geschlossen werden dürfen oder die
Quelle streng unverändert bleiben muss. Bisher keine solche Nahtreparatur
integriert. Auch danach bleiben reale Detail-/Stützfälle zu lösen.

## Prüfungen dieses Arbeitsstands

Zwölf neue Tests erfolgreich, zusätzlich mit Shapely 1.8.5.post1. Zehn relevante
Suiten (.40, .47 bis .55) insgesamt erfolgreich; genaue Returncodes und Logs
unter `verification-26.55-work/`. Kein vollständiger Release-/Hardwaretest.
API-Zugangsdaten sind weder Bestandteil der Quellen noch der Nachweise.
