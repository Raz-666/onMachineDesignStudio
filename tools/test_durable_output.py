"""Crash, collision and ownership cases for durable grouped publication."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import r2_durable_output as output
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue


class Interrupted(BaseException): pass


class DurableOutput(unittest.TestCase):
    def test_large_group_recovers_more_than_old_256_entries(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/'source.tmp';source.write_text('bytes')
            pairs=[(str(source),str(root/('part-%03d.gcode'%i))) for i in range(260)]
            real=os.link;calls=[]
            def stop(src,dst,**kw):
                calls.append(dst)
                if len(calls)==140:raise Interrupted()
                return real(src,dst,**kw)
            with patch.object(output.os,'link',side_effect=stop):
                with self.assertRaises(Interrupted):output.publish(str(root),'f'*32,pairs)
            source.unlink();paths=output.recover(str(root),'f'*32)
            self.assertEqual([target for _,target in pairs],paths)
            self.assertTrue(all(Path(path).read_text()=='bytes' for path in paths))

    def test_partial_publication_recovers_same_group(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();dest=root/'Molds';dest.mkdir()
            a=root/'a.tmp';b=root/'b.tmp';a.write_text('one');b.write_text('two')
            pairs=[(str(a),str(dest/'Part-Mold1.gcode')),(str(b),str(dest/'Part-Mold2.gcode'))]
            real=os.link;calls=[]
            def stop(src,dst,**kw):
                calls.append(dst)
                if len(calls)==2:raise Interrupted()
                return real(src,dst,**kw)
            with patch.object(output.os,'link',side_effect=stop):
                with self.assertRaises(Interrupted):output.publish(str(root),'a'*32,pairs)
            a.unlink();b.unlink()
            self.assertTrue(Path(pairs[0][1]).exists());self.assertFalse(Path(pairs[1][1]).exists())
            paths=output.recover(str(root),'a'*32)
            self.assertEqual([p[1] for p in pairs],paths)
            self.assertEqual(['one','two'],[Path(x).read_text() for x in paths])
            self.assertEqual(paths,output.recover(str(root),'a'*32))

    def test_competing_files_not_overwritten_and_group_suffix_is_coherent(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/'a.tmp';b=root/'b.tmp';a.write_text('one');b.write_text('two')
            x=root/'Part-Mold1.gcode';y=root/'Part-Mold2.gcode';y.write_text('competitor')
            paths=output.publish(str(root),'b'*32,[(str(a),str(x)),(str(b),str(y))])
            self.assertEqual(['Part-Mold1B.gcode','Part-Mold2B.gcode'],[Path(p).name for p in paths])
            self.assertEqual('competitor',y.read_text());self.assertFalse(x.exists())
            self.assertEqual(paths,output.recover(str(root),'b'*32))

    def test_long_group_collisions_keep_preview_next_to_owner_and_replay(self):
        from r2_output_names import insert_marker, b_suffix
        from r2_path_preview import render_png
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/'a.tmp';p=root/'p.tmp'
            a.write_text('G90\nG1 X1\n')
            p.write_bytes(render_png([((0,0,0),(1,1,1))]))
            source='Long-'+''.join('T%d-' % i for i in range(1,100))+'Shape.gcode'
            name=insert_marker(source,'T15')+'.gcode'; original_name=name
            for i in range(24):
                (root/name).write_text('existing %d' % i)
                name=b_suffix(name)
            paths=output.publish(str(root),'a'*32,[(str(a),str(root/original_name)),
                (str(p),str(root/(original_name+'.png.gcode')))])
            self.assertEqual(paths[0]+'.png.gcode',paths[1])
            self.assertTrue(all(len(Path(x).name.encode())<=255 for x in paths))
            self.assertEqual('G90\nG1 X1\n',Path(paths[0]).read_text())
            self.assertEqual(paths,output.recover(str(root),'a'*32))
            self.assertEqual('existing 0',(root/original_name).read_text())

    def test_tampered_spool_is_not_published(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/'a.tmp';a.write_text('one')
            with patch.object(output.os,'link',side_effect=Interrupted()):
                with self.assertRaises(Interrupted):output.publish(str(root),'c'*32,[(str(a),str(root/'A-Shape.gcode'))])
            (root/'.r2-output-jobs'/('c'*32)/'0000.dat').write_text('tampered')
            with self.assertRaisesRegex(ValueError,'changed'):output.recover(str(root),'c'*32)
            self.assertFalse((root/'A-Shape.gcode').exists())

    def test_terminal_cleanup_keeps_public_files_and_cancel_cleans_private(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();a=root/'a.tmp';a.write_text('one')
            q=DurableQueue(d);self.addCleanup(q.close);jid=q.enqueue('shape',{})
            q.transition(jid,'queued','running')
            paths=output.publish(str(root),jid,[(str(a),str(root/'A-Shape.gcode'))])
            q.transition(jid,'running','completed')
            self.assertFalse((root/'.r2-output-jobs'/jid).exists());self.assertEqual('one',Path(paths[0]).read_text())
            jid=q.enqueue('shape',{})
            output.publish(str(root),jid,[(str(a),str(root/'B-Shape.gcode'))])
            self.assertEqual(1,intake.cancel_saved(str(root))[0])
            self.assertFalse((root/'.r2-output-jobs'/jid).exists());self.assertTrue((root/'B-Shape.gcode').exists())

    def test_terminal_spool_cleaned_after_restart(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();a=root/'a.tmp';a.write_text('one')
            q=DurableQueue(d);jid=q.enqueue('shape',{})
            q.transition(jid,'queued','running');paths=output.publish(str(root),jid,[(str(a),str(root/'A-Shape.gcode'))])
            with q._connect() as db:db.execute("UPDATE jobs SET state='completed' WHERE id=?",(jid,))
            q.close();q=DurableQueue(d);self.addCleanup(q.close)
            self.assertFalse((root/'.r2-output-jobs'/jid).exists());self.assertTrue(Path(paths[0]).is_file())

    def test_modifying_a_published_hardlink_is_detected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/'a.tmp';a.write_text('one')
            path=Path(output.publish(str(root),'d'*32,[(str(a),str(root/'A-Shape.gcode'))])[0])
            path.write_text('user edit')
            with self.assertRaisesRegex(ValueError,'changed'):output.recover(str(root),'d'*32)
            self.assertEqual('user edit',path.read_text())

    def test_obj_collision_retains_the_double_extension(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/'a.tmp';a.write_text('v 0 0 0\n');target=root/'Part-Obj.obj.gcode';target.write_text('other')
            result=output.publish(str(root),'e'*32,[(str(a),str(target))])
            self.assertEqual('Part-ObjB.obj.gcode',Path(result[0]).name)
            self.assertEqual('other',target.read_text())
