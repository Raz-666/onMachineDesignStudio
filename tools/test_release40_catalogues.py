#!/usr/bin/env python3
"""Real catalogue contracts on deterministic paged/mesh fixtures; no network/keys/printer."""
import ast
import base64
from copy import deepcopy
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shlex
import struct
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit, parse_qs
import jinja2
import r2_catalog as core
import lego_rebrickable_ldraw_catalog as lego
import rc_modellbau_catalog_builder as rc
import r2_catalog_service as service
from test_release39_calibration_feedback import config, render

ROOT=Path(__file__).resolve().parents[1]


class FakeHTTP:
    def __init__(self,pages=None,files=None):
        self.pages=pages or {};self.files=files or {};self.calls=[];self.tick=lambda:None
    def json(self,url,force=False):
        self.calls.append((url,force));data=self.pages[url]
        if isinstance(data,Exception):raise data
        return deepcopy(data)
    def get(self,url,force=False,missing=False):
        self.calls.append((url,force))
        if url in self.files:return self.files[url]
        if missing:return None
        raise core.CatalogError('Fixture resource missing')


def page(rows,next=None):return dict(results=rows,next=next)


def rb_fixture():
    b=lego.BASE
    return FakeHTTP({b+'themes/?page_size=1000':page([dict(id=1,name='Botanicals',parent_id=None),dict(id=2,name='Flowers',parent_id=1)]),
      b+'colors/?page_size=1000':page([dict(id=0,name='Black'),dict(id=4,name='Red')]),
      b+'parts/?page_size=1000':page([dict(part_num='3001',name='Brick')],b+'parts/?page=2'),
      b+'parts/?page=2':page([dict(part_num='3626',name='Minifig Head')]),
      b+'sets/?page_size=1000':page([dict(set_num='new-1',name='New flowers',theme_id=2),dict(set_num='40460-1',name='Roses',theme_id=99)])})


