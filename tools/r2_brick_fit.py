"""Shared nozzle-dependent fit, derived from the supplied Botanicals module.

Nominal data are a design input, not a measured guarantee of clutch strength.
Tube/axle geometry not present in the upload retains the existing dimensions.
"""
import math
from botanicals_modul import LEGO_MASSE, berechne_druck_toleranzen


def brick_fit(nozzle=0.6, layer_h=0.2):
    nozzle, layer_h = float(nozzle), float(layer_h)
    if not math.isfinite(nozzle) or not .2 <= nozzle <= 1.2:
        raise ValueError('Fit profile requires nozzle 0.2..1.2 mm')
    if not math.isfinite(layer_h) or not .08 <= layer_h <= nozzle * .8:
        raise ValueError('Fit profile requires layer 0.08..0.8*nozzle')
    p = berechne_druck_toleranzen(nozzle, layer_h)
    return dict(pitch=LEGO_MASSE['stud_pitch_mm'], brick_h=LEGO_MASSE['brick_height_mm'],
                plate_h=LEGO_MASSE['plate_height_mm'], stud_h=LEGO_MASSE['stud_height_mm'],
                stud_d=p['noppe_aussen_eff_mm'], stud_wall=p['wand_min_mm'],
                body_play=p['passung_spiel_mm'], wall=p['wand_empfohlen_mm'],
                bar_d=LEGO_MASSE['bar_diameter_mm'], pin_hole_d=LEGO_MASSE['pin_hole_diameter_mm'],
                axle_d=LEGO_MASSE['axle_diameter_mm'])
