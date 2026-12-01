#!/usr/bin/env python3
"""Bricks > Botanicals: validated planning bridge for the supplied 25-plant catalogue.

Original-fidelity is required. Export catalogue/reference audits only while
original identity, inventory, part geometry and assembly are unavailable.
Legacy native R2 adaptations remain preserved but are NOT substitutes and are
no longer automatically generated. Reports never masquerade as print jobs.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import tempfile
from botanicals_modul import BotanicalsManager, HALTUNG_MODIFIKATOREN, LEGO_MASSE
from r2_brick_fit import brick_fit


def export_plan(root, plant='rose', posture='gerade', quantity=1, nozzle=.6,
                layer_h=.16, bed=(0, 0, 220, 220)):
    if isinstance(quantity, bool) or not isinstance(quantity, int) or not 1 <= quantity <= 12:
        raise ValueError('Quantity must be an integer in 1..12')
    if posture not in HALTUNG_MODIFIKATOREN:
        raise ValueError('Unknown plant posture')
    fit = brick_fit(nozzle, layer_h)
    x0, y0, x1, y1 = map(float, bed)
    if not 60 <= x1-x0 <= 1000 or not 60 <= y1-y0 <= 1000:
        raise ValueError('Invalid bed dimensions')
    out = Path(root) / 'Bricks' / 'Botanicals'
    if not out.resolve().is_relative_to(Path(root).resolve()):
        raise ValueError('Botanicals output escapes gcodes root')
    out.mkdir(parents=True, exist_ok=True)
    manager = BotanicalsManager(out, layer_height_mm=layer_h,
                                breite_mm=x1-x0-12, tiefe_mm=y1-y0-12)
    manager.bricks_zielordner = out
    manager.nozzle_mm = nozzle  # caller uses live _gen_nozzle, not a guessed cfg default
    if plant not in manager.katalog:
        raise ValueError('Unknown plant: ' + plant)
    for _ in range(quantity):
        manager.add_job(plant, posture)
    data = manager.export_fuer_hauptskript()
    count = sum(len(manager._teile_pro_job(job)) for job in manager.warteschlange)
    actual = sum(len(p['bauteile']) for p in data['platten'])
    if count != actual:
        raise ValueError('Planner dropped parts; refusing incomplete plan')
    parts = Counter((t.teil_nr, t.name, t.farbe) for job in manager.warteschlange
                    for t in manager._teile_pro_job(job))
    data.update(schema='r2-botanicals-plan/2', plant=plant, posture=posture,
                quantity=quantity, shared_brick_fit=fit, print_ready=False,
                plate_origin_mm=[x0+6, y0+6],
                geometry_status='MISSING: catalogue envelopes are not printable part geometry',
                missing_geometry=[dict(number=k[0], name=k[1], color=k[2], count=n)
                                  for k, n in parts.items()],
                limitations=['No leaf/clip/ball joint meshes supplied; no substitute boxes generated.',
                             'Print-by-object clearances are NOT certified: plan must be sliced by layer.',
                             'Fin-support/brim fields are intentions, not generated supports.',
                             'Clutch strength needs physical fit coupons; data are not measured fit evidence.'])
    # No suffix .gcode and no auto-selection. Exclusive directory keeps old runs.
    run = Path(tempfile.mkdtemp(prefix=plant+'-', dir=out))
    from r2_botanical_reference import reference_audit
    audit = reference_audit(plant, posture, quantity)
    (run/'reference-audit.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2)+'\n')
    data['original_fidelity'] = {'required':True, 'status':'BLOCKED_REFERENCE',
                                 'report':'reference-audit.json', 'substitutions_allowed':False,
                                 'original_set_or_model':None,
                                 'original_inventory_verified':False,
                                 'same_assembled_result_verified':False}
    data['legacy_native_models'] = {'automatic_export':False,
                                    'accepted_as_original_replica':False,
                                    'existing_outputs':'preserved, not renamed or deleted'}
    dest = run / 'plan.json';dest.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')
    lines = ['BOTANICALS - ORIGINAL REPLICA BLOCKED / NOT PRINT READY', manager.katalog[plant].name,
             f'Posture: {posture}; quantity: {quantity}; nozzle: {nozzle:g} mm',
             'Exact original set/model, authoritative inventory and part geometry required.',
             'Catalogue is an adapted draft, not a verified original-set build.',
             'No native R2 substitutes generated. See reference-audit.json.',
             'Body clearance and stud data imported; clutch test still required.', 'BILL OF MATERIALS:']
    lines += [f'{n}x {k[0]} {k[1]} ({k[2]})' for k,n in parts.items()]
    lines += ['ASSEMBLY INTENT (not verified geometry):']
    lines += ['PART ACCOUNTING ONLY - original connections/positions unverified.']
    for group in audit['catalogue_role_groups']:
        lines.append(group['role']+': '+', '.join(str(t['count'])+'x '+t['part_id']+' ('+t['color']+')' for t in group['parts']))
    import textwrap
    lines=[wrapped for line in lines for wrapped in (textwrap.wrap(line, width=83) or [''])]
    (run/'assembly.pdf').write_bytes(manager._baue_minimal_pdf(lines))
    return dest, data


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', required=True);p.add_argument('--plant',default='rose')
    p.add_argument('--posture',default='gerade');p.add_argument('--quantity',type=int,default=1)
    p.add_argument('--nozzle',type=float,default=.6);p.add_argument('--layer',type=float,default=.16)
    a=p.parse_args();path,_=export_plan(a.out,a.plant,a.posture,a.quantity,a.nozzle,a.layer)
    print('Original replica BLOCKED - catalogue/reference audit only, no substitute STL:', path)


if __name__=='__main__':
    main()
