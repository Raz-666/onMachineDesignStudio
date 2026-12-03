#!/usr/bin/env python3
"""Source-preserving rounded starts: real cap checks, foundations and G-code."""
from copy import deepcopy
import json,math,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from shapely.geometry import Polygon,Point,LineString
import r2_bricks_gcode as g
import r2_bricks_orientation as orientation
import r2_bricks_start_support as start
from r2_bricks_support import deposited
from r2_catalog import CatalogError
from test_release49_bricks_gcode import prism,source,settings,basket,extrusion


def rod():
    ring=Polygon([(2*math.cos(i*math.pi/8),2*math.sin(i*math.pi/8)) for i in range(16)])
    return orientation.rotate(prism(ring,0,8),orientation.ROTATIONS['X_POS'])


class EventCaps(unittest.TestCase):
    def test_diagnostic_join_cannot_widen_source_tolerance(self):
        for join in (0,-1,True,float('nan'),float('inf'),g.JOIN_MM*2):
            with self.assertRaises(CatalogError):g.section(rod(),0.,join=join)

    def test_tangent_event_contacts_are_not_missing_caps(self):
        mesh=rod();before=deepcopy(mesh);g.validate_caps(mesh,lambda:None);self.assertEqual(mesh,before)

    def test_missing_real_flat_cap_and_inverted_mesh_still_fail(self):
        from shapely.geometry import box
        mesh=prism(box(0,0,8,8),0,2)
        for broken in ([t for t in mesh if not all(p[2]==2 for p in t)],[list(reversed(t)) for t in mesh]):
            with self.assertRaises(CatalogError):g.validate_caps(broken,lambda:None)

    def test_contact_skin_is_only_a_tolerance_band_not_filled_polygon(self):
        from shapely.geometry import box
        from r2_bricks_caps import contact_skin
        mesh=[t for t in prism(box(0,0,8,8),0,2) if not all(p[2]==2 for p in t)]
        skin=contact_skin(mesh,2,lambda:None)
        self.assertFalse(skin.covers(Point(4,4)));self.assertLess(skin.area,.01)
        with self.assertRaises(InterruptedError):contact_skin(mesh,2,lambda:(_ for _ in ()).throw(InterruptedError()))


class Foundations(unittest.TestCase):
    def test_actual_separated_heads_source_unchanged_and_rigid_z_lift(self):
        mesh=rod();before=deepcopy(mesh);p=g.plan(mesh,.2,.4,support_mode='MODEL');h=p['layer_h']
        self.assertTrue(p['support']['start_on_support']);self.assertAlmostEqual(p['support']['source_z_lift_mm'],3*h)
        self.assertEqual(mesh,before);self.assertAlmostEqual(p['height'],4+3*h)
        self.assertTrue(all(not (l['walls'] or l['fill']) for l in p['layers'][:3]))
        for layer in p['layers'][:2]:self.assertGreater(deposited(layer['support_walls']+layer['support_fill'],p['width']).area,4*p['width']**2)
        # No invented source bottom: the translated ORIGINAL first mid-slice.
        first=g.section(mesh,-2+h/2)
        for path in p['layers'][3]['walls']+p['layers'][3]['fill']:
            self.assertLess(LineString(path).difference(first.buffer(.0002)).length,.0002)
        self.assertGreater(start.verify_contact(mesh,p,lambda:None),0)

    def test_flat_source_keeps_no_foundation_and_bed_mode_not_silently_extended(self):
        from shapely.geometry import box
        mesh=prism(box(0,0,8,8),0,2);p=g.plan(mesh,.2,.4,support_mode='MODEL')
        self.assertNotIn('start_on_support',p['support']);self.assertAlmostEqual(p['height'],2)
        with self.assertRaises(CatalogError):orientation.choose(rod(),.2,.4,[0,0,220,220],250,'PLA','ORIGINAL',support_mode='BED')

    def test_real_height_limit_includes_support_lift_and_stop_escapes(self):
        with self.assertRaises(CatalogError):orientation.choose(rod(),.2,.4,[0,0,220,220],4.5,'PLA','ORIGINAL',support_mode='MODEL')
        p=g._plan(rod(),.2,.4,lambda:None,permit_support=True)
        with self.assertRaises(InterruptedError):start.prepare(rod(),p,lambda:(_ for _ in ()).throw(InterruptedError()))
        with patch.object(g,'MAX_LAYERS',1):
            with self.assertRaises(CatalogError):start.prepare(rod(),p,lambda:None)

    def test_contact_flags_alone_are_not_a_safety_proof(self):
        mesh=rod();p=g.plan(mesh,.2,.4,support_mode='MODEL')
        for field in ('gap','no_bed','wrong_lift','body_in_gap'):
            bad=deepcopy(p)
            if field=='gap':bad['layers'][2]['support_walls']=bad['layers'][3]['walls']
            if field=='no_bed':bad['layers'][0]['support_walls']=[];bad['layers'][0]['support_fill']=[]
            if field=='wrong_lift':bad['support']['source_z_lift_mm']=0
            if field=='body_in_gap':bad['layers'][2]['walls']=bad['layers'][3]['walls']
            with self.assertRaises(CatalogError):orientation.contact(mesh,bad,lambda:None)

    def test_actual_gcode_quantities_coordinates_brim_interface_and_atomic_failure(self):
        mesh=rod()
        with tempfile.TemporaryDirectory() as d:
            files=g.build(source(mesh),basket(2),d,**settings(),orientation='ORIGINAL',support_mode='MODEL')
            m=json.loads(Path(files[-1]).read_text());self.assertEqual(m['quantity_check']['generated_instances'],2)
            self.assertFalse(m['autostart']);self.assertFalse(m['physical_fit_verified'])
            text=Path(files[0]).read_text();moves=list(extrusion(text));self.assertTrue(any(x['kind']=='BRIM' for x in moves))
            items={i['name']:i for plate in m['plates'] for i in plate['instances']}
            source_moves=[];support_moves=[]
            for move in moves:
                if move['kind']=='BRIM':continue
                if move['kind']=='SUPPORT':support_moves.append(move);continue
                source_moves.append(move);pose=items[move['obj']]['source_to_bed'];shift=pose['translation_mm'];matrix=pose['matrix']
                q=[sum(matrix[j][i]*([*move['a'],move['z']-.1][j]-shift[j]) for j in range(3)) for i in range(3)]
                self.assertLess(g.section(mesh,q[2]).distance(Point(q[:2])),.002)
            self.assertTrue(source_moves and support_moves)
            self.assertAlmostEqual(min(x['z'] for x in source_moves),.8)
            self.assertAlmostEqual(min(x['z'] for x in support_moves),.2)
            with self.assertRaises(CatalogError):g.build(source(mesh),basket(),d,**(settings()|dict(max_z=4.5)),orientation='ORIGINAL',support_mode='MODEL')
            self.assertEqual(len(list(Path(d).rglob('manifest.json'))),1)


