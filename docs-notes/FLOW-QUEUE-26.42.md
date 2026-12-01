# 26.42 – FLOW-Vorprüfung in der globalen Queue, noch kein Druckjob

## Aktive Änderung gegenüber 26.41

Die reine Geometriebibliothek ist jetzt über **beide identischen Engines** an
die vorhandene Generator-FIFO angebunden. Das ist eine echte Queue-Integration
für Prüfpakete, aber ausdrücklich **noch keine ausführbare Virtual-SD-Datei**.
C39-09..13 sind dadurch nicht geschlossen. Keine Hardware wurde angesprochen.

**Sichtbare Änderung:** Maintenance > Flow Cal. > `Plan erstellen` ersetzt den
bisherigen unmittelbaren LCD-Aufruf von FLOW_TEST. Zwei Betätigungen innerhalb
des bestehenden 10s-Fensters bestätigen exakt denselben Parameter-/Hardware-
Snapshot. Kein Umdeuten eines nicht steuerbaren Direktmakros zu einem Druckjob.
Der alte FLOW_TEST-Code und dessen tatsächliches Muster bleiben unverändert
per Konsole erhalten, sind aber weiterhin kein voll steuerbarer SD-Druckjob.
Die Flow-Ergebnisberechnung/Übernahme im Menü bleibt unverändert bedienbar.

## Bedienung

1. Bettgrenzen im vorhandenen Hardwareprofil müssen explizit vorhanden sein;
   keine erfundene 220-mm-Platte. Das Profil wird mit den realen Achsgrenzen
   geschnitten. Düsen-/Filamentdurchmesser, Heizlimits und maximale Bewegung
   kommen aus der Klipper-Konfiguration bzw. aktuellen Toolhead-Limits.
2. FLOW-Watcher-Handshake muss vorhanden sein. Nach einem reinen Klipper-
   Neustart fordert der erste Klick nur den Handshake an, noch keinen Plan;
   anschliessend erneut die zwei Bestaetigungsklicks ausfuehren. Ohne passende
   Makros bestaetigt der Watcher nichts und erzeugt keine Datei.
3. Flow-Größe, Höhe, Layer, Flow, Speed, Bett und Hotend wie bisher einstellen.
   Der LCD-Flowbereich endet nun bei tatsächlich zulässigen 300 statt 400 %.
4. Im Leerlauf zweimal `Plan erstellen`. Eine Änderung der Einstellungen
   **oder Hardwarewerte** zwischen beiden Betätigungen entwertet die Bestätigung.
   Während eines Drucks/aktiver SD-Datei oder eines ausstehenden eigenen
   Auftrags wird kein weiterer Snapshot geschrieben.
5. Status zeigt Auftrag gesendet, Warteschlange, Bau, Plan bereit oder Fehler.
   Validierungsfehler unterscheiden am LCD Layerzahl, Brim/Bett, Temperatur-,
   Bewegungs-, Flow- und Groessenlimit, statt fremde Exceptiontexte auszugeben.
   Die bestehende System-/Gen-jobs-Queue zeigt denselben Auftrag als `FlowPlan`;
   keine zweite Queue/kein separater unkontrollierter Worker.
6. Fertige Datei im G-Code-Verzeichnis unter
   `FlowPlan/FlowPlan-V0001a-Cube--S30-H10-F100.plan.zip` (Zahlen entsprechend
   Eingabe). **Das ist kein Update-ZIP und kein Druck-ZIP.** Es enthält nur
   `manifest.json` und `preview.txt`. Letztere besteht ausschließlich aus
   Kommentaren. Auch Entpacken/Umbenennen erzeugt keine ausführbare Druckdatei.
7. Kein M23, M24 oder SDCARD_PRINT_FILE; keine Vorschauauswahl, Heizung oder
   Bewegung durch diesen Pfad. `gen_out=QUEUE` ändert das nicht.