def macro_printer(pending=False,arm='',token='a'*64):
    return {'save_variables':{'variables':{}},'gcode_macro _STATE':{'gen_arm':arm},
      'gcode_macro _CATALOG_UI':dict(pending=pending,token=token,bricks_snapshot='b'*64,rc_snapshot='c'*64)}


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.store=core.Store(self.root/'data')
    def tearDown(self):self.store.close();self.tmp.cleanup()

    def test_full_pagination_theme_descendants_and_figures(self):
        h=rb_fixture();lego.refresh(self.store,h)
        self.assertEqual(self.store.page('bricks','parts')['total'],2)
        self.assertEqual(self.store.page('bricks','botanicals')['total'],2)
        self.assertIn('3626',[r['id'] for r in self.store.page('bricks','parts')['rows']])
        self.assertEqual(len(h.calls),5)

    def test_known_botanical_sets_visible_offline_without_inventing_inventory(self):
        sent=[]
        data=service.push_ui(self.store,'bricks','botanicals',0,'',sent.append)
        self.assertEqual(len(lego._bundled_botanical_snapshot()['names']),data['total'])
        ids=[]
        for n in range((data['total']+7)//8):
            ids.extend(r['id'] for r in service.push_ui(self.store,'bricks','botanicals',n,'',sent.append)['rows'])
        self.assertEqual(set(lego._bundled_botanical_snapshot()['names']) | set(lego.BOTANICALS_SETS),set(ids))
        self.assertTrue(self.store.item('bricks','botanicals','40460-1')['local_index_only'])
        self.assertEqual([],self.store.basket('bricks'))
        # A real refreshed entry must not be overwritten by the offline index.
        with self.store.db:self.store.put('bricks','botanicals','40460-1','Real name',{'set_num':'40460-1','source':'remote'})
        service.push_ui(self.store,'bricks','botanicals',0,'',sent.append)
        self.assertEqual('remote',self.store.item('bricks','botanicals','40460-1')['source'])
        self.assertEqual(0,self.store.db.execute("SELECT count(*) FROM items WHERE kind LIKE 'inventory-%'").fetchone()[0])

    def test_refresh_error_rolls_back_entire_previous_snapshot(self):
        h=rb_fixture();lego.refresh(self.store,h);h.pages[lego.BASE+'parts/?page=2']=core.CatalogError('HTTP 429')
        with self.assertRaises(core.CatalogError):lego.refresh(self.store,h,True)
        self.assertEqual(self.store.page('bricks','parts')['total'],2)
        self.assertTrue(all(force for _,force in h.calls[-4:]))

    def test_pagination_refuses_foreign_host_and_loops(self):
        for next_url in ['https://evil.invalid/steal',lego.BASE+'parts/']:
            h=FakeHTTP({lego.BASE+'parts/':page([],next_url)})
            with self.assertRaises(core.CatalogError):list(lego.pages(h,'parts/'))
            self.assertEqual(len(h.calls),1)

    def test_baskets_merge_color_and_persist_separate_from_legacy(self):
        self.store.add('bricks','3001',0,2,{'part_num':'3001'})
        self.store.add('bricks','3001',0,3,{'part_num':'3001'})
        self.store.add('bricks','3001',4,1,{'part_num':'3001'})
        self.store.add('rc','3001',0,7,{'path':'3001.stl'})
        self.store.close();self.store=core.Store(self.root/'data')
        self.assertEqual([r['quantity'] for r in self.store.basket('bricks')],[5,1])
        self.assertEqual(self.store.basket('rc')[0]['quantity'],7)
        self.store.remove_last('bricks');self.assertEqual(len(self.store.basket('bricks')),1)
        self.store.clear('bricks');self.assertEqual(self.store.basket('bricks'),[])
        self.assertEqual(len(self.store.basket('rc')),1)

    def test_paged_literal_search_no_hidden_eight_or_25_cap(self):
        with self.store.db:
            for i in range(35):self.store.put('rc','parts',str(i),'Asset %d'%i,dict(id=i))
        self.assertEqual(self.store.page('rc','parts',3)['total'],35)
        self.assertEqual(len(self.store.page('rc','parts',4)['rows']),3)
        self.assertEqual(self.store.page('rc','parts',0,'%')['total'],0)
        self.assertEqual(self.store.page('rc','parts',0,'Asset 34')['total'],1)

    def inventory(self):
        return FakeHTTP({lego.BASE+'sets/40460-1/parts/?page_size=1000&inc_minifig_parts=1':page([
          dict(part=dict(part_num='3001',name='Brick'),color=dict(id=4,name='Red'),quantity=3,is_spare=False),
          dict(part=dict(part_num='3001',name='Spare'),color=dict(id=4,name='Red'),quantity=1,is_spare=True)])})

    def test_authoritative_set_inventory_count_color_spares(self):
        lego.add_set(self.store,self.inventory(),'40460-1',2)
        row=self.store.basket('bricks')[0]
        self.assertEqual((row['id'],row['color'],row['quantity']),('3001','4',6))
        self.assertEqual(row['data']['source_set'],'40460-1')
        self.assertEqual(self.store.page('bricks','inventory-40460-1')['total'],2)

    def test_set_uses_committed_inventory_only_when_source_unavailable(self):
        lego.add_set(self.store, self.inventory(), '40460-1')
        self.store.clear('bricks')
        url = lego.BASE+'sets/40460-1/parts/?page_size=1000&inc_minifig_parts=1'
        for error in (core.CatalogError('Catalogue network failed - old cache retained'),
                      core.CatalogError('Rebrickable key missing - run catalogue setup in terminal')):
            self.store.clear('bricks')
            result = lego.add_set(self.store, FakeHTTP({url:error}), '40460-1', 2)
            self.assertTrue(result['cached_inventory'])
            row = self.store.basket('bricks')[0]
            self.assertEqual(6, row['quantity'])
            self.assertEqual('cached-offline-may-be-outdated', row['data']['inventory_source_status'])
        self.store.clear('bricks')
        self.store.add('bricks', '3001', 4, 1, {'part_num': '3001'})
        lego.add_set(self.store, FakeHTTP({url:core.CatalogError('Catalogue network failed')}), '40460-1')
        self.assertEqual(['40460-1'], self.store.basket('bricks')[0]['data']['cached_inventory_sets'])
        self.store.clear('bricks')
        with self.assertRaises(core.CatalogError):
            lego.add_set(self.store, FakeHTTP({url:core.CatalogError('Invalid catalogue JSON')}), '40460-1')
        self.assertEqual([], self.store.basket('bricks'))
        with self.assertRaises(core.CatalogError):
            lego.add_set(self.store, FakeHTTP({lego.BASE+'sets/other-1/parts/?page_size=1000&inc_minifig_parts=1':core.CatalogError('Catalogue network failed')}), 'other-1')

    def test_original_snapshot_is_offline_selectable_without_guessing(self):
        url = lego.BASE+'sets/40460-1/parts/?page_size=1000&inc_minifig_parts=1'
        unavailable = FakeHTTP({url:core.CatalogError('Rebrickable key missing - run catalogue setup in terminal')})
        result = lego.add_set(self.store, unavailable, '40460-1')
        snapshot = lego._bundled_botanical_snapshot()['requested']['40460-1']
        expected = sum(row['quantity'] for row in snapshot)
        actual = self.store.basket('bricks')
        self.assertTrue(result['cached_inventory'])
        self.assertEqual(expected, sum(row['quantity'] for row in actual))
        self.assertTrue(all(row['data']['inventory_source_status'] == 'bundled-107-may-be-outdated' for row in actual))
        self.assertTrue(all('40460-1' in row['data']['cached_inventory_sets'] for row in actual))
        # Unknown inventory is a typed set request, never a fabricated part.
        missing = lego.BASE+'sets/11515-1/parts/?page_size=1000&inc_minifig_parts=1'
        result = lego.add_set(self.store, FakeHTTP({missing:core.CatalogError('Catalogue network failed')}), '11515-1')
        self.assertTrue(result['inventory_unknown'])
        marker = next(row for row in self.store.basket('bricks') if row['id']=='SET-11515-1')
        self.assertTrue(marker['data']['inventory_unavailable'])
        with self.assertRaises(core.CatalogInventoryUnavailable):
            lego.part_mesh(None, marker['data'])

    def test_known_unknown_set_handles_404_or_empty_without_masking_bad_data(self):
        parts=lego.BASE+'sets/11515-1/parts/?page_size=1000&inc_minifig_parts=1'
        children=lego.BASE+'sets/11515-1/sets/?page_size=1000'
        for pages in ({parts:core.CatalogError('Catalogue HTTP 404 - old cache retained')},
                      {parts:{'results':[],'next':None},children:{'results':[],'next':None}}):
            self.store.clear('bricks')
            self.assertTrue(lego.add_set(self.store,FakeHTTP(pages),'11515-1')['inventory_unknown'])
        self.store.clear('bricks')
        with self.assertRaises(core.CatalogError):
            lego.add_set(self.store,FakeHTTP({parts:core.CatalogError('Invalid catalogue JSON')}),'11515-1')
        self.assertEqual([],self.store.basket('bricks'))

    def test_unknown_set_is_selectable_and_ui_never_calls_it_a_part(self):
        token=service.put_token(self.store.root,'views',dict(domain='bricks',kind='botanicals',
                                rows=[dict(id='11515-1',title='Unknown inventory',data={})]))
        url=lego.BASE+'sets/11515-1/parts/?page_size=1000&inc_minifig_parts=1'
        sent=[]
        service.run_action(dict(catalog_action='set',catalog_token=token,catalog_slot=0,catalog_count=2),
            self.root,sent.append,store=self.store,http=FakeHTTP({url:core.CatalogError('Catalogue network failed')}))
        self.assertIn('Stueckliste unbekannt', '\n'.join(sent))
        sent=[]
        service.run_action(dict(catalog_action='list'),self.root,sent.append,store=self.store,http=FakeHTTP())
        self.assertIn('2x Set 11515-1: Stueckliste unbekannt','\n'.join(sent))
        self.assertIn('2x 11515-1 BOM unbekannt','\n'.join(sent))

    def test_offline_set_selection_reports_stale_inventory_in_ui(self):
        token = service.put_token(self.store.root, 'views', dict(domain='bricks', kind='botanicals',
                                  rows=[dict(id='40460-1', title='Tulips', data={})]))
        url = lego.BASE+'sets/40460-1/parts/?page_size=1000&inc_minifig_parts=1'
        sent = []
        service.run_action(dict(catalog_action='set', catalog_token=token, catalog_slot=0),
                           self.root, sent.append, store=self.store,
                           http=FakeHTTP({url:core.CatalogError('Catalogue network failed')}))
        self.assertIn('gespeicherte Setliste verwendet; sie kann veraltet sein', '\n'.join(sent))
        self.assertGreater(len(self.store.basket('bricks')), 0)

    def test_service_reports_empty_job_not_printed_parts(self):
        token=service.put_token(self.store.root,'snapshots',dict(domain='bricks',parts=[dict(id='absent',color='4',quantity=1,data={'part_num':'absent'})]))
        folder=self.root/'fixture';folder.mkdir()
        gcode=folder/'Bricks-Empty.gcode';gcode.write_text('PRINT_START\nPRINT_END\n')
        manifest=folder/'manifest.json';manifest.write_text(json.dumps(dict(status='NO_PARTS',empty_job=True)))
        from test_catalog_preparation_queue import SETTINGS
        values=dict(catalog_action='gcode',catalog_snapshot=token,catalog_gcode_request=repr(SETTINGS))
        sent=[]
        with patch('r2_bricks_gcode.build',return_value=[str(gcode),str(manifest)]):
            service.run_action(values,self.root,sent.append,store=self.store,http=FakeHTTP())
        self.assertIn('Leerdatei mit Start/Purge/Ende', '\n'.join(sent))
        self.assertNotIn('G-Code 1 Platten', '\n'.join(sent))
        sent=[];values['catalog_action']='practical'
        with patch('r2_practical.build',return_value=[str(manifest)]):
            service.run_action(values,self.root,sent.append,store=self.store,http=FakeHTTP(),submit_plates=lambda *a,**k:None)
        self.assertIn('Leerdatei mit Start/Purge/Ende', '\n'.join(sent))
        self.assertNotIn('Platten einzeln dauerhaft gespeichert', '\n'.join(sent))

    def test_inventory_cap_prevents_partial_add(self):
        self.store.add('bricks','old',0,9999,{})
        for i in range(9):self.store.add('bricks',str(i),0,9999,{})
        before=self.store.basket('bricks')
        with self.assertRaises(core.CatalogError):lego.add_set(self.store,self.inventory(),'40460-1',100)
        self.assertEqual(self.store.basket('bricks'),before)

    def test_set_inventory_duplicate_rows_and_cross_set_membership_not_lost(self):
        h=self.inventory();url=next(iter(h.pages))
        h.pages[url]['results'].append(deepcopy(h.pages[url]['results'][0]))
        lego.add_set(self.store,h,'40460-1')
        self.assertEqual(self.store.basket('bricks')[0]['quantity'],6)
        self.store.add('bricks','3001',4,2,dict(part_num='3001',source_set='other-1'))
        row=self.store.basket('bricks')[0]
        self.assertEqual(row['quantity'],8)
        self.assertEqual(row['data']['contributions'],{'set:40460-1':6,'set:other-1':2})

    def test_ldraw_recursive_matrix_quad_units_and_dependency_hashes(self):
        base='https://library.ldraw.org/library/official/'
        h=FakeHTTP({lego.BASE+'parts/3001/':dict(external_ids={'LDraw':['3001']})},
          {base+'parts/3001.dat':b'0 !LICENSE CC BY 4.0\n1 16 10 0 0 0 -1 0 1 0 0 0 0 1 s/one.dat\n',
           base+'parts/s/one.dat':b'4 16 0 0 0 1 0 0 1 1 0 0 1 0\n'})
        mesh,proof=lego.part_mesh(h,dict(part_num='3001'))
        self.assertEqual(len(mesh),2)
        self.assertEqual(mesh[0][0],(4.,0.,0.))
        self.assertEqual(mesh[0][1],(4.,0.,-.4))
        self.assertAlmostEqual(mesh[0][2][0],3.6)
        self.assertEqual(len(proof['dependencies']),2)
        p=self.root/'model.obj';lego.write_obj(p,mesh)
        self.assertEqual(p.read_text().count('\nf '),2)

    def test_ldraw_primitives_cycles_missing_ambiguous_fail_closed(self):
        b='https://library.ldraw.org/library/official/'
        h=FakeHTTP(files={b+'parts/a.dat':b'1 16 0 0 0 1 0 0 0 1 0 0 0 1 a.dat'})
        with self.assertRaises(core.CatalogError):lego.LDraw(h).visit('a.dat')
        with self.assertRaises(core.CatalogError):lego.LDraw(h).visit('../a.dat')
        with self.assertRaises(core.CatalogError):lego.LDraw(h).visit('missing.dat')
        h=FakeHTTP({lego.BASE+'parts/3001/':dict(external_ids={'LDraw':['a','b']})})
        with self.assertRaises(core.CatalogError):lego.part_mesh(h,dict(part_num='3001'))

    def test_ldraw_primitive_fallback_and_nonfinite_guard(self):
        b='https://library.ldraw.org/library/official/'
        h=FakeHTTP(files={b+'p/48/disc.dat':b'3 16 0 0 0 1 0 0 0 1 0'})
        obj=lego.LDraw(h);obj.visit('48/disc.dat');self.assertEqual(len(obj.mesh),1)
        h.files[b+'p/48/disc.dat']=b'3 16 nan 0 0 1 0 0 0 1 0'
        with self.assertRaises(core.CatalogError):lego.LDraw(h).visit('48/disc.dat')

    def test_rc_all_assets_actual_branch_pinned_sha_and_license(self):
        src=dict(id='fixture',owner='owner',repo='repo',model='Test')
        base='https://api.github.com/repos/owner/repo'
        h=FakeHTTP({base:dict(default_branch='actual',full_name='owner/repo',license={'spdx_id':'MIT'}),
          base+'/commits/actual':dict(sha='c'*40,commit={'tree':{'sha':'t'*40}}),
          base+'/git/trees/'+'t'*40+'?recursive=1':dict(truncated=False,tree=[
          dict(type='blob',path='folder/part%d.stl'%i,sha='%040x'%i) for i in range(32)])})
        with patch.object(rc,'API_SOURCES',[src]):rc.refresh(self.store,h)
        self.assertEqual(self.store.page('rc','parts')['total'],32)
        row=self.store.page('rc','parts')['rows'][0]['data']
        self.assertEqual((row['commit'],row['license']),('c'*40,'MIT'))
        self.assertIn('/commits/actual',h.calls[1][0])

    def test_rc_truncated_tree_expands_instead_of_silent_cut(self):
        src=dict(id='f',owner='a',repo='b',model='Test');b='https://api.github.com/repos/a/b'
        h=FakeHTTP({b:dict(default_branch='main',full_name='a/b'),b+'/commits/main':dict(sha='c'*40,commit={'tree':{'sha':'x'}}),
          b+'/git/trees/x?recursive=1':dict(truncated=True,tree=[]),
          b+'/git/trees/x':dict(tree=[dict(type='tree',path='sub',sha='y')]),
          b+'/git/trees/y?recursive=1':dict(tree=[dict(type='blob',path='a.obj',sha='a'*40)])})
        with patch.object(rc,'API_SOURCES',[src]):rc.refresh(self.store,h)
        self.assertEqual(self.store.page('rc','parts')['rows'][0]['data']['path'],'sub/a.obj')

    def test_rc_blob_hash_and_collision_safe_identity(self):
        data=b'v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n'
        sha=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        row=dict(repository='o/r',blob_sha=sha)
        h=FakeHTTP({'https://api.github.com/repos/o/r/git/blobs/'+sha:dict(encoding='base64',content=base64.b64encode(data).decode())})
        self.assertEqual(rc.asset_bytes(h,row),data)
        h.pages[next(iter(h.pages))]['content']=base64.b64encode(b'changed').decode()
        with self.assertRaises(core.CatalogError):rc.asset_bytes(h,row)

    def test_rc_stl_input_obj_only_output_and_negative_cases(self):
        data=b'\0'*80+struct.pack('<I',1)+struct.pack('<12fH',0,0,1,0,0,0,1,0,0,0,1,0,0)
        p=self.root/'part.obj';rc.obj_from_asset(p,data,'part.stl')
        self.assertIn('f 1 2 3',p.read_text())
        with self.assertRaises(core.CatalogError):rc.obj_from_asset(p,b'fake','part.step')
        with self.assertRaises(core.CatalogError):rc.obj_from_asset(p,b'v nan 0 0\nf 1 1 1','part.obj')
        with self.assertRaises(core.CatalogError):rc.obj_from_asset(p,b'v 0 0 0\nf 0 1 1','part.obj')

    def test_ui_opaque_tokens_safe_gcode_and_snapshot_binding(self):
        with self.store.db:self.store.put('bricks','parts','evil',"title\";G28\n",dict(part_num='evil'))
        self.store.add('bricks','3001',0,2,dict(part_num='3001'))
        sent=[];service.push_ui(self.store,'bricks','parts',0,'',sent.append)
        script=sent[0];self.assertNotIn(';',script);self.assertNotIn('G28\n',script)
        values={}
        for line in script.splitlines():
            if line.startswith('SET_GCODE_VARIABLE'):
                args=dict(v.split('=',1) for v in shlex.split(line)[1:])
                values[args['VARIABLE']]=ast.literal_eval(args['VALUE'])
        self.assertEqual(len(values['rows']),8)
        snap=service.get_token(self.store.root,'snapshots',values['bricks_snapshot'])
        self.store.add('bricks','3001',0,1,dict(part_num='3001'))
        self.assertEqual(snap['parts'][0]['quantity'],2)
        self.assertEqual(self.store.basket('bricks')[0]['quantity'],3)
        with self.assertRaises(core.CatalogError):service.get_token(self.store.root,'views','../../outside')

    def test_stale_page_selection_uses_original_payload(self):
        with self.store.db:
            self.store.put('bricks','parts','3001','Brick',dict(part_num='3001'))
            self.store.put('bricks','colors','0','Black',dict(id=0))
        sent=[];service.push_ui(self.store,'bricks','parts',0,'',sent.append)
        token=re.search(r'VARIABLE=token VALUE=\'"([a-f0-9]+)',sent[0])[1]
        with self.store.db:self.store.put('bricks','parts','0001','Other',dict(part_num='0001'))
        service.run_action(dict(catalog_action='add',catalog_token=token,catalog_slot=0),self.root,sent.append,store=self.store,http=FakeHTTP())
        self.assertEqual(self.store.basket('bricks')[0]['id'],'3001')
        self.assertIn('pending VALUE=False',sent[-1])

    def test_model_export_no_overwrite_no_autoprint_and_cancel_cleanup(self):
        data=b'v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n'
        sha=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        row=dict(repository='o/r',blob_sha=sha,path='a.obj')
        h=FakeHTTP({'https://api.github.com/repos/o/r/git/blobs/'+sha:dict(encoding='base64',content=base64.b64encode(data).decode())})
        basket=[dict(id='same',color='0',quantity=3,data=row)]
        paths=core.export_models(self.store,h,'rc',deepcopy(basket),self.root)
        saved={p:Path(p).read_bytes() for p in paths}
        second=core.export_models(self.store,h,'rc',deepcopy(basket),self.root)
        self.assertTrue(all('/V02_' in p for p in second))
        self.assertTrue(all(Path(p).read_bytes()==b for p,b in saved.items()))
        self.assertFalse(any(p.endswith('.gcode') for p in paths))
        manifest=json.loads(next(Path(p).read_text() for p in paths if p.endswith('.json')))
        self.assertFalse(manifest['print_ready']);self.assertEqual(manifest['parts'][0]['quantity'],3)
        def cancel():raise RuntimeError('cancel fixture')
        with self.assertRaises(RuntimeError):core.export_models(self.store,h,'rc',deepcopy(basket),self.root,cancel)
        self.assertEqual(len(list((self.root/'RCModels').iterdir())),2)

    def test_poll_no_replay_fifo_request_snapshot_and_shared_queue(self):
        queued=[];state={};values={'catalog_nonce':5,'catalog_action':'page'}
        service.poll(state,values,self.root,lambda *a,**k:queued.append((a,k)),lambda x:None)
        self.assertEqual(queued,[])
        values['catalog_nonce']=6
        service.poll(state,values,self.root,lambda *a,**k:queued.append((a,k)),lambda x:None)
        values['catalog_action']='clear'
        service.poll(state,values,self.root,lambda *a,**k:queued.append((a,k)),lambda x:None)
        self.assertEqual(len(queued),1);self.assertEqual(queued[0][1]['ram_min'],110)
        with patch.object(service,'run_action',return_value=[]) as run:
            queued[0][0][2]();self.assertEqual(run.call_args[0][0]['catalog_action'],'page')

    def test_macro_export_two_click_fingerprint_pending_and_injection(self):
        cfg=config('macros/19_bricks.cfg')['gcode_macro CATALOG_ACTION']['gcode']
        params=dict(ACTION='export',DOMAIN='bricks',CONFIRM='1')
        first=render(cfg,macro_printer(),params)
        self.assertIn('_GEN_ARM KEY=cat_bricks_export_'+'b'*64,first)
        self.assertNotIn('VARIABLE=catalog_nonce',first)
        second=render(cfg,macro_printer(arm='cat_bricks_export_'+'b'*64),params)
        self.assertIn('VARIABLE=catalog_nonce',second)
        pending=render(cfg,macro_printer(pending=True),params)
        self.assertNotIn('VARIABLE=catalog_nonce',pending)
        bad=render(cfg,macro_printer(),dict(QUERY='evil";G28'))
        self.assertIn('Invalid catalogue request',bad);self.assertNotIn('VARIABLE=catalog_nonce',bad)

    def test_remote_parse_error_never_becomes_gcode_exception_text(self):
        data=b'v BAD_REMOTE_WORD 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n'
        sha=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        asset=dict(repository='o/r',blob_sha=sha,path='part.obj')
        snap=service.put_token(self.store.root,'snapshots',dict(domain='rc',parts=[dict(id='part',color=0,quantity=1,data=asset)]))
        http=FakeHTTP({'https://api.github.com/repos/o/r/git/blobs/'+sha:dict(encoding='base64',content=base64.b64encode(data).decode())})
        sent=[]
        with self.assertRaises(core.CatalogError) as error:
            service.run_action(dict(catalog_domain='rc',catalog_action='export',catalog_snapshot=snap),
                               self.root,sent.append,store=self.store,http=http)
        self.assertNotIn('BAD_REMOTE_WORD',str(error.exception))
        self.assertNotIn('BAD_REMOTE_WORD',''.join(sent))
        self.assertEqual(list((self.root/'RCModels').iterdir()),[])

    def test_set_confirmation_binds_exact_page_slot_count_and_clear_snapshot(self):
        cfg=config('macros/19_bricks.cfg')['gcode_macro CATALOG_ACTION']['gcode']
        params=dict(ACTION='set',DOMAIN='bricks',KIND='sets',SLOT='0',COUNT='1',CONFIRM='1')
        first=render(cfg,macro_printer(),params)
        key=re.search(r'_GEN_ARM KEY=(\S+)',first)[1]
        same=render(cfg,macro_printer(arm=key),params)
        self.assertIn('VARIABLE=catalog_nonce',same)
        for changed in (dict(params,SLOT='1'),dict(params,COUNT='2'),dict(params,TOKEN='c'*64)):
            changed_text=render(cfg,macro_printer(arm=key),changed)
            self.assertIn('_GEN_ARM KEY=',changed_text)
            self.assertNotIn('VARIABLE=catalog_nonce',changed_text)
        clear=render(cfg,macro_printer(),dict(ACTION='clear',CONFIRM='1'))
        self.assertIn('cat_bricks_clear_'+'b'*64,clear)

    def test_menu_generic_separate_rc_and_botanicals_and_all_rows(self):
        cfg=config('menus/lcd_menues.cfg')
        for suffix in ('cat','create','q'):
            row=cfg['menu __main __gen __bricks __'+suffix]
            self.assertNotEqual(row.get('enable'),'{False}')
            self.assertIn('Generic',row['name'])
        figures=cfg['menu __main __gen __bricks __fig']
        self.assertNotEqual(figures.get('enable'),'{False}')
        self.assertIn('Generic',figures['name'])
        for path in ('__main __gen __bricks __usr','__main __gen __bricks __fig __usr'):
            self.assertNotEqual(cfg['menu '+path].get('enable'),'{False}')
        self.assertIn('GEN_FIGURES CONFIRM=1',cfg['menu __main __gen __bricks __fig __go']['gcode'])
        self.assertIn('BRICK_CREATE CONFIRM=1',cfg['menu __main __gen __bricks __create']['gcode'])
        self.assertIn('GEN_BOTANICALS',cfg['menu __main __gen __bricks __botanicals']['enable'])
        for root in ('__main __gen __bricks __online','__main __gen __rc'):
            for i in range(8):self.assertIn('menu '+root+' __view __p'+str(i),cfg)
        self.assertIn('menu __main __gen __bricks __originals',cfg)
        engine=(ROOT/'tools/r2_postproc.py').read_text()
        self.assertIn('_catalog_poll(catalog_state, rv, directory, _spawn_job,',engine)
        self.assertIn("catalog_state.update(started=True, nonce=_np.get('catalog_nonce')",engine)
        self.assertIn('R2_POSTPROC_COMPAT_SHIM = 1', (ROOT/'tools/r2_postproc_next.py').read_text())

    def test_http_scope_key_no_redirect_no_sticky_error_marker(self):
        http=core.HTTP(self.root,config={'rebrickable_key':'LOCAL_FIXTURE_ONLY'})
        for url in ('http://rebrickable.com/api/v3/lego/parts/','https://evil.invalid/','https://rebrickable.com/elsewhere','https://u:p@api.github.com/'):
            with self.assertRaises(core.CatalogError):http.get(url)
        self.assertEqual(list((self.root/'http').glob('*')),[])
        with self.assertRaises(core.CatalogError):core.NoRedirect().redirect_request(None,None,302,'',{},'https://evil.invalid')

    def test_auto_refresh_is_off_by_default_durable_and_no_boot_model_replay(self):
        queued=[];enqueue=lambda *a,**k:queued.append(a)
        with patch.dict(os.environ,{'R2_CATALOG_HOME':str(self.root/'auto')}):
            service.poll({}, {'catalog_nonce':123},self.root,enqueue,lambda s:None)
            self.assertEqual(queued,[])
            state={}
            with patch.object(service.time,'monotonic',return_value=1000):
                service.poll(state, {'catalog_auto_hours':24},self.root,enqueue,lambda s:None)
            self.assertEqual(len(queued),2)
            with patch.object(service.time,'monotonic',return_value=2000):
                service.poll({}, {'catalog_auto_hours':24},self.root,enqueue,lambda s:None)
            self.assertEqual(len(queued),2,'durable attempt timestamp prevents every-restart retries')
            self.assertTrue(all('auto:' in x[1] for x in queued))

    def test_internal_list_is_paged_on_lcd_and_color_pick_uses_source_id(self):
        self.store.add('bricks','3001',4,3,dict(part_num='3001'))
        sent=[];service.push_ui(self.store,'bricks','basket',0,'',sent.append)
        self.assertIn('3x 3001 C4',sent[0])
        with self.store.db:self.store.put('bricks','colors','4','Red',dict(id=4,name='Red'))
        sent=[];service.push_ui(self.store,'bricks','colors',0,'',sent.append)
        token=re.search(r'VARIABLE=token VALUE=\'"([a-f0-9]+)',sent[0])[1]
        service.run_action(dict(catalog_action='color',catalog_kind='colors',catalog_token=token,catalog_slot=0),
                           self.root,sent.append,store=self.store,http=FakeHTTP())
        self.assertTrue(any('VARIABLE=catalog_color VALUE=4' in line for line in sent))

    def test_private_setup_unattended_never_prompts_or_writes(self):
        import r2_catalog_cli as cli
        path=self.root/'private/settings.json'
        with patch.dict(os.environ,{'R2_CATALOG_CONFIG':str(path),'REBRICKABLE_API_KEY':''}), \
             patch.object(cli.sys.stdin,'isatty',return_value=False), \
             patch.object(cli.getpass,'getpass',side_effect=AssertionError('must not prompt')):
            cli.configure()
        self.assertFalse(path.exists())

    def test_global_cancel_also_interrupts_busy_yield_old_backlog_A38_06(self):
        import r2_postproc as pp
        old_yield=dict(pp._JOB_YIELD);old_kill=pp._JOB_STATE.get('kill')
        try:
            pp._JOB_YIELD.update(on=True,n=0,busy_aware=True)
            pp._JOB_STATE['kill']=None
            def after_wait(seconds):pp._JOB_STATE['kill']='STOP'
            with patch.object(pp,'_printer_busy',side_effect=[True,True,True,False]), patch.object(pp.time,'sleep',side_effect=after_wait) as wait:
                with self.assertRaises(pp._JobCancelled):pp._job_tick(every=1)
                self.assertEqual(wait.call_count,1)
        finally:
            pp._JOB_YIELD.clear();pp._JOB_YIELD.update(old_yield)
            pp._JOB_STATE['kill']=old_kill

    def test_http_real_cache_force_and_credential_host_scope(self):
        import io,itertools
        calls=[]
        class Opener:
            def open(self,request,timeout):
                calls.append((request,timeout));return io.BytesIO(b'{"results":[]}')
        clock=itertools.count(100,2)
        http=core.HTTP(self.root,config={'rebrickable_key':'LOCAL_FIXTURE_ONLY'})
        with patch.object(core.urllib.request,'build_opener',return_value=Opener()), \
             patch.object(core.time,'monotonic',side_effect=lambda:next(clock)):
            url=lego.BASE+'parts/'
            self.assertEqual(http.json(url),{'results':[]})
            http.json(url);self.assertEqual(len(calls),1)
            http.json(url,True);self.assertEqual(len(calls),2)
            http.json('https://api.github.com/repos/o/r');self.assertEqual(len(calls),3)
        self.assertEqual(calls[0][0].get_header('Authorization'),'key LOCAL_FIXTURE_ONLY')
        self.assertIsNone(calls[2][0].get_header('Authorization'))
        self.assertTrue(all(timeout==20 for _,timeout in calls))
        self.assertFalse(any(b'LOCAL_FIXTURE_ONLY' in p.read_bytes() for p in (self.root/'http').iterdir()))

    def test_supplied_scripts_preserved_imports_prompt_and_network_free(self):
        expected={'lego_rebrickable_ldraw_catalog':'7951cf023ffe9f748dffc91abd861ee110335a5c152fabbdd53def7f6ba15e5f',
                  'rc_modellbau_catalog_builder':'284e56ad45bed0730f400edf70f6d4033930535d9fa5d6391dff9ebe27c6c414'}
        for name,sha in expected.items():
            self.assertEqual(hashlib.sha256((ROOT/'docs-notes/imported-26.40'/(name+'.original.py.txt')).read_bytes()).hexdigest(),sha)
            self.assertNotIn('input(', (ROOT/'tools'/(name+'.py')).read_text())


if __name__=='__main__':unittest.main(verbosity=2)
