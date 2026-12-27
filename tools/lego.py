#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LEGO-Sets suchen und ihre Teile als STL fuer den 3D-Druck exportieren.

Ersetzt lego_teile.py und lego_teile_py31.py. Laeuft mit alten und neuen
Python-3-Versionen (Syntax bewusst ohne f-Strings, Walrus, yield from).

  python3 lego.py laden            Daten pruefen/laden (hoechstens einmal am Tag)
  python3 lego.py suche bouquet    Sets suchen
  python3 lego.py set 10280        Set exportieren: Ordner, STLs, teileliste.csv, ZIP

Ablage: Ordner "lego". Im Paket (~/printer_data/config/klipper-e3-r2d2/tools) liegt er
eine Ebene hoeher: ~/printer_data/config/lego (bleibt bei Paket-Updates erhalten).
Ausserhalb des Pakets neben dem Skript.
  lego/daten/   Rebrickable-CSVs (*.csv.gz), LDraw complete.zip, stand.json
  lego/stl/     pro Set ein Ordner <set>/ und ein ZIP <set>.zip

Datenquellen:
  Rebrickable (CC0): Set-Inventare. Taeglich aktualisiert. Automatische Pruefung
      hoechstens einmal am Tag; eine Datei wird nur neu geladen, wenn Rebrickable
      sie geaendert hat (If-Modified-Since).
  LDraw (CC BY 4.0): Teilegeometrie, ca. 150 MB. Wird einmal geladen, danach
      nie automatisch erneuert.

Passung: LDraw-Masse sind Nennmasse. Echte Steine sind etwa 0,2 mm kleiner.
Jedes STL wird deshalb pro Achse um PASSUNG_MM verkleinert (Mitte bleibt).

