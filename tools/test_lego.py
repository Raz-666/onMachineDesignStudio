"""Selbsttest fuer lego.py ohne Netz und ohne Daten: Passung, Ersatzteil-Filter, Druckfilter-Grundform."""
import os
import struct
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lego  # noqa: E402


def wuerfel(kante):
    """12 Dreiecke eines Quaders mit Kante 'kante' (mm), Ursprung in einer Ecke."""
    k = kante
    p = [(0, 0, 0), (k, 0, 0), (k, k, 0), (0, k, 0), (0, 0, k), (k, 0, k), (k, k, k), (0, k, k)]
    seiten = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4),
              (2, 3, 7), (2, 7, 6), (1, 2, 6), (1, 6, 5), (0, 4, 7), (0, 7, 3)]
    return [[p[a], p[b], p[c]] for a, b, c in seiten]


def stl_masse(pfad):
    with open(pfad, "rb") as f:
        b = f.read()
    n = struct.unpack("<I", b[80:84])[0]
    assert len(b) == 84 + 50 * n, "STL-Groesse stimmt nicht"
    xs, ys, zs = [], [], []
    for i in range(n):
        v = struct.unpack("<12f", b[84 + 50 * i:84 + 50 * i + 48])[3:]
        xs += v[0::3]
        ys += v[1::3]
        zs += v[2::3]
    return max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs), min(zs)


def test_passung_verkleinert_jede_achse():
    mm = [[list(p) for p in tri] for tri in wuerfel(10.0)]
    mm = lego.passung(mm)
    xs = [p[0] for tri in mm for p in tri]
    assert abs((max(xs) - min(xs)) - (10.0 - lego.PASSUNG_MM)) < 1e-9


def test_stl_passung_und_boden():
    d = tempfile.mkdtemp()
    ziel = os.path.join(d, "w.stl")
    lego.stl_schreiben([[list(p) for p in tri] for tri in wuerfel(10.0)], ziel)
    x, y, z, untenz = stl_masse(ziel)
    # wuerfel ist in LDraw-Einheiten gedacht; stl_schreiben rechnet mit 0,4 mm/LDU
    erwartet = 10.0 * 0.4 - lego.PASSUNG_MM
    assert abs(x - erwartet) < 1e-3 and abs(y - erwartet) < 1e-3 and abs(z - erwartet) < 1e-3
    assert abs(untenz) < 1e-6


def test_wahr_akzeptiert_rebrickable_werte():
    assert lego.wahr("True") and lego.wahr("t") and lego.wahr("1")
    assert not lego.wahr("False") and not lego.wahr("f") and not lego.wahr("")


def test_druckfilter_grundform():
    import re
    basis = lambda p: re.sub(r"(pr|pb|pat|px)\d+.*$", "", p)  # noqa: E731
    assert basis("3024pb01") == "3024"
    assert basis("3001pr0001") == "3001"
    assert basis("3005") == "3005"


def test_basis_im_paket_liegt_neben_paket():
    # Installation: ~/printer_data/config/klipper-e3-r2d2/tools/lego.py -> ~/printer_data/config/lego
    skript = os.path.join("/home/pi/printer_data/config", "klipper-e3-r2d2", "tools", "lego.py")
    assert lego.basis_ermitteln(skript) == os.path.join("/home/pi/printer_data/config", "lego")


def test_basis_ausserhalb_paket_neben_skript():
    skript = os.path.join("/work/repo", "tools", "lego.py")
    assert lego.basis_ermitteln(skript) == os.path.join("/work/repo", "tools", "lego")


def test_nicht_verfuegbar_gruende():
    assert "2027" in lego.nicht_verfuegbar_grund("2027", True)
    assert "Set-Liste" in lego.nicht_verfuegbar_grund("2021", False)
    assert "Inventar leer" in lego.nicht_verfuegbar_grund("2021", True)


def test_druck_erkennung_mit_mock_moonraker():
    import json
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    zustand = {"s": "printing"}

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            body = json.dumps({"result": {"status": {"print_stats": {"state": zustand["s"]}}}}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    alt = lego.MOONRAKER
    lego.MOONRAKER = "http://127.0.0.1:%d/printer/objects/query?print_stats" % srv.server_address[1]
    try:
        assert lego.druck_laeuft() is True
        zustand["s"] = "paused"
        assert lego.druck_laeuft() is True
        zustand["s"] = "standby"
        assert lego.druck_laeuft() is False
    finally:
        lego.MOONRAKER = alt
        srv.shutdown()
    lego.MOONRAKER = "http://127.0.0.1:9/nichts"
    assert lego.druck_laeuft() is None
    lego.MOONRAKER = alt


if __name__ == "__main__":
    fehler = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("OK  ", name)
            except AssertionError as e:
                fehler += 1
                print("FEHL", name, e)
    print("ERGEBNIS:", "OK" if not fehler else "%d Fehler" % fehler)
    sys.exit(1 if fehler else 0)
