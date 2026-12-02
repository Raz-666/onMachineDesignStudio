#!/usr/bin/env python3
"""Analytic centerline color proofs, not a hardware/pixel-appearance certificate."""
from copy import deepcopy
import io,json,math,re,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import r2_bricks_colors as colors
import r2_bricks_color_edges as edges
import r2_bricks_gcode as g
from r2_catalog import CatalogError
from test_release53_bricks_printing import colored_source,basket,settings
from test_release49_bricks_gcode import extrusion,prism,source
from shapely.geometry import box
import r2_bricks_sections as sections


def face(index=0,z=0.,code='15'):
    return dict(index=index,a=(0.,0.,z),u=(8.,0.,0.),v=(0.,8.,0.),n=(0.,0.,1.),uu=64.,vv=64.,uv=0.,det=4096.,reach=.1,code=code)


def png_fixture():
    http=colored_source(True);im=Image.new('RGB',(256,1),'white')
    for x in list(range(32,64))+[120]:im.putpixel((x,0),(0,0,0))
    stream=io.BytesIO();im.save(stream,format='PNG')
    http.files['https://library.ldraw.org/library/official/parts/textures/decal.png']=stream.getvalue()
    return http


class AnalyticCuts(unittest.TestCase):
    def test_texel_boundaries_inside_old_sample_interval_found_exactly(self):
        f=face();asset=dict(rendered_sha256='image');assets={0:dict(asset=asset,uv=[(0.,0.),(1.,0.),(0.,1.)])}
        images={'image':Image.new('RGB',(256,1))};budget=edges.Budget(lambda:None)
        values=edges.cuts((3.7,.5),(3.9,.5),0.,[f],assets,images,budget)
        for x in (3.71875,3.75,3.78125,3.8125,3.84375,3.875):
            self.assertTrue(any(abs(3.7+.2*t-x)<1e-10 for t in values),x)
        self.assertGreater(budget.cuts,4)

    def test_triangle_skin_entry_exit_not_spread_to_whole_work_segment(self):
        values=edges.cuts((-.1,1.),(.1,1.),0.,[face()],{},{},edges.Budget(lambda:None))
        self.assertTrue(any(abs(t-.4996)<1e-6 for t in values),values)
        self.assertEqual(edges.cuts((1.,1.),(1.2,1.),.3,[face()],{},{},edges.Budget(lambda:None)),[0.,1.])

    def test_nearest_surface_exchange_cut(self):
        a=face();b=face(1);b.update(a=(1.,0.,0.),n=(1.,0.,0.),u=(0.,8.,0.),v=(0.,0.,8.),reach=2.)
        a['reach']=2.
        # |distance to z=0| is .5, |distance to x=1| crosses .5 at x=.5.
        values=edges.cuts((.4,1.),(.6,1.),.5,[a,b],{},{},edges.Budget(lambda:None))
        self.assertTrue(any(abs(t-.5)<1e-8 for t in values),values)

    def test_no_input_mutation(self):
        f=face();before=deepcopy(f);edges.cuts((.1,.1),(.3,.1),0.,[f],{},{},edges.Budget(lambda:None));self.assertEqual(f,before)

    def test_face_pair_and_cut_limits_include_work_not_only_output(self):
        for field,value in [('MAX_FACE_TESTS',0),('MAX_PAIR_TESTS',0)]:
            with patch.object(edges,field,value):
                with self.assertRaises(CatalogError):edges.cuts((.1,.1),(.3,.1),0.,[face(),face(1)],{},{},edges.Budget(lambda:None))
        with patch.object(edges,'MAX_CUTS',0):
            with self.assertRaises(CatalogError):edges.cuts((-.1,1.),(.1,1.),0.,[face()],{},{},edges.Budget(lambda:None))

    def test_stop_inside_candidate_scan(self):
        with self.assertRaises(InterruptedError):
            edges.cuts((.1,.1),(.3,.1),0.,[face(i) for i in range(129)],{},{},edges.Budget(lambda:(_ for _ in ()).throw(InterruptedError())))


