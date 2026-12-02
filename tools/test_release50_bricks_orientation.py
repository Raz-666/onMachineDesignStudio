#!/usr/bin/env python3
"""Six-axis orientation tested against actual extrusion bytes, never hardware."""
from copy import deepcopy
import ast
import json
import math
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from shapely.geometry import box,LineString
import r2_bricks_orientation as o
import r2_bricks_gcode as g
from r2_catalog import CatalogError,Store
import r2_catalog_service as service
from test_release49_bricks_gcode import prism,source,basket,settings,extrusion
from test_release40_catalogues import config,render,macro_printer


def cup():
    return prism(box(0,0,16,16).difference(box(2,2,14,14)),0,1.6)+prism(box(0,0,16,16),1.6,2)


def choose(mesh,mode='AUTO',**kw):
    args=dict(layer_h=.2,nozzle=.4,bed=[0,0,220,220],max_z=250,material='PLA',mode=mode)
    return o.choose(mesh,**(args|kw))


def apply(matrix,p):return tuple(sum(row[j]*p[j] for j in range(3)) for row in matrix)


def determinant(m):
    return sum(m[0][i]*(m[1][(i+1)%3]*m[2][(i+2)%3]-m[1][(i+2)%3]*m[2][(i+1)%3]) for i in range(3))


class OrientationTests(unittest.TestCase):
    def test_six_rotations_are_rigid_positive_and_never_mutate_sources(self):
        mesh=prism(box(-2,-1,7,4),-3,5);before=deepcopy(mesh)
        self.assertEqual(len(o.ROTATIONS),6)
        for matrix in o.ROTATIONS.values():
            self.assertEqual(determinant(matrix),1)
            transformed=o.rotate(mesh,matrix)
            for a,b in zip(mesh,transformed):
                for i in range(3):self.assertAlmostEqual(math.dist(a[i],a[(i+1)%3]),math.dist(b[i],b[(i+1)%3]))
            self.assertEqual(abs(sum(matrix[i][2] for i in range(3))),1)
        self.assertEqual(mesh,before)

    def test_actual_support_failure_can_be_rotated_not_replaced(self):
        mesh=cup()
        with self.assertRaises(CatalogError):choose(mesh,'ORIGINAL',material='ABS')
        p,proof=choose(mesh,material='ABS')
        self.assertEqual(proof['selected'],'Z_NEG');self.assertEqual(len(p['layers']),10)
        self.assertTrue(proof['search_complete']);self.assertEqual(proof['tested_candidates'],6)
        self.assertEqual(max(l['bridge_mm'] for l in p['layers']),0)
        self.assertEqual(proof['matrix'],[[1,0,0],[0,-1,0],[0,0,-1]])
        self.assertFalse(proof['scaled']);self.assertFalse(proof['reflected'])

    def test_auto_uses_bed_and_real_z_limits_before_selecting(self):
        mesh=prism(box(0,0,20,4),0,4)
        with self.assertRaises(ValueError):choose(mesh,'ORIGINAL',bed=[0,0,26,26])
        p,proof=choose(mesh,bed=[0,0,26,26],max_z=25)
        self.assertEqual(proof['selected'],'X_POS');self.assertAlmostEqual(p['height'],20)
        with self.assertRaises(CatalogError):choose(mesh,bed=[0,0,26,26],max_z=10)

    def test_auto_scores_contact_and_remains_deterministic(self):
        mesh=prism(box(0,0,8,6),0,2)
        first=choose(mesh)[1]
        self.assertEqual(first['selected'],'ORIGINAL')
        self.assertEqual(first,choose(mesh)[1])
        good=[a for a in first['attempts'] if a['eligible']]
        self.assertEqual(max(a['contact_area_mm2'] for a in good),48)

    def test_explicit_pose_is_not_silently_changed_when_invalid(self):
        mesh=cup()
        with self.assertRaises(CatalogError):choose(mesh,'X_POS',material='ABS')
        with self.assertRaises(CatalogError):choose(mesh,'GUESS')
        p,receipt=choose(mesh,'Z_NEG',material='ABS')
        self.assertEqual(receipt['selected'],'Z_NEG');self.assertEqual(receipt['tested_candidates'],1)

    def test_bounded_search_reports_incomplete_without_claiming_optimality(self):
        mesh=prism(box(0,0,8,6),0,2)
        # Exactly one full candidate fits this deliberately tiny test budget.
        work=len(mesh)*(10+4)
        with patch.object(o,'MAX_SEARCH_WORK',work):
            _,receipt=choose(mesh)
        self.assertEqual(receipt['selected'],'ORIGINAL')
        self.assertFalse(receipt['search_complete'])
        self.assertEqual(sum(a['eligible'] for a in receipt['attempts']),1)
        self.assertLessEqual(receipt['estimated_triangle_section_tests'],work)
        with patch.object(o,'MAX_SEARCH_WORK',0):
            with self.assertRaises(CatalogError):choose(mesh)

    def test_no_empty_nonnumeric_or_oversized_mesh_and_cancel_is_not_a_failed_pose(self):
        for mesh in ([],[[(float('nan'),0,0)]*3],[[(0,0)]*3]):
            with self.assertRaises(CatalogError):choose(mesh)
        mesh=prism(box(0,0,8,6),0,2)
        with self.assertRaises(InterruptedError):choose(mesh,tick=lambda:(_ for _ in ()).throw(InterruptedError()))
        import r2_postproc as pp
        with self.assertRaises(pp._JobCancelled):choose(mesh,tick=lambda:(_ for _ in ()).throw(pp._JobCancelled('STOP')))
        with self.assertRaises(CatalogError):choose(mesh,max_moves=1)

    def test_missing_geometry_dependency_is_not_hidden_as_six_failed_poses(self):
        with patch.object(g,'geometry_api',side_effect=CatalogError('dependency absent')):
            with self.assertRaisesRegex(CatalogError,'dependency absent'):choose(prism(box(0,0,8,6)))

    def test_source_to_bed_composes_rigid_placement_for_all_rotations(self):
        mesh=prism(box(-3,-2,9,5),-4,6)
        for matrix in o.ROTATIONS.values():
            bb=o.bounds(o.rotate(mesh,matrix));lo,hi=bb
            for rotated in (False,True):
                pose=o.source_to_bed(matrix,bb,dict(x=7,y=11,rotated=rotated),2)
                self.assertEqual(determinant(pose['matrix']),1)
                vertices=[tuple(a+b for a,b in zip(apply(pose['matrix'],p),pose['translation_mm'])) for t in mesh for p in t]
                limits=[[min(p[i] for p in vertices) for i in range(3)],[max(p[i] for p in vertices) for i in range(3)]]
                self.assertEqual(limits[0],[9,13,0])
                self.assertEqual(limits[1],[9+hi[1 if rotated else 0]-lo[1 if rotated else 0],13+hi[0 if rotated else 1]-lo[0 if rotated else 1],hi[2]-lo[2]])


