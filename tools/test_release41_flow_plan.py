#!/usr/bin/env python3
"""Offline FLOW geometry foundation; deliberately NOT a Virtual-SD control test."""
import configparser
from dataclasses import FrozenInstanceError, asdict, replace
import hashlib
import json
import math
from pathlib import Path
import re
import unittest

from r2_flow_plan import (Machine, canonical, freeze, plan, manifest,
                          serialize_preview, bounds)
from test_calibration_and_pause_guards import render_gcode

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT/'tools/fixtures/calibration/flow-test-26.40.cfg.txt'


def machine(**changes):
    values = dict(x_min=0,x_max=235,y_min=0,y_max=235,z_max=250,nozzle=0.4,
                  filament=1.75,max_velocity=300,max_accel=5000,
                  hotend_max=285,bed_max=120)
    return Machine(**dict(values, **changes))


def legacy(spec):
    cfg = configparser.RawConfigParser(interpolation=None)
    cfg.read(FIXTURE)
    p = {'gcode_macro _STATE': {'mode':'idle'},
         'save_variables': {'variables':{}},
         'configfile': {'settings':{'extruder':{'nozzle_diameter':spec.machine.nozzle}}},
         'toolhead': {'max_accel':4000,'axis_maximum':{'x':235,'y':235}},
         'bed_mesh': {'profile_name':'r2','profiles':{'r2':{}}}}
    fields = dict(SIZE=spec.size,HEIGHT=spec.height,LAYER=spec.layer,FLOW=spec.flow,
                  SPEED=spec.speed,EXTRUDER=spec.hotend,BED=spec.bed,ACCEL=spec.accel,
                  WIDTH=spec.width,CENTER_X=spec.center_x,CENTER_Y=spec.center_y)
    return '\n'.join(render_gcode(cfg.get('gcode_macro FLOW_TEST','gcode'),
                                  printer=p, params=fields))