8. Bei globalem STOP/SKIP vor Veröffentlichung wird kein fertiges Prüfpaket
   angelegt; temporäre eigene Datei entfernt, ältere Versionen bleiben erhalten.
   Wenn ein noch wartender Auftrag durch globales Queue-Clear verworfen wird,
   nach leerer Queue `Plan entsperren` verwenden. Das ist nur möglich, nachdem
   der Watcher den konkreten Auftrag bestätigt hat und Drucker/Queue frei sind.
   Es erfolgt kein automatischer Neuversuch.

Console-Beispiel (bewusst direkte Console-Anforderung ohne Doppelklick):

```text
FLOW_PLAN_CREATE SIZE=20 HEIGHT=2 FLOW=110 SPEED=60 EXTRUDER=215 BED=60
```

Unbekannte/nichtnumerische Parameter werden verworfen, nicht zu Null gemacht.
Vollständige Größen-/Envelope-/Heiz-/Bewegungsvalidierung folgt im Service,
bevor überhaupt ein Job in die FIFO kommt. Fehler erzeugt keine Ausgabe.
Explizite Eingaben > gespeicherte FLOW-Werte > bisherige Defaults, Herkunft
je Feld im Manifest. **Keine neue Materialvererbungs-/Gültigkeitspolitik**
behauptet; dieser ältere Auftrag bleibt offen.

## Technischer Vertrag

- `FLOW_PLAN_CREATE` friert den Snapshot bereits im Makro ein, nicht erst beim
  späteren Queue-Start. Kleine literale Dictionary-Nutzlast plus Nonce als
  letzter gespeicherter Wert. Request-Limit 8192 Byte, nur bekannte Schemafelder
  und endliche numerische Werte. Kein Remote-Text/Pfad/URL als G-Code.
- `flow_plan_nonce` in NONCE_KEYS, Boot-Priming und Busy-Freeze beider Engines.
  Neustart übernimmt den gespeicherten Wert ohne Wiederholung. Nach Bootstrap
  führt jede neue Nonce maximal zu einem Auftrag; auch Fehler werden nicht
  in jeder Poll-Runde erneut eingereiht.
- `_spawn_job`, dieselbe Registry/FIFO/Idle-/RAM-Schranke (60 MB), vorhandenes
  STOP/SKIP und Ausgabevalidierung. Der Service startet selbst keinen Thread.
- Capability-Handshake prueft auch den echten Adapter-Rueckgabewert False,
  nicht nur Exceptions. Ein eigener hello-Nonce repariert verlorene RAM-
  Capability nach Klipper-Neustart ohne neue Generierung. Boot-ACK des
  konsumierten Altauftrags erlaubt danach manuelles Entsperren, kein Replay.
- ACK neuer Planauftraege erst nach Einreihen/Queuefeedback. Eine fehlgeschlagene ACK-Anzeige wird
  später erneut gesendet, **nur die ACK**, niemals die Dateigenerierung.
- Kommentarvorschau und vollständiges Manifest samt Geometrie-/Request-/Bundle-
  SHA-256. Status `BLOCKED_INTEGRATION`, `print_ready=false`. Maximal 400 Layer,
  Paketnutzlast höchstens 1 MiB, keine unbeschränkte Katalog-/Dateiliste im RAM.
- Zuerst komplettes ZIP im Speicher erzeugen/CRC/Inhalte zurücklesen, dann
  private temporäre Datei schreiben und fsync. Freigabe durch einen einzigen
  Hardlink ohne Ersetzen bestehender Namen. Fehlerhafte Hardlink-Unterstützung
  blockiert, niemals Ersatz durch überschreibendes rename/replace.
- Verzeichnisinode per O_DIRECTORY/O_NOFOLLOW gebunden, relative dir_fd-
  Operationen. Kein Schreiben durch ein eingeschobenes FlowPlan-Symlink.
  Nichtblockierende, abbrechbare und zeitlich begrenzte flock-Sperre für
  eindeutige Versionen auch zwischen Prozessen. Keine stale Lockdatei.
