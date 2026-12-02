#!/usr/bin/env python3
"""Original plate handoff oracles; no slicer/hardware or complete-set claim."""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import zipfile

from r2_brick_mesh_audit import audit_mesh
from r2_bricks_3mf import CORE, write_plate
from r2_catalog import CatalogError
from r2_catalog_plates import build_plates
import lego_rebrickable_ldraw_catalog as lego
from test_release40_catalogues import FakeHTTP

N={'m':CORE}
BASE='https://library.ldraw.org/library/official/'


def tetra():
    a,b,c,d=(0,0,0),(10,0,0),(0,6,0),(0,0,4)
    return [[a,c,b],[a,b,d],[a,d,c],[b,c,d]]


def apply(p,t):
    return tuple(sum(p[k]*t[k*3+i] for k in range(3))+t[9+i] for i in range(3))


def read_instances(path):
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None:raise ValueError('Bad package CRC')
        root=ET.fromstring(z.read('3D/3dmodel.model'))
        assert root.get('unit')=='millimeter'
        objects={n.get('id'):n for n in root.findall('m:resources/m:object',N)}
        result=[]
        for item in root.findall('m:build/m:item',N):
            obj=objects[item.get('objectid')]
            t=list(map(float,item.get('transform').split()))
            assert len(t)==12
            verts=[tuple(float(v.get(a)) for a in 'xyz') for v in obj.findall('m:mesh/m:vertices/m:vertex',N)]
            triangles=[[apply(verts[int(f.get('v%d'%i))],t) for i in (1,2,3)] for f in obj.findall('m:mesh/m:triangles/m:triangle',N)]
            result.append((obj,triangles,t))
        return root,result


class SurfaceTests(unittest.TestCase):
    def test_positive_closed_tetra_diagnostics_are_not_print_certification(self):
        mesh=tetra();before=deepcopy(mesh);r=audit_mesh(mesh)
        self.assertTrue(r['single_positive_shell_candidate']);self.assertEqual(r['boundary_edges'],0)
        self.assertAlmostEqual(r['signed_volume_mm3'],40)
        self.assertFalse(r['print_ready']);self.assertFalse(r['self_intersections_checked'])
        self.assertFalse(r['vertex_manifold_checked']);self.assertEqual(mesh,before)

    def test_open_duplicate_nonmanifold_insideout_and_degenerate_are_flagged(self):
        mesh=tetra()
        self.assertEqual(audit_mesh(mesh[:-1])['boundary_edges'],3)
        self.assertEqual(audit_mesh(mesh+[mesh[0]])['duplicate_triangles'],1)
        self.assertGreater(audit_mesh(mesh+[mesh[0]])['nonmanifold_edges'],0)
        flipped=deepcopy(mesh);flipped[0].reverse()
        self.assertGreater(audit_mesh(flipped)['inconsistent_edges'],0)
        self.assertFalse(audit_mesh([list(reversed(t)) for t in mesh])['single_positive_shell_candidate'])
        self.assertEqual(audit_mesh(mesh+[[mesh[0][0]]*3])['degenerate_triangles'],1)

    def test_components_exact_welding_cancel_and_invalid(self):
        mesh=tetra();shifted=[[(x+20,y,z) for x,y,z in t] for t in mesh]
        self.assertEqual(audit_mesh(mesh+shifted)['connected_components'],2)
        bad=deepcopy(mesh);bad[0][0]=(1e-12,0,0)
        self.assertGreater(audit_mesh(bad)['boundary_edges'],0) # do NOT epsilon-repair
        for bad in ([],[[(float('nan'),0,0)]*3],[[[0,0]]*3]):
            with self.assertRaises(ValueError):audit_mesh(bad)
        with self.assertRaises(InterruptedError):audit_mesh(mesh,lambda:(_ for _ in ()).throw(InterruptedError()))


