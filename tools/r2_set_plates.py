"""Watcher-side adapter: LEGO set -> G-code plates (tools/r2_set_gcode.py).

Runs only in the watcher Python (needs shapely and numpy). It must never be
imported by the Klipper-side queue intake, which runs inside Klippy and may not
load watcher dependencies. Input is validated here; nothing is started, heated
or homed. The caller decides where the files go and which queue job runs this.
"""
import re
from pathlib import Path

from r2_set_gcode import build

SET_NUMBER = re.compile(r'[0-9]{3,6}(-[0-9]{1,2})?')
NOZZLE_RANGE = (0.2, 1.0)


def set_directory(stl_root, set_number):
    """Folder lego/stl/<set> with teileliste.csv. Rejects anything but a set number."""
    text = str(set_number).strip()
    if not SET_NUMBER.fullmatch(text):
        raise ValueError('Set-Nummer ungueltig (Format 10280-1)')
    folder = Path(stl_root) / text
    if not (folder / 'teileliste.csv').is_file():
        raise ValueError('Set %s: Teileliste fehlt - Set zuerst laden' % text)
    return folder


def validate_request(request):
    """Bounded numeric settings from the catalogue request. Returns a clean dict."""
    bed = request.get('bed')
    if not isinstance(bed, (list, tuple)) or len(bed) != 4:
        raise ValueError('Druckbett fehlt')
    x0, y0, x1, y1 = (float(v) for v in bed)
    if not (0 <= x0 < x1 <= 1000 and 0 <= y0 < y1 <= 1000):
        raise ValueError('Druckbett ungueltig')
    nozzle = float(request['nozzle'])
    if not NOZZLE_RANGE[0] <= nozzle <= NOZZLE_RANGE[1]:
        raise ValueError('Duese ausserhalb 0.2-1.0 mm')
    layer = float(request['layer_h'])
    if not 0.08 <= layer <= nozzle * 0.8:
        raise ValueError('Layerhoehe passt nicht zur Duese')
    max_z = float(request.get('max_z', 100.0))
    if not 0 < max_z <= 500:
        raise ValueError('Max-Hoehe ungueltig')
    return dict(bed=(x0, y0, x1, y1), layer_h=layer, nozzle=nozzle, max_z=max_z)


def build_set_plates(stl_root, out_dir, set_number, request):
    """Write Set-<n>_Platte<k>of<m>.gcode into out_dir. Returns (files, skipped).

    files: [(Path, copies)], skipped: [(part number, count)] - every skipped part
    is named, nothing disappears silently (see r2_set_gcode.plan_plates).
    """
    settings = validate_request(request)
    folder = set_directory(stl_root, set_number)
    name = str(set_number).strip()
    return build(folder, out_dir, name, **settings)
