"""Safe direct plot publication and restartable legacy plot requests."""
import ast
import copy
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image, ImageDraw
import r2_postproc as pp
from r2_durable_queue import DurableQueue
from test_image_filecheck_workflows import watcher_handler
from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS


class PlotPublication(unittest.TestCase):
    def test_text_direct_never_rewrites_source_or_output(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/'note.txt.gcode';src.write_text('Hello!\n')
            old=src.read_bytes()
            first,_,_=pp.text_convert(str(src));self.assertEqual('note.txt-Plot.gcode',Path(first).name)
            contents=Path(first).read_bytes()
            from r2_preview_data import is_preview
            self.assertTrue(is_preview(first+'.png.gcode'))
            second,_,_=pp.text_convert(str(src));self.assertEqual('note.txt-PlotB.gcode',Path(second).name)
            self.assertTrue(is_preview(second+'.png.gcode'))
            self.assertEqual(contents,Path(first).read_bytes());self.assertEqual(old,src.read_bytes())
            explicit,_,_=pp.text_convert(str(src),out=str(src))
            self.assertNotEqual(explicit,str(src));self.assertEqual(old,src.read_bytes())
            self.assertFalse(list(root.glob('.r2plot-build-*')))

    def test_raster_requires_new_explicit_output_and_keeps_source(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);img=root/'img.png';im=Image.new('RGB',(20,20),'white');ImageDraw.Draw(im).rectangle((4,4,15,15),fill='black');im.save(img)
            old=img.read_bytes();output=root/'drawing.gcode';output.write_bytes(b'existing')
            with self.assertRaisesRegex(ValueError,'output path is required'):pp.plot_convert(str(img))
            with self.assertRaises(FileExistsError):pp.plot_convert(str(img),out=str(output))
            with self.assertRaises(FileExistsError):pp.plot_convert(str(img),out=str(img))
            self.assertEqual(old,img.read_bytes());self.assertEqual(b'existing',output.read_bytes())
            self.assertFalse(list(root.glob('.r2plot-build-*')))

    def test_source_change_and_publish_error_leave_no_output(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/'t.txt';src.write_text('Text')
            original=pp._plot_write
            def change(path,*a,**kw):
                n=original(path,*a,**kw);src.write_text('Changed');return n
            with patch.object(pp,'_plot_write',side_effect=change):
                with self.assertRaisesRegex(ValueError,'changed during'):
                    pp.text_convert(str(src))
            self.assertEqual(['t.txt'],[p.name for p in root.iterdir()])
            with patch('r2_output_group.os.link',side_effect=OSError('link failed')):
                with self.assertRaisesRegex(OSError,'link failed'):pp.text_convert(str(src))
            self.assertEqual(['t.txt'],[p.name for p in root.iterdir()])

    def test_old_image_nonce_is_frozen_and_resumes_from_journal(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();sub=root/'sub';sub.mkdir();src=sub/'x.svg'
            src.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"><path d="M10 10 L90 90" stroke="black" fill="none"/></svg>')
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            env.update(rv={'plot_nonce':1,'plot_src':'sub/x.svg','plot_speed':26},last_plot_nonce=None)
            exec(watcher_handler('plot_nonce'),env)
            journal=DurableQueue(data);jid,kind,snap=journal.queued()[0];journal.close()
            self.assertEqual('intake:plot',kind);self.assertTrue(snap['source_copy'])
            src.unlink()
            journal=DurableQueue(data);self.addCleanup(journal.close)
            jid,kind,snap=journal.queued()[0];payload=pp._intake_payload('plot',snap,str(root));journal.upgrade_intake(jid,'plot',payload)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            env['_spawn_job']('Plot','resume',env['_durable_job']('plot',payload),replay_id=jid);rid=state['job_ids']['resume']
            with self.assertRaises(StopWorker):env['_job_worker']()
            record=reg.get(rid);self.assertEqual('succeeded',record['state'],record)
            self.assertEqual('x-Plot.gcode',Path(record['outputs'][0]).name)
            self.assertIn('_PLOT_END',Path(record['outputs'][0]).read_text())
            from r2_preview_data import is_preview
            image=Path(record['outputs'][0]+'.png.gcode')
            self.assertTrue(is_preview(image));self.assertEqual(1,len(record['outputs']))
            self.assertFalse(any('.png.gcode' in message and '_SELECT_FILE' in message for message in messages))

    def test_progressive_jpeg_survives_queue_restart_and_original_deletion(self):
        from r2_preview_data import is_preview
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();src=root/'photo.jpg'
            img=Image.new('RGB',(32,32),'white');ImageDraw.Draw(img).rectangle((5,5,26,26),fill='black')
            img.save(src,'JPEG',progressive=True)
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            env.update(rv={'plot_nonce':1,'plot_src':'photo.jpg'},last_plot_nonce=None)
            exec(watcher_handler('plot_nonce'),env)
            db=DurableQueue(data);jid,kind,snap=db.queued()[0]
            payload=pp._intake_payload('plot',snap,str(root));db.upgrade_intake(jid,'plot',payload)
            db.close();src.unlink();db=DurableQueue(data);self.addCleanup(db.close)
            state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_durable_job'])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<progressive plot>','exec'),env)
            jid,kind,payload=db.queued()[0]
            env['_spawn_job']('plot',jid,env['_durable_job'](kind,payload),replay_id=jid)
            rid=state['job_ids'][jid]
            with self.assertRaises(StopWorker):env['_job_worker']()
            result=reg.get(rid);self.assertEqual('succeeded',result['state'],result)
            self.assertTrue(is_preview(result['outputs'][0]+'.png.gcode'))
            self.assertEqual([],db.queued())

    def test_old_wrapped_svg_is_copied_and_decodable(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();src=root/'old.svg.gcode'
            src.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"><path d="M10 10 L90 90" stroke="black" fill="none"/></svg>')
            original=src.read_bytes();state,reg,msg,env=QueueLifecycle().make_queue(root)
            env.update(rv={'plot_nonce':1,'plot_src':'old.svg.gcode'},last_plot_nonce=None)
            exec(watcher_handler('plot_nonce'),env)
            journal=DurableQueue(data);self.addCleanup(journal.close)
            jid,_,snap=journal.queued()[0];payload=pp._intake_payload('plot',snap,str(root));journal.upgrade_intake(jid,'plot',payload)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            env['_spawn_job']('Plot','wrapped',env['_durable_job']('plot',payload),replay_id=jid);rid=state['job_ids']['wrapped']
            with self.assertRaises(StopWorker):env['_job_worker']()
            record=reg.get(rid);self.assertEqual('succeeded',record['state'],record)
            self.assertEqual(original,src.read_bytes());self.assertEqual('old.svg-Plot.gcode',Path(record['outputs'][0]).name)

    def test_unsafe_old_nonce_is_rejected_visibly(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();outside=Path(data)/'outside.svg';outside.write_text('svg')
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            env.update(rv={'plot_nonce':1,'plot_src':'../outside.svg'},last_plot_nonce=None)
            exec(watcher_handler('plot_nonce'),env)
            self.assertTrue(any('Plot ERROR' in m for m in msg));self.assertFalse(state['queue'])
            self.assertFalse((Path(data)/'.r2-generator-queue.sqlite3').exists())

if __name__=='__main__':unittest.main()
