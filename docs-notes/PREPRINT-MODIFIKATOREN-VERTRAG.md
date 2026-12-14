# Pre-Print-Modifikatoren – Vertrag (Nutzervorgabe 2026-12-12)

Grundregel (wörtlich sinngemäss): **Die Tools im Pre-Print-Menü sind
Modifikatoren für ALLE G-Code-Dateien.** Jede zum Drucken vorbereitbare
Datei – Fremd-G-Code, Generator-Ausgabe, Ausgabe eines anderen Tools –
kann beliebig oft modifiziert werden, manuell oder in beliebiger
Werkzeugkette, mit jeweils eigenen Einstellungen. **Keine Abweisungen,
keine Sperren** nach dem Muster „diesen Modifikator hast du auf dieser
Datei schon verwendet" oder „diese Datei stammt aus Tool X".

## Die zwei Funktionen des Pre-Print-Menüs

1. **Drucken:** den Druck mit (anderen) Einstellungen starten, kleinere
   Anpassungen vor dem Start.
2. **Editieren/Modifizieren:** eine Datei auswählen (wie zum Starten) und
   auf dieser Grundlage Modifikatoren/Tools anwenden – aus kreativen
   Gründen oder zur Fehlerbehebung/-analyse komplizierter Drucke.

## Werkzeugkette = Effektkette

- Ein Tool darf **beliebig oft** in derselben Kette stehen, mit
  unterschiedlichen Einstellungen/Presets an verschiedenen Positionen
  (z. B. Twist → [weiterer Modifikator] → ScaleXY → Scale erneut →
  Texturing → Range → Twist erneut).
- Jeder Schritt nimmt die **Ausgabe des Vorschritts** als Quelle
  (`run_chain`: Schritt 1 = gewählte Datei, Schritt n>1 = Ausgabe n-1).
  Im Hintergrund; für den Nutzer bleibt nur das Endprodukt.
- Manuelle Verkettung (Tool anwenden → Ausgabe wählen → nächstes Tool)
  funktioniert genauso und war schon immer der Normalfall.
- Ausdrücklich erwünscht: Wiederholung eines Modifikators auf seiner
  eigenen Ausgabe (z. B. Scale auf `Scale/…_S110-100.gcode`) – die
  Flow-Basis verschiebt sich dabei erneut, das ist Wirkung, kein Fehler.

## Umfang: alle Dateien, alle Modi

- Gilt für Dateien mit **beliebig viele Objekten** und in **jedem
  Abarbeitungsmodus** (auch By-Object/Sequenzdruck).
- Werkzeuge, die Objekte erkennen (Texturing je Objekt, OBJ-Export ohne
  Stützen), nutzen das; die übrigen arbeiten bewusst dateiweit auf
  allen Moves.

## Audit 2026-12-12 – was geändert wurde

- **ScaleXY-Wiederholungssperre (AGAIN=1) wieder ENTFERNT** – sie war eine
  Fehlinterpretation (A38-07) und verstösst gegen diesen Vertrag.
- **Ketten-Registry-Sperre ersetzt:** `validate_preset` lehnte Werkzeuge
  mit mehreren Ausgaben pauschal ab ("noch nicht zulässig") – damit war
  Cake/Mold/Mold-Blank in Ketten tot, obwohl der Adapter längst
  EINZELTEILE beherrscht. Neu entscheidet `effective_outputs()` die
  **tatsächliche** Ausgabemenge der Einstellungen: ein expliziter Teil
  (Cake `PART=UPPER/LOWER`, Mold/Mold-Blank `PART=TOP/BOTTOM`,
  `sectors=0`) ist EINE Ausgabe und damit **kettenfähig**; die
  Mehrdatei-Modi (`BOTH`, Stück-Sets) bleiben aus der *linearen* Kette
  draussen und laufen im Standalone-Generator-Menue – nicht als
  Datei-/Herkunftsablehnung, sondern weil eine lineare Kette genau eine
  Ausgabe pro Schritt weiterreicht. Die Ablehnung nennt jetzt den
  Ausweg (Teil wählen / Generator-Menue).
- Keine weiteren Herkunfts-/Eligibilitäts-Sperren gefunden: Scale,
  Twist, Mirror, Range, Texturing, Toolchain nehmen jede .gcode-Datei;
  Cake schneidet auch Mehrfachobjekt-/Sequenzdateien (Testbeleg) und
  verarbeitet eigene Alt-Ausgaben (`old_CUT-U.gcode` im Test); die
  Range-Werkzeuge bauen Markierungen notfalls neu auf.

## Was bewusst KEINE Datei-Abweisung ist (bleibt bestehen)

- **Namens-/Pfadsicherheit** (keine `/`-Sprünge, `..`, Steuerzeichen in
  Dateinamen) – Injektionsschutz, keine Eligibilität.
- **Maschinenzustand** („Druck aktiv – Generierung gesperrt", SD-Reader
  offen, Bewegung erkannt) – Schutz von Maschine und laufenden Dateien.
- **Einstellungs-Plausibilität** (25..300 %, Winkelbereiche, „100/100
  ändert nichts") – Parameter, nicht Dateien.
- **Bettmass** („braucht X×Y mm – das Bett hat …") – ein Druck ausserhalb
  des Bettes rammt die Hardware; das ist Maschinenschutz.
- **Bildauswahl-/Slot-Schutz** (A38-05: Namens-/Revisionsbindung bei
  Bild-Pickern) – betrifft PNG/JPG-Auswahllisten, nicht G-Code-Modifier.

Falls eine dieser Grenzen im Einzelfall ebenfalls fallen soll: bitte
benennen – sie wird dann einzeln entschieden, nicht still gelockert.