- Cancel-Safepoints vor Freigabe. Nach dem atomaren Link ist das Paket fertig:
  ein nachfolgender LCD-/Netzwerk-Anzeigefehler macht die erfolgreiche
  Veröffentlichung nicht wieder zu einer fehlgeschlagenen Generierung.
  Ein Crash kann eine eigene versteckte Tempdatei zurücklassen; sie ist keine
  veröffentlichte Ausgabe und wird niemals automatisch gestartet/verarbeitet.

## Nachweise (keine Drucksteuerungsabnahme)

`tools/test_release42_flow_queue.py`: 29 Testmethoden. Darunter:

- Original-Klipperparser: echtes Makrorender -> SAVE_VARIABLE -> echte
  `_read_vars`-Datei -> Service/FIFO -> tatsächlich zurückgelesenes ZIP.
- Unveränderlichkeit/Herkunft, Doppelklick mit Parameter-/Hardwareänderung,
  ungültige Daten, fehlendes Hardwareprofil, Wiederanlauf ohne Replay,
  ACK-Ausfall, abgelehnte Queue und gesichertes Entsperren.
- Tatsächliche `_spawn_job`- und `_job_worker`-Funktionen aus der aktiven
  Enginequelle (Next byte-identisch); echte Threads/Registry, Service, Writer und Ausgabevalidator.
  Nur Uhr, Printer-/RAM-Proben und ausgehende Meldungen ersetzt: Warten bei
  Busy/zu wenig RAM, anschließende erfolgreiche Publikation und STOP-Abbruch.
  Negativmutationen, die das Idle-/RAM-Gate entfernen, werden erkannt.
- Alle 80 Messsegmente eines 20-Layer-Plans unverändert im fertigen Paket;
  Brim/Erstschicht ebenfalls erhalten. Die 24 Altmakro-Kombinationen aus .41
  bleiben separat vollständig erhalten.
- Vier gleichzeitige Publisher mit verschiedenen Parametern: Versionen 1..4;
  alte Bytes bleiben unverändert. Symlink-/Hardlink-Fehler, Cancel an jedem
  Präpublikations-Safepoint, kein Temp-/Outputrest, kein fremder Fehlertext
  im an Klipper gesendeten G-Code.

Diese Nachweise testen **Queue/Prüfpakete**, nicht den noch fehlenden
integrierten Virtual-SD-Pause-/Z-/Fan-/Cancel-Druckablauf. UI-Webexport aus LCD
neu erzeugt, beide Engines gleich, ganze Regression/PDF/CI separat nachziehen.

## Nächster Implementierungsschritt bleibt verbindlich

Echte ausführbare SD-Datei mit kleinem Start-/Mesh-/Heizwait-Vertrag und
Override-Isolation, sichere Prime-/Retraction-/Travel-Abfolge, normalem
print_stats-Fortschritt, LCD-Steuerung und Erfolg-/Fehler-/Cancel-Cleanup.
Vor Bereitmeldung integriertes Stream-Orakel samt Direktmakro-Negativmutation.
Erst dann nächste Muster (PA/Smooth/Towers usw.) jeweils mit eigenem Altvergleich.
Alle alten Register-/Analyse-/Botanicals-/RC-/Audio-Aufgaben bleiben bestehen.

## Workspace-Sicherheit

Zu Beginn kein Reset: sauberer HEAD `a1661345c88f7b130f2f810ffa648d90cc5d8753`,
Remote-Session-Branch identisch. Dessen Main-Merge `0b8205d` per Fast-Forward
übernommen, kein Branchwechsel/Reset/Force-Push. .41-Recovery-Archiv und alle
bisherigen ZIPs bleiben erhalten; diesmal keine alten Dateien zurückzuspielen.
Fortlaufender Sicherungsstand .42 mit Commit, ZIP und Merge nach grüner CI.