class GeometryTests(unittest.TestCase):
    def test_fixture_is_exact_historical_macro(self):
        cfg = configparser.RawConfigParser(interpolation=None)
        cfg.read(ROOT/'macros/12_maintenance.cfg')
        old = configparser.RawConfigParser(interpolation=None)
        old.read(FIXTURE)
        # The only intentional change is use of the native alias: the public
        # wrapper freezes machine limits during calibration. Keep the historic
        # fixture untouched and require every other byte to match.
        current = cfg.get('gcode_macro FLOW_TEST','gcode')
        historical = old.get('gcode_macro FLOW_TEST','gcode')
        self.assertEqual(1, historical.count('SET_VELOCITY_LIMIT ACCEL={acc}'))
        self.assertEqual(current, historical.replace('SET_VELOCITY_LIMIT ACCEL={acc}',
                                                     'BASE_SET_VELOCITY_LIMIT ACCEL={acc}'))

    def test_legacy_geometry_across_parameter_grid(self):
        cases = [dict(size=size,height=2,flow=flow,speed=60)
                 for size in (10,20,30,55.5,120) for flow in (50,100,170,300)]
        cases += [dict(height=12,layer=lh,width=w,center_x=115,center_y=108)
                  for lh,w in ((0.06,0.4),(0.12,0.46),(0.3,0.6),(0.4,0.8))]
        for params in cases:
            with self.subTest(params=params):
                spec = freeze(machine(),params)
                old = legacy(spec)
                commands = re.findall(r'^\s*G1 X([\d.]+) Y([\d.]+) E([\d.]+) F([\d.]+)',old,re.M)
                walls = [s for s in plan(spec) if s.kind == 'wall']
                self.assertEqual(spec.layers*4,len(commands))
                self.assertEqual(len(commands),len(walls))
                for values, segment in zip(commands,walls):
                    x,y,e,feed = map(float,values)
                    self.assertEqual((x,y,e),(segment.x,segment.y,segment.e))
                    self.assertEqual(feed*(0.5 if segment.layer==1 else 1),segment.feed)
                zs = [float(v) for v in re.findall(r'^\s*G1 Z([\d.]+)',old,re.M)]
                self.assertEqual(zs,[s.z for s in walls[::4]])

    def test_touching_two_mm_brim_independent_bead_oracle(self):
        for width in (0.4,0.46,0.51,0.8):
            spec = freeze(machine(),{'width':width,'size':20,'height':2})
            moves = plan(spec)
            rings = []
            for start in range(0,len(moves),5):
                travel = moves[start]
                if travel.kind != 'brim-travel':
                    break
                ring = moves[start+1:start+5]
                self.assertTrue(all(s.kind=='brim' for s in ring))
                pts = [(travel.x,travel.y)] + [(s.x,s.y) for s in ring]
                self.assertEqual(pts[0],pts[-1])
                distances = [math.dist(a,b) for a,b in zip(pts,pts[1:])]
                self.assertTrue(all(abs(d-distances[0])<1e-8 for d in distances))
                for distance,seg in zip(distances,ring):
                    self.assertAlmostEqual(round(distance*spec.e_per_mm,3),seg.e,places=3)
                rings.append((pts[0][0],pts[0][1]))
            model_x = spec.center_x-spec.size/2
            offsets = sorted(model_x-x for x,_ in rings)
            self.assertAlmostEqual(2,offsets[-1])
            # Center pitch <= bead width means no gap from wall to last ring.
            previous = 0
            for offset in offsets:
                self.assertGreater(offset,previous)
                self.assertLessEqual(offset-previous,width+1e-8)
                previous = offset
            self.assertEqual(math.ceil(2/width),len(rings))

    def test_every_extrusion_on_first_layer_is_half_speed(self):
        spec = freeze(machine(),{'speed':73.5})
        for segment in plan(spec):
            if segment.e>0:
                self.assertEqual(spec.speed*(30 if segment.layer==1 else 60),segment.feed)

    def test_wall_remains_hollow_four_segments(self):
        spec = freeze(machine(),{'height':2})
        segments = plan(spec)
        for layer in range(1,spec.layers+1):
            wall = [s for s in segments if s.kind=='wall' and s.layer==layer]
            self.assertEqual(4,len(wall))
            self.assertEqual(4,len({(s.x,s.y) for s in wall}))
            self.assertTrue(all(s.e>0 for s in wall))
        self.assertTrue(all(s.layer==1 for s in segments if s.kind.startswith('brim')))

    def test_brim_envelope_includes_bead_radius(self):
        spec = freeze(machine())
        x0,y0,x1,y1 = spec.envelope
        self.assertAlmostEqual(spec.size+4+spec.width,x1-x0)
        for segment in plan(spec):
            self.assertTrue(x0+spec.width/2-1e-8 <= segment.x <= x1-spec.width/2+1e-8)
            self.assertTrue(y0+spec.width/2-1e-8 <= segment.y <= y1-spec.width/2+1e-8)

    def test_bed_fit_considers_negative_axis_minimum(self):
        m = machine(x_min=-50,x_max=100,y_min=-50,y_max=100)
        s = freeze(m,{'center_x':0,'center_y':0})
        self.assertLess(s.envelope[0],0)
        with self.assertRaisesRegex(ValueError,'brim'):
            freeze(m,{'center_x':-33,'center_y':0})

    def test_maximum_layer_count_and_truncated_height_are_explicit(self):
        s = freeze(machine(),{'height':80,'layer':0.2})
        self.assertEqual(400,s.layers)
        self.assertLess(len(plan(s)),1700)
        s = freeze(machine(),{'height':2.09,'layer':0.2})
        self.assertEqual(2.0,manifest(s)['actual_height'])
        self.assertEqual(2.09,manifest(s)['parameters']['height'])

    def test_reject_nonfinite_bool_string_and_unsafe_limits(self):
        bad = [dict(size=v) for v in (True,'30',float('nan'),float('inf'),9,121)]
        bad += [dict(height=v) for v in (0,0.5,81,251)]
        bad += [dict(layer=v) for v in (0,0.05,0.8)]
        bad += [dict(flow=v) for v in (49,301)]
        bad += [dict(speed=v) for v in (0,301)]
        bad += [dict(hotend=v) for v in (0,169,281)]
        bad += [dict(bed=v) for v in (-1,116)]
        bad += [dict(accel=v) for v in (0,5001)]
        bad += [dict(width=v) for v in (0,0.3,0.81)]
        bad += [dict(center_x=v) for v in (0,19,230)]
        bad += [dict(center_y=v) for v in (0,19,230)]
        bad += [dict(unexpected=10)]
        for params in bad:
            with self.subTest(params=params), self.assertRaises(ValueError):
                freeze(machine(),params)

    def test_invalid_hardware_never_guessed(self):
        for params in ({'filament':2.85},{'x_max':0},{'max_velocity':0},
                       {'nozzle':0.1},{'z_max':float('nan')},{'bed_max':0}):
            with self.subTest(params=params), self.assertRaises(ValueError):
                machine(**params)

    def test_inputs_detached_and_provenance_frozen(self):
        explicit = {'size':20}
        saved = {'flow_t_flow':150,'flow_t_hotend':215}
        spec = freeze(machine(),explicit,saved)
        digest = manifest(spec)['sha256']
        explicit['size']=60
        saved['flow_t_flow']=300
        self.assertEqual(20,spec.size)
        self.assertEqual(150,spec.flow)
        self.assertEqual(digest,manifest(spec)['sha256'])
        with self.assertRaises(FrozenInstanceError):
            spec.size=100
        sources = json.loads(spec.provenance_json)
        self.assertEqual('explicit',sources['size'])
        self.assertEqual('saved',sources['flow'])
        self.assertEqual('hardware',sources['width'])
        self.assertEqual('legacy-default',sources['speed'])

    def test_explicit_wins_saved_and_bad_saved_rejected(self):
        self.assertEqual(100,freeze(machine(),{'flow':100},{'flow_t_flow':200}).flow)
        with self.assertRaises(ValueError):
            freeze(machine(),saved={'flow_t_flow':float('nan')})

    def test_direct_constructor_cannot_bypass_provenance_validation(self):
        spec = freeze(machine())
        with self.assertRaises(ValueError):
            replace(spec,provenance_json='{}')
        sources = json.loads(spec.provenance_json)
        sources['flow']='guessed-material'
        with self.assertRaises(ValueError):
            replace(spec,provenance_json=canonical(sources))

    def test_receipt_hash_covers_parameters_hardware_geometry_and_sources(self):
        spec = freeze(machine())
        receipt = manifest(spec)
        sha = receipt.pop('sha256')
        self.assertEqual(sha,hashlib.sha256(canonical(receipt).encode()).hexdigest())
        self.assertNotEqual(sha,manifest(freeze(machine(),{'flow':101}))['sha256'])
        self.assertNotEqual(sha,manifest(freeze(machine(x_max=236)))['sha256'])
        # Identical value with a different source remains distinguishable.
        self.assertNotEqual(sha,manifest(freeze(machine(),{'flow':100}))['sha256'])
        self.assertEqual('BLOCKED_INTEGRATION',receipt['status'])

    def test_preview_can_never_execute_even_if_renamed_gcode(self):
        output = serialize_preview(freeze(machine()))
        self.assertTrue(all(line.startswith(';') for line in output.splitlines()))
        self.assertNotIn('\nG1 ',output)
        self.assertIn('NOT A PRINT JOB',output)
        self.assertIn('BLOCKED_INTEGRATION',output)

    def test_l1_speed_and_brim_mutations_are_detectable(self):
        # Small negative mutations exercise the independent acceptance predicates.
        spec = freeze(machine())
        segments = plan(spec)
        first = next(s for s in segments if s.kind=='wall')
        is_slow = lambda s: s.feed <= spec.speed*30
        self.assertTrue(is_slow(first))
        self.assertFalse(is_slow(replace(first,feed=spec.speed*60)))
        gap_ok = lambda offset: offset <= spec.width+1e-8
        self.assertTrue(gap_ok(2/math.ceil(2/spec.width)))
        self.assertFalse(gap_ok(spec.width+0.01))


if __name__ == '__main__':
    unittest.main(verbosity=2)