class PhysicalCoverage(unittest.TestCase):
    def fixture(self):
        f=face();f.update(a=(.5,.05,0.),u=(.5,0.,0.),v=(0.,.05,0.))
        p=dict(layer_h=.2,width=.4,bounds=[(0,0,0),(8,8,1)],layers=[dict(z=.2,color_walls=[dict(color='RGB_FFFFFF',vertices=[(0,0),(2,0)])],color_fill=[])])
        return f,p

    def test_whole_small_same_color_triangle_proved_by_actual_bead_footprint(self):
        f,p=self.fixture();before=deepcopy((f,p))
        self.assertEqual(edges.covered_horizontal_faces([f],set(),{}, {'15':'RGB_FFFFFF'},'RB_4',p,lambda:None),{0})
        self.assertEqual((f,p),before)

    def test_wrong_color_gap_and_unproven_texmap_not_accepted(self):
        for what in ('wrong','gap','texture','vertical'):
            f,p=self.fixture();assets={}
            if what=='wrong':p['layers'][0]['color_walls'][0]['color']='RB_4'
            if what=='gap':f['a']=(.5,.3,0.)
            if what=='texture':assets={0:dict()}
            if what=='vertical':f['n']=(0.,1.,0.)
            self.assertEqual(edges.covered_horizontal_faces([f],set(),assets,{'15':'RGB_FFFFFF'},'RB_4',p,lambda:None),set(),what)

    def test_coverage_segment_budget_and_stop(self):
        f,p=self.fixture()
        with patch.object(edges,'MAX_COVERAGE_SEGMENTS',0):
            with self.assertRaises(CatalogError):edges.covered_horizontal_faces([f],set(),{}, {'15':'RGB_FFFFFF'},'RB_4',p,lambda:None)
        with self.assertRaises(InterruptedError):edges.covered_horizontal_faces([f],set(),{}, {'15':'RGB_FFFFFF'},'RB_4',p,lambda:(_ for _ in ()).throw(InterruptedError()))


class RealOutput(unittest.TestCase):
    def test_repeated_palette_tiny_island_not_erased_between_uniform_samples(self):
        with tempfile.TemporaryDirectory() as d:
            files=g.build(png_fixture(),basket(),d,**settings(),color_mode='MANUAL')
            manifest=json.loads(Path(files[-1]).read_text());plate=manifest['plates'][0]
            meta=manifest['parts'][0]['color_separation'];self.assertTrue(meta['analytic_color_boundaries']);self.assertGreater(meta['boundary_cuts'],0)
            item=plate['instances'][0];pose=item['source_to_bed'];matrix=pose['matrix'];shift=pose['translation_mm']
            def inv(p,z):
                v=[a-b for a,b in zip((*p,z),shift)]
                return tuple(sum(matrix[j][i]*v[j] for j in range(3)) for i in range(3))
            text=Path(files[0]).read_text();color='RB_4';color_at_move=[]
            for line in text.splitlines():
                if line.startswith('_BRICKS_COLOR_CHANGE'):color=line.split('COLOR=')[1]
                if line.startswith('G1 ') and re.search(r'\b[XY]-?[0-9]',line):
                    e=re.search(r'\bE(-?[0-9.]+)',line)
                    if e and float(e[1])>0:color_at_move.append(color)
            moves=list(extrusion(text));self.assertEqual(len(moves),len(color_at_move));island=0;wide=0
            for move,color in zip(moves,color_at_move):
                if color!='RGB_000000':continue
                a,b=[inv(p,move['z']-.1) for p in (move['a'],move['b'])];x=(a[0]+b[0])/2
                self.assertAlmostEqual(a[2],.9,places=3)
                self.assertTrue(.999<=x<=2.001 or 3.749<=x<=3.782,x)
                if 3.749<=x<=3.782:
                    island+=1;self.assertGreater(move['e'],0)
                    self.assertGreaterEqual(min(a[0],b[0]),3.749);self.assertLessEqual(max(a[0],b[0]),3.782)
                else:wide+=1
            self.assertGreater(island,5);self.assertGreater(wide,5)
            self.assertFalse(manifest['autostart']);self.assertTrue(manifest['quantity_check']['exact'])

    def test_unrepresentable_color_run_fails_instead_of_zero_extrusion_success(self):
        http=colored_source(True);url='https://library.ldraw.org/library/official/parts/fixture.dat'
        lines=[]
        for line in http.files[url].decode().splitlines():
            if line.startswith('3 '):
                t=line.split()
                for i in (2,5,8):t[i]=str(float(t[i])/10)
                line=' '.join(t)
            if line.startswith('0 !TEXMAP'):line=line.replace('20 -2.5 0','2 -2.5 0')
            lines.append(line)
        http.files[url]=('\n'.join(lines)+'\n').encode()
        im=Image.new('RGB',(4096,1),'white')
        for i in list(range(1024,1536))+[1920]:im.putpixel((i,0),(0,0,0))
        stream=io.BytesIO();im.save(stream,format='PNG')
        http.files['https://library.ldraw.org/library/official/parts/textures/decal.png']=stream.getvalue()
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(CatalogError) as error:g.build(http,basket(),d,**settings(),color_mode='MANUAL')
            self.assertFalse(list(Path(d).rglob('*.gcode')))
            import r2_bricks_job as job
            self.assertIsInstance(error.exception,job.BricksJobError)
            report=json.loads(Path(error.exception.report).read_text())
            self.assertIn('Ausgabeaufloesung',report['failures'][0]['detail'])

    def test_candidate_budget_failure_atomic(self):
        with tempfile.TemporaryDirectory() as d,patch.object(edges,'MAX_FACE_TESTS',1):
            with self.assertRaises(CatalogError):g.build(png_fixture(),basket(),d,**settings(),color_mode='MANUAL')
            self.assertFalse(list(Path(d).rglob('*.gcode')))


