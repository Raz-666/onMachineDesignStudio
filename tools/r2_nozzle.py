"""Numeric nozzle/layer contract for direct Bricks and Blocks printing.

This describes a configured physical nozzle, not a software nozzle swap.
Geometry, source identity, support and resource checks remain separate gates.
"""
import math


def print_profile(nozzle, layer_h=None):
    if type(nozzle) not in (int, float) or not math.isfinite(nozzle) or not .2 <= nozzle <= 1.0:
        raise ValueError('Duese muss endlich und 0.2..1.0 mm sein')
    maximum = min(.32, nozzle * .8)
    if layer_h is None:
        layer_h = .12 if nozzle < .25 else .2
    if type(layer_h) not in (int, float) or not math.isfinite(layer_h) or not .08 <= layer_h <= maximum:
        raise ValueError('Schichthoehe muss 0.08..%g mm fuer Duese %g sein' % (maximum, nozzle))
    return dict(nozzle=float(nozzle), layer_h=float(layer_h), width=nozzle * 1.08,
                max_layer_h=maximum)


def configured_nozzle(gcodes_directory):
    """Strict host read with bounded includes; no guessed 0.4/0.6 fallback.

    For the watcher/toolchain, not a physical nozzle sensor. Direct library
    callers may still supply an explicit nozzle to make_print.
    """
    from pathlib import Path
    from r2_machine import load_machine_profile
    path=Path(gcodes_directory).resolve().parent/'config'/'printer.cfg'
    machine=load_machine_profile(path)
    extruder=machine.get('extruder') or {}
    nozzle=extruder.get('nozzle_diameter_mm')
    return print_profile(nozzle)['nozzle']