class SourceColorTests(unittest.TestCase):
    def test_inherited_fixed_quad_and_palette_sha(self):
        h=FakeHTTP({lego.BASE+'parts/p/':dict(external_ids={'LDraw':['p']})}, {
            BASE+'parts/p.dat':b'0 !LICENSE CC BY 4.0\n1 16 0 0 0 1 0 0 0 1 0 0 0 1 a.dat\n1 4 20 0 0 1 0 0 0 1 0 0 0 1 a.dat\n',
            BASE+'parts/a.dat':b'4 16 0 0 0 10 0 0 10 0 10 0 0 10\n3 14 0 0 0 0 10 0 10 0 0\n',
            BASE+'LDConfig.ldr':b'0 !COLOUR Red CODE 4 VALUE #C91A09 EDGE #333333\n0 !COLOUR Trans_Yellow CODE 14 VALUE #F2CD37 EDGE #333333 ALPHA 128\n'})
        mesh,proof=lego.part_mesh(h,{'part_num':'p'})
        self.assertEqual(len(mesh),6)
        self.assertEqual(proof['face_color_runs'],[
            dict(start=0,count=2,ldraw_color='16'),dict(start=2,count=1,ldraw_color='14'),
            dict(start=3,count=2,ldraw_color='4'),dict(start=5,count=1,ldraw_color='14')])
        self.assertEqual(proof['fixed_face_palette'],{'4':'#C91A09FF','14':'#F2CD3780'})
        self.assertEqual(proof['palette_source']['sha256'],hashlib.sha256(h.files[BASE+'LDConfig.ldr']).hexdigest())

    def test_direct_rgb_preserved_without_palette_and_unknown_colors_fail(self):
        h=FakeHTTP({lego.BASE+'parts/p/':{}},{BASE+'parts/p.dat':b'3 0x2ABCDEF 0 0 0 10 0 0 0 10 0\n'})
        _,p=lego.part_mesh(h,{'part_num':'p'})
        self.assertEqual(p['fixed_face_palette'],{'0x2ABCDEF':'#ABCDEFFF'})
        h.files[BASE+'parts/p.dat']=b'3 999 0 0 0 10 0 0 0 10 0\n'
        h.files[BASE+'LDConfig.ldr']=b'0 !COLOUR Red CODE 4 VALUE #C91A09 EDGE #333333\n'
        with self.assertRaises(CatalogError):lego.part_mesh(h,{'part_num':'p'})

    def test_manual_pick_freezes_authoritative_rgb_and_transparency(self):
        import r2_catalog as core
        import r2_catalog_service as service
        with tempfile.TemporaryDirectory() as d:
            store=core.Store(Path(d)/'catalog')
            try:
                store.put('bricks','colors','4','Red',dict(name='Red',rgb='C91A09',is_trans=False))
                token=service.put_token(store.root,'views',dict(domain='bricks',kind='parts',
                    rows=[dict(id='p',title='Part',data={'part_num':'p'})]))
                service.run_action(dict(catalog_action='add',catalog_token=token,catalog_slot=0,catalog_color=4),
                    d,lambda s:None,store=store,http=FakeHTTP())
                data=store.snapshot('bricks')[0]['data']
                self.assertEqual(data['color_rgb'],'C91A09');self.assertFalse(data['color_is_trans'])
            finally:store.close()

    def test_bfc_ccw_cw_reflection_invertnext_and_quad_diagonal(self):
        child=b'0 BFC CERTIFY CCW\n4 16 0 0 0 10 0 0 10 10 0 0 10 0\n'
        def read(matrix='1 0 0 0 1 0 0 0 1',invert='',source=child):
            h=FakeHTTP({}, {BASE+'parts/p.dat':('0 BFC CERTIFY CCW\n'+invert+'1 16 0 0 0 '+matrix+' a.dat\n').encode(),BASE+'parts/a.dat':source})
            r=lego.LDraw(h);r.visit('p.dat');return r
        normal=read();reflected=read('-1 0 0 0 1 0 0 0 1')
        inverse=read(invert='0 BFC INVERTNEXT\n')
        double=read('-1 0 0 0 1 0 0 0 1','0 BFC INVERTNEXT\n')
        cw=read(source=child.replace(b'CERTIFY CCW',b'CERTIFY CW'))
        for tri,mir,inv,dbl,cwtri in zip(normal.mesh,reflected.mesh,inverse.mesh,double.mesh,cw.mesh):
            self.assertEqual(inv,list(reversed(tri)))
            self.assertEqual(cwtri,list(reversed(tri)))
            self.assertEqual(mir,[[-x,y,z] for x,y,z in reversed(tri)])
            self.assertEqual(dbl,[[-x,y,z] for x,y,z in tri])
        self.assertEqual(normal.bfc_double_sided_triangles,0)
        self.assertEqual(reflected.bfc_flips,2)
        self.assertEqual(double.bfc_flips,0)
        # Quad diagonal is identical even after reversal (no re-triangulation).
        self.assertEqual(set(map(tuple,normal.mesh[0])) & set(map(tuple,normal.mesh[1])),
                         set(map(tuple,inverse.mesh[0])) & set(map(tuple,inverse.mesh[1])))

    def test_bfc_dangling_singular_scoped_colors_and_double_sided(self):
        for raw in (b'0 BFC INVERTNEXT\n',b'0 BFC INVERTNEXT\n3 16 0 0 0 10 0 0 0 10 0\n',
                    b'1 16 0 0 0 0 0 0 0 0 0 0 0 0 a.dat\n'):
            h=FakeHTTP({}, {BASE+'parts/p.dat':raw,BASE+'parts/a.dat':b'0 test\n'})
            with self.assertRaises(CatalogError):lego.LDraw(h).visit('p.dat')
        h=FakeHTTP({lego.BASE+'parts/p/':{}},{BASE+'parts/p.dat':b'0 !COLOUR Custom CODE 4 VALUE #123456 EDGE #333333\n3 4 0 0 0 10 0 0 0 10 0\n'})
        with self.assertRaises(CatalogError):lego.part_mesh(h,{'part_num':'p'})
        h.files[BASE+'parts/p.dat']=b'3 16 0 0 0 10 0 0 0 10 0\n'
        _,p=lego.part_mesh(h,{'part_num':'p'})
        self.assertEqual(p['double_sided_source_triangles'],1)
        self.assertTrue(p['bfc_orientation_applied'])