class Diagnostics(unittest.TestCase):
    def test_failed_full_pose_search_keeps_bounded_source_identity_and_exact_causes(self):
        import r2_bricks_job as job
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(job.BricksJobError) as error:
                g.build(source(prism(box(0,0,8,8))),basket(),d,**(settings()|dict(max_z=.5)),orientation='AUTO')
            report=json.loads(Path(error.exception.report).read_text());failure=report['failures'][0]
            self.assertEqual(len(failure['pose_attempts']),6)
            self.assertTrue(all('Z-Grenze' in a['detail'] for a in failure['pose_attempts']))
            self.assertEqual(failure['source']['dependency_count'],1)
            self.assertRegex(failure['source']['dependencies_sha256'],r'^[0-9a-f]{64}$')
            self.assertFalse(report['partial_gcode_published']);self.assertFalse(list(Path(d).rglob('*.gcode')))
            self.assertIn('Drucklagen geprueft:',Path(error.exception.report).with_name('PRUEFUNG.md').read_text())


class CompleteInventoryVerifier(unittest.TestCase):
    def fixture(self,root):
        from test_release49_bricks_gcode import ldraw
        (root/'inventories.csv').write_text('id,version,set_num\n1,1,test-1\n2,2,test-1\n')
        (root/'colors.csv').write_text('id,rgb,is_trans\n4,C91A09,False\n')
        (root/'parts.csv').write_text('inventory_id,part_num,color_id,quantity,is_spare\n1,fixture,4,99,False\n2,fixture,4,2,False\n2,fixture,4,9,True\n')
        lib=root/'library';(lib/'parts').mkdir(parents=True);(lib/'parts/fixture.dat').write_bytes(ldraw(prism(box(0,0,8,8))))
        return root/'inventories.csv',root/'colors.csv',[root/'parts.csv'],lib

    def test_latest_complete_inventory_quantities_spares_and_real_extrusion(self):
        import verify_bricks_sets as verifier
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);i,c,parts,lib=self.fixture(root)
            proof=verifier.verify(['test-1'],i,c,parts,lib,root/'out',settings())
            self.assertEqual(proof[0]['status'],'GENERATED');self.assertEqual(proof[0]['requested_instances'],2)
            self.assertEqual(proof[0]['manifest']['quantity_check']['generated_instances'],2)
            self.assertFalse(proof[0]['live_api_acceptance']);self.assertTrue(proof[0]['exact_number_ldraw_lookup'])
            self.assertTrue(proof[0]['manifest']['plates'][0]['extrusion_check']['exact'])
            with self.assertRaises(CatalogError):verifier.verify(['test-1'],i,c,parts,lib,root/'out',settings())

    def test_missing_inventory_never_made_into_zero_piece_success(self):
        import verify_bricks_sets as verifier
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);i,c,parts,lib=self.fixture(root)
            proof=verifier.verify(['missing-1'],i,c,parts,lib,root/'out',settings())
            self.assertEqual(proof[0]['status'],'MISSING_INVENTORY');self.assertFalse(list((root/'out').rglob('*.gcode')))

    def test_duplicate_or_overbudget_inputs_rejected(self):
        import verify_bricks_sets as verifier
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);i,c,parts,lib=self.fixture(root)
            with self.assertRaises(CatalogError):verifier.read_inventories(i,c,parts*2,['test-1'])
            with patch.object(verifier,'MAX_CSV_BYTES',1):
                with self.assertRaises(CatalogError):verifier.read_inventories(i,c,parts,['test-1'])
            with patch.object(verifier,'MAX_CSV_ROWS',1):
                with self.assertRaises(CatalogError):verifier.read_inventories(i,c,parts,['test-1'])
            with parts[0].open('a') as f:f.write('2,fixture,4,2,False\n')
            with self.assertRaises(CatalogError):verifier.read_inventories(i,c,parts,['test-1'])

    def test_source_escape_and_missing_original_fail_closed(self):
        import verify_bricks_sets as verifier
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);i,c,parts,lib=self.fixture(root);h=verifier.LocalLibrary(lib)
            with self.assertRaises(CatalogError):h.get('https://library.ldraw.org/library/official/../../x.dat')
            self.assertIsNone(h.get('https://library.ldraw.org/library/official/parts/missing.dat',missing=True))
            self.assertEqual(h.json('anything'),{})
            (lib/'parts/fixture.dat').unlink()
            proof=verifier.verify(['test-1'],i,c,parts,lib,root/'out',settings())
            self.assertEqual(proof[0]['status'],'BLOCKED');self.assertFalse(list((root/'out').rglob('*.gcode')))