Nicht waehrend eines Drucks ausfuehren: das Skript prueft ueber Moonraker
(localhost:7125) und bricht ab, wenn gerade gedruckt oder pausiert wird.
"""
import csv
import gzip
import io
import json
import os
import re
import shutil
import struct
import sys
import time
import zipfile
from collections import defaultdict
from urllib.error import HTTPError
from urllib.request import Request, urlopen

PAKET_NAME = "klipper-e3-r2d2"


def basis_ermitteln(skript):
    """Ablage 'lego/'. Liegt das Skript im Paketordner ~/printer_data/config/klipper-e3-r2d2/tools,
    wird 'lego/' neben den Paketordner gelegt (~/printer_data/config/lego/): ein Update des
    Pakets ersetzt den Paketordner, die Daten sollen aber bleiben. Sonst neben dem Skript."""
    ordner = os.path.dirname(os.path.abspath(skript))
    paket = os.path.dirname(ordner)
    if os.path.basename(paket) == PAKET_NAME:
        return os.path.join(os.path.dirname(paket), "lego")
    return os.path.join(ordner, "lego")


BASIS = basis_ermitteln(__file__)
DATEN = os.environ.get("LEGO_DATEN") or os.path.join(BASIS, "daten")  # grosse Rohdaten koennen ausserhalb liegen
STL_ORDNER = os.path.join(BASIS, "stl")
RB = "https://cdn.rebrickable.com/media/downloads/"
LDRAW = "https://library.ldraw.org/library/updates/complete.zip"
# Spiegel auf GitHub, falls library.ldraw.org nicht erreichbar ist (gleiche LDraw-Bibliothek, CC BY 4.0)
LDRAW_SPIEGEL = "https://codeload.github.com/gkjohnson/ldraw-parts-library/tar.gz/refs/heads/master"
CSVS = ["sets", "inventories", "inventory_parts", "inventory_minifigs",
        "inventory_sets", "parts", "part_relationships", "part_mappings"]
PASSUNG_MM = 0.2
MOONRAKER = "http://127.0.0.1:7125/printer/objects/query?print_stats"
UA = {"User-Agent": "lego-teile/2.0"}
INVENTAR_CSVS = ["inventories", "inventory_parts", "inventory_minifigs"]
SNAPSHOT = "r2_botanical_inventory_107.json.xz"  # Offline-Inventar im Repo (Rebrickable-Stand, historisch)
REFERENZ = "reference-models/thall72"            # Rebrickable-CSVs (Klartext) im Repo


# ---------------------------------------------------------------- Daten laden

def pfad(name):
    return os.path.join(DATEN, name)


def csv_pfad(name):
    """Vorhandene Datei fuer eine Tabelle: .csv.gz oder Klartext .csv, sonst None."""
    for ende in (".csv.gz", ".csv"):
        if os.path.exists(pfad(name + ende)):
            return pfad(name + ende)
    return None


def im_repo(relativ):
    """Sucht eine Datei relativ zum Skript und zu einem Repo-Checkout (tools/..)."""
    basis = os.path.dirname(os.path.abspath(__file__))
    for kandidat in (os.path.join(basis, relativ), os.path.join(basis, "..", relativ),
                     os.path.join(basis, "..", "..", relativ)):
        if os.path.exists(kandidat):
            return kandidat
    return None


def heute():
    return time.strftime("%Y-%m-%d")


def stand_lesen():
    try:
        with open(pfad("stand.json"), "r", encoding="utf-8") as f:
            return json.load(f)
    except (IOError, OSError, ValueError):
        return {"geprueft": "", "dateien": {}}


def stand_schreiben(stand):
    with open(pfad("stand.json") + ".tmp", "w", encoding="utf-8") as f:
        json.dump(stand, f, indent=1)
    if os.path.exists(pfad("stand.json")):
        os.remove(pfad("stand.json"))
    os.rename(pfad("stand.json") + ".tmp", pfad("stand.json"))


def herunterladen(url, ziel, bedingt=None, timeout=120):
    """Laedt url nach ziel. Gibt (\"neu\"|\"unveraendert\", Last-Modified) zurueck."""
    kopf = dict(UA)
    if bedingt and os.path.exists(ziel):
        kopf["If-Modified-Since"] = bedingt
    try:
        r = urlopen(Request(url, headers=kopf), timeout=timeout)
    except HTTPError as e:
        if e.code == 304:
            return "unveraendert", bedingt
        raise
    lm = r.headers.get("Last-Modified")
    tmp = ziel + ".tmp"
    f = open(tmp, "wb")
    try:
        while True:
            block = r.read(1 << 20)
            if not block:
                break
            f.write(block)
    finally:
        f.close()
        r.close()
    if os.path.exists(ziel):
        os.remove(ziel)
    os.rename(tmp, ziel)
    return "neu", lm


def ldraw_aus_spiegel():
    """Holt den GitHub-Spiegel (nur parts/ und p/) und packt ihn als complete.zip."""
    import tarfile
    tmp = pfad("spiegel.tar.gz")
    herunterladen(LDRAW_SPIEGEL, tmp, timeout=900)
    ziel = pfad("complete.zip.tmp")
    z = zipfile.ZipFile(ziel, "w", zipfile.ZIP_DEFLATED)
    try:
        with tarfile.open(tmp, "r:gz") as tar:
            for m in tar.getmembers():
                teil = m.name.split("/", 1)[-1] if "/" in m.name else m.name
                if m.isfile() and (teil.startswith("complete/ldraw/parts/") or teil.startswith("complete/ldraw/p/")):
                    daten = tar.extractfile(m).read()
                    z.writestr("ldraw/" + teil[len("complete/ldraw/"):], daten)
    finally:
        z.close()
        os.remove(tmp)
    os.rename(ziel, pfad("complete.zip"))


def aktualisieren(erzwingen=False):
    """Fehlende Daten laden; Rebrickable-CSVs hoechstens einmal am Tag pruefen.

    Rueckfall, wenn das Netz blockiert ist: Tabellen aus dem Repo (reference-models)
    und das Offline-Inventar (SNAPSHOT) werden genutzt, damit der Export trotzdem laeuft.
    """
    if not os.path.isdir(DATEN):
        os.makedirs(DATEN)
    stand = stand_lesen()
    if not os.path.exists(pfad("complete.zip")):
        print("LDraw-Bibliothek (ca. 150 MB, CC BY 4.0) wird einmalig geladen ...")
        sys.stdout.flush()
        try:
            herunterladen(LDRAW, pfad("complete.zip"), timeout=600)
        except Exception as e:
            print("  offizielle Seite nicht erreichbar (%s), nehme GitHub-Spiegel" % e)
            try:
                ldraw_aus_spiegel()
            except Exception as e2:
                sys.exit("LDraw-Download fehlgeschlagen (%s / %s).\nIm Browser laden: %s\n"
                         "Dann ablegen als: %s" % (e, e2, LDRAW, pfad("complete.zip")))
    # Repo-Tabellen als Grundlage (nur wenn noch keine Datei da ist)
    ref = im_repo(REFERENZ)
    for n in CSVS:
        if csv_pfad(n) is not None:
            continue
        for quelle in [os.path.join(ref, n + ".csv") if ref else None,
                       os.path.join(ref, n + ".csv.zip") if ref else None,
                       pfad(n + ".csv.zip")]:  # zu grosse Dateien liegen gepackt
            if not quelle or not os.path.exists(quelle):
                continue
            if quelle.endswith(".zip"):
                import zipfile as _zf
                with _zf.ZipFile(quelle) as z:
                    with open(pfad(n + ".csv"), "wb") as f:
                        f.write(z.read(z.namelist()[0]))
            else:
                shutil.copy(quelle, pfad(n + ".csv"))
            break
    if any(csv_pfad(n) is None for n in ("inventories", "inventory_parts", "inventory_minifigs")):
        snap = im_repo(os.path.join("tools", SNAPSHOT))
        if snap and not os.path.exists(pfad(SNAPSHOT)):
            shutil.copy(snap, pfad(SNAPSHOT))
    fehlend = [n for n in CSVS if csv_pfad(n) is None]
    if not erzwingen and not fehlend and stand.get("geprueft") == heute():
        return
    for n in CSVS:
        ziel = pfad(n + ".csv.gz")
        da = csv_pfad(n) is not None
        bedingt = stand.get("dateien", {}).get(n, {}).get("last_modified")
        try:
            status, lm = herunterladen(RB + n + ".csv.gz", ziel,
                                       bedingt if os.path.exists(ziel) else None, timeout=60)
        except Exception as e:
            if not da:
                if n in INVENTAR_CSVS and os.path.exists(pfad(SNAPSHOT)):
                    print("  Hinweis: %s nicht ladbar (%s), nutze Offline-Inventar." % (n, e))
                    continue
                sys.exit("Rebrickable-Datei %s.csv.gz fehlt und kann nicht geladen werden (%s).\n"
                         "Im Browser laden: %s%s.csv.gz\nDann ablegen in: %s"
                         % (n, e, RB, n, DATEN))
            print("  Hinweis: %s nicht pruefbar (%s), vorhandene Datei bleibt." % (n, e))
            continue
        if status == "neu":
            print("  aktualisiert: %s.csv.gz" % n)
            stand.setdefault("dateien", {})[n] = {"last_modified": lm or ""}
    stand["geprueft"] = heute()
    stand_schreiben(stand)


def tabelle(name):
    """Zeilen einer Rebrickable-CSV als dict, zeilenweise gelesen (kleiner Speicher)."""
    quelle = csv_pfad(name)
    if quelle is None:
        sys.exit("Tabelle %s fehlt in %s." % (name, DATEN))
    if quelle.endswith(".gz"):
        f = gzip.GzipFile(quelle, "rb")
    else:
        f = open(quelle, "rb")
    try:
        text = io.TextIOWrapper(f, encoding="utf-8-sig", newline="")
        for zeile in csv.DictReader(text):
            yield zeile
    finally:
        f.close()


def wahr(wert):
    return (wert or "").strip().lower() in ("t", "true", "1", "yes", "y")


def ausgabe(text):
    # alte Windows-Konsolen koennen nicht jedes Zeichen darstellen
    kod = sys.stdout.encoding or "ascii"
    print(text.encode(kod, "replace").decode(kod))


def druck_laeuft():
    """True = druckt gerade, None = unbekannt (kein Moonraker erreichbar)."""
    try:
        r = urlopen(Request(MOONRAKER, headers=UA), timeout=3)
        daten = json.loads(r.read().decode("utf-8"))
        r.close()
        zustand = daten["result"]["status"]["print_stats"]["state"]
        return zustand in ("printing", "paused")
    except Exception:
        return None


def pruefe_druck():
    lauft = druck_laeuft()
    if lauft:
        sys.exit("Ein Druck laeuft gerade (oder ist pausiert). Skript nicht ausfuehren.")
    if lauft is None:
        print("Hinweis: Druckstatus nicht pruefbar (kein Moonraker). Nicht waehrend eines Drucks starten!")


# ---------------------------------------------------------------- Suche

def suche(text):
    gesucht = text.lower()
    for s in tabelle("sets"):
        if gesucht in (s["set_num"] + " " + s["name"]).lower():
            kat = im_botanicals_katalog(s["set_num"])
            marke = "  [Botanicals]" if kat else ""
            ausgabe("%-12s %s  %5s Teile  %s%s"
                    % (s["set_num"], s["year"], s["num_parts"], s["name"], marke))


def inventar_snapshot(set_num):
    """Rueckfall: Offline-Inventar aus dem Repo (Rebrickable-Stand, historisch)."""
    import lzma
    with lzma.open(pfad(SNAPSHOT), "rb") as f:
        daten = json.loads(f.read().decode("utf-8"))
    zeilen = daten["requested"].get(set_num)
    if not zeilen:
        sys.exit("Set %s ist im Offline-Inventar nicht enthalten. Live-Daten (Rebrickable) noetig." % set_num)
    summe = defaultdict(int)
    for z in zeilen:
        summe[z["data"]["part_num"]] += int(z["quantity"])
    print("Hinweis: Offline-Inventar (historisch) wird genutzt, nicht das Live-Inventar.")
    return summe


def inventar(set_num):
    """{part_num: Stueckzahl}, ohne Ersatzteile, inkl. Minifiguren und Unter-Sets."""
    if any(csv_pfad(n) is None for n in ("inventories", "inventory_parts", "inventory_minifigs", "inventory_sets")):
        return inventar_snapshot(set_num)
    inv = {}  # set/fig -> (version, inventory_id), neueste Version gewinnt
    for r in tabelle("inventories"):
        v = int(r["version"])
        if v > inv.get(r["set_num"], (0, None))[0]:
            inv[r["set_num"]] = (v, r["id"])
    if set_num not in inv:
        sys.exit("Set %s nicht gefunden. Erst 'suche' benutzen." % set_num)
    teile = defaultdict(list)
    for r in tabelle("inventory_parts"):
        if not wahr(r["is_spare"]):
            teile[r["inventory_id"]].append((r["part_num"], int(r["quantity"])))
    unter = defaultdict(list)
    for name, spalte in (("inventory_minifigs", "fig_num"), ("inventory_sets", "set_num")):
        for r in tabelle(name):
            unter[r["inventory_id"]].append((r[spalte], int(r["quantity"])))
    summe = defaultdict(int)

    def sammeln(nummer, faktor, tiefe):
        if nummer not in inv or tiefe > 10:
            return
        i = inv[nummer][1]
        for p, q in teile[i]:
            summe[p] += q * faktor
        for n, q in unter[i]:
            sammeln(n, q * faktor, tiefe + 1)

    sammeln(set_num, 1, 0)
    return summe


def namen_lesen():
    return dict((r["part_num"], r["name"]) for r in tabelle("parts"))


# ---------------------------------------------------------------- LDraw

class Bibliothek:
    def __init__(self):
        self.zip = zipfile.ZipFile(pfad("complete.zip"))
        self.index, self.cache, self.gemeldet = {}, {}, set()
        for n in self.zip.namelist():
            m = re.match(r"(?:ldraw/)?(?:parts|p)/(.+\.dat)$", n, re.I)
            if m:
                self.index[m.group(1).lower()] = n

    def schliessen(self):
        self.zip.close()

    def hat(self, nummer):
        return nummer.lower() + ".dat" in self.index

    def dreiecke(self, name):
        """Dreiecke einer Datei im eigenen Koordinatensystem, Normalen nach aussen."""
        name = name.lower().replace("\\", "/")
        if name in self.cache:
            return self.cache[name]
        tris, cw, invert = [], False, False
        if name not in self.index:
            if name not in self.gemeldet:
                self.gemeldet.add(name)
                print("  Warnung: Unterdatei fehlt: " + name)
            return tris
        zeilen = self.zip.read(self.index[name]).decode("utf-8", "replace").splitlines()
        for zeile in zeilen:
            t = zeile.split()
            if not t:
                continue
            if t[0] == "0" and "BFC" in t:
                if "INVERTNEXT" in t:
                    invert = True
                elif "CW" in t:
                    cw = True
                elif "CCW" in t:
                    cw = False
            elif t[0] == "1" and len(t) >= 15:
                x, y, z, a, b, c, d, e, f, g, h, i = [float(v) for v in t[2:14]]
                det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
                drehen = invert != (det < 0)
                for tri in self.dreiecke(" ".join(t[14:])):
                    neu = [(a * u + b * v + c * w + x, d * u + e * v + f * w + y,
                            g * u + h * v + i * w + z) for u, v, w in tri]
                    if drehen:
                        neu.reverse()
                    tris.append(neu)
                invert = False
            elif t[0] in ("3", "4"):
                n = int(t[0])
                w = [float(v) for v in t[2:2 + 3 * n]]
                p = [tuple(w[k:k + 3]) for k in range(0, 3 * n, 3)]
                if cw:
                    p.reverse()
                tris.append(p[:3])
                if n == 4:
                    tris.append([p[0], p[2], p[3]])
        self.cache[name] = tris
        return tris


def passung(mm):
    """Verkleinert jede Achse um PASSUNG_MM (Mitte bleibt), dann auf z=0 setzen."""
    alle = [p for tri in mm for p in tri]
    for k in range(3):
        lo = min(p[k] for p in alle)
        hi = max(p[k] for p in alle)
        d = hi - lo
        if d > PASSUNG_MM:
            mitte = (lo + hi) / 2.0
            s = (d - PASSUNG_MM) / d
            for tri in mm:
                for p in tri:
                    p[k] = mitte + (p[k] - mitte) * s
    return mm


def stl_schreiben(tris, ziel):
    # LDraw: 1 Einheit = 0,4 mm, -Y ist oben. STL: mm, +Z ist oben, Teil auf z=0.
    mm = [[[x * 0.4, z * 0.4, -y * 0.4] for x, y, z in tri] for tri in tris]
    mm = passung(mm)
    mins = [min(p[k] for tri in mm for p in tri) for k in range(3)]
    f = open(ziel, "wb")
    try:
        f.write(bytes(80) + struct.pack("<I", len(mm)))
        for tri in mm:
            werte = [0.0, 0.0, 0.0] + [p[k] - mins[k] for p in tri for k in range(3)] + [0]
            f.write(struct.pack("<12fH", *werte))
    finally:
        f.close()


def ldraw_nummern(gesucht):
    """Rebrickable-Nummer -> moegliche LDraw-Nummern, in Reihenfolge der Guete."""
    mapping, verwandt = defaultdict(list), defaultdict(list)
    for r in tabelle("part_mappings"):
        if (r.get("ext_system") or "").upper() in ("LD", "LDRAW"):
            p, ext = r["part_num"], r["ext_id"]
            if p in gesucht and ext:
                mapping[p].append(ext)
    for r in tabelle("part_relationships"):
        typ = r["rel_type"]
        if typ in ("P", "T", "M", "A"):
            verwandt[r["child_part_num"]].append(r["parent_part_num"])
            if typ in ("M", "A"):
                verwandt[r["parent_part_num"]].append(r["child_part_num"])
    ergebnis = {}
    for p in gesucht:
        basis = re.sub(r"(pr|pb|pat|px)\d+.*$", "", p)  # Bedruckung -> Grundform
        ergebnis[p] = [p] + mapping[p] + [basis] + verwandt[p]
    return ergebnis


def exportieren(set_num, ausgabe=True):
    """Exportiert ein Set. Gibt eine Zusammenfassung (dict) zurueck."""
    if "-" not in set_num:
        set_num += "-1"
    bedarf = inventar(set_num)
    if not bedarf:
        sys.exit("Set %s hat keine Teile (oder kein Inventar)." % set_num)
    namen = namen_lesen()
    kandidaten = ldraw_nummern(set(bedarf))
    ordner = os.path.join(os.environ.get("LEGO_ORDNER") or STL_ORDNER, set_num)  # Kopien ausserhalb moeglich
    if not os.path.isdir(ordner):
        os.makedirs(ordner)
    for alt in os.listdir(ordner):  # alte Ergebnisse weg, sonst bleiben Reste
        if alt.endswith(".stl") or alt == "teileliste.csv":
            os.remove(os.path.join(ordner, alt))
    lib = Bibliothek()
    liste, fehlt, stueck = [], 0, 0
    try:
        for p, anzahl in sorted(bedarf.items()):
            datei, nummer = "", ""
            for k in kandidaten[p]:
                if lib.hat(k):
                    tris = lib.dreiecke(k + ".dat")
                    if tris:
                        datei, nummer = "%s_x%d.stl" % (p, anzahl), k
                        stl_schreiben(tris, os.path.join(ordner, datei))
                        break
            if datei:
                stueck += anzahl
            else:
                fehlt += 1
            liste.append([p, namen.get(p, ""), anzahl, nummer, datei or "FEHLT"])
    finally:
        lib.schliessen()
    with open(os.path.join(ordner, "teileliste.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Teilenummer", "Name", "Anzahl", "LDraw-Nummer", "Datei"])
        w.writerows(liste)
    zielzip = os.path.join(STL_ORDNER, set_num + ".zip")
    if os.path.exists(zielzip):
        os.remove(zielzip)
    z = zipfile.ZipFile(zielzip, "w", zipfile.ZIP_DEFLATED)
    try:
        for name in sorted(os.listdir(ordner)):
            if name.endswith(".stl") or name == "teileliste.csv":
                z.write(os.path.join(ordner, name), set_num + "/" + name)
    finally:
        z.close()
    erg = dict(set_num=set_num, arten=len(liste), stueck=stueck, fehlt=fehlt,
               ordner=ordner, zip=zielzip)
    if ausgabe:
        print("Set %s: %d Teile-Arten, %d Teile als STL, %d ohne Geometrie (siehe teileliste.csv)"
              % (set_num, len(liste), stueck, fehlt))
        print("Ordner: %s" % ordner)
        print("ZIP (Mainsail-Download): %s" % zielzip)
        print("Quelle LDraw: CC BY 4.0. Passung: %.1f mm pro Achse verkleinert." % PASSUNG_MM)
    return erg


def im_botanicals_katalog(set_num):
    """True/False aus dem Botanicals-Katalog des Pakets, None wenn das Katalogmodul fehlt."""
    try:
        from lego_rebrickable_ldraw_catalog import BOTANICALS_SETS
    except ImportError:
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            from lego_rebrickable_ldraw_catalog import BOTANICALS_SETS
        except Exception:
            return None
    return set_num in BOTANICALS_SETS


def nicht_verfuegbar_grund(jahr, in_liste_rebrickable):
    """Sachlicher Grund, warum ein Set ohne Teileliste nicht exportiert werden kann."""
    if not in_liste_rebrickable:
        return "Set-Nummer nicht in der Rebrickable-Set-Liste"
    if str(jahr or "").strip() == "2027":
        return "Erscheinungsjahr 2027: Teileliste bei Rebrickable noch nicht veroeffentlicht"
    return "Rebrickable fuehrt keine Teileliste (Inventar leer)"


def hinweis(erg, gruppe):
    """Kurzer, sachlicher Druck-Hinweis aus Teilezahl, Geometrie und Gruppe."""
    tipps = []
    if erg is None:
        return "Export nicht moeglich (siehe Ergebnis)"
    if erg["fehlt"]:
        tipps.append("%d Teil(e) ohne Geometrie: in teileliste.csv pruefen" % erg["fehlt"])
    if erg["stueck"] > 1000:
        tipps.append("sehr viele Teile (%d): in Etappen drucken" % erg["stueck"])
    elif erg["stueck"] > 400:
        tipps.append("viele Teile (%d): Druckplan vor dem Start pruefen" % erg["stueck"])
    if "botanic" in gruppe.lower():
        tipps.append("Blueten/Blaetter sind duenn: Passung mit Probedruck pruefen")
    return "; ".join(tipps) or "keine Auffaelligkeiten"


def liste(datei):
    """Alle Sets einer CSV-Liste exportieren und eine Uebersicht schreiben.

    Eingabe: Semikolon-CSV mit Setnummer;Name;Gruppe;Jahr;Status (UTF-8, BOM ok).
    Ausgabe: lego/stl/uebersicht.csv mit Titel aus der Liste UND aus Rebrickable.
    """
    if not os.path.exists(datei):
        sys.exit("Datei nicht gefunden: %s" % datei)
    with open(datei, "r", encoding="utf-8-sig", newline="") as f:
        zeilen = list(csv.DictReader(f, delimiter=";"))
    namen = {}
    for s_ in tabelle("sets"):
        namen[s_["set_num"]] = s_["name"]
    if not os.path.isdir(STL_ORDNER):
        os.makedirs(STL_ORDNER)
    ergebnisse = []
    for n, z in enumerate(zeilen, 1):
        nummer = (z.get("Setnummer") or "").strip()
        if not nummer:
            continue
        set_num = nummer if "-" in nummer else nummer + "-1"
        print("[%d/%d] %s %s" % (n, len(zeilen), set_num, z.get("Name", "")))
        sys.stdout.flush()
        erg, fehler = None, ""
        try:
            erg = exportieren(set_num, ausgabe=False)
        except SystemExit as e:
            fehler = str(e.code) if e.code else "Abbruch"
        except Exception as e:
            fehler = "%s: %s" % (type(e).__name__, e)
        gruppe = z.get("Gruppe", "")
        in_liste = set_num in namen
        if erg:
            ergebnis = "OK: " + os.path.relpath(erg["zip"], BASIS)
        elif "keine Teile" in fehler or not in_liste:
            ergebnis = "NICHT VERFUEGBAR: " + nicht_verfuegbar_grund(z.get("Jahr", ""), in_liste)
        else:
            ergebnis = "FEHLER: " + fehler.replace("\n", " ")
        kat = im_botanicals_katalog(set_num)
        ergebnisse.append([
            nummer, z.get("Name", ""), namen.get(set_num, "(nicht in Rebrickable-Liste)"),
            gruppe, z.get("Jahr", ""), z.get("Status", ""),
            erg["stueck"] if erg else "", erg["arten"] if erg else "",
            erg["fehlt"] if erg else "", ergebnis,
            hinweis(erg, gruppe), {True: "ja", False: "nein", None: "unbekannt"}[kat],
        ])
    ziel = os.path.join(STL_ORDNER, "uebersicht.csv")
    with open(ziel, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Setnummer", "Titel (Liste)", "Titel (Rebrickable)", "Gruppe", "Jahr", "Status",
                    "Teile", "Teile-Arten", "Ohne Geometrie", "Ergebnis", "Hinweis", "Botanicals-Katalog"])
        w.writerows(ergebnisse)
    ok = sum(1 for r in ergebnisse if r[9].startswith("OK"))
    nv = sum(1 for r in ergebnisse if r[9].startswith("NICHT VERFUEGBAR"))
    print("Fertig: %d von %d Sets exportiert, %d nicht verfuegbar (Grund in uebersicht.csv). Uebersicht: %s"
          % (ok, len(ergebnisse), nv, ziel))


# ---------------------------------------------------------------- Start

HILFE = """Aufruf:
  python3 lego.py laden            Daten pruefen/laden (hoechstens einmal am Tag)
  python3 lego.py suche bouquet    Sets suchen
  python3 lego.py set 10280        Set als STL, teileliste.csv und ZIP exportieren
  python3 lego.py liste setliste.csv   alle Sets einer Liste exportieren + uebersicht.csv
"""


def main(argv):
    befehl = argv[1] if len(argv) > 1 else ""
    if befehl == "laden":
        pruefe_druck()
        aktualisieren(erzwingen=True)
        print("Alles da: %s" % DATEN)
    elif befehl == "suche" and len(argv) > 2:
        pruefe_druck()
        aktualisieren()
        suche(" ".join(argv[2:]))
    elif befehl == "set" and len(argv) > 2:
        pruefe_druck()
        aktualisieren()
        exportieren(argv[2])
    elif befehl == "liste" and len(argv) > 2:
        pruefe_druck()
        aktualisieren()
        liste(argv[2])
    else:
        sys.exit(HILFE)


if __name__ == "__main__":
    main(sys.argv)
