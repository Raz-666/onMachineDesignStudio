#!/usr/bin/env python3
"""Independent extrusion/holes/quantities/FIFO/publication oracles (no hardware).

LDraw test geometry is generated here, not alleged to be a catalogue original.
The pinned real 3001 proof is separately recorded in verification-26.49.
"""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from shapely.geometry import Polygon, LineString, box
from shapely.ops import triangulate, unary_union
import r2_bricks_gcode as g
from r2_catalog import CatalogError,Store
import r2_catalog_service as service
import lego_rebrickable_ldraw_catalog as lego
import r2_postproc as pp
from test_release40_catalogues import FakeHTTP,macro_printer
from test_release40_catalogues import config,render


def prism(shape,z0=0,z1=1):
    mesh=[]
    for poly in g.polygons(shape):
        # Boolean GEOS polygons can be CW. Fixture prisms need outward BFC
        # winding too; do not rely on the old even/odd fast-path accepting
        # inverted walls around cavities. This changes tests, not originals.
        from shapely.geometry.polygon import orient
        poly=orient(poly,sign=1.)
        for ring in [poly.exterior,*poly.interiors]:
            for a,b in zip(list(ring.coords),list(ring.coords)[1:]):
                p,q=(a[0],a[1],z0),(b[0],b[1],z0)
                r,s=(b[0],b[1],z1),(a[0],a[1],z1)
                mesh.extend([[p,q,r],[p,r,s]])
        for t in triangulate(poly):
            if not poly.covers(t):continue
            a,b,c=list(t.exterior.coords)[:3]
            mesh.extend([[(x,y,z0) for x,y in (a,c,b)],[(x,y,z1) for x,y in (a,b,c)]])
    return mesh


def ldraw(mesh):
    # Exact inverse of the production LDU -> print-mm transform.
    return ('0 Test geometry, generated in test, not a catalogue part\n0 BFC CERTIFY CCW\n'+''.join(
        '3 16 '+' '.join('%.8f'%v for x,y,z in tri for v in (x/.4,-z/.4,y/.4))+'\n' for tri in mesh)).encode()


def source(mesh):
    return FakeHTTP({lego.BASE+'parts/fixture/':dict(external_ids={'LDraw':['fixture']})},
        {'https://library.ldraw.org/library/official/parts/fixture.dat':ldraw(mesh)})


def basket(count=1,color=4):
    return [dict(id='fixture',quantity=count,color=color,data=dict(part_num='fixture',color_id=color,color_rgb='C91A09'))]


def settings():
    return dict(bed=[0,0,220,220],nozzle=.4,layer_h=.2,material='PLA',max_z=250.,max_velocity=120.,max_accel=1500.,filament=1.75)


def extrusion(text):
    """Read ACTUAL G0/G1 endpoints, not manifest/toolpath-plan counts."""
    x=y=z=None;obj=None;kind=None
    for line in text.splitlines():
        if line.startswith('EXCLUDE_OBJECT_START'):obj=line.split('NAME=')[1]
        if line.startswith('APPLY_TYPE'):kind=line.split('TYPE=')[1]
        if not re.match(r'G[01] ',line):continue
        a={k:float(v) for k,v in re.findall(r'\b([XYZEF])(-?[0-9.]+)',line)}
        old=(x,y);x=a.get('X',x);y=a.get('Y',y);z=a.get('Z',z)
        if a.get('E',0)>0 and 'X' in a and 'Y' in a:
            yield dict(a=old,b=(x,y),z=z,e=a['E'],feed=a['F'],obj=obj,kind=kind)