class PlateTests(unittest.TestCase):
    def rows(self):
        return [dict(id='part',color='4',quantity=3,data={'part_num':'p','color_rgb':'C91A09'}),
                dict(id='part',color='14',quantity=2,data={'part_num':'p'})]

    def test_quantities_names_color_separation_instancing_scale_and_obj_agree(self):
        rows=self.rows();before=deepcopy(rows)
        with tempfile.TemporaryDirectory() as d,patch.object(lego,'part_mesh',return_value=(tetra(),{'fixture':'original'})):
            paths=build_plates(None,rows,d,(0,0,75,60))
            manifest=json.loads(Path(paths[-1]).read_text())
            self.assertEqual(rows,before);self.assertEqual(manifest['instances'],5)
            self.assertTrue(manifest['separate_target_colors']);self.assertFalse(manifest['mesh_repairs_applied'])
            self.assertFalse(manifest['print_ready']);self.assertFalse(manifest['print_strategy_verified'])
            total=0
            for plate in manifest['plates']:
                self.assertEqual({str(e['color']) for e in plate['instances']},{plate['target_color']})
                obj=Path(paths[-1]).parent/plate['file']
                expected=[tuple(map(float,line.split()[1:])) for line in obj.read_text().splitlines() if line.startswith('v ')]
                path=obj.with_suffix('.3mf');root,items=read_instances(path)
                self.assertEqual(len(items),len(plate['instances']));total+=len(items)
                self.assertEqual(plate['model_3mf']['mesh_objects'],1)
                self.assertEqual(plate['model_3mf']['sha256'],hashlib.sha256(path.read_bytes()).hexdigest())
                actual=[p for _,tris,_ in items for tri in tris for p in tri]
                self.assertEqual(len(actual),len(expected))
                for a,b in zip(actual,expected):
                    self.assertTrue(all(abs(x-y)<1e-5 for x,y in zip(a,b)))
                for node,tris,t in items:
                    self.assertEqual(node.get('partnumber'),'part')
                    self.assertIn('RB color '+plate['target_color'],node.get('name'))
                    self.assertAlmostEqual(audit_mesh(tris)['signed_volume_mm3'],40)
                    for tri in tris:
                        for x,y,z in tri:self.assertTrue(0<=x<=75 and 0<=y<=60 and z>=0)
                bases=root.findall('m:resources/m:basematerials/m:base',N)
                if plate['target_color']=='4':self.assertEqual(bases[0].get('displaycolor'),'#C91A09FF')
                else:self.assertEqual(bases,[]) # no guessed yellow RGB from ID14
            self.assertEqual(total,5)

    def test_service_uses_real_plate_export_feedback_and_never_selects_print(self):
        from r2_catalog import Store
        import r2_catalog_service as service
        with tempfile.TemporaryDirectory() as d,patch.object(lego,'part_mesh',return_value=(tetra(),{})):
            store=Store(Path(d)/'catalog');sent=[]
            try:
                token=service.put_token(store.root,'snapshots',dict(domain='bricks',parts=self.rows()[:1]))
                files=service.run_action(dict(catalog_action='plates',catalog_snapshot=token,
                    catalog_plate_bed=(0,0,75,60)),d,sent.append,store=store,http=FakeHTTP())
                self.assertTrue(any(p.endswith('.3mf') for p in files))
                self.assertIn('3MF 1P Warn0','\n'.join(sent))
                self.assertTrue(any('README' in x for x in sent))
                self.assertFalse(any(cmd in '\n'.join(sent) for cmd in ('M23 ','M24','SDCARD_PRINT_FILE')))
                readme=Path(files[-1]).with_name('README.txt').read_text()
                self.assertIn('OBJ is a flattened geometry fallback only',readme)
                self.assertIn('3 instances',readme)
                self.assertTrue(any('pending VALUE=False' in x for x in sent))
            finally:store.close()

    def test_rotation_matrix_nonzero_source_origin_is_rigid_and_matches_obj(self):
        mesh=[[(x+7,y-8,z+12) for x,y,z in t] for t in tetra()]
        with tempfile.TemporaryDirectory() as d,patch.object(lego,'part_mesh',return_value=(mesh,{})):
            paths=build_plates(None,self.rows()[:1],d,(0,0,23,60))
            manifest=json.loads(Path(paths[-1]).read_text())
            self.assertTrue(any(e['placement']['rotated'] for p in manifest['plates'] for e in p['instances']))
            for p in paths:
                if not p.endswith('.3mf'):continue
                _,items=read_instances(p)
                for _,triangles,t in items:
                    self.assertAlmostEqual(audit_mesh(triangles)['signed_volume_mm3'],40)
                    self.assertAlmostEqual(math.dist(triangles[0][0],triangles[0][1]),6)
                    self.assertEqual(min(p[2] for tri in triangles for p in tri),0)

    def test_fixed_face_properties_not_overwritten_by_target_color(self):
        rows=self.rows()[:1]
        rows[0].update(source_bounds_mm=[[0,0,0],[10,6,4]],geometry=dict(
            face_color_runs=[dict(start=0,count=1,ldraw_color='14'),dict(start=1,count=3,ldraw_color='16')],
            fixed_face_palette={'14':'#F2CD37FF'}))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'plate.3mf'
            write_plate(p,rows,[tetra()],[dict(row=0,copy=1)],[dict(x=6,y=6,rotated=False)])
            root,items=read_instances(p)
            materials=root.findall('m:resources/m:basematerials/m:base',N)
            self.assertEqual({m.get('name'):m.get('displaycolor') for m in materials},{'RB 4':'#C91A09FF','LDraw 14':'#F2CD37FF'})
            triangles=items[0][0].findall('m:mesh/m:triangles/m:triangle',N)
            self.assertNotEqual(triangles[0].get('p1'),triangles[1].get('p1'))
            saved=p.read_bytes()
            with self.assertRaises(FileExistsError):write_plate(p,rows,[tetra()],[dict(row=0,copy=1)],[dict(x=6,y=6,rotated=False)])
            self.assertEqual(p.read_bytes(),saved)

    def test_optional_independent_lib3mf_reader(self):
        try:import lib3mf
        except ImportError:self.skipTest('Optional lib3mf independent reader not installed')
        rows=self.rows()[:1]
        rows[0].update(source_bounds_mm=[[0,0,0],[10,6,4]],geometry=dict(
            face_color_runs=[dict(start=0,count=1,ldraw_color='14'),dict(start=1,count=3,ldraw_color='16')],
            fixed_face_palette={'14':'#F2CD37FF'}))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'plate.3mf'
            write_plate(p,rows,[tetra()],[dict(row=0,copy=i+1) for i in range(2)],
                        [dict(x=i*20,y=0,rotated=False) for i in range(2)])
            wrapper=lib3mf.get_wrapper();model=wrapper.CreateModel();reader=model.QueryReader('3mf')
            reader.ReadFromFile(str(p))
            self.assertEqual([reader.GetWarning(i) for i in range(reader.GetWarningCount())],[])
            self.assertEqual(model.GetMeshObjects().Count(),1)
            self.assertEqual(model.GetBuildItems().Count(),2)

    def test_package_is_deterministic_and_cancel_or_texture_leaves_no_partial(self):
        rows=self.rows()[:1]
        with tempfile.TemporaryDirectory() as d,patch.object(lego,'part_mesh',return_value=(tetra(),{})):
            a=build_plates(None,rows,d,(0,0,75,60));b=build_plates(None,rows,d,(0,0,75,60))
            for p,q in zip(a,b):
                if p.endswith('.3mf'):self.assertEqual(Path(p).read_bytes(),Path(q).read_bytes())
            existing=set((Path(d)/'BricksPlates').iterdir())
            with patch('r2_catalog_plates.write_plate',side_effect=InterruptedError('cancel')):
                with self.assertRaises(InterruptedError):build_plates(None,rows,d,(0,0,75,60))
            self.assertEqual(set((Path(d)/'BricksPlates').iterdir()),existing)
        with tempfile.TemporaryDirectory() as d,patch.object(lego,'part_mesh',return_value=(tetra(),{'texture_mapping_present':True})):
            with self.assertRaisesRegex(CatalogError,'texture-aware'):build_plates(None,rows,d,(0,0,75,60))
            self.assertEqual(list(Path(d).iterdir()),[])


if __name__=='__main__':unittest.main(verbosity=2)
