#!/usr/bin/env python3
"""PLANAR source-to-3MF appearance oracles, not a multicolor print certificate."""
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import zipfile
from PIL import Image

import lego_rebrickable_ldraw_catalog as lego
from r2_catalog import CatalogError
from r2_catalog_plates import build_plates
from r2_bricks_3mf import CORE,MATERIALS
import r2_ldraw_texture as tex
from test_release40_catalogues import FakeHTTP
from test_release47_bricks import read_instances

B=tex.BASE
HEADER='0 BFC CERTIFY CCW\n'
MAP='0 !TEXMAP START PLANAR 0 0 0 10 0 0 0 0 10 decal.png\n'
FACE='4 16 0 0 0 0 0 10 10 0 10 10 0 0\n'
BLOCK=MAP+'0 !: '+FACE+'0 !TEXMAP FALLBACK\n'+FACE+'0 !TEXMAP END\n'
SIDE='3 16 0 0 0 10 0 0 0 -10 0\n'
NS={'c':CORE,'m':MATERIALS}


def png(alpha=False):
    im=Image.new('RGBA',(2,2));im.putdata([(255,0,0,255),(0,255,0,128 if alpha else 255),
                                          (0,0,255,0 if alpha else 255),(255,255,0,255)])
    out=io.BytesIO();im.save(out,format='PNG');return out.getvalue()


def fixture(text=HEADER+BLOCK+SIDE,alpha=False):
    return FakeHTTP({lego.BASE+'parts/p/':{}},{B+'parts/p.dat':text.encode(),B+'parts/textures/decal.png':png(alpha)})


def row(rgb='FFFFFF'):
    return dict(id='p',color='4',quantity=2,data=dict(part_num='p',color_rgb=rgb))


class MappingTests(unittest.TestCase):
    def test_protected_quad_uses_primary_once_not_fallback_with_corner_uv(self):
        mesh,proof=lego.part_mesh(fixture(),{'part_num':'p'})
        self.assertEqual(len(mesh),3);self.assertEqual(len(proof['texture_faces']),2)
        first,second=proof['texture_faces']
        self.assertEqual(first['uv'],[[0,1],[0,0],[1,0]])
        self.assertEqual(second['uv'],[[0,1],[1,0],[1,1]])
        self.assertEqual([x['triangle'] for x in proof['texture_faces']],[0,1])
        self.assertTrue(proof['texture_mapping_supported'])
        self.assertEqual(mesh[0],[(0,0,0),(0,4,0),(4,4,0)])

    def test_unprotected_and_next_scope_only_next_geometry(self):
        text=HEADER+MAP.replace('START','NEXT')+FACE+FACE+SIDE
        mesh,proof=lego.part_mesh(fixture(text),{'part_num':'p'})
        self.assertEqual(len(mesh),5);self.assertEqual(len(proof['texture_faces']),2)
        self.assertEqual(proof['texture_faces'][0]['uv'][0],[0,1])

    def test_parent_transform_reflection_and_bfc_keep_uv_attached(self):
        child=HEADER+BLOCK+SIDE
        h=fixture(HEADER+'1 16 30 7 -5 -1 0 0 0 1 0 0 0 1 a.dat\n')
        h.files[B+'parts/a.dat']=child.encode()
        mesh,proof=lego.part_mesh(h,{'part_num':'p'})
        for actual,expected in zip(mesh[0],[(8,2,-2.8),(12,2,-2.8),(12,-2,-2.8)]):
            for a,b in zip(actual,expected):self.assertAlmostEqual(a,b)
        self.assertEqual(proof['texture_faces'][0]['uv'],[[1,0],[0,0],[0,1]])

    def test_mapping_on_subfile_inherits_source_coordinates(self):
        h=fixture(HEADER+MAP+'1 16 0 0 0 1 0 0 0 1 0 0 0 1 a.dat\n0 !TEXMAP END\n')
        h.files[B+'parts/a.dat']=(HEADER+FACE+SIDE.replace('0 -10 0','0 0 0')).encode()
        mesh,proof=lego.part_mesh(h,{'part_num':'p'})
        self.assertEqual(len(proof['texture_faces']),len(mesh))
        self.assertEqual(proof['texture_faces'][0]['declared_in'],'parts/p.dat')

    def test_malformed_unsupported_and_unsafe_maps_fail_closed(self):
        invalid=[MAP.replace('PLANAR','CYLINDRICAL'),MAP.replace('decal.png','../decal.png'),
                 MAP.replace('decal.png','https://evil.test/decal.png'),MAP.replace('decal.png','decal.png GLOSSMAP gloss.png'),
                 MAP.replace('10 0 0','0 0 0'),MAP+FACE,MAP+MAP+FACE+'0 !TEXMAP END\n',
                 '0 !: '+FACE,'0 !TEXMAP FALLBACK\n',MAP+'0 !TEXMAP FALLBACK\n'+FACE+'0 !TEXMAP END\n',
                 MAP+FACE.replace('10 0 10','11 0 10')+'0 !TEXMAP END\n']
        for text in invalid:
            with self.subTest(text=text),self.assertRaises(CatalogError):lego.part_mesh(fixture(HEADER+text),{'part_num':'p'})


