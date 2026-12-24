"""Physical cleanup controls in the real stamp/plot pipelines and queue."""
import math
import ast
import copy
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image, ImageDraw
import r2_imaging as imaging
import r2_postproc as pp
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue
from test_queue_intake import IntakeTests


class PhysicalCleanup(unittest.TestCase):
    def test_grow_matches_naive_rectangles_and_keeps_edges_bounded(self):
        rng=random.Random(46)
        for n in range(60):
            rows,cols=rng.randint(1,15),rng.randint(1,15)
            m=[[rng.random()<.15 for _ in range(cols)] for _ in range(rows)]
            px,py,mm=.3,.7,rng.choice((.1,.3,.5,1.4))
            rx,ry=math.ceil(mm/px),math.ceil(mm/py)
            expected=[[any(m[rr][cc] for rr in range(max(0,r-ry),min(rows,r+ry+1))
                           for cc in range(max(0,c-rx),min(cols,c+rx+1)))
                       for c in range(cols)] for r in range(rows)]
            self.assertEqual(expected,imaging.grow_ink(m,mm,px,py))
        self.assertEqual([[True,False]],imaging.grow_ink([[True,False]],0,.4,.4))
        self.assertEqual(1,imaging.physical_area_cells(-1,.4,.4))
        self.assertEqual(3,imaging.physical_area_cells(0,.4,.4))
        self.assertEqual(7,imaging.physical_area_cells(1,.4,.4))
        for amount in (-1,2.1,float('nan')):
            with self.assertRaises(ValueError):imaging.grow_ink([[True]],amount,.4,.4)

    def test_actual_plot_uses_scaled_physical_area_and_grows_closed_contours(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'ring.png';image=Image.new('L',(64,64),255)
            draw=ImageDraw.Draw(image);draw.rectangle((8,8,55,55),fill=0);draw.rectangle((22,22,41,41),fill=255);image.save(path)
            states=[];real=imaging.grow_ink
            def capture(mask,mm,px,py):
                result=real(mask,mm,px,py);states.append((mask,result,mm,px,py));return result
            values={'plot_algorithm':'ADAPTIVE_CONTOUR','plot_size':60,'plot_scale_x':200,'plot_scale_y':50,
                    'plot_speckle_area':2,'plot_grow_mm':1}
            with patch.object(imaging,'grow_ink',side_effect=capture):
                out=Path(d)/'plot.gcode';pp.plot_convert(str(path),out=str(out),values=values)
            mask,result,mm,px,py=states[0]
            self.assertEqual((1,60/64*2,60/64*.5),(mm,px,py))
            self.assertGreater(sum(map(sum,result)),sum(map(sum,mask)))
            self.assertIn('adaptive cleanup: minimum 3 cells; grow 1.00mm',out.read_text())
            self.assertIn('_PLOT_END',out.read_text())

    def test_actual_stamp_grows_ink_and_warns_about_cleanup(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'stamp.png';image=Image.new('L',(64,64),255)
            draw=ImageDraw.Draw(image);draw.rectangle((8,8,55,55),fill=0);draw.rectangle((22,22,41,41),fill=255);image.save(path)
            states=[];real=imaging.grow_ink
            def capture(mask,mm,px,py):
                result=real(mask,mm,px,py);states.append((mask,result,mm));return result
            with patch.object(imaging,'grow_ink',side_effect=capture):
                out,info=pp.make_lithophane(str(path),orient='FLAT',stamp=1,stamp_algorithm='ADAPTIVE',
                    height_mm=30,frame=False,out_dir=d,stamp_speckle_area=2,stamp_grow_mm=.6)
            self.assertTrue(Path(out).is_file());self.assertEqual(.6,states[0][2])
            self.assertGreater(sum(map(sum,states[0][1])),sum(map(sum,states[0][0])))
            self.assertTrue(any('stamp cleanup:' in x for x in info['notes']))

    def test_settings_are_frozen_per_job_across_restart(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();im=Image.new('L',(32,32),255);ImageDraw.Draw(im).rectangle((6,6,24,24),fill=0);im.save(root/'img.png')
            rig,q=IntakeTests().rig(root);variables=rig.p['save_variables']['variables']
            variables.update(plot_algorithm='ADAPTIVE_CONTOUR',plot_speckle_area=1.5,plot_grow_mm=.3,
                stamp_algorithm='ADAPTIVE',stamp_speckle_area=2,stamp_grow_mm=.7,litho_orient='FLAT',litho_stamp=True, litho_height=30, litho_frame=False)
            rig.cmd('_GEN_QUEUE_INTAKE KIND=plot SOURCE="img.png" TEXT=0')
            rig.cmd('_GEN_QUEUE_INTAKE KIND=litho SOURCE="img.png"')
            requests=[q.pending.get_nowait(),q.pending.get_nowait()]
            variables.update(plot_speckle_area=9,plot_grow_mm=2,stamp_speckle_area=9,stamp_grow_mm=2)
            for request in requests:intake.persist(*request)
            db=DurableQueue(d);self.addCleanup(db.close)
            payload=[pp._intake_payload(kind.split(':')[-1],snap,str(root)) for _,kind,snap in db.queued()]
            db.close();db=DurableQueue(d);self.addCleanup(db.close)
            self.assertEqual((1.5,.3),(payload[0]['values']['plot_speckle_area'],payload[0]['values']['plot_grow_mm']))
            self.assertEqual((2,.7),(payload[1]['args']['stamp_speckle_area'],payload[1]['args']['stamp_grow_mm']))
            self.assertEqual(2,len(db.queued()))
            for (jid,kind,_), item in zip(db.queued(),payload):
                db.upgrade_intake(jid,kind.split(':')[-1],item)
            (root/'img.png').unlink();db.close();db=DurableQueue(d);self.addCleanup(db.close)
            from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            nodes=[copy.deepcopy(FUNCTIONS[k]) for k in ('_submit_stencil_plates','_durable_job')]
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<image cleanup queue>','exec'),env)
            ids=[]
            for jid,kind,item in db.queued():
                env['_spawn_job']('Image',jid,env['_durable_job'](kind,item),replay_id=jid);ids.append(state['job_ids'][jid])
            with self.assertRaises(StopWorker):env['_job_worker']()
            done=[reg.get(i) for i in ids]
            self.assertEqual(['succeeded','succeeded'],[r['state'] for r in done],done)
            self.assertIn('grow 0.30mm',Path(done[0]['outputs'][0]).read_text())
            self.assertIn('grow 0.70 mm',Path(done[1]['outputs'][0]).read_text())

    def test_nonadaptive_modes_are_byte_identical_and_bad_values_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/'image.png';im=Image.new('L',(48,32),255)
            ImageDraw.Draw(im).rectangle((10,8,35,25),fill=0);im.save(src)
            a,b=root/'a.gcode',root/'b.gcode'
            pp.plot_convert(str(src),out=str(a),values={'plot_algorithm':'HATCH'})
            pp.plot_convert(str(src),out=str(b),values={'plot_algorithm':'HATCH','plot_speckle_area':8,'plot_grow_mm':1})
            self.assertEqual(a.read_bytes(),b.read_bytes())
            x,y=root/'x',root/'y';x.mkdir();y.mkdir()
            base=dict(orient='FLAT',stamp=0,height_mm=30,frame=False)
            one,_=pp.make_lithophane(str(src),out_dir=str(x),**base)
            two,_=pp.make_lithophane(str(src),out_dir=str(y),stamp_speckle_area=8,stamp_grow_mm=1,**base)
            self.assertEqual(Path(one).read_bytes(),Path(two).read_bytes())
            with self.assertRaisesRegex(ValueError,'range'):
                pp.plot_convert(str(src),out=str(root/'bad.gcode'),values={'plot_algorithm':'ADAPTIVE_CONTOUR','plot_grow_mm':2.5})
            self.assertFalse((root/'bad.gcode').exists())

    def test_plot_cleanup_uses_bed_capped_anisotropic_scale(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/'image.png';im=Image.new('L',(40,40),255)
            ImageDraw.Draw(im).rectangle((8,8,31,31),fill=0);im.save(src)
            seen=[];actual=imaging.grow_ink
            def capture(mask,grow,x,y):seen.append((x,y));return actual(mask,grow,x,y)
            values={'plot_algorithm':'ADAPTIVE_CONTOUR','plot_size':160,'plot_scale_x':200,'plot_scale_y':50,
                    'plot_bed_min_x':0,'plot_bed_max_x':104,'plot_bed_min_y':0,'plot_bed_max_y':104}
            with patch.object(imaging,'grow_ink',side_effect=capture):
                pp.plot_convert(str(src),out=str(root/'output.gcode'),values=values)
            self.assertEqual((2.5,2.0),seen[0])
