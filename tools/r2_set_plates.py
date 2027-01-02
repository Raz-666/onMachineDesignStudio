"""Watcher-side adapter: LEGO set -> G-code plates (tools/r2_set_gcode.py).

Runs only in the watcher Python (needs shapely and numpy). It must never be
imported by the Klipper-side queue intake, which runs inside Klippy and may not
load watcher dependencies. Parts come from the catalogue itself (set inventory
+ LDraw geometry), so no separate export folder is needed. Nothing is started,
heated or homed here; the caller decides where the files go.
"""
import re

from r2_set_gcode import build_parts

SET_NUMBER = re.compile(r'[0-9]{3,6}(-[0-9]{1,2})?')
NOZZLE_RANGE = (0.2, 1.0)
FIT_MM = 0.2  # Passung: each axis 0.2 mm smaller than the LDraw geometry (as in the earlier export)


def validate_set_number(set_number):
    text = str(set_number).strip()
    if not SET_NUMBER.fullmatch(text):
        raise ValueError('Set-Nummer ungueltig (Format 10280-1)')
    return text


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


def fit_tris(tris, fit=FIT_MM):
    """Shrink every axis by `fit` mm around the bounding-box centre."""
    pts = [p for t in tris for p in t]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    scale = []
    for i in range(3):
        size = hi[i] - lo[i]
        if size <= fit:
            raise ValueError('Teil kleiner als die Passung')
        scale.append((size - fit) / size)
    centre = [(lo[i] + hi[i]) / 2 for i in range(3)]
    return [tuple(tuple(centre[i] + (p[i] - centre[i]) * scale[i] for i in range(3)) for p in t)
            for t in tris]


def catalog_parts(store, http, set_number, tick=lambda: None):
    """[(part number, count, triangles)] plus [(part number, count)] that have no geometry.

    Spare parts are not part of the build and are left out. Colours are ignored:
    the set prints in one colour.
    """
    import lego_rebrickable_ldraw_catalog as lego
    from r2_catalog import CatalogError
    records = lego.inventory(store, http, set_number)
    totals, order = {}, []
    for rec in records:
        if rec.get('is_spare'):
            continue
        number = rec['part']['part_num']
        if number not in totals:
            totals[number] = 0
            order.append(number)
        totals[number] += int(rec['quantity'])
    parts, skipped = [], []
    for number in order:
        try:
            tris, _ = lego.part_mesh(http, dict(part_num=number), tick)
            parts.append((number, totals[number], fit_tris(tris)))
        except (CatalogError, ValueError):
            skipped.append((number, totals[number]))
    return parts, skipped


def build_set_plates(store, http, out_dir, set_number, request, tick=lambda: None):
    """Write Set-<n>_Platte<k>of<m>.gcode into out_dir. Returns (files, skipped).

    files: [(Path, copies)]. skipped: [(part number, count)], every one named.
    """
    number = validate_set_number(set_number)
    settings = validate_request(request)
    parts, missing = catalog_parts(store, http, number, tick)
    if not parts:
        raise ValueError('Set %s: keine druckbaren Teile' % number)
    files, skipped = build_parts(parts, out_dir, number, **settings)
    return files, skipped + missing