class RetracedSource(unittest.TestCase):
    def fixture(self,external=False):
        mesh=prism(box(0,0,8,8))
        tri=[(2,2,0),(6,2,0),(2,2,1)] if not external else [(10,2,0),(12,2,0),(10,2,1)]
        return mesh+[tri,list(reversed(tri))]

    def test_internal_zero_signed_sheet_removed_without_source_contour_change(self):
        mesh=self.fixture();before=deepcopy(mesh);a=g.section(mesh,.5)
        self.assertLess(a.symmetric_difference(box(0,0,8,8)).area,1e-10);self.assertEqual(mesh,before)
        p=g.plan(mesh,.2,.4);plain=g.plan(prism(box(0,0,8,8)),.2,.4)
        from shapely.geometry import LineString
        from shapely.ops import unary_union
        for a,b in zip(p['layers'],plain['layers']):
            self.assertEqual(a['z'],b['z']);self.assertEqual(a['bridge_mm'],b['bridge_mm'])
            for key in ('walls','fill'):
                aa=unary_union([LineString(v) for v in a[key]]);bb=unary_union([LineString(v) for v in b[key]])
                self.assertLess(aa.symmetric_difference(bb).length,1e-8)

    def test_internal_cavity_tangent_cancels_but_does_not_fill_hole(self):
        from shapely.geometry.polygon import orient
        ring=orient(box(0,0,8,8).difference(box(3,3,5,5)),sign=1.);tri=[(3.5,4.,0.),(4.5,4.,0.),(3.5,4.,1.)]
        mesh=prism(ring)+[tri,list(reversed(tri))];cut=g.section(mesh,.5)
        self.assertLess(cut.symmetric_difference(ring).area,1e-8)
        self.assertEqual(len(cut.interiors),1)

    def test_external_zero_thickness_feature_is_not_silently_deleted(self):
        with self.assertRaises(CatalogError):g.section(self.fixture(True),.5)

    def test_deleted_side_or_inverted_solid_remains_rejected(self):
        mesh=self.fixture()
        for candidate in (mesh[1:], [list(reversed(t)) for t in mesh]):
            with self.assertRaises(CatalogError):g.section(candidate,.5)
        base=prism(box(0,0,8,8))+prism(box(4,0,12,8))
        with self.assertRaises(CatalogError):g.section(base+[list(reversed(t)) for t in base],.5)

    def test_node_budget_and_stop(self):
        with patch.object(sections,'MAX_NODE_TESTS',1):
            with self.assertRaises(CatalogError):g.section(self.fixture(),.5)
        with self.assertRaises(InterruptedError):g.section(self.fixture(),.5,tick=lambda:(_ for _ in ()).throw(InterruptedError()))


if __name__=='__main__':unittest.main(verbosity=2)