class OutputTests(unittest.TestCase):
    def test_rotated_source_to_real_gcode_preserves_internal_cavity_in_both_copies(self):
        with tempfile.TemporaryDirectory() as d:
            rows=basket(2);before=deepcopy(rows)
            files=g.build(source(cup()),rows,d,**(settings()|dict(material='ABS',orientation='AUTO')))
            report=json.loads(Path(files[-1]).read_text());text=Path(files[0]).read_text()
            self.assertEqual(rows,before);self.assertEqual(report['parts'][0]['print_orientation']['selected'],'Z_NEG')
            instances=report['plates'][0]['instances'];self.assertEqual(len(instances),2)
            moves=list(extrusion(text));self.assertGreater(len(moves),100)
            for instance in instances:
                transform=instance['source_to_bed'];matrix=transform['matrix'];shift=transform['translation_mm']
                self.assertEqual(determinant(matrix),1)
                def inverse(x,y,z):
                    v=[a-b for a,b in zip((x,y,z),shift)]
                    return tuple(sum(matrix[j][i]*v[j] for j in range(3)) for i in range(3))
                void_checks=0
                for move in moves:
                    if move['obj']!=instance['name'] or move['kind']=='BRIM':continue
                    a,b=[inverse(*p,move['z']-.1) for p in (move['a'],move['b'])]
                    self.assertTrue(all(-.002<=p[0]<=16.002 and -.002<=p[1]<=16.002 and -.002<=p[2]<=2.002 for p in (a,b)))
                    if a[2]<1.6-1e-5:
                        self.assertLess(LineString([a[:2],b[:2]]).intersection(box(2.01,2.01,13.99,13.99)).length,.001)
                        void_checks+=1
                self.assertGreater(void_checks,100)
            self.assertNotIn('M106 S255',text)
            self.assertIn('PRINT_START MATERIAL=ABS',text);self.assertTrue(text.rstrip().endswith('PRINT_END'))
            self.assertEqual(text.count('EXCLUDE_OBJECT_DEFINE'),2)
            self.assertTrue(all(v['feed']<=1200 for v in moves if v['z']==.2))
            self.assertFalse(report['autostart'])

    def test_failed_pose_or_cancel_never_publishes_a_partial_job(self):
        with tempfile.TemporaryDirectory() as d:
            for mode in ('X_POS','BAD'):
                with self.assertRaises(CatalogError):g.build(source(cup()),basket(),d,**(settings()|dict(material='ABS',orientation=mode)))
                self.assertEqual(list(Path(d).rglob('*.gcode')),[])
            with self.assertRaises(InterruptedError):g.build(source(cup()),basket(),d,**settings(),orientation='AUTO',tick=lambda:(_ for _ in ()).throw(InterruptedError()))
            self.assertEqual(list(Path(d).rglob('*.gcode')),[])

    def test_old_requests_stay_original_new_modes_are_strict_and_queued_frozen(self):
        self.assertEqual(g.parse_request(repr(settings())),settings())
        request=settings()|dict(orientation='AUTO')
        self.assertEqual(g.parse_request(repr(request)),request)
        for value in ('DROP',1,{},None):
            with self.assertRaises(CatalogError):g.parse_request(repr(settings()|dict(orientation=value)))
        vals=dict(catalog_nonce=1,catalog_action='gcode',catalog_gcode_request=repr(request))
        queued=[];state={}
        service.poll(state,vals,'unused',lambda *a,**kw:queued.append((a,kw)),lambda _:None)
        vals['catalog_nonce']=2;service.poll(state,vals,'unused',lambda *a,**kw:queued.append((a,kw)),lambda _:None)
        vals['catalog_gcode_request']=repr(settings()|dict(orientation='ORIGINAL'))
        with patch.object(service,'run_action',return_value=[]) as run:
            queued[0][0][2]();self.assertEqual(run.call_args[0][0]['catalog_gcode_request'],repr(request))
        self.assertEqual(queued[0][1]['ram_min'],180)

    def test_service_uses_orientation_snapshot_without_autoselect(self):
        with tempfile.TemporaryDirectory() as d:
            store=Store(Path(d)/'catalog');push=[]
            try:
                token=service.put_token(store.root,'snapshots',dict(domain='bricks',parts=basket()))
                files=service.run_action(dict(catalog_action='gcode',catalog_snapshot=token,
                    catalog_gcode_request=repr(settings()|dict(orientation='AUTO',material='ABS'))),d,push.append,store=store,http=source(cup()))
                report=json.loads(Path(files[-1]).read_text())
                self.assertEqual(report['parts'][0]['print_orientation']['selected'],'Z_NEG')
                for cmd in ('M23','M24','SDCARD_PRINT_FILE','PRINT_START'):
                    self.assertNotIn(cmd,'\n'.join(push))
                self.assertIn('pending VALUE=False','\n'.join(push))
            finally:store.close()

    def test_lcd_orientation_edit_is_inert_and_changed_pose_rearms_confirmation(self):
        cfg=config('menus/lcd_menues.cfg')
        menu=cfg['menu __main __gen __bricks __online __jobs __orientation']['gcode']
        self.assertIn('SAVE_VARIABLE VARIABLE=catalog_gcode_orientation',menu)
        for cmd in ('CATALOG_GCODE','CATALOG_ACTION','PRINT_START','G28'):self.assertNotIn(cmd,menu)
        macro=config('macros/19_bricks.cfg')['gcode_macro CATALOG_GCODE']['gcode']
        printer=macro_printer()
        printer['configfile']=dict(settings=dict(extruder=dict(nozzle_diameter=.4,filament_diameter=1.75),printer=dict(max_velocity=120,max_accel=1500)))
        printer['gcode_macro _R2_CONFIG']=dict(bed_min_x=0,bed_min_y=0,bed_max_x=220,bed_max_y=220)
        printer['toolhead']=dict(axis_minimum=dict(x=0,y=0),axis_maximum=dict(x=220,y=220,z=250),max_velocity=120,max_accel=1500)
        first=render(macro,printer,dict(CONFIRM='1'))
        request=ast.literal_eval(re.search(r'VARIABLE=gcode_arm VALUE="(.+)"',first)[1]);self.assertEqual(request['orientation'],'ORIGINAL')
        printer['gcode_macro _CATALOG_UI']['gcode_arm']=request
        printer['gcode_macro _STATE']['gen_arm']='cat_bricks_gcode_'+'b'*64
        self.assertIn('CATALOG_ACTION DOMAIN=bricks ACTION=gcode',render(macro,printer,dict(CONFIRM='1')))
        printer['save_variables']['variables']['catalog_gcode_orientation']='AUTO'
        changed=render(macro,printer,dict(CONFIRM='1'))
        self.assertIn('_GEN_ARM',changed);self.assertNotIn('CATALOG_ACTION DOMAIN',changed)


if __name__=='__main__':unittest.main(verbosity=2)
