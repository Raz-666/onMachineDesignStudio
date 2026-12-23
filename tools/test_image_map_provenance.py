#!/usr/bin/env python3
"""Confirmed MAP revision through real macro, intake, persistence and worker."""
import ast
import copy
from pathlib import Path
import tempfile
import unittest

from PIL import Image
import r2_postproc as pp
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue
import test_queue_intake as fixtures
import test_queue_lifecycle_block as lifecycle


class ImageMapProvenance(unittest.TestCase):
    def setup_case(self, data):
        root=Path(data)/'gcodes';root.mkdir()
        src,_=pp.make_shape(height=3,walls=1,base=3,out_dir=str(root))
        image=root/'map.png';Image.new('L',(8,8),80).save(image)
        rig,q=fixtures.IntakeTests().rig(root)
        rig.register('NOTIFY',lambda c:None,extended=True)
        rig.register('_PACE',lambda c:None,extended=True)
        sv=rig.p['save_variables']['variables']
        sv.update(preview_file=Path(src).name,texture_map='',texture_pattern='MAP',texture_mode='BUMPS',
                  toolchain_chain='texture:pattern=MAP,mode=BUMPS,scale_mm=10,zsize_mm=5,depth_mm=0.3')
        rig.cmd('_IMAGE_PICK_REQUEST FILE=map.png')
        rig.cmd(pp._image_pick_request_command(str(root),sv['img_pick_request']))
        return root,Path(src),image,rig,q,sv

    def submit(self, rig, q, src, kind):
        if kind=='texture':
            rig.cmd('TEXTURE_APPLY FILE="%s" MODE=BUMPS PATTERN=MAP' % src.name)
        else:
            rig.cmd('TOOLCHAIN_APPLY')
        return q.pending.get_nowait()

    def test_changed_after_confirmation_rejected_for_direct_and_toolchain(self):
        with tempfile.TemporaryDirectory() as data:
            root,src,image,rig,q,sv=self.setup_case(data)
            requests=[self.submit(rig,q,src,k) for k in ('texture','toolchain')]
            old_revision=':'.join(map(str,pp._image_revision(image)))
            self.assertEqual(old_revision,requests[0][2]['texture_map_revision'])
            self.assertEqual(old_revision,requests[1][2]['toolchain_texture_map_revision'])
            replacement=root/'replacement.png';Image.new('L',(8,8),180).save(replacement)
            replacement.replace(image)
            for req in requests:
                with self.subTest(kind=req[1]),self.assertRaisesRegex(ValueError,'changed; select it again'):
                    intake.persist(*req)
            db=DurableQueue(data);self.addCleanup(db.close)
            self.assertEqual([],db.queued())

    def test_changed_before_submit_requires_fresh_confirmation(self):
        with tempfile.TemporaryDirectory() as data:
            root,src,image,rig,q,sv=self.setup_case(data)
            replacement=root/'replacement.png';Image.new('L',(8,8),180).save(replacement)
            replacement.replace(image)
            for kind in ('texture','toolchain'):
                req=self.submit(rig,q,src,kind)
                with self.assertRaisesRegex(ValueError,'changed; select it again'):
                    intake.persist(*req)
            rig.cmd('_IMAGE_PICK_REQUEST FILE=map.png')
            rig.cmd(pp._image_pick_request_command(str(root),sv['img_pick_request']))
            for kind in ('texture','toolchain'):
                intake.persist(*self.submit(rig,q,src,kind))
            db=DurableQueue(data);self.addCleanup(db.close)
            self.assertEqual(2,len(db.queued()))

    def test_changed_bytes_are_rejected_even_if_stat_guard_is_bypassed(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as data:
            root,src,image,rig,q,sv=self.setup_case(data)
            original=image.read_bytes()
            requests=[self.submit(rig,q,src,k) for k in ('texture','toolchain')]
            mutated=bytearray(original);mutated[len(mutated)//2]^=1
            image.write_bytes(mutated)
            self.assertEqual(len(original),image.stat().st_size)
            # Model a filesystem/writer where the metadata guard cannot see
            # the change. The snapshot-content check must still reject it.
            with patch.object(intake,'_check_image_revision',return_value=None):
                for req in requests:
                    with self.subTest(kind=req[1]),self.assertRaisesRegex(ValueError,'content changed'):
                        intake.persist(*req)
            db=DurableQueue(data);self.addCleanup(db.close)
            self.assertEqual([],db.queued())

    def test_retry_reuses_only_a_snapshot_matching_confirmed_hash(self):
        import hashlib
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();source=root/'map.png'
            source.write_bytes(b'original source bytes')
            digest=hashlib.sha256(source.read_bytes()).hexdigest()
            ref,_,created=intake._copy_snapshot(str(root),'map.png','b'*32,'map',expected_sha256=digest)
            self.assertTrue(created)
            same,_,created=intake._copy_snapshot(str(root),'map.png','b'*32,'map',expected_sha256=digest)
            self.assertEqual(ref,same);self.assertFalse(created)
            with self.assertRaisesRegex(ValueError,'content changed'):
                intake._copy_snapshot(str(root),'map.png','b'*32,'map',expected_sha256='0'*64)
            self.assertEqual(b'original source bytes',Path(intake.resolve_snapshot(str(root),ref)).read_bytes())

    def test_confirmed_source_is_frozen_across_reselection_and_restart(self):
        with tempfile.TemporaryDirectory() as data:
            root,src,image,rig,q,sv=self.setup_case(data)
            original=image.read_bytes()
            requests=[self.submit(rig,q,src,k) for k in ('texture','toolchain')]
            for req in requests:intake.persist(*req)
            Image.new('L',(8,8),200).save(image)
            rig.cmd('_IMAGE_PICK_REQUEST FILE=map.png')
            rig.cmd(pp._image_pick_request_command(str(root),sv['img_pick_request']))
            db=DurableQueue(data);items=db.queued();self.assertEqual(2,len(items))
            db.close();db=DurableQueue(data);self.addCleanup(db.close)
            items=db.queued()
            for _,kind,snap in items:
                self.assertEqual(original,Path(intake.resolve_snapshot(str(root),snap['map_copy'])).read_bytes())
                self.assertTrue(pp._intake_payload(kind.removeprefix('intake:'),snap,str(root)))
            # Run the actual durable direct-texture worker on the frozen snapshot.
            jid,_,snap=next(x for x in items if x[1]=='intake:texture')
            kind='texture'
            payload=pp._intake_payload(kind,snap,str(root));db.upgrade_intake(jid,kind,payload)
            state,registry,_,env=lifecycle.QueueLifecycle().make_queue(root)
            state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(lifecycle.FUNCTIONS['_durable_job'])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<map worker>','exec'),env)
            env['_spawn_job']('Texture',jid,env['_durable_job'](kind,payload),replay_id=jid)
            job=state['job_ids'][jid]
            with self.assertRaises(lifecycle.StopWorker):env['_job_worker']()
            result=registry.get(job)
            self.assertEqual('succeeded',result['state'],result)
            self.assertTrue(Path(result['outputs'][0]).is_file())

    def test_explicit_map_does_not_inherit_browser_revision(self):
        with tempfile.TemporaryDirectory() as data:
            root,src,image,rig,q,sv=self.setup_case(data)
            Image.new('L',(8,8),180).save(image)
            sv['texture_map']='map.png'
            for kind in ('texture','toolchain'):
                req=self.submit(rig,q,src,kind)
                key='texture_map_revision' if kind=='texture' else 'toolchain_texture_map_revision'
                self.assertEqual('',req[2][key])
                intake.persist(*req)
            db=DurableQueue(data);self.addCleanup(db.close)
            self.assertEqual(2,len(db.queued()))


if __name__=='__main__':
    unittest.main(verbosity=2)