class SectionTests(unittest.TestCase):
    def test_concave_material_and_nested_holes_not_convex_hull(self):
        shape=box(0,0,12,12).difference(box(2,2,10,10)).union(box(14,0,18,4))
        cut=g.section(prism(shape),.1)
        self.assertLess(cut.symmetric_difference(shape).area,1e-8)
        p=g.plan(prism(shape),.2,.4)
        for layer in p['layers']:
            for path in layer['walls']+layer['fill']:
                self.assertTrue(shape.buffer(1e-7).covers(LineString(path)))
        self.assertEqual(sum(len(p.interiors) for p in g.polygons(cut)),1)

    def test_open_duplicate_self_intersect_and_small_detail_fail(self):
        mesh=prism(box(0,0,10,10))
        with self.assertRaises(CatalogError):g.plan(mesh[1:],.2,.4)
        with self.assertRaises(CatalogError):g.plan(mesh+[mesh[0]],.2,.4)
        with self.assertRaises(CatalogError):g.plan(prism(box(0,0,.2,10)),.2,.4)
        bad=[[(float('nan'),0,0)]*3]
        with self.assertRaises(CatalogError):g.plan(bad,.2,.4)

    def test_overhang_floating_and_long_bridge_fail_anchored_roof_passes(self):
        ring=box(0,0,12,12).difference(box(2,2,10,10))
        mesh=prism(ring,0,2)+prism(box(0,0,12,12),2,2.4)
        p=g.plan(mesh,.2,.4)
        self.assertGreater(max(l['bridge_mm'] for l in p['layers']),7)
        long=prism(box(0,0,30,30).difference(box(2,2,28,28)),0,2)+prism(box(0,0,30,30),2,2.4)
        with self.assertRaises(CatalogError):g.plan(long,.2,.4)
        floating=prism(box(0,0,4,4),0,1)+prism(box(10,0,14,4),1,2)
        with self.assertRaises(CatalogError):g.plan(floating,.2,.4)

    def test_missing_horizontal_source_faces_never_get_invented_caps(self):
        mesh=prism(box(0,0,8,8))
        no_top=[t for t in mesh if not all(p[2]==1 for p in t)]
        with self.assertRaisesRegex(CatalogError,'Quellflaeche'):g.plan(no_top,.2,.4)

    def test_budgets_and_cancel(self):
        mesh=prism(box(0,0,4,4))
        with patch.object(g,'MAX_WORK',1):
            with self.assertRaises(CatalogError):g.plan(mesh,.2,.4)
        with self.assertRaises(InterruptedError):g.plan(mesh,.2,.4,lambda:(_ for _ in ()).throw(InterruptedError()))


class GcodeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.ring=box(0,0,12,12).difference(box(2,2,10,10))
        self.http=source(prism(self.ring))
    def tearDown(self):self.tmp.cleanup()
    def build(self,rows=None,**kw):
        return g.build(self.http,rows or basket(),self.root,**(settings()|kw))

    def test_real_source_parser_to_extrusion_holes_e_volume_and_brim(self):
        files=self.build(basket(2));text=Path(files[0]).read_text();m=json.loads(Path(files[-1]).read_text())
        moves=list(extrusion(text));self.assertGreater(len(moves),100)
        self.assertEqual(len(m["plates"]),1);instances=m['plates'][0]['instances'];self.assertEqual(len(instances),2)
        self.assertEqual({v['obj'] for v in moves},{'BRICK_1','BRICK_2'})
        for instance in instances:
            pos=instance['placement'];pad=g.BRIM_MM+.432
            def world(shape):
                from shapely.affinity import affine_transform
                return affine_transform(shape,[0,-1,1,0,pos['x']+pad+12,pos['y']+pad] if pos['rotated'] else [1,0,0,1,pos['x']+pad,pos['y']+pad])
            material=world(self.ring);hole=world(box(2.01,2.01,9.99,9.99))
            objmoves=[v for v in moves if v['obj']==instance['name']]
            for move in objmoves:
                segment=LineString([move['a'],move['b']]);length=segment.length
                self.assertAlmostEqual(move['e']*pp.FIL_AREA,length*.2*.432,delta=.001)
                if move['kind']=='BRIM':self.assertLess(segment.intersection(material.buffer(-.01)).length,.01)
                else:
                    self.assertLess(segment.intersection(hole).length,1e-5)
                    self.assertTrue(material.buffer(.002).covers(segment))
                if abs(move['z']-.2)<1e-6:self.assertLessEqual(move['feed'],1200)
                self.assertTrue(0<=move['b'][0]<=220 and 0<=move['b'][1]<=220)
            brims=[LineString([v['a'],v['b']]).buffer(.216) for v in objmoves if v['kind']=='BRIM']
            adhesion=unary_union(brims)
            self.assertLess(adhesion.distance(material),.003)
            self.assertTrue(1<max(adhesion.bounds[2]-material.bounds[2],adhesion.bounds[3]-material.bounds[3])<2)
        proof=m['parts'][0]['geometry'];self.assertEqual(proof['ldraw'],'fixture.dat')
        self.assertEqual(proof['dependencies']['parts/fixture.dat']['sha256'],hashlib.sha256(ldraw(prism(self.ring))).hexdigest())
        self.assertEqual(m['plates'][0]['gcode_sha256'],hashlib.sha256(Path(files[0]).read_bytes()).hexdigest())
        self.assertIn('PRINT_START MATERIAL=PLA',text);self.assertTrue(text.rstrip().endswith('PRINT_END'))
        self.assertIn('LAYER_MARK',text);self.assertIn('M83',text)
        self.assertTrue(pp._is_gen_name(Path(files[0]).name))

    def test_colors_are_real_separate_plate_jobs_not_rgb_metadata(self):
        files=self.build(basket(2,4)+basket(1,14));m=json.loads(Path(files[-1]).read_text())
        self.assertEqual(len(files),3)
        self.assertEqual([(p['requested_color'],len(p['instances'])) for p in m['plates']],[('4',2),('14',1)])
        for f in files[:-1]:self.assertIn('PRINT_START',Path(f).read_text())
        self.assertFalse(m['autostart'])

    def test_small_bed_overflow_z_and_nozzle_fail_without_output(self):
        for options in [dict(bed=[0,0,20,20]),dict(max_z=.5),dict(nozzle=2),dict(filament=2.85)]:
            with self.assertRaises((CatalogError,ValueError)):self.build(**options)
            self.assertEqual(list(self.root.rglob('*.gcode')),[])

    def test_multi_plate_cancel_removes_all_staging_not_old_output(self):
        old=self.build()
        def snapshot():
            return {p.relative_to(self.root):p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        before=snapshot()
        old_manifest=json.loads(Path(old[-1]).read_text())
        previews=[]
        for record in old_manifest['plates']:
            if record.get('preview_file'):
                preview=Path(old[-1]).parent/record['preview_file']
                self.assertTrue(preview.read_bytes().startswith(b'\x89PNG\r\n\x1a\n'))
                self.assertEqual(record['preview_sha256'],hashlib.sha256(preview.read_bytes()).hexdigest())
                previews.append(preview)
        self.assertTrue(previews)  # exercise the .png.gcode distinction
        plate_paths={Path(path).relative_to(self.root) for path in old[:-1]}
        self.assertEqual(plate_paths,{p for p in before if str(p).endswith('.gcode') and not str(p).endswith('.png.gcode')})
        hit=[]
        def tick():
            stages=list(self.root.glob('Bricks/.original-gcode-*'))
            if any(list(p.rglob('*.r2tmp')) for p in stages):
                hit.append(True)
                raise InterruptedError('STOP')
        with self.assertRaises(InterruptedError):self.build(basket(2),tick=tick)
        self.assertTrue(hit)  # cancellation really occurred during staging
        self.assertEqual(before,snapshot())  # includes manifest, plan and previews byte-for-byte
        self.assertEqual(list(self.root.glob('Bricks/.original-gcode-*')),[])
        self.assertFalse(list(self.root.rglob('*.r2tmp')))
        self.assertFalse(list(self.root.rglob('.r2-preview-*')))

    def test_no_clobber_empty_existing_directory_and_version_names(self):
        existing=self.root/'Bricks/OriginalGcode-V0001';existing.mkdir(parents=True)
        files=self.build();self.assertIn('OriginalGcode-V0002',files[0]);self.assertTrue(existing.is_dir())
        self.assertEqual(list(existing.iterdir()),[])

    def test_decorated_geometry_is_rejected_not_substituted(self):
        for proof in [dict(texture_mapping_present=True),dict(fixed_face_palette={'4':'#FFFFFF'})]:
            with self.subTest(proof=proof),patch.object(lego,'part_mesh',return_value=(prism(self.ring),proof)):
                with self.assertRaises(CatalogError):self.build()
        self.assertEqual(list(self.root.rglob('*.gcode')),[])

    def test_missing_later_source_reports_partial_without_substitution(self):
        import csv
        from r2_bricks_job import BricksJobError,build as whole_build
        self.http.pages[lego.BASE+'parts/missing/']=dict(external_ids={'LDraw':['missing']})
        rows=basket()+[dict(id='missing',quantity=2,color=4,data={'part_num':'missing'})]
        frozen=deepcopy(rows)
        files=self.build(rows)
        manifest_path=Path(files[-1]);manifest=json.loads(manifest_path.read_text())
        self.assertEqual(frozen,rows)
        self.assertFalse(manifest['complete_parts_list'])
        self.assertFalse(manifest['autostart'])
        self.assertFalse(manifest['quantity_check']['exact'])
        self.assertEqual((3,1,2,1),tuple(manifest['quantity_check'][k] for k in
                         ('requested_instances','generated_instances','requested_rows','generated_rows')))
        self.assertEqual([],manifest['failed_parts'])
        omitted=manifest['missing_parts']
        self.assertEqual(1,len(omitted))
        self.assertEqual((2,'missing','4',2),tuple(omitted[0][k] for k in ('position','part','color','quantity')))
        self.assertIn('no substitute',omitted[0]['reason'])
        self.assertEqual(['fixture'],[part['id'] for part in manifest['parts']])
        instances=[instance for plate in manifest['plates'] for instance in plate['instances']]
        self.assertEqual([('fixture','4',1)],[(i['part'],i['color'],i['copy']) for i in instances])
        self.assertEqual(len(manifest['plates']),len(files)-1)
        for path,plate in zip(files[:-1],manifest['plates']):
            self.assertTrue(Path(path).is_file())
            self.assertEqual(plate['gcode_sha256'],hashlib.sha256(Path(path).read_bytes()).hexdigest())
            self.assertTrue(plate['extrusion_check']['exact'])
        with (manifest_path.parent/'BOM.csv').open(newline='') as stream:
            bom=list(csv.DictReader(stream))
        self.assertEqual([('fixture','1','1'),('missing','2','0')],
                         [(r['part'],r['requested'],r['generated']) for r in bom])
        plan=(manifest_path.parent/'DRUCKPLAN.md').read_text()
        self.assertIn('Teilauftrag',plan);self.assertIn('2 x missing, Farbe 4',plan)
        reports=list(self.root.rglob('pruefung.json'));self.assertEqual(1,len(reports))
        report=json.loads(reports[0].read_text())
        self.assertEqual('BLOCKED',report['status']);self.assertFalse(report['complete'])
        self.assertFalse(report['actual_gcode']);self.assertFalse(report['partial_gcode_published'])
        self.assertEqual(1,report['blocked_rows'])
        self.assertEqual(('missing','CatalogSourceMissing'),(report['failures'][0]['part'],report['failures'][0]['error_type']))
        self.assertEqual([],list(self.root.glob('Bricks/.original-gcode-*')))
        # Call the whole-job API explicitly with partial output disabled.
        strict=self.root/'strict'
        with self.assertRaises(BricksJobError) as failed:
            whole_build(self.http,rows,strict,g._build_batch,settings(),allow_partial=False)
        strict_report=json.loads(Path(failed.exception.report).read_text())
        self.assertEqual('BLOCKED',strict_report['status'])
        self.assertEqual('missing',strict_report['failures'][0]['part'])
        self.assertFalse(strict_report['partial_gcode_published'])
        self.assertEqual([],list(strict.rglob('*.gcode')))
        self.assertEqual([],list(strict.glob('Bricks/.original-gcode-*')))

    def test_actual_bridge_fan_and_speed_cap_nonpla_blocks(self):
        self.http=source(prism(self.ring,0,2)+prism(box(0,0,12,12),2,2.4))
        files=self.build();text=Path(files[0]).read_text()
        bridges=[v for v in extrusion(text) if v['kind']=='BRIDGE'];self.assertTrue(bridges)
        self.assertTrue(all(v['feed']<=1200 for v in bridges));self.assertIn('M106 S255',text)
        with self.assertRaises(CatalogError):self.build(material='ABS')

    def test_short_travels_across_holes_retract_and_hop_even_on_first_layer(self):
        self.http=source(prism(box(0,0,12,12).difference(box(4,4,8,8))))
        files=self.build();report=json.loads(Path(files[-1]).read_text())
        pos=report['plates'][0]['instances'][0]['placement'];pad=g.BRIM_MM+.432
        hole=box(pos['x']+pad+4.01,pos['y']+pad+4.01,pos['x']+pad+7.99,pos['y']+pad+7.99)
        x=y=None;retracted=False;crossings=0
        for line in Path(files[0]).read_text().splitlines():
            if line=='G10':retracted=True
            if line=='G11':retracted=False
            if not re.match(r'G[01] ',line):continue
            fields={k:float(v) for k,v in re.findall(r'\b([XY])(-?[0-9.]+)',line)}
            nx,ny=fields.get('X',x),fields.get('Y',y)
            if line.startswith('G0 ') and x is not None and nx is not None and 'X' in fields:
                segment=LineString([(x,y),(nx,ny)])
                if segment.intersection(hole).length>.05:
                    crossings+=1;self.assertTrue(retracted)
            x,y=nx,ny
        self.assertGreater(crossings,0)

    def test_nearly_equal_layer_grids_do_not_double_union_or_compress_height(self):
        meshes=[prism(box(0,0,8,8),0,1),prism(box(0,0,8,8),0,.9999998)]
        proof=dict(texture_mapping_present=False,fixed_face_palette={})
        with patch.object(lego,'part_mesh',side_effect=[(m,proof) for m in meshes]):
            files=self.build(basket()+basket())
        report=json.loads(Path(files[-1]).read_text())
        self.assertEqual(len(report['plates']),2)
        for file in files[:-1]:
            text=Path(file).read_text();self.assertEqual(text.count('\nLAYER_MARK\n'),5)
            self.assertAlmostEqual(max(v['z'] for v in extrusion(text)),1,places=3)

    def test_cancel_at_final_publication_boundary_leaves_no_visible_gcode(self):
        def tick():
            if list(self.root.glob('Bricks/.original-gcode-*/manifest.json')):raise InterruptedError()
        with self.assertRaises(InterruptedError):self.build(tick=tick)
        self.assertEqual(list(self.root.rglob('*.gcode')),[])
        self.assertEqual(list(self.root.glob('Bricks/OriginalGcode-*')),[])

    def test_actual_motion_limits_and_first_layer_feed_metadata(self):
        files=self.build(max_velocity=12,max_accel=500)
        text=Path(files[0]).read_text()
        for move in extrusion(text):self.assertLessEqual(move['feed'],360 if move['z']==.2 else 720)
        for acc in re.findall(r'M204 S(\d+)',text):self.assertLessEqual(int(acc),500)
        self.assertIn('SPEED_FIRST=6',text)


class IntegrationTests(unittest.TestCase):
    def test_request_parser_exact_numeric_schema_and_no_eval(self):
        self.assertEqual(g.parse_request(repr(settings())),settings())
        for raw in [None,'__import__("os").system("false")',repr(settings()|{'path':'x'}),repr(settings()|{'bed':[True,0,1,1]}),repr(settings()|{'nozzle':'x'})]:
            with self.assertRaises(CatalogError):g.parse_request(raw)

    def test_global_queue_frozen_no_boot_replay_and_higher_ram_gate(self):
        vals=dict(catalog_nonce=1,catalog_action='gcode',catalog_gcode_request=repr(settings()))
        state={};queued=[]
        enqueue=lambda *a,**k:queued.append((a,k))
        service.poll(state,vals,'unused',enqueue,lambda _:None)
        self.assertEqual(queued,[])
        vals['catalog_nonce']=2;service.poll(state,vals,'unused',enqueue,lambda _:None)
        vals['catalog_gcode_request']='bad';service.poll(state,vals,'unused',enqueue,lambda _:None)
        self.assertEqual(len(queued),1);self.assertEqual(queued[0][1]['ram_min'],180)
        with patch.object(service,'run_action',return_value=[]) as action:
            queued[0][0][2]();self.assertEqual(action.call_args[0][0]['catalog_gcode_request'],repr(settings()))

    def test_service_original_snapshot_not_live_basket_and_no_autoselect(self):
        with tempfile.TemporaryDirectory() as d:
            store=Store(Path(d)/'catalog');push=[]
            try:
                snap=service.put_token(store.root,'snapshots',dict(domain='bricks',parts=basket(2)))
                values=dict(catalog_action='gcode',catalog_snapshot=snap,catalog_gcode_request=repr(settings()))
                files=service.run_action(values,d,push.append,store=store,http=source(prism(box(0,0,8,8))))
                m=json.loads(Path(files[-1]).read_text());self.assertEqual(len(m['plates'][0]['instances']),2)
                self.assertFalse(store.basket('bricks'))
                commands='\n'.join(push)
                for forbidden in ('SDCARD_PRINT_FILE','M23 ','M24','START_NOW','slice separately'):
                    self.assertNotIn(forbidden,commands)
                self.assertIn('pending VALUE=False',commands);self.assertIn('G-Code 1 Platten',commands)
                values['catalog_domain']='rc'
                with self.assertRaises(CatalogError):service.run_action(values,d,push.append,store=store,http=FakeHTTP())
            finally:store.close()

    def test_lcd_double_confirmation_binds_basket_and_machine_and_pending(self):
        macro=config('macros/19_bricks.cfg')['gcode_macro CATALOG_GCODE']['gcode']
        printer=macro_printer()
        printer['configfile']=dict(settings=dict(extruder=dict(nozzle_diameter=.4,filament_diameter=1.75),printer=dict(max_velocity=120,max_accel=1500)))
        printer['gcode_macro _R2_CONFIG']=dict(bed_min_x=0,bed_min_y=0,bed_max_x=220,bed_max_y=220)
        printer['toolhead']=dict(axis_minimum=dict(x=0,y=0),axis_maximum=dict(x=220,y=220,z=250),max_velocity=120,max_accel=1500)
        first=render(macro,printer,dict(CONFIRM='1'));self.assertIn('_GEN_ARM',first);self.assertNotIn('CATALOG_ACTION DOMAIN',first)
        request=re.search(r'VARIABLE=gcode_arm VALUE="(.+)"',first)[1]
        import ast
        printer['gcode_macro _CATALOG_UI']['gcode_arm']=ast.literal_eval(request)
        printer['gcode_macro _STATE']['gen_arm']='cat_bricks_gcode_'+'b'*64
        second=render(macro,printer,dict(CONFIRM='1'));self.assertIn('CATALOG_ACTION DOMAIN=bricks ACTION=gcode',second)
        printer['configfile']['settings']['extruder']['nozzle_diameter']=.6
        self.assertIn('_GEN_ARM',render(macro,printer,dict(CONFIRM='1')))
        printer['gcode_macro _CATALOG_UI']['pending']=True
        self.assertNotIn('SAVE_VARIABLE',render(macro,printer,dict(CONFIRM='1')))

    def test_both_engines_wire_existing_queue_and_existing_print_controls_retained(self):
        text=Path('tools/r2_postproc.py').read_text();self.assertIn('_catalog_poll(catalog_state',text)
        self.assertIn('_moonraker_gcode, _job_tick',text)
        self.assertIn('R2_POSTPROC_COMPAT_SHIM = 1', Path('tools/r2_postproc_next.py').read_text())
        menu=Path('menus/lcd_menues.cfg').read_text();self.assertIn('gcode: CATALOG_GCODE CONFIRM=1',menu)
        # Reuse normal PRINT_START and virtual SD lifecycle, not a fake mode flag.
        for command in ('PRINT_START','PRINT_END'):
            self.assertIn('[gcode_macro '+command+']',Path('macros/08_print_start_stop.cfg').read_text())


if __name__=='__main__':unittest.main(verbosity=2)