class HandoffTests(unittest.TestCase):
    def test_embedded_image_uv_hash_relationships_instances_and_geometry(self):
        h=fixture();basket=[row()];before=deepcopy(basket)
        with tempfile.TemporaryDirectory() as d:
            files=build_plates(h,basket,d,(0,0,75,60));proof=json.loads(Path(files[-1]).read_text())
            self.assertEqual(basket,before)
            self.assertTrue(proof['texture_appearance_retained']);self.assertFalse(proof['texture_is_physical_material_assignment'])
            self.assertFalse(proof['print_ready']);self.assertFalse(proof['mesh_repairs_applied'])
            geometry=proof['parts'][0]['geometry'];descriptor=geometry['texture_images'][0]
            self.assertEqual(descriptor['source_sha256'],hashlib.sha256(png()).hexdigest())
            p=next(Path(x) for x in files if x.endswith('.3mf'));root,items=read_instances(p)
            self.assertEqual(len(items),2);self.assertEqual(root.get('requiredextensions'),'m')
            with zipfile.ZipFile(p) as z:
                images=[n for n in z.namelist() if n.endswith('.png')];self.assertEqual(len(images),1)
                self.assertEqual(hashlib.sha256(z.read(images[0])).hexdigest(),descriptor['rendered_sha256'])
                self.assertEqual(list(Image.open(io.BytesIO(z.read(images[0]))).getdata()),list(Image.open(io.BytesIO(png())).getdata()))
                rel=ET.fromstring(z.read('3D/_rels/3dmodel.model.rels'))
                self.assertEqual(next(iter(rel)).get('Target'),'/'+images[0])
            coords=root.findall('c:resources/m:texture2dgroup/m:tex2coord',NS)
            self.assertEqual([(float(n.get('u')),float(n.get('v'))) for n in coords],[(0,1),(0,0),(1,0),(0,1),(1,0),(1,1)])
            tris=items[0][0].findall('c:mesh/c:triangles/c:triangle',NS)
            self.assertNotEqual(tris[0].get('pid'),tris[2].get('pid'))
            self.assertEqual(proof['plates'][0]['model_3mf']['embedded_texture_images'],1)

    def test_alpha_composites_against_verified_color_and_records_derivation(self):
        h=fixture(alpha=True)
        with tempfile.TemporaryDirectory() as d:
            files=build_plates(h,[row('FFFFFF')],d,(0,0,75,60));proof=json.loads(Path(files[-1]).read_text())
            image=proof['parts'][0]['geometry']['texture_images'][0]
            self.assertTrue(image['alpha_composited']);self.assertEqual(image['backing_rgba'],'#FFFFFFFF')
            with zipfile.ZipFile(next(x for x in files if x.endswith('.3mf'))) as z:
                name=next(n for n in z.namelist() if n.endswith('.png'))
                pixels=list(Image.open(io.BytesIO(z.read(name))).getdata())
                self.assertEqual(pixels,[(255,0,0,255),(127,255,127,255),(255,255,255,255),(255,255,0,255)])

    def test_unknown_or_transparent_backing_blocks_alpha_but_opaque_is_allowed(self):
        for change in ({'color_rgb':None},{'color_is_trans':True}):
            r=row();r['data'].update(change)
            with tempfile.TemporaryDirectory() as d:
                with self.assertRaisesRegex(CatalogError,'backing RGB'):build_plates(fixture(alpha=True),[r],d,(0,0,75,60))
                self.assertFalse(list(Path(d).glob('BricksPlates/*')))
                build_plates(fixture(),[r],d,(0,0,75,60))

    def test_missing_corrupt_oversized_and_cancel_never_publish_partial(self):
        for raw in (b'not a png',b'',b'x'*(tex.MAX_BYTES+1)):
            h=fixture();h.files[B+'parts/textures/decal.png']=raw
            with tempfile.TemporaryDirectory() as d:
                with self.assertRaises(CatalogError):build_plates(h,[row()],d,(0,0,75,60))
                self.assertFalse(list(Path(d).glob('BricksPlates/*')))
        h=fixture();del h.files[B+'parts/textures/decal.png']
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(CatalogError):build_plates(h,[row()],d,(0,0,75,60))
        with tempfile.TemporaryDirectory() as d,patch('r2_ldraw_texture.prepare',side_effect=InterruptedError()):
            with self.assertRaises(InterruptedError):build_plates(fixture(),[row()],d,(0,0,75,60))
            self.assertEqual(list(Path(d).iterdir()),[])

    def test_deterministic_no_overwrite_and_image_budget(self):
        h=fixture()
        with tempfile.TemporaryDirectory() as d:
            a=build_plates(h,[row()],d,(0,0,75,60));b=build_plates(h,[row()],d,(0,0,75,60))
            self.assertEqual(Path(a[1]).read_bytes(),Path(b[1]).read_bytes())
            self.assertNotEqual(Path(a[1]).parent,Path(b[1]).parent)
        with tempfile.TemporaryDirectory() as d,patch.object(tex,'MAX_PIXELS',1):
            with self.assertRaisesRegex(CatalogError,'bounded'):build_plates(h,[row()],d,(0,0,75,60))

    def test_missing_texture_asset_in_direct_writer_is_not_silent(self):
        from r2_bricks_3mf import write_plate
        h=fixture();mesh,proof=lego.part_mesh(h,{'part_num':'p'})
        r=row();r.update(geometry=proof,source_bounds_mm=[[0,0,0],[4,4,4]])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'unpainted.3mf'
            with self.assertRaisesRegex(ValueError,'complete appearance'):
                write_plate(p,[r],[mesh],[dict(row=0,copy=1)],[dict(x=0,y=0,rotated=False)])
            self.assertFalse(p.exists())

    def test_corrupt_icc_profile_and_image_count_budget_block_without_publish(self):
        h=fixture();im=Image.open(io.BytesIO(png()));out=io.BytesIO()
        im.save(out,format='PNG',icc_profile=b'not an ICC profile')
        h.files[B+'parts/textures/decal.png']=out.getvalue()
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(CatalogError,'profile'):build_plates(h,[row()],d,(0,0,75,60))
            self.assertFalse(list(Path(d).glob('BricksPlates/*')))
        with tempfile.TemporaryDirectory() as d,patch.object(tex,'MAX_IMAGES',0):
            with self.assertRaisesRegex(CatalogError,'count budget'):build_plates(fixture(),[row()],d,(0,0,75,60))

    def test_optional_independent_lib3mf_materials_reader(self):
        try:import lib3mf
        except ImportError:self.skipTest('Optional lib3mf reader not installed')
        with tempfile.TemporaryDirectory() as d:
            files=build_plates(fixture(),[row()],d,(0,0,75,60))
            w=lib3mf.get_wrapper();model=w.CreateModel();reader=model.QueryReader('3mf')
            reader.ReadFromFile(next(x for x in files if x.endswith('.3mf')))
            self.assertEqual([reader.GetWarning(i) for i in range(reader.GetWarningCount())],[])
            self.assertEqual(model.GetTexture2Ds().Count(),1)
            self.assertEqual(model.GetTexture2DGroups().Count(),1)
            groups=model.GetTexture2DGroups();groups.MoveNext();group=groups.GetCurrentTexture2DGroup()
            self.assertEqual(group.GetCount(),6)
            coords=[group.GetTex2Coord(i) for i in group.GetAllPropertyIDs()]
            self.assertEqual([(p.U,p.V) for p in coords],[(0,1),(0,0),(1,0),(0,1),(1,0),(1,1)])
            self.assertEqual(model.GetBuildItems().Count(),2)


if __name__=='__main__':unittest.main(verbosity=2)