class SourceTiers(unittest.TestCase):
    def test_official_first_unofficial_exact_id_and_source_hash_preserved(self):
        from shapely.geometry import box
        from lego_rebrickable_ldraw_catalog import part_mesh
        http=source(prism(box(0,0,8,8)));official='https://library.ldraw.org/library/official/parts/fixture.dat'
        unofficial=official.replace('/official/','/unofficial/');http.files[unofficial]=http.files[official]
        a,receipt=part_mesh(http,basket()[0]['data']);self.assertEqual(receipt['unofficial_dependencies'],[])
        del http.files[official]
        b,receipt=part_mesh(http,basket()[0]['data']);self.assertEqual(a,b)
        self.assertEqual(receipt['unofficial_dependencies'],['parts/fixture.dat'])
        self.assertEqual(receipt['dependencies']['parts/fixture.dat']['url'],unofficial)
        import hashlib
        self.assertEqual(receipt['dependencies']['parts/fixture.dat']['sha256'],hashlib.sha256(http.files[unofficial]).hexdigest())

    def test_unofficial_source_texmap_uses_unofficial_image_not_official_namesake(self):
        from test_release53_bricks_printing import colored_source,basket as color_basket
        http=colored_source(True)
        for url in list(http.files):
            if '/official/parts/' in url:http.files[url.replace('/official/','/unofficial/')]=http.files.pop(url)
        with tempfile.TemporaryDirectory() as d:
            files=g.build(http,color_basket(),d,**settings(),color_mode='MANUAL')
            m=json.loads(Path(files[-1]).read_text());self.assertTrue(m['parts'][0]['geometry']['unofficial_dependencies'])
            self.assertTrue(any('/unofficial/parts/textures/' in url for url,force in http.calls))

    def test_local_unofficial_directory_confined_and_optional(self):
        from verify_bricks_sets import LocalLibrary
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'official').mkdir();(root/'unofficial'/'parts').mkdir(parents=True)
            (root/'unofficial'/'parts'/'fixture.dat').write_text('private test fixture')
            url='https://library.ldraw.org/library/unofficial/parts/fixture.dat'
            self.assertIsNone(LocalLibrary(root/'official').get(url,missing=True))
            h=LocalLibrary(root/'official',root/'unofficial');self.assertEqual(h.get(url),b'private test fixture')
            self.assertIn('unofficial/parts/fixture.dat',h.loaded)
            for bad in ('https://evil.test/library/unofficial/parts/fixture.dat',
                        'https://library.ldraw.org/library/unofficial/../../secret.dat'):
                with self.assertRaises(CatalogError):h.get(bad)


if __name__=='__main__':unittest.main(verbosity=2)
