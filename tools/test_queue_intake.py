#!/usr/bin/env python3
"""Real parser to async intake snapshot to persistent journal recovery."""
import os
import ast
import copy
import time
import queue
import tempfile
import threading
from unittest.mock import patch
from pathlib import Path
from types import SimpleNamespace
import unittest

import r2_queue_intake as intake
import r2_postproc as pp
from r2_durable_queue import DurableQueue
from test_release43_flow_sd import Rig


class IntakeTests(unittest.TestCase):
    def rig(self, root):
        r = Rig(root)
        r.register('G4', lambda c: None)
        i = object.__new__(intake.QueueIntake)
        i.root = str(root)
        i.pending = queue.Queue(maxsize=128)
        i.reactor = SimpleNamespace(monotonic=lambda: 0.)
        class Variables:
            def get_status(self, eventtime): return {'variables': r.p['save_variables']['variables']}
        i.printer = SimpleNamespace(lookup_object=lambda name: Variables())
        r.register('_GEN_QUEUE_INTAKE', i.cmd_submit, extended=True)
        r.p['gcode_macro _STATE']['mode'] = 'idle'
        return r, i

    def test_preset_shelves_are_not_worker_settings_but_other_invalid_values_fail(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();r,q=self.rig(root)
            sv=r.p['save_variables']['variables']
            for kind,prefix in (('frame','frame'),('figures','figures'),('brickkit','brickkit'),
                                ('labels','label'),('seal','seal'),('angles','angle')):
                with self.subTest(kind=kind):
                    shelf=prefix+'_user_presets';sv[shelf]={'Saved':{prefix+'_value':3}}
                    r.cmd('_GEN_QUEUE_INTAKE KIND='+kind)
                    values=q.pending.get_nowait()[2]
                    self.assertNotIn(shelf,values)
                    self.assertEqual({'Saved':{prefix+'_value':3}},sv[shelf])
            sv['figures_bad']={'not':'a scalar'}
            with self.assertRaisesRegex(Exception,'unsupported value'):
                r.cmd('_GEN_QUEUE_INTAKE KIND=figures')
            self.assertTrue(q.pending.empty())

    def test_multiple_immutable_requests_before_watcher_and_restart(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            (root/'part with spaces.gcode').write_text('G1 X1 E1\n')
            r, obj = self.rig(root)
            r.p['save_variables']['variables']['preview_file']='part with spaces.gcode'
            r.cmd('SET_LAYER_RANGE START=2 END=3')
            r.cmd('SET_LAYER_RANGE START=5 END=7')
            one=obj.pending.get_nowait();two=obj.pending.get_nowait()
            self.assertNotEqual(one[3],two[3])
            self.assertEqual((2,3), (one[2]['range_start'],one[2]['range_end']))
            self.assertEqual((5,7), (two[2]['range_start'],two[2]['range_end']))
            for req in (one,two): intake.persist(*req)
            q=DurableQueue(data)
            try:
                rows=q.queued();self.assertEqual([one[3],two[3]],[r[0] for r in rows])
                for jid, raw_kind, snapshot in rows:
                    self.assertEqual('intake:range',raw_kind)
                    payload=pp._intake_payload('range',snapshot,str(root))
                    q.upgrade_intake(jid,'range',payload)
            finally: q.close()
            q=DurableQueue(data)
            try:
                rows=q.queued();self.assertEqual([one[3],two[3]],[r[0] for r in rows])
                self.assertEqual([2,5],[r[2]['start'] for r in rows])
            finally: q.close()

    def test_range_coin3d_snapshot_and_explicit_hop_contract(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            (root/'source.gcode').write_text('G1 X1 E1\n')
            r,q=self.rig(root)
            r.p['save_variables']['variables']['preview_file']='source.gcode'
            r.cmd('SET_LAYER_RANGE START=1 END=2 TOP_HOLE_KIND=COIN COIN3D=1')
            self.assertTrue(q.pending.empty())
            r.cmd('SET_LAYER_RANGE START=1 END=2 TOP_HOLE_KIND=COIN COIN3D=1 COIN3D_HOPMODE=1 COIN3D_BEAD=0.6')
            request=q.pending.get_nowait();intake.persist(*request)
            journal=DurableQueue(data)
            try:
                _,_,snapshot=journal.queued()[0]
                payload=pp._intake_payload('range',snapshot,str(root))
                self.assertEqual('off',payload['coin3d']['zhop'])
                self.assertEqual(.6,payload['coin3d']['bead_width'])
                self.assertEqual('COIN',payload['args']['top_hole_kind'])
                snapshot['values']['r2_machine_snapshot']='{"bed":[0,0,220,220],"nozzle":0.4,"arc_resolution":0.7}'
                frozen=pp._intake_payload('range',snapshot,str(root))
                self.assertEqual(.7,frozen['coin3d']['arc_resolution'])
            finally: journal.close()

    def test_range_coin3d_worker_success_and_failure_are_staged(self):
        from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS
        import r2_coin_top_slot
        for mode in ('success', 'floor_and_top', 'failure', 'cancel'):
            fail=mode in ('failure','cancel')
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as data:
                root=Path(data)/'gcodes';root.mkdir()
                source,_=pp.make_shape(shape='SQUARE',size_x=40,size_y=40,height=5,out_dir=str(root))
                original=Path(source).read_bytes()
                r,q=self.rig(root);r.p['save_variables']['variables']['preview_file']=Path(source).name
                command='SET_LAYER_RANGE START=1 END=20 FLOOR=3 TOP=3 TOP_HOLE_KIND=COIN COIN3D=1 COIN3D_HOPMODE=1 COIN3D_BEAD=0.6 COIN3D_DEPTH=0.8 COIN3D_CLEAR=0.1'
                if mode=='floor_and_top':command+=' FLOOR_HOLE_KIND=COIN'
                r.cmd(command)
                intake.persist(*q.pending.get_nowait())
                journal=DurableQueue(data);self.addCleanup(journal.close)
                jid,_,snapshot=journal.queued()[0];payload=pp._intake_payload('range',snapshot,str(root))
                journal.upgrade_intake(jid,'range',payload)
                journal.close()
                # Restore the exact request from disk, not live settings.
                r.p['save_variables']['variables']['range_coin3d_bead']=1.9
                journal=DurableQueue(data);self.addCleanup(journal.close)
                saved_id,saved_kind,payload=journal.queued()[0]
                self.assertEqual((jid,'range'),(saved_id,saved_kind))
                self.assertEqual(.6,payload['coin3d']['bead_width'])
                with tempfile.TemporaryDirectory(dir=data) as scratch:
                    example,_=pp.make_range(source,1,20,floor=3,top=3,out_dir=scratch)
                    target_name=Path(example).name
                output_dir=root/'Range';output_dir.mkdir(exist_ok=True)
                existing=output_dir/target_name;existing.write_bytes(b'original output')
                state,reg,messages,env=QueueLifecycle().make_queue(root)
                state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
                node=copy.deepcopy(FUNCTIONS['_durable_job'])
                exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])), '<range worker>', 'exec'),env)
                actual=r2_coin_top_slot.make_searched_top_slot
                error=ValueError('injected search failure') if mode=='failure' else pp._JobCancelled('SKIP') if mode=='cancel' else actual
                with patch.object(r2_coin_top_slot,'make_searched_top_slot',side_effect=error):
                    env['_spawn_job']('Range','test-3d',env['_durable_job']('range',payload),replay_id=jid)
                    local=state['job_ids']['test-3d']
                    with self.assertRaises(StopWorker):env['_job_worker']()
                self.assertEqual({'failure':'failed','cancel':'cancelled','success':'succeeded','floor_and_top':'succeeded'}[mode],reg.get(local)['state'])
                self.assertEqual(b'original output',existing.read_bytes())
                outputs=[p for p in (root/'Range').glob('*.gcode') if p!=existing and not p.name.endswith('.png.gcode')]
                self.assertEqual(0 if fail else 1,len(outputs))
                self.assertEqual(original,Path(source).read_bytes())
                if not fail:
                    self.assertNotEqual(existing.name,outputs[0].name)
                    text=outputs[0].read_text()
                    self.assertIn('sampled 3D COIN',text)
                    self.assertIn('COIN test:',text)
                    self.assertIn('NOT a physical fit or cavity proof',text)
                    self.assertIn('PRINT_END',text)
                    if mode=='floor_and_top':
                        self.assertIn('floor opening COIN',text)
                        self.assertIn('COIN floor path estimate:',text)
                        self.assertIn('recomputed after 3D cut',text)
                        self.assertNotIn('COIN floor passage estimate invalidated by a later 3D cut',text)
                        self.assertIn('sampled COIN path estimate:',text)

    def test_range_completion_sound_only_after_validated_output(self):
        from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS
        import r2_job_service
        for valid in (True, False):
            with self.subTest(valid=valid), tempfile.TemporaryDirectory() as data:
                root=Path(data)/'gcodes';root.mkdir()
                source,_=pp.make_shape(height=3,walls=1,base=3,out_dir=str(root))
                r,intaker=self.rig(root)
                r.p['save_variables']['variables']['preview_file']=Path(source).name
                r.cmd('SET_LAYER_RANGE START=1 END=2')
                intake.persist(*intaker.pending.get_nowait())
                journal=DurableQueue(data);self.addCleanup(journal.close)
                jid,_,snapshot=journal.queued()[0]
                payload=pp._intake_payload('range',snapshot,str(root))
                journal.upgrade_intake(jid,'range',payload)
                state,reg,messages,env=QueueLifecycle().make_queue(root)
                state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
                node=copy.deepcopy(FUNCTIONS['_durable_job'])
                exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),
                             '<range worker>', 'exec'),env)
                env['_spawn_job']('Range','test-range',env['_durable_job']('range',payload),replay_id=jid)
                local_id=state['job_ids']['test-range']
                real_validate=r2_job_service.validate_job_output
                def validate(path,**kwargs):
                    self.assertNotIn('M117 Range ready',''.join(messages))
                    return real_validate(path,**kwargs) if valid else {'ok':False,'path':str(path),'errors':['test validation failure']}
                with patch.object(r2_job_service,'validate_job_output',side_effect=validate):
                    with self.assertRaises(StopWorker):env['_job_worker']()
                self.assertEqual('succeeded' if valid else 'failed',reg.get(local_id)['state'])
                report=''.join(messages)
                self.assertEqual(valid,'M117 Range ready' in report)
                self.assertEqual(valid,'_SOUND_LIB NAME=r2_done' in report)
                if not valid:self.assertIn('_SOUND_LIB NAME=r2_error',report)

    def test_modifier_requests_survive_restart_and_run_with_their_own_values(self):
        from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes'; root.mkdir()
            source, _ = pp.make_shape(height=3, walls=1, base=3, out_dir=str(root))
            rel=Path(source).name
            r,intaker=self.rig(root)
            r.register('_PACE',lambda c:None,extended=True)
            r.p['save_variables']['variables']['preview_file']=rel
            commands=['SCALE_APPLY X=110 Y=100','SCALE_APPLY X=110 Y=100','SCALE_APPLY X=130 Y=100',
                      'TWIST_APPLY DEG=15','TWIST_APPLY DEG=45',
                      'MIRROR_APPLY AXIS=X','MIRROR_APPLY AXIS=Y',
                      'CAKE_APPLY Z=1.5 PART=BOTH REORIENT=0','CAKE_APPLY Z=1.5 PART=BOTH REORIENT=0']
            for command in commands: r.cmd(command)
            requests=[intaker.pending.get_nowait() for _ in commands]
            self.assertEqual(9,len({req[3] for req in requests}))
            for req in requests: intake.persist(*req)
            journal=DurableQueue(data)
            self.addCleanup(journal.close)
            raw=journal.queued(); self.assertEqual(11,len(raw))
            payloads=[]
            for jid, raw_kind, snapshot in raw:
                kind=raw_kind.split(':',1)[1]
                payload=pp._intake_payload(kind,snapshot,str(root))
                journal.upgrade_intake(jid,kind,payload)
                payloads.append((kind,payload))
            self.assertEqual([1.1,1.1,1.3],[round(p['args']['sx'],2) for k,p in payloads if k=='scale'])
            self.assertEqual([15.,45.],[p['args']['deg'] for k,p in payloads if k=='twist'])
            self.assertEqual(['x','y'],[p['args']['axis'] for k,p in payloads if k=='mirror'])
            self.assertEqual([1.5]*4,[p['args']['z_offset'] for k,p in payloads if k=='cake'])
            self.assertEqual(['UPPER','LOWER','UPPER','LOWER'],[p['args']['part'] for k,p in payloads if k=='cake'])
            journal.close(); journal=DurableQueue(data); self.addCleanup(journal.close)
            restored=journal.queued(); self.assertEqual(11,len(restored))
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=journal, durable_jobs={}, durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_durable_job'])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),
                         '<actual durable callback>', 'exec'),env)
            ids=[]
            for index, (saved_id,kind,payload) in enumerate(restored):
                key='test:'+str(index)
                env['_spawn_job'](kind,key,env['_durable_job'](kind,payload),replay_id=saved_id)
                ids.append(state['job_ids'][key])
            with self.assertRaises(StopWorker): env['_job_worker']()
            outputs=[]
            for jid in ids:
                record=reg.get(jid)
                self.assertEqual('succeeded',record['state'],record)
                outputs.extend(record['outputs'])
            self.assertEqual(11,len(set(outputs)))
            from r2_output_names import split_stem
            self.assertTrue(split_stem(Path(outputs[1]).name)[1][0].endswith('B'))
            self.assertTrue(all(split_stem(Path(path).name)[1][0].endswith('B') for path in outputs[-2:]))
            self.assertTrue(all(split_stem(Path(path).name)[1][-1] == 'Shape' for path in outputs))
            self.assertNotIn('_',Path(outputs[1]).name)
            self.assertTrue(all(Path(path).is_file() for path in outputs))
            self.assertEqual(11,sum('_SELECT_FILE FILE=' in message for message in messages))
            self.assertEqual([],journal.queued())
            with journal._connect() as db:
                self.assertEqual([('completed',)]*11,db.execute('SELECT state FROM jobs ORDER BY rowid').fetchall())

    def test_scale_twist_and_cake_use_configured_bed_not_source_file(self):
        from test_queue_lifecycle_block import QueueLifecycle, FUNCTIONS
        import r2_cake
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            cfg=Path(data)/'config';cfg.mkdir()
            (cfg/'printer.cfg').write_text('[gcode_macro _R2_CONFIG]\n'
                'variable_bed_min_x: 4\nvariable_bed_max_x: 180\n'
                'variable_bed_min_y: 6\nvariable_bed_max_y: 170\n')
            source=root/'source.gcode';source.write_text('G1 X1 Y1 E1\n')
            revision=pp._preview_key('',str(source))
            _,_,_,env=QueueLifecycle().make_queue(root)
            env['_job_report']=lambda *_:None
            expected=(4.,6.,180.,170.);seen=[]
            def transform(src, **kwargs):
                seen.append(kwargs['bed']);p=Path(kwargs['out_dir'])/'result.gcode';p.write_text('G90\nG1 X1\n')
                return str(p),{'file':'result.gcode'}
            def cake(src, **kwargs):
                seen.append(kwargs['bed']);p=Path(kwargs['out_dir'])/'result.gcode';p.write_text('G90\nG1 X1\n')
                return [str(p)],{'file':['result.gcode']}
            env['apply_scale']=env['apply_twist']=transform
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),
                         '<real durable callback>', 'exec'),env)
            payload={'source':source.name,'revision':list(revision),'args':{}}
            with patch.object(r2_cake,'cut_cake',side_effect=cake):
                for kind in ('scale','twist','cake'):env['_durable_job'](kind,payload)()
            self.assertEqual([expected]*3,seen)

    def test_collision_markers_stay_in_history_when_chaining(self):
        import r2_output_names as names
        self.assertEqual('Part-S110B-T15.gcode', names.b_suffix('Part-S110-T15.gcode'))
        self.assertEqual('Part-S110BB-T15.gcode', names.b_suffix('Part-S110B-T15.gcode'))
        self.assertEqual('Part-My-S110BB-T15.gcode', names.make_name('Mirror','Part-S110BB-T15.gcode',('y',)))

    def test_toolchains_survive_restart_with_independent_lists_and_real_engines(self):
        from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            src,_=pp.make_shape(height=3,walls=1,base=3,out_dir=str(root))
            r,intaker=self.rig(root);r.register('_PACE',lambda c:None,extended=True)
            v=r.p['save_variables']['variables'];v['preview_file']=Path(src).name
            v['toolchain_chain']='scale:x=110,y=110|twist:deg=15'
            r.cmd('TOOLCHAIN_APPLY')
            v['toolchain_chain']='scale:x=120,y=100|twist:deg=30'
            r.cmd('TOOLCHAIN_APPLY')
            requests=[intaker.pending.get_nowait() for _ in range(2)]
            self.assertNotEqual(requests[0][3],requests[1][3])
            for request in requests: intake.persist(*request)
            journal=DurableQueue(data);self.addCleanup(journal.close)
            for jid,kind,snapshot in journal.queued():
                payload=pp._intake_payload('toolchain',snapshot,str(root))
                journal.upgrade_intake(jid,'toolchain',payload)
            journal.close();journal=DurableQueue(data);self.addCleanup(journal.close)
            saved=journal.queued()
            self.assertEqual([15,30],[row[2]['preset']['steps'][1]['params']['deg'] for row in saved])
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),
                         '<actual durable chain callback>','exec'),env)
            ids=[]
            for n,(jid,kind,payload) in enumerate(saved):
                key='chain:'+str(n);env['_spawn_job']('Toolchain',key,env['_durable_job'](kind,payload),replay_id=jid)
                ids.append(state['job_ids'][key])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(jid) for jid in ids]
            self.assertTrue(all(r['state']=='succeeded' for r in records),records)
            paths=[Path(r['outputs'][0]) for r in records]
            self.assertTrue(all(p.is_file() for p in paths))
            self.assertNotEqual(paths[0],paths[1]);self.assertNotIn('_',paths[0].name)
            self.assertIn('-T15-S110', paths[0].stem)
            self.assertIn('-T30-S120100', paths[1].stem)
            self.assertEqual(2,sum('_SELECT_FILE FILE=' in m for m in messages))
            self.assertFalse(list(paths[0].parent.glob('.r2chain-*')))

    def test_toolchain_cake_both_branches_through_next_modifier_and_survives_restart(self):
        from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            src,_=pp.make_shape(height=3,walls=1,base=3,out_dir=str(root))
            rig,intaker=self.rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.p['save_variables']['variables'].update(preview_file=Path(src).name,
                toolchain_chain='cake:pitch=0,roll=0,zoff=1.5,part=BOTH,reorient=0|twist:deg=15')
            rig.cmd('TOOLCHAIN_APPLY')
            request=intaker.pending.get_nowait();intake.persist(*request)
            journal=DurableQueue(data);self.addCleanup(journal.close)
            jid,kind,snapshot=journal.queued()[0]
            payload=pp._intake_payload('toolchain',snapshot,str(root))
            journal.upgrade_intake(jid,'toolchain',payload);journal.close()
            journal=DurableQueue(data);self.addCleanup(journal.close)
            jid,kind,payload=journal.queued()[0]
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),
                         '<real branch callback>','exec'),env)
            env['_spawn_job']('Toolchain','branch',env['_durable_job'](kind,payload),replay_id=jid)
            worker_id=state['job_ids']['branch']
            with self.assertRaises(StopWorker):env['_job_worker']()
            record=reg.get(worker_id)
            self.assertEqual('succeeded',record['state'],record)
            children=journal.queued();self.assertEqual(2,len(children))
            worker_ids=[]
            for jid,kind,child in children:
                env['_spawn_job']('Toolchain child',jid,env['_durable_job'](kind,child),replay_id=jid)
                worker_ids.append(state['job_ids'][jid])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(i) for i in worker_ids]
            self.assertTrue(all(r['state']=='succeeded' for r in records),records)
            outputs=[Path(r['outputs'][0]) for r in records]
            self.assertTrue(all(p.is_file() and '-T15-Cut' in p.name for p in outputs))
            from r2_output_names import split_stem
            self.assertEqual({'CutU','CutL'}, {split_stem(p.name)[1][1] for p in outputs})
            self.assertTrue(all(split_stem(p.name)[1][-1] == 'Shape' for p in outputs))
            self.assertEqual(2,sum('_SELECT_FILE FILE=' in m for m in messages))
            for output in outputs:self.assertIn('TWIST',output.read_text().upper())
            self.assertFalse(list(outputs[0].parent.glob('.r2chain-*')))

    def test_toolchain_mold_both_branches_then_mirror_through_real_worker(self):
        from r270_mold_check import write_shape
        from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            config=Path(data)/'config';config.mkdir();(config/'printer.cfg').write_text('[extruder]\nnozzle_diameter: 0.4\n')
            src=write_shape(str(root),'cylinder.gcode',lambda z:12.,n_lay=20)
            rig,intaker=self.rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.p['save_variables']['variables'].update(preview_file=Path(src).name,
                toolchain_chain='mold:part=BOTH,wall=5|mirror:axis=x')
            rig.cmd('TOOLCHAIN_APPLY');intake.persist(*intaker.pending.get_nowait())
            journal=DurableQueue(data);self.addCleanup(journal.close)
            jid,_,snapshot=journal.queued()[0]
            payload=pp._intake_payload('toolchain',snapshot,str(root))
            journal.upgrade_intake(jid,'toolchain',payload)
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),
                         '<real mold branch callback>','exec'),env)
            env['_spawn_job']('Toolchain','branch',env['_durable_job']('toolchain',payload),replay_id=jid)
            worker_id=state['job_ids']['branch']
            with self.assertRaises(StopWorker):env['_job_worker']()
            record=reg.get(worker_id)
            self.assertEqual('succeeded',record['state'],record)
            children=journal.queued();self.assertEqual(2,len(children))
            worker_ids=[]
            for jid,kind,child in children:
                env['_spawn_job']('Toolchain child',jid,env['_durable_job'](kind,child),replay_id=jid)
                worker_ids.append(state['job_ids'][jid])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(i) for i in worker_ids]
            self.assertTrue(all(r['state']=='succeeded' for r in records),records)
            outputs=[Path(r['outputs'][0]) for r in records]
            self.assertEqual(2,sum('_SELECT_FILE FILE=' in m for m in messages))
            for output in outputs:self.assertIn('MIRROR',output.read_text().upper())
            self.assertFalse(list(outputs[0].parent.glob('.r2chain-*')))

    def test_toolchain_preset_is_frozen_before_original_changes(self):
        import json, toolchain
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            (root/'part.gcode').write_text('G1 X1 E1\n')
            preset=root/'chain.json';preset.write_text(json.dumps({'schema':toolchain.SCHEMA,
                'name':'Test','steps':[{'tool':'scale','params':{'x':110,'y':100}}]}))
            r,intaker=self.rig(root);r.register('_PACE',lambda c:None,extended=True)
            r.p['save_variables']['variables']['preview_file']='part.gcode'
            r.cmd('TOOLCHAIN_APPLY PRESET=chain.json')
            intake.persist(*intaker.pending.get_nowait())
            q=DurableQueue(data);self.addCleanup(q.close)
            _,_,snapshot=q.queued()[0]
            preset.write_text(preset.read_text()+' ')
            payload=pp._intake_payload('toolchain',snapshot,str(root))
            self.assertEqual(110,payload['preset']['steps'][0]['params']['x'])

    def test_stringart_spiral_and_photo_survive_restart_with_snapshots(self):
        from PIL import Image, ImageDraw
        from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();src=root/'photo.png'
            image=Image.new('L',(28,28),255);ImageDraw.Draw(image).rectangle((4,4,22,22),fill=0);image.save(src)
            rig,intaker=self.rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.register('NOTIFY',lambda c:None,extended=True)
            rig.p['gcode_macro _SDM']['litho_files']=['photo.png']
            rig.p['gcode_macro _SDM']['litho_revs']=[':'.join(map(str,pp._image_revision(str(src))))]
            v=rig.p['save_variables']['variables'];v.update(stringart_src='photo.png',stringart_src_rev='stale')
            rig.cmd('STRINGART_APPLY PATTERN=0 DIAMETER=65 ANCHORS=24 LINES=50 ARC=0')
            rig.cmd('STRINGART_APPLY PATTERN=1 FILE=photo.png DIAMETER=70 ANCHORS=24 LINES=50 ARC=1')
            rig.cmd('STRINGART_APPLY PATTERN=0 DIAMETER=65 ANCHORS=24 LINES=50 ARC=0')
            requests=[intaker.pending.get_nowait() for _ in range(3)]
            self.assertEqual([0,1,0],[r[2]['stringart_pattern'] for r in requests])
            self.assertEqual(['','photo.png',''],[r[2]['stringart_src'] for r in requests])
            for req in requests:intake.persist(*req)
            journal=DurableQueue(data)
            raw=journal.queued();self.assertEqual([],raw[0][2]['revision'])
            for jid,_,snapshot in raw:journal.upgrade_intake(jid,'stringart',pp._intake_payload('stringart',snapshot,str(root)))
            journal.close();journal=DurableQueue(data);self.addCleanup(journal.close)
            rows=journal.queued();self.assertEqual(['SPIRAL','PHOTO','SPIRAL'],[r[2]['args']['pattern'] for r in rows])
            self.assertEqual([0,1,0],[r[2]['args']['arc'] for r in rows])
            config=Path(data)/'config';config.mkdir()
            (config/'printer.cfg').write_text('[gcode_macro _R2_CONFIG]\nvariable_bed_min_x: 10\nvariable_bed_min_y: 20\nvariable_bed_max_x: 150\nvariable_bed_max_y: 180\n')
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            beds=[]
            def build(*args,**kwargs):
                beds.append(kwargs['bed']);return pp.make_string_art(*args,**kwargs)
            env['make_string_art']=build
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),
                         '<actual stringart callback>','exec'),env)
            ids=[]
            for i,(jid,kind,payload) in enumerate(rows):
                key='string:'+str(i);env['_spawn_job']('StringArt',key,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][key])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(jid) for jid in ids]
            self.assertTrue(all(r['state']=='succeeded' for r in records),records)
            outputs=[Path(r['outputs'][0]) for r in records]
            self.assertEqual(['Spiral-StringArt.gcode','photo-StringArt.gcode','Spiral-StringArtB.gcode'],[p.name for p in outputs])
            self.assertTrue(all(p.is_file() and pp._is_new_gen_path(str(p.relative_to(root))) for p in outputs))
            self.assertEqual(3,sum('_SELECT_FILE FILE=' in m for m in messages))
            self.assertEqual([(10,20,150,180)]*3,beds)

    def test_stringart_photo_revision_and_symlink_rejected_at_intake(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();src=root/'photo.png';src.write_bytes(b'one')
            rev=':'.join(map(str,pp._image_revision(str(src))));src.write_bytes(b'different')
            values={'stringart_pattern':1,'stringart_src':'photo.png','stringart_src_rev':rev}
            with self.assertRaisesRegex(ValueError,'changed since confirmation'):
                intake.persist(str(root),'stringart',values,'a'*32)
            (root/'link.png').symlink_to(src);values.update(stringart_src='link.png',stringart_src_rev='')
            with self.assertRaisesRegex(ValueError,'regular file'):
                intake.persist(str(root),'stringart',values,'b'*32)

    def test_stringart_cooperative_cancel_removes_private_output(self):
        from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            intake.persist(str(root),'stringart',{'stringart_pattern':0,'stringart_lines':50,
                'stringart_diameter':65,'stringart_anchors':24},'a'*32)
            journal=DurableQueue(data);self.addCleanup(journal.close)
            jid,_,snapshot=journal.queued()[0];payload=pp._intake_payload('stringart',snapshot,str(root))
            journal.upgrade_intake(jid,'stringart',payload)
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            calls=[]
            def cancel(*args,**kwargs):
                calls.append(1)
                if len(calls)>=3:raise pp._JobCancelled('SKIP')
            env['_job_tick']=cancel
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),
                         '<actual stringart callback>','exec'),env)
            env['_spawn_job']('StringArt','cancel',env['_durable_job']('stringart',payload),replay_id=jid)
            rid=state['job_ids']['cancel']
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('cancelled',reg.get(rid)['state'])
            self.assertGreaterEqual(len(calls),3)
            self.assertFalse(list(root.rglob('*.gcode')))
            self.assertFalse(list(root.rglob('.r2stringart-*')))
            self.assertFalse(any('_SELECT_FILE' in m or 'StringArt ready' in m for m in messages))

    def test_plot_macro_snapshots_restart_real_raster_vector_and_text_worker(self):
        from PIL import Image, ImageDraw
        from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir(); (root/'Inputs').mkdir()
            image=Image.new('L',(40,40),255);ImageDraw.Draw(image).rectangle((8,8,32,32),fill=0)
            image.save(root/'Inputs'/'ring.png')
            (root/'Inputs'/'vector.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"><path d="M10 10 L90 10 L90 90 Z" stroke="black" fill="none"/></svg>')
            (root/'Inputs'/'words.txt').write_text('HELLO R2\n')
            import zlib
            (root/'Inputs'/'vector.pdf').write_bytes(b'%PDF-1.4\n1 0 obj\n<< /Filter /FlateDecode >>\nstream\n' + zlib.compress(b'10 10 m 80 10 l 80 80 l s\n') + b'\nendstream\nendobj\n%%EOF\n')
            rig,intaker=self.rig(root)
            sv=rig.p['save_variables']['variables']
            sv.update(plot_algorithm='ADAPTIVE_CONTOUR',plot_size=40,plot_speed=25,plot_extrude=1,plot_text_size=8)
            rig.cmd('SDCARD_PRINT_FILE FILENAME="Inputs/ring.png"')
            sv.update(plot_algorithm='HATCH',plot_speed=39,plot_extrude=0)
            rig.cmd('SDCARD_PRINT_FILE FILENAME="Inputs/vector.svg"')
            sv.update(plot_text_size=11,plot_speed=31,plot_extrude=1)
            rig.cmd('SDCARD_PRINT_FILE FILENAME="Inputs/words.txt"')
            rig.cmd('SDCARD_PRINT_FILE FILENAME="Inputs/vector.svg"')
            rig.cmd('SDCARD_PRINT_FILE FILENAME="Inputs/vector.pdf"')
            requests=[intaker.pending.get_nowait() for _ in range(5)]
            self.assertEqual(['plot']*5,[r[1] for r in requests])
            self.assertEqual([25,39,31,31,31],[r[2]['plot_speed'] for r in requests])
            for req in requests:intake.persist(*req)
            journal=DurableQueue(data)
            for jid,kind,snapshot in journal.queued():
                journal.upgrade_intake(jid,'plot',pp._intake_payload('plot',snapshot,str(root)))
            journal.close();journal=DurableQueue(data);self.addCleanup(journal.close)
            rows=journal.queued();self.assertEqual(['ADAPTIVE_CONTOUR','HATCH','HATCH','HATCH','HATCH'],[r[2]['values']['plot_algorithm'] for r in rows])
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),
                         '<actual plot callback>','exec'),env)
            ids=[]
            for i,(jid,kind,payload) in enumerate(rows):
                key='plot:'+str(i);env['_spawn_job']('Plot',key,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][key])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(jid) for jid in ids]
            self.assertTrue(all(r['state']=='succeeded' for r in records),records)
            outputs=[Path(r['outputs'][0]) for r in records]
            self.assertEqual(['ring-Plot.gcode','vector-Plot.gcode','words-Plot.gcode','vector-PlotB.gcode','vector-PlotBB.gcode'],[p.name for p in outputs])
            self.assertIn('adaptive contour:',outputs[0].read_text())
            self.assertIn('_PLOT_START EXTRUDE=1',outputs[0].read_text())
            self.assertIn('_PLOT_START EXTRUDE=0',outputs[1].read_text())
            self.assertIn('_PLOT_START EXTRUDE=1',outputs[2].read_text())
            self.assertIn('PDF: vector paths only',outputs[4].read_text())
            self.assertTrue(all('_PLOT_END' in p.read_text() for p in outputs))
            self.assertEqual(5,sum('_SELECT_FILE FILE=' in m for m in messages))
            self.assertTrue(all(pp._is_new_gen_path(str(p.relative_to(root))) for p in outputs))

    def test_plot_text_confirm_is_source_bound_and_gcode_upload_is_not_overwritten(self):
        from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();src=root/'second.txt.gcode';src.write_text('A TEXT PAGE\n')
            rig,intaker=self.rig(root);rig.register('NOTIFY',lambda c:None,extended=True)
            rig.cmd('PLOT_TEXT FILE=first.txt CONFIRM=1')
            self.assertTrue(intaker.pending.empty())
            rig.cmd('PLOT_TEXT FILE=second.txt CONFIRM=1')
            self.assertTrue(intaker.pending.empty())
            rig.cmd('PLOT_TEXT FILE=second.txt CONFIRM=1')
            req=intaker.pending.get_nowait();self.assertEqual(1,req[2]['plot_as_text'])
            before=src.read_bytes();intake.persist(*req)
            journal=DurableQueue(data);self.addCleanup(journal.close)
            jid,_,snapshot=journal.queued()[0];self.assertEqual('second.txt.gcode',snapshot['source'])
            payload=pp._intake_payload('plot',snapshot,str(root));self.assertTrue(payload['as_text'])
            journal.upgrade_intake(jid,'plot',payload)
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),
                         '<actual plot callback>','exec'),env)
            env['_spawn_job']('Plot','text',env['_durable_job']('plot',payload),replay_id=jid)
            rid=state['job_ids']['text']
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(rid)['state'])
            self.assertEqual(before,src.read_bytes())
            out=Path(reg.get(rid)['outputs'][0]);self.assertEqual('second.txt-Plot.gcode',out.name)
            self.assertIn('_PLOT_END',out.read_text())

    def test_legacy_plot_text_nonce_never_overwrites_gcode_source(self):
        from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS
        from test_image_filecheck_workflows import watcher_handler
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();src=root/'legacy.txt.gcode';src.write_text('HELLO LEGACY\n')
            before=src.read_bytes();state,reg,messages,env=QueueLifecycle().make_queue(root)
            env.update(rv={'plot_text_nonce':1, 'plot_text_file':'legacy.txt', 'plot_speed':26},
                       last_plottext_nonce=None)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),
                         '<actual plot callback>','exec'),env)
            exec(watcher_handler('plot_text_nonce'),env)
            journal=DurableQueue(data);self.addCleanup(journal.close)
            jid,kind,snapshot=journal.queued()[0];self.assertEqual('intake:plot',kind)
            self.assertEqual('legacy.txt.gcode',snapshot['source'])
            self.assertTrue(snapshot.get('source_copy'))
            src.write_text('CHANGED AFTER ACCEPTANCE')
            payload=pp._intake_payload('plot',snapshot,str(root))
            journal.upgrade_intake(jid,'plot',payload)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            env['_spawn_job']('Plot','text',env['_durable_job']('plot',payload),replay_id=jid)
            rid=state['job_ids']['text']
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(rid)['state'])
            self.assertEqual('CHANGED AFTER ACCEPTANCE',src.read_text())
            out=Path(reg.get(rid)['outputs'][0]);self.assertEqual('legacy.txt-Plot.gcode',out.name)
            self.assertIn('_PLOT_END',out.read_text())
            self.assertTrue(any('_SELECT_FILE' in m for m in messages))

    def test_plot_rejects_unsafe_damaged_copy_and_nonfinite_parameters(self):
        from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();src=root/'plot.txt';src.write_text('TEST')
            rig,intaker=self.rig(root)
            rig.cmd('SDCARD_PRINT_FILE FILENAME="../plot.txt"')
            self.assertTrue(intaker.pending.empty())
            sv=rig.p['save_variables']['variables'];sv['plot_speed']='nan'
            rig.cmd('SDCARD_PRINT_FILE FILENAME="plot.txt"');req=intaker.pending.get_nowait()
            intake.persist(*req);journal=DurableQueue(data);self.addCleanup(journal.close)
            jid,_,snapshot=journal.queued()[0]
            with self.assertRaisesRegex(ValueError,'invalid numeric plot'):
                pp._intake_payload('plot',snapshot,str(root))
            sv['plot_speed']=30
            rig.cmd('SDCARD_PRINT_FILE FILENAME="plot.txt"');req=intaker.pending.get_nowait()
            intake.persist(*req);jid,_,snapshot=journal.queued()[-1]
            payload=pp._intake_payload('plot',snapshot,str(root));journal.upgrade_intake(jid,'plot',payload)
            Path(intake.resolve_snapshot(str(root),payload['source_copy'])).write_text('CORRUPT SNAPSHOT')
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),
                         '<actual plot callback>','exec'),env)
            env['_spawn_job']('Plot','changed',env['_durable_job']('plot',payload),replay_id=jid)
            rid=state['job_ids']['changed']
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('failed',reg.get(rid)['state'])
            self.assertFalse(list(root.rglob('*.gcode')))
            self.assertFalse(any('Plot ready' in m or '_SELECT_FILE' in m for m in messages))

    def test_direct_colorpic_snapshots_console_values_and_image_identity(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();image=root/'photo.png'
            Image.new('L',(20,20),128).save(image)
            rig,intaker=self.rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.register('NOTIFY',lambda c:None,extended=True)
            rig.p['gcode_macro _SDM']['litho_files']=['photo.png']
            rig.p['gcode_macro _SDM']['litho_revs']=[':'.join(map(str,pp._image_revision(str(image))))]
            rig.cmd('GEN_COLORPIC SRC=photo.png WIDTH=35 BANDS=3 SWAP=0')
            req=intaker.pending.get_nowait()
            self.assertEqual('colorpic',req[1]);self.assertEqual(35,req[2]['colorpic_width'])
            self.assertEqual(3,req[2]['colorpic_bands']);self.assertFalse(req[2]['colorpic_swap'])
            intake.persist(*req)
            image.unlink();image.symlink_to(root/'missing.png')
            for kind in ('litho','colorpic'):
                with self.subTest(kind=kind), self.assertRaises((ValueError,OSError)):
                    intake.persist(str(root),kind,{'litho_file':'photo.png'},'c'*32)

    def test_litho_stamp_colorpic_queued_snapshots_restart_and_real_worker(self):
        from PIL import Image, ImageDraw
        from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();src=root/'photo.png'
            image=Image.new('L',(45,45),255);ImageDraw.Draw(image).rectangle((5,5,30,35),fill=0);image.save(src)
            rig,intaker=self.rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.register('NOTIFY',lambda c:None,extended=True)
            rig.p['gcode_macro _SDM']['litho_files']=['photo.png']
            rig.p['gcode_macro _SDM']['litho_revs']=[':'.join(map(str,pp._image_revision(str(src))))]
            v=rig.p['save_variables']['variables']
            v.update(litho_orient='FLAT',litho_stamp=False,litho_height=30,litho_frame=False,litho_levels=3,litho_mapping='BEER')
            rig.cmd('LITHO_CREATE INDEX=0')
            v.update(litho_stamp=True,litho_handle=2,stamp_algorithm='ADAPTIVE',litho_mapping='LINEAR')
            rig.cmd('LITHO_CREATE INDEX=0')
            v.update(colorpic_width=30,colorpic_bands=2,colorpic_bandh=.4,colorpic_swap=False,colorpic_ironing=False,colorpic_algorithm='KMEANS')
            rig.cmd('COLORPIC_CREATE INDEX=0')
            requests=[intaker.pending.get_nowait() for _ in range(3)]
            self.assertEqual(['litho','litho','colorpic'],[r[1] for r in requests])
            self.assertFalse(requests[0][2]['litho_stamp']);self.assertTrue(requests[1][2]['litho_stamp'])
            for req in requests:intake.persist(*req)
            journal=DurableQueue(data)
            for jid,raw,snapshot in journal.queued():
                kind=raw.split(':',1)[1];journal.upgrade_intake(jid,kind,pp._intake_payload(kind,snapshot,str(root)))
            journal.close();journal=DurableQueue(data);self.addCleanup(journal.close)
            rows=journal.queued();self.assertEqual(['BEER','LINEAR'],[r[2]['args']['mapping'] for r in rows[:2]])
            self.assertEqual('KMEANS',rows[2][2]['args']['algorithm'])
            (root/'Litho').mkdir(); (root/'Litho'/'photo-Stamp.gcode').write_text('previous')
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_submit_stencil_plates']),copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),
                         '<actual image callback>','exec'),env)
            ids=[]
            for i,(jid,kind,payload) in enumerate(rows):
                key='image:'+str(i);env['_spawn_job'](kind,key,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][key])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(jid) for jid in ids]
            self.assertTrue(all(r['state']=='succeeded' for r in records),records)
            outputs=[Path(p) for r in records for p in r['outputs'] if p.endswith('.gcode')]
            children=journal.queued();self.assertEqual(2,len(children));src.unlink()
            state,reg,more,env=QueueLifecycle().make_queue(root);state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_submit_stencil_plates']),copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<image worker>','exec'),env)
            ids=[]
            for jid,kind,payload in children:
                env['_spawn_job'](kind,jid,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][jid])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(jid) for jid in ids]
            self.assertTrue(all(r['state']=='succeeded' for r in records),records)
            outputs += [Path(p) for r in records for p in r['outputs']]
            self.assertEqual({'photo-Litho.gcode','photo-StampB.gcode','photo-Handle.gcode','photo-ColorPic.gcode'}, {p.name for p in outputs})
            self.assertTrue(all(p.is_file() for p in outputs))
            self.assertEqual(4,sum('_SELECT_FILE FILE=' in m for m in messages+more))
            self.assertEqual('previous',(root/'Litho'/'photo-Stamp.gcode').read_text())
            self.assertTrue(all(pp._is_new_gen_path(str(p.relative_to(root))) for p in outputs))

    def test_queued_stamp_handle_publication_failure_removes_body(self):
        from PIL import Image, ImageDraw
        from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();src=root/'photo.png'
            image=Image.new('L',(40,40),255);ImageDraw.Draw(image).rectangle((5,5,25,30),fill=0);image.save(src)
            values={'litho_file':'photo.png','litho_orient':'FLAT','litho_stamp':True,
                    'litho_handle':2,'litho_height':30,'litho_frame':False,'stamp_algorithm':'ADAPTIVE'}
            intake.persist(str(root),'litho',values,'a'*32)
            journal=DurableQueue(data);self.addCleanup(journal.close)
            jid,_,snapshot=journal.queued()[0];payload=pp._intake_payload('litho',snapshot,str(root))
            journal.upgrade_intake(jid,'litho',payload)
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_submit_stencil_plates']),copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),
                         '<actual image callback>','exec'),env)
            env['_spawn_job']('Litho','handle',env['_durable_job']('litho',payload),replay_id=jid)
            rid=state['job_ids']['handle'];original=os.link
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(rid)['state'])
            children=journal.queued();self.assertEqual(2,len(children))
            state,reg,messages,env=QueueLifecycle().make_queue(root);state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_submit_stencil_plates']),copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<image worker>','exec'),env)
            ids=[]
            for jid,kind,payload in children:
                env['_spawn_job'](kind,jid,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][jid])
            def link(source,target,*args,**kwargs):
                if str(target).endswith('-Handle.gcode'):raise OSError('injected handle failure')
                return original(source,target,*args,**kwargs)
            with patch('r2_output_group.os.link',side_effect=link):
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual(['succeeded','retrying'],[reg.get(i)['state'] for i in ids])
            self.assertTrue(Path(reg.get(ids[0])['outputs'][0]).is_file())
            self.assertFalse(list((root/'Litho').glob('.r2image-*')))
            self.assertEqual(1,journal.retry_waiting())
            with journal._connect() as sql:sql.execute('UPDATE job_retries SET due=0')
            jid,kind,payload=journal.queued()[0]
            env['_spawn_job'](kind,'retry',env['_durable_job'](kind,payload),replay_id=jid)
            rid=state['job_ids']['retry']
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(rid)['state'])
            self.assertTrue(Path(reg.get(rid)['outputs'][0]).is_file())

    def test_stencil_snapshots_survive_restart_and_produce_spray_and_collage(self):
        from PIL import Image, ImageDraw
        from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();src=root/'photo.png'
            image=Image.new('L',(80,60),255); draw=ImageDraw.Draw(image)
            draw.rectangle((4,5,30,55),fill=80);draw.ellipse((45,10,73,50),fill=0);image.save(src)
            rig,intaker=self.rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.p['gcode_macro _SDM']['litho_files']=['photo.png']
            rig.p['gcode_macro _SDM']['litho_revs']=[':'.join(map(str,pp._image_revision(str(src))))]
            v=rig.p['save_variables']['variables']
            v.update(stencil_mode='SPRAY',stencil_steps=2,stencil_size=40,stencil_algorithm='KMEANS')
            rig.cmd('STENCIL_CREATE INDEX=0');v.update(stencil_mode='COLLAGE',stencil_algorithm='LINEAR')
            rig.cmd('STENCIL_CREATE INDEX=0')
            reqs=[intaker.pending.get_nowait() for _ in range(2)]
            self.assertEqual(['SPRAY','COLLAGE'],[r[2]['stencil_mode'] for r in reqs])
            for req in reqs:intake.persist(*req)
            journal=DurableQueue(data);self.addCleanup(journal.close)
            for jid,_,snapshot in journal.queued():
                payload=pp._intake_payload('stencil',snapshot,str(root))
                journal.upgrade_intake(jid,'stencil',payload)
            journal.close();journal=DurableQueue(data);self.addCleanup(journal.close)
            rows=journal.queued();self.assertEqual(['KMEANS','LINEAR'],[r[2]['args']['algorithm'] for r in rows])
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_submit_stencil_plates']),copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),
                         '<actual stencil callback>','exec'),env)
            ids=[]
            for i,(jid,kind,payload) in enumerate(rows):
                key='stencil:'+str(i);env['_spawn_job']('Stencil',key,env['_durable_job'](kind,payload),replay_id=jid)
                ids.append(state['job_ids'][key])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(jid) for jid in ids]
            self.assertTrue(all(r['state']=='succeeded' for r in records),records)
            self.assertTrue(all(Path(r['outputs'][0]).suffix=='.json' for r in records))
            children=journal.queued();self.assertEqual(4,len(children));src.unlink()
            journal.close();journal=DurableQueue(data);self.addCleanup(journal.close)
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_submit_stencil_plates']),copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<actual stencil callback>','exec'),env)
            ids=[]
            for jid,kind,payload in journal.queued():
                env['_spawn_job']('Stencil',jid,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][jid])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(jid) for jid in ids]
            self.assertTrue(all(r['state']=='succeeded' for r in records),records)
            paths=[Path(p) for r in records for p in r['outputs']]
            self.assertEqual(4,len(paths));self.assertTrue(all(p.is_file() for p in paths))
            self.assertTrue(all('_' not in p.name for p in paths))
            self.assertEqual(4,sum('_SELECT_FILE FILE=' in m for m in messages))

    def test_damaged_private_stencil_copy_fails_explicitly(self):
        from PIL import Image
        from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();src=root/'photo.png'
            Image.new('L',(20,20),0).save(src)
            intake.persist(str(root),'stencil',{'stencil_file':'photo.png'},'a'*32)
            journal=DurableQueue(data);self.addCleanup(journal.close)
            jid,kind,snapshot=journal.queued()[0]
            kind='stencil';payload=pp._intake_payload(kind,snapshot,str(root))
            journal.upgrade_intake(jid,kind,payload)
            other=root/'replacement.png';Image.new('L',(20,20),255).save(other)
            other.replace(src)
            Path(intake.resolve_snapshot(str(root),payload['source_copy'])).write_bytes(b'broken private image')
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),
                         '<actual stencil callback>','exec'),env)
            env['_spawn_job']('Stencil','changed',env['_durable_job'](kind,payload),replay_id=jid)
            rid=state['job_ids']['changed']
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('failed',reg.get(rid)['state'])
            self.assertFalse(any('_SELECT_FILE' in m or 'Stencil ready' in m for m in messages))
            self.assertFalse(list(root.rglob('*.gcode')))

    def test_stencil_confirmed_revision_and_symlink_fail_before_persist(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();src=root/'photo.png';src.write_bytes(b'one')
            rev=':'.join(map(str,pp._image_revision(str(src))))
            vals={'stencil_file':'photo.png','stencil_file_rev':rev}
            src.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'changed since confirmation'):
                intake.persist(str(root),'stencil',vals,'a'*32)
            (root/'link.png').symlink_to(src)
            with self.assertRaisesRegex(ValueError,'regular file'):
                intake.persist(str(root),'stencil',{'stencil_file':'link.png'},'b'*32)

    def test_mold_jobs_save_distinct_snapshots_and_generate_actual_parts(self):
        from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            src,_=pp.make_shape(height=5,walls=1,base=3,out_dir=str(root))
            rig,intaker=self.rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.p['save_variables']['variables'].update(preview_file=Path(src).name,
                                                        mold_layout='FLAT')
            rig.cmd('MOLD_CREATE PART=TOP')
            rig.p['save_variables']['variables']['mold_wall']=6
            rig.cmd('MOLD_CREATE PART=TOP')
            requests=[intaker.pending.get_nowait() for _ in range(2)]
            self.assertNotEqual(requests[0][3],requests[1][3])
            for request in requests: intake.persist(*request)
            journal=DurableQueue(data);self.addCleanup(journal.close)
            loaded=[]
            for jid,kind,snapshot in journal.queued():
                payload=pp._intake_payload('mold',snapshot,str(root))
                journal.upgrade_intake(jid,'mold',payload);loaded.append((jid,payload))
            self.assertEqual(['TOP','TOP'],[p['args']['part'] for _,p in loaded])
            self.assertEqual([5.,6.],[p['args']['wall'] for _,p in loaded])
            journal.close();journal=DurableQueue(data);self.addCleanup(journal.close)
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),
                         '<real durable mold callback>','exec'),env)
            ids=[]
            for index,(jid,kind,payload) in enumerate(journal.queued()):
                key='mold:'+str(index)
                env['_spawn_job']('Mold',key,env['_durable_job'](kind,payload),replay_id=jid)
                ids.append(state['job_ids'][key])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(jid) for jid in ids]
            self.assertTrue(all(record['state']=='succeeded' for record in records),records)
            self.assertTrue(all(Path(record['outputs'][0]).is_file() for record in records))
            self.assertEqual(2,sum('_SELECT_FILE FILE=' in msg for msg in messages))
            self.assertEqual([],journal.queued())

    def test_middle_only_scale_is_not_blocked_at_macro(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('G1 X1 E1\n')
            r,intaker=self.rig(root);r.register('_PACE',lambda c:None,extended=True)
            r.p['save_variables']['variables'].update(preview_file='part.gcode',scale_xy_mid_x=140)
            r.cmd('SCALE_APPLY X=100 Y=100')
            req=intaker.pending.get_nowait()
            self.assertEqual(140.,req[2]['mid_x'])
            intake.persist(*req)
            q=DurableQueue(data);self.addCleanup(q.close)
            _,kind,snapshot=q.queued()[0]
            payload=pp._intake_payload(kind.split(':',1)[1],snapshot,str(root))
            self.assertEqual(1.4,payload['args']['scale_xy_mid_x'])

    def test_original_revision_change_keeps_saved_copy(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();source=root/'part.gcode';source.write_text('first')
            jid='a'*32
            intake.persist(str(root),'blocks',{'blocks_src':'part.gcode','blocks_x':3},jid)
            source.write_text('replacement with different size')
            q=DurableQueue(data)
            try:
                snapshot=q.queued()[0][2]
                payload=pp._intake_payload('blocks',snapshot,str(root))
                self.assertEqual('first',Path(intake.resolve_snapshot(str(root),payload['source_copy'])).read_text())
            finally:q.close()

    def test_real_watcher_polls_and_imports_new_jobs_without_restart(self):
        tree=ast.parse(Path(pp.__file__).read_text())
        watch=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='watch')
        nodes=[n for n in ast.walk(watch) if isinstance(n,ast.If) and '_durable_try' in ast.unparse(n.test)]
        self.assertEqual(1,len(nodes))
        code=compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(nodes[0])],type_ignores=[])), '<watcher poll>', 'exec')
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('G1 X1 E1')
            q=DurableQueue(data);self.addCleanup(q.close)
            calls=[]
            env=dict(vars(pp), directory=str(root), journal=q, busy=False,
                     _JOB_STATE={'durable_journal':q,'durable_ready':True,'durable_jobs':{},'lock':threading.Lock()},
                     _durable_seen=set(),_durable_try=[-1e9],_catalog_history=[0,True],
                     _durable_job=lambda kind,payload:(lambda:None),
                     _spawn_job=lambda name,key,fn,**kw: calls.append((name,key,kw['replay_id'])) or True,
                     _moonraker_gcode=lambda *a,**kw:True)
            intake.persist(str(root),'blocks',{'blocks_src':'part.gcode','blocks_x':3},'1'*32)
            exec(code,env);self.assertEqual(['1'*32],[x[2] for x in calls])
            env['_durable_try'][0]=-1e9;exec(code,env);self.assertEqual(1,len(calls))
            intake.persist(str(root),'blocks',{'blocks_src':'part.gcode','blocks_x':4},'2'*32)
            env['_durable_try'][0]=-1e9;exec(code,env)
            self.assertEqual(['1'*32,'2'*32],[x[2] for x in calls])
            self.assertEqual(['blocks','blocks'],[x[1] for x in q.queued()])

    def test_damaged_private_copy_reports_reason(self):
        tree=ast.parse(Path(pp.__file__).read_text())
        watch=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='watch')
        node=next(n for n in ast.walk(watch) if isinstance(n,ast.If) and '_durable_try' in ast.unparse(n.test))
        code=compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(node)],type_ignores=[])), '<watcher poll>', 'exec')
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();src=root/'part.gcode';src.write_text('first')
            intake.persist(str(root),'twist',{'twist_file':'part.gcode','deg':15},'3'*32)
            src.write_text('source replaced after acceptance')
            Path(intake.resolve_snapshot(str(root),'3'*32+'/source/part.gcode')).write_text('private snapshot corrupted')
            journal=DurableQueue(data);self.addCleanup(journal.close)
            sent=[]
            env=dict(vars(pp),directory=str(root),busy=False,
                     _JOB_STATE={'durable_journal':journal,'durable_ready':True,'durable_jobs':{},'lock':threading.Lock()},
                     _durable_seen=set(),_durable_try=[-1e9],_catalog_history=[0,True],
                     _durable_job=lambda *a:None,_spawn_job=lambda *a,**kw:self.fail('invalid job ran'),
                     _moonraker_gcode=lambda msg,**kw:sent.append(msg) or True)
            exec(code,env)
            self.assertEqual([],journal.queued())
            self.assertTrue(any('Queued source snapshot changed' in msg and 'failed' in msg for msg in sent))
            with journal._connect() as db:
                self.assertEqual('failed',db.execute('SELECT state FROM jobs').fetchone()[0])

    def test_real_klipper_parser_dispatches_generator_hold(self):
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d)
            r.p['gcode_macro _STATE']['mode']='idle'
            r.cmd('_GEN_ACQUIRE_HOLD')
            self.assertEqual(1,r.p['save_variables']['variables']['gen_busy'])

    def test_cancel_before_watcher_transfer_and_resume(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('G1 X1 E1')
            jid='b'*32;intake.persist(str(root),'blocks',{'blocks_src':'part.gcode','blocks_x':3},jid)
            q=DurableQueue(data)
            try:
                self.assertEqual(1,q.cancel_unclaimed(set()))
                self.assertEqual([],q.queued())
            finally:q.close()
            q=DurableQueue(data)
            try:self.assertEqual([],q.queued())
            finally:q.close()

    def test_texture_snapshot_keeps_preset_and_zero_seed_without_disk_setting_writes(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('G1 X1 E1')
            r,obj=self.rig(root)
            sv=r.p['save_variables']['variables'];sv.update(texture_pattern='MAP',texture_map='',img_pick_file='')
            r.cmd('TEXTURE_APPLY FILE=part.gcode PRESET=BASKET SEED=0')
            req=obj.pending.get_nowait()
            self.assertEqual('BASKET',req[2]['texture_pattern'])
            self.assertEqual(0,req[2]['texture_seed'])
            self.assertEqual('MAP',sv['texture_pattern'])
            intake.persist(*req)
            q=DurableQueue(data)
            try:
                payload=pp._intake_payload('texture',q.queued()[0][2],str(root))
                self.assertEqual('BASKET',payload['args']['bump_pattern'])
                self.assertEqual('BASKET',payload['args']['name_hint'])
                self.assertEqual(0,payload['args']['seed'])
            finally:q.close()

    def test_texture_preset_name_is_frozen_and_explicit_pattern_discards_it(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('G1 X1 E1')
            rig,obj=self.rig(root)
            sv=rig.p['save_variables']['variables']
            sv.update(texture_pattern='RIDGES',texture_preset_name='Waben markant')
            rig.cmd('TEXTURE_APPLY FILE=part.gcode MODE=BUMPS')
            first=obj.pending.get_nowait()
            sv['texture_preset_name']='Changed later'
            rig.cmd('TEXTURE_APPLY FILE=part.gcode MODE=BUMPS PATTERN=GRID')
            second=obj.pending.get_nowait()
            self.assertEqual('WabenMarkant',first[2]['texture_preset_name'])
            self.assertEqual('',second[2]['texture_preset_name'])
            for req in (first,second):intake.persist(*req)
            q=DurableQueue(data);self.addCleanup(q.close)
            p=[pp._intake_payload('texture',snap,str(root)) for _,_,snap in q.queued()]
            self.assertEqual(['WabenMarkant',None],[x['args']['name_hint'] for x in p])

    def test_texture_preset_names_and_collision_survive_restart(self):
        from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            src,_=pp.make_shape(height=3,walls=1,base=3,out_dir=str(root))
            rig,obj=self.rig(root);rig.register('_PACE',lambda c:None,extended=True)
            sv=rig.p['save_variables']['variables']
            sv.update(texture_pattern='RIDGES',texture_preset_name='Waben markant')
            for _ in range(2):
                rig.cmd('TEXTURE_APPLY FILE="%s" MODE=BUMPS' % Path(src).name)
                intake.persist(*obj.pending.get_nowait())
            db=DurableQueue(data)
            for jid,_,snap in db.queued():db.upgrade_intake(jid,'texture',pp._intake_payload('texture',snap,str(root)))
            Path(src).unlink();sv['texture_preset_name']='Changed'
            db.close();db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,messages,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<texture names>','exec'),env)
            ids=[]
            for jid,kind,payload in db.queued():
                env['_spawn_job']('Texture',jid,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][jid])
            with self.assertRaises(StopWorker):env['_job_worker']()
            done=[reg.get(x) for x in ids];self.assertTrue(all(x['state']=='succeeded' for x in done),done)
            names=[Path(x['outputs'][0]).name for x in done]
            from r2_output_names import split_stem
            self.assertEqual(['TexWabenMarkant','Shape'],split_stem(names[0])[1])
            self.assertEqual(['TexWabenMarkantB','Shape'],split_stem(names[1])[1])

    def test_selecting_texture_pattern_clears_stale_preset_label(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();rig,_=self.rig(root)
            sv=rig.p['save_variables']['variables'];sv['texture_preset_name']='Old preset'
            rig.cmd('_TX_PATTERN SLOT=0')
            self.assertEqual('',sv['texture_preset_name'])

    def test_clear_confirm_dispatches_barrier_without_premature_nonce(self):
        with tempfile.TemporaryDirectory() as data:
            root = Path(data) / 'gcodes'; root.mkdir()
            r, _ = self.rig(root)
            calls = []
            r.register('_GEN_QUEUE_BARRIER', lambda gcmd: calls.append(gcmd.get('MODE')), extended=True)
            before = dict(r.p['save_variables']['variables'])
            r.cmd('_GEN_QUEUE_CLEAR CONFIRM=1')
            self.assertEqual(['CLEAR'], calls)
            self.assertEqual(before, dict(r.p['save_variables']['variables']))

    def test_barrier_cancels_before_watcher_restart_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('hi')
            jid='e'*32;intake.persist(str(root),'blocks',{'blocks_src':'part.gcode'},jid)
            q=DurableQueue(data)
            try:
                self.assertEqual(1,intake.cancel_saved(str(root))[0])
                q.transition(jid,'queued','cancelled')
                self.assertEqual([],q.queued())
            finally:q.close()
            q=DurableQueue(data)
            try:self.assertEqual([],q.queued())
            finally:q.close()

    def test_acknowledgement_is_sent_only_after_real_commit(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('hi')
            obj=object.__new__(intake.QueueIntake)
            obj.pending=queue.Queue();entered=threading.Event();release=threading.Event();messages=[]
            obj.gcode=SimpleNamespace(respond_info=messages.append)
            obj.reactor=SimpleNamespace(register_async_callback=lambda fn:fn(0.))
            orig=intake.persist
            def paused(*args):
                entered.set();self.assertTrue(release.wait(5));return orig(*args)
            with patch.object(intake,'persist',side_effect=paused):
                threading.Thread(target=obj.worker,daemon=True).start()
                obj.pending.put((str(root),'blocks',{'blocks_src':'part.gcode'},'f'*32))
                self.assertTrue(entered.wait(5));self.assertEqual([],messages)
                release.set();obj.pending.join()
            self.assertEqual(1,len(messages));self.assertIn('saved',messages[0])
            q=DurableQueue(data)
            try:self.assertEqual('f'*32,q.queued()[0][0])
            finally:q.close()

    def test_printing_request_snapshots_without_save_variable_burst(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('G1 X1 E1')
            r,obj=self.rig(root);r.p['gcode_macro _STATE']['mode']='printing'
            sv=r.p['save_variables']['variables'];sv['preview_file']='part.gcode'
            before=dict(sv)
            r.cmd('SET_LAYER_RANGE START=1 END=2')
            r.cmd('GEN_BLOCKS X=3 Y=4 Z=5')
            self.assertEqual(before,dict(sv))
            self.assertEqual(('range','blocks'), (obj.pending.get_nowait()[1],obj.pending.get_nowait()[1]))

    def test_barrier_follows_prior_request_and_preserves_later_request(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('G1 X1 E1')
            obj=object.__new__(intake.QueueIntake);obj.pending=queue.Queue()
            messages=[];scripts=[]
            obj.gcode=SimpleNamespace(respond_info=messages.append,run_script=scripts.append)
            obj.reactor=SimpleNamespace(register_async_callback=lambda fn:fn(0.))
            obj.pending.put((str(root),'blocks',{'blocks_src':'part.gcode'},'1'*32))
            obj.pending.put((str(root),'barrier','STOP','2'*32))
            obj.pending.put((str(root),'blocks',{'blocks_src':'part.gcode'},'3'*32))
            threading.Thread(target=obj.worker,daemon=True).start();obj.pending.join()
            self.assertEqual(['_GEN_QUEUE_BARRIER_DONE MODE=STOP CUTOFF=1'],scripts)
            self.assertEqual(3,len(messages))
            q=DurableQueue(data)
            try:self.assertEqual(['3'*32],[r[0] for r in q.queued()])
            finally:q.close()

    def test_delayed_watcher_clear_preserves_jobs_after_barrier(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('G1 X1 E1')
            intake.persist(str(root),'blocks',{'blocks_src':'part.gcode'},'1'*32)
            q=DurableQueue(data);self.addCleanup(q.close)
            count,cutoff=intake.cancel_saved(str(root));self.assertEqual(1,count)
            intake.persist(str(root),'blocks',{'blocks_src':'part.gcode'},'2'*32)
            state={'queue':[('old','a',None,None,0,None,0,60),('new','b',None,None,0,None,0,60)],
                   'keys':{'a','b'},'job_ids':{},'registry':None,'durable_journal':q,
                   'durable_jobs':{'a':{'id':'1'*32,'state':'queued'},'b':{'id':'2'*32,'state':'queued'}}}
            self.assertEqual(1,pp._job_drop_pending_locked(state,cutoff))
            self.assertEqual(['b'],[item[1] for item in state['queue']])
            self.assertEqual(['2'*32],[item[0] for item in q.queued()])

    def test_real_parser_dispatches_barrier_completion(self):
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d);r.cmd('_GEN_QUEUE_BARRIER_DONE MODE=STOP')
            sv=r.p['save_variables']['variables']
            self.assertEqual('STOP',sv['genq_kill_mode'])
            self.assertEqual(1,sv['genq_kill_nonce'])

    def test_source_escape_and_symlink_database_are_rejected(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('hi')
            with self.assertRaises(ValueError):intake.persist(str(root),'blocks',{'blocks_src':'../outside'},'c'*32)
            target=Path(data)/'other';target.write_text('untouched')
            os.symlink(target,Path(data)/'.r2-generator-queue.sqlite3')
            with self.assertRaises(OSError):intake.persist(str(root),'blocks',{'blocks_src':'part.gcode'},'d'*32)
            self.assertEqual('untouched',target.read_text())

if __name__=='__main__': unittest.main(verbosity=2)
