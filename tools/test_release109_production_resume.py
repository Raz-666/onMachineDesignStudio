#!/usr/bin/env python3
"""Focused .107 source/BOM/resume contracts, no repeated full calibration suite."""
from copy import deepcopy
import hashlib
import io
import json
import lzma
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile
from collections import Counter

import r2_practical as practical
import r2_practical_sources as sources
import r2_practical_batch as batch
import lego_rebrickable_ldraw_catalog as lego
from r2_catalog import CatalogError, Store
from test_release40_catalogues import FakeHTTP,page
from test_release49_bricks_gcode import settings


class ProductionResume(unittest.TestCase):
    def test_source_pack_checksum_paths_and_license_checked_without_execution(self):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w')as z:
            z.writestr('parts/example.dat','0 Example\n0 Author: Fixture Author\n0 !LICENSE Licensed under CC BY 4.0 : see CAreadme.txt\n')
        raw=buf.getvalue()
        with tempfile.TemporaryDirectory()as d,patch.dict(os.environ,R2_PRACTICAL_HOME=d),patch.object(sources,'SHA256',hashlib.sha256(raw).hexdigest()):
            path=Path(d)/'pack.zip';path.write_bytes(raw);root=sources.install(path)
            proxy=sources.SupplementalHTTP(FakeHTTP());url=sources.PREFIX+'parts/example.dat'
            self.assertEqual(proxy.get(url),b'0 Example\n0 Author: Fixture Author\n0 !LICENSE Licensed under CC BY 4.0 : see CAreadme.txt\n')
            provenance=proxy.annotate(dict(dependencies={'part':dict(url=url)}))
            self.assertEqual(provenance['dependencies']['part']['local_supplemental_source']['archive_sha256'],sources.SHA256)
            (root/'parts/example.dat').write_bytes(b'changed')
            with self.assertRaisesRegex(CatalogError,'geaendert'):proxy.get(url)
        for name,body in (('../bad.dat',''),('parts/unlicensed.dat','0 Author: Fixture\n')):
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,'w')as z:z.writestr(name,body)
            raw=buf.getvalue()
            with tempfile.TemporaryDirectory()as d,patch.dict(os.environ,R2_PRACTICAL_HOME=d),patch.object(sources,'SHA256',hashlib.sha256(raw).hexdigest()):
                path=Path(d)/'bad.zip';path.write_bytes(raw)
                with self.assertRaises(CatalogError):sources.install(path)
        with tempfile.TemporaryDirectory()as d:
            path=Path(d)/'bad.zip';path.write_bytes(b'not pinned')
            with self.assertRaisesRegex(CatalogError,'SHA256'):sources.install(path)

    def test_supplemental_library_never_replaces_official_or_unknown_paths(self):
        url='https://library.ldraw.org/library/official/parts/3001.dat'
        http=FakeHTTP(files={url:b'official'})
        with tempfile.TemporaryDirectory()as d,patch.dict(os.environ,R2_PRACTICAL_HOME=d):
            proxy=sources.SupplementalHTTP(http)
            self.assertEqual(proxy.get(url),b'official')
            self.assertIsNone(proxy.get(sources.PREFIX+'parts/missing.dat',missing=True))
            self.assertEqual(proxy.served,{})

    def job(self,root):
        rows=[dict(id='fixture',color='4',quantity=2,data=dict(part_num='fixture'))]
        cfg=settings();cfg.update(nozzle=.2,layer_h=.12,orientation='AUTO',support_mode='MODEL',color_mode='OFF')
        path=root/'manifest.json';gcode=root/'Plate-001.gcode';gcode.write_bytes(b'real retained bytes fixture\n')
        fingerprint=practical.sha(json.dumps(practical.cura_settings(cfg),sort_keys=True,separators=(',',':')).encode())
        record=dict(schema='r2-practical-production/1',complete_requested_bom=True,producer_sha256='previous-wrapper',
            rows=rows,settings=cfg,slicer=dict(package_sha256=practical.PACKAGE_SHA,settings_sha256=fingerprint),generated_instances=2,
            plates=[dict(file=gcode.name,requested_color='4',actual_gcode=dict(sha256=practical.sha(gcode.read_bytes())),instances=[
                dict(row=0,row_copy=i,part='fixture',color='4')for i in (1,2)])])
        path.write_text(json.dumps(record));return path,record,rows,cfg

    def test_resume_binds_full_profile_real_files_and_exact_numbered_copies(self):
        with tempfile.TemporaryDirectory()as d:
            path,j,rows,cfg=self.job(Path(d));self.assertIsNotNone(batch.reusable_job(path,rows,cfg))
            for mutate in (
                lambda x:x['plates'][0]['instances'].pop(),
                lambda x:x['plates'][0]['instances'][1].update(row_copy=1),
                lambda x:x['plates'][0]['instances'][0].update(color='5'),
                lambda x:x['plates'][0].update(file='../outside.gcode'),
                lambda x:x['settings'].update(max_velocity=30),
                lambda x:x['slicer'].update(package_sha256='not pinned')):
                changed=deepcopy(j);mutate(changed);path.write_text(json.dumps(changed))
                self.assertIsNone(batch.reusable_job(path,rows,cfg))
            path.write_text(json.dumps(j));(Path(d)/'Plate-001.gcode').write_bytes(b'corrupt')
            self.assertIsNone(batch.reusable_job(path,rows,cfg))

    def test_old_job_needs_all_actual_slicer_request_settings_not_producer_hash_alone(self):
        with tempfile.TemporaryDirectory()as d:
            path,j,rows,cfg=self.job(Path(d));del j['slicer']['settings_sha256'];path.write_text(json.dumps(j))
            self.assertIsNone(batch.reusable_job(path,rows,cfg))
            req=Path(d)/'Plate-001.request.json';request=dict(package_sha256=practical.PACKAGE_SHA,settings=practical.cura_settings(cfg))
            req.write_text(json.dumps(request));self.assertIsNotNone(batch.reusable_job(path,rows,cfg))
            request['settings']['hole_xy_offset']=.3;req.write_text(json.dumps(request));self.assertIsNone(batch.reusable_job(path,rows,cfg))

    def test_snapshot_xz_bounded_and_old_48_boms_unchanged(self):
        base=Path('docs-notes/verification-26.63-work/all-61-inventory-requests.json')
        original=json.loads(base.read_text());_,current=batch.read_snapshot('docs-notes/verification-26.107/botanicals-snapshot.json.xz')
        for number,rows in original['requested'].items():
            if rows:self.assertEqual(rows,current['requested'][number])
        self.assertEqual(sum(bool(rows)for rows in current['requested'].values()),56)
        self.assertEqual(len(current['supplement']['added']),8)
        # Real bundle, not replacement by one unrelated set or a guessed part count.
        bundle=current['supplement']['added'][1]
        by_number={r['set_num']:r for r in current['supplement']['added']}
        self.assertEqual([r['set_num']for r in by_number['5009239-1']['children']],['10309-1','10329-1'])
        with tempfile.TemporaryDirectory()as d:
            bad=Path(d)/'trailing.json.xz';bad.write_bytes(lzma.compress(b'{}')+b'junk')
            with self.assertRaises(ValueError):batch.read_snapshot(bad)

    def test_private_exact_input_cache_survives_retry_and_invalidates_on_profile_or_bytes(self):
        with tempfile.TemporaryDirectory()as d,patch.dict(os.environ,R2_PRACTICAL_HOME=d):
            root=Path(d);stl=root/'input.stl';stl.write_bytes(b'exact mesh bytes');raw=root/'output.raw';cfg=settings()
            def engine(*args):args[2].write_bytes(b'exact raw engine output')
            with patch.object(practical,'_run_slicer',side_effect=engine)as run:
                practical.run_slicer(root,stl,raw,cfg,lambda:None);self.assertEqual(run.call_count,1)
                raw.unlink();practical.run_slicer(root,stl,raw,cfg,lambda:None);self.assertEqual(run.call_count,1)
                self.assertEqual(raw.read_bytes(),b'exact raw engine output')
                practical.run_slicer(root,stl,raw,dict(cfg,nozzle=.6),lambda:None);self.assertEqual(run.call_count,2)
                stl.write_bytes(b'different mesh bytes');practical.run_slicer(root,stl,raw,cfg,lambda:None);self.assertEqual(run.call_count,3)

    def test_safe_stop_is_not_a_complete_set_and_keeps_completed_jobs(self):
        with tempfile.TemporaryDirectory()as d:
            root=Path(d);base=root/'snapshot.json';base.write_text(json.dumps(dict(requested={'fixture-1':[]})))
            out=root/'output';out.mkdir();old=out/'previous.gcode';old.write_bytes(b'keep')
            def stop():raise batch.ProductionStopped('fixture stop')
            with self.assertRaises(batch.ProductionStopped):batch.run(base,root,out,settings(),tick=stop)
            record=json.loads((out/'progress.json').read_text())
            self.assertTrue(record['stopped']);self.assertFalse(record['all_sets_generated']);self.assertEqual(old.read_bytes(),b'keep')

    def test_same_geometry_in_different_colors_loaded_once_and_bounded_plates_keep_all_quantities(self):
        mesh=[[(0,0,0),(2,0,0),(0,2,1)]]
        provenance=dict(kind='fixture',license='CC0',sha256='fixture')
        with tempfile.TemporaryDirectory()as d,patch.dict(os.environ,R2_PRACTICAL_HOME=d):
            root=Path(d);rows=[dict(id='fixture',color=str(c),quantity=q,data=dict(part_num='fixture'))for c,q in ((1,17),(2,1))]
            def wrap(raw,path,settings,instances):
                path.write_bytes(b'fixture gcode');return dict(sha256=practical.sha(path.read_bytes()),layers=1,extrusion_moves=1,instances_with_extrusion=len(instances))
            with patch.object(practical,'checked_engine',return_value=root),patch.object(practical,'source_mesh',return_value=(mesh,provenance))as load,patch.object(practical,'run_slicer',side_effect=lambda engine,stl,raw,settings,tick:raw.write_bytes(b'fixture raw')),patch.object(practical,'wrap_gcode',side_effect=wrap):
                result=practical.build(None,rows,root,**settings())
            manifest=json.loads(Path(result[-1]).read_text());self.assertEqual(load.call_count,1)
            self.assertEqual(sorted(len(p['instances'])for p in manifest['plates']),[1,1,8,8])
            self.assertEqual(manifest['generated_instances'],18)

    def test_csv_import_expands_real_bundle_keeps_spares_out_and_leaves_figures_or_empty_unresolved(self):
        from r2_inventory_snapshot import supplement
        tables={
          'inventories':'id,version,set_num\n1,1,bundle-1\n2,1,child-1\n3,1,empty-1\n4,1,figure-1\n',
          'inventory_sets':'inventory_id,set_num,quantity\n1,child-1,2\n',
          'colors':'id,name,rgb,is_trans\n4,Red,C91A09,False\n',
          'inventory_minifigs':'inventory_id,fig_num,quantity\n4,fig-fixture,1\n',
          'inventory_parts':'inventory_id,part_num,color_id,quantity,is_spare\n2,fixture,4,3,False\n2,fixture,4,99,True\n4,fixture,4,1,False\n'}
        with tempfile.TemporaryDirectory()as d:
            root=Path(d);base=root/'base.json';out=root/'out.json.xz'
            kept=[dict(id='old',quantity=7,color='4',data={})]
            base.write_text(json.dumps(dict(requested={'bundle-1':[],'empty-1':[],'figure-1':[],'absent-1':[],'existing-1':kept})))
            for name,text in tables.items():
                with zipfile.ZipFile(root/(name+'.csv.zip'),'w')as archive:archive.writestr(name+'.csv',text)
            receipt=supplement(base,root,out,'local-test-fixture')
            _,result=batch.read_snapshot(out)
            self.assertEqual(result['requested']['bundle-1'][0]['quantity'],6)
            self.assertEqual(result['requested']['existing-1'],kept)
            self.assertEqual(set(receipt['missing']),{'empty-1','figure-1','absent-1'})
            self.assertEqual(len(receipt['inputs']),5)

    def bundle_http(self,cycle=False):
        b=lego.BASE
        part=dict(part=dict(part_num='fixture',name='Fixture'),color=dict(id=4,name='Red'),quantity=3,is_spare=False)
        return FakeHTTP({
            b+'sets/bundle-1/parts/?page_size=1000&inc_minifig_parts=1':page([]),
            b+'sets/bundle-1/sets/?page_size=1000':page([dict(set=dict(set_num='bundle-1'if cycle else'child-1'),quantity=2)]),
            b+'sets/child-1/parts/?page_size=1000&inc_minifig_parts=1':page([part])})

    def test_live_bundle_expands_real_child_bom_in_same_atomic_basket(self):
        with tempfile.TemporaryDirectory()as d:
            store=Store(Path(d)/'store')
            try:
                lego.add_set(store,self.bundle_http(),'bundle-1',2)
                row=store.basket('bricks')[0]
                self.assertEqual(row['quantity'],12)
                self.assertEqual(row['data']['source_inventory_path'],['bundle-1','child-1'])
            finally:store.close()

    def test_live_bundle_cycle_or_invalid_quantity_never_changes_basket(self):
        with tempfile.TemporaryDirectory()as d:
            store=Store(Path(d)/'store')
            try:
                for cycle in (True,False):
                    http=self.bundle_http(cycle)
                    if not cycle:http.pages[lego.BASE+'sets/bundle-1/sets/?page_size=1000']['results'][0]['quantity']=float('nan')
                    with self.assertRaises(CatalogError):lego.add_set(store,http,'bundle-1')
                    self.assertEqual(store.basket('bricks'),[])
            finally:store.close()


if __name__=='__main__':unittest.main(verbosity=2)
