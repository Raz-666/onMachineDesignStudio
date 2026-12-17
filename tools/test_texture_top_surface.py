"""Optional top relief changes real G-code paths and preserves modal state."""
import re
import tempfile
import unittest
from pathlib import Path
import r2_texture as tx
import r2_postproc as pp

SOURCE='''G90
M83
G0 X40 Y40 Z1 F3000
;TYPE:External perimeter
G1 X60 Y40 E1 F1200
G1 X60 Y60 E1
G1 X40 Y60 E1
G1 X40 Y40 E1
;TYPE:Top surface
G0 X45 Y45 F3000
G1 X55 Y45 E1 F1200
G0 X45 Y46 F3000
G1 X55 Y46 E1 F1200
;TYPE:Internal perimeter
G1 X55 Y47 E0.1 F1200
'''

class TopRelief(unittest.TestCase):
    def make(self,source=SOURCE,**opts):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        root=Path(tmp.name);src=root/'part.gcode';src.write_text(source)
        out,info=tx.apply_texture(str(src),out_dir=str(root),mode='BUMPS',bump_pattern='GRID',**opts)
        return Path(out).read_text(),info
    def test_top_on_emits_real_z_relief_and_lifts_travel(self):
        text,info=self.make(top_surface=True)
        self.assertEqual(2,info['top_moves'])
        self.assertIn('R2-TEXTURE top clearance',text)
        self.assertIn('R2-TEXTURE restore source plane',text)
        top=text.split(';TYPE:Top surface',1)[1].split(';TYPE:Internal perimeter',1)[0]
        zs=[float(m.group(1)) for line in top.splitlines() if line.startswith('G1 X') for m in [re.search(r' Z([0-9.]+)',line)] if m]
        self.assertGreaterEqual(len(zs),10);self.assertTrue(all(1<=z<=1.12 for z in zs))
        self.assertGreater(max(zs)-min(zs),.001)
    def test_disabled_does_not_change_top_paths(self):
        text,info=self.make()
        self.assertEqual(0,info['top_moves'])
        top=text.split(';TYPE:Top surface',1)[1].split(';TYPE:Internal perimeter',1)[0]
        self.assertIn('G1 X55 Y45 E1 F1200',top)
        self.assertNotIn('R2-TEXTURE top',text)
    def test_absolute_extrusion_and_arc(self):
        src=SOURCE.replace('M83','M82').replace('G1 X60 Y60 E1','G1 X60 Y60 E2').replace('G1 X40 Y60 E1','G1 X40 Y60 E3').replace('G1 X40 Y40 E1','G1 X40 Y40 E4').replace('G1 X55 Y45 E1 F1200','G2 X55 Y45 I5 J0 E5 F1200').replace('G1 X55 Y46 E1 F1200','G1 X55 Y46 E6 F1200').replace('G1 X55 Y47 E0.1','G1 X55 Y47 E6.1')
        text,info=self.make(src,top_surface=True)
        self.assertEqual(2,info['top_moves'])
        top=text.split(';TYPE:Top surface',1)[1].split(';TYPE:Internal perimeter',1)[0]
        self.assertNotIn('G2 X55',top)
        self.assertGreater(len([x for x in top.splitlines() if x.startswith('G1 X')]),20)
    def test_macro_and_snapshot_setting(self):
        from test_range_texture_handoff import Handoff
        with tempfile.TemporaryDirectory() as d:
            rig=Handoff().rig(d);rig.register('G4',lambda c:None);rig.p['gcode_macro _STATE']['mode']='idle'
            rig.cmd('TEXTURE_APPLY MODE=BUMPS PATTERN=GRID FILE=part.gcode TOP=1')
            self.assertEqual('1',rig.requests[0]['TOP'])
            self.assertTrue(pp._texture_watch_params({'texture_mode':'BUMPS','texture_top':1},'',None)['top_surface'])

    def test_rejects_higher_extrusion_and_unsupported_modes(self):
        higher=SOURCE+'G0 Z1.2\nG1 X50 Y50 E1 F1200\n'
        with self.assertRaisesRegex(ValueError, 'later higher extrusion'):
            self.make(higher, top_surface=True)
        with self.assertRaisesRegex(ValueError, 'ordinary procedural'):
            self.make(top_surface=True, tilt=True)

    def test_small_source_zhop_still_lifts_before_travel(self):
        source=SOURCE.replace('G0 X45 Y46 F3000', 'G0 Z1.02 F300\nG0 X45 Y46 F3000\nG0 Z1 F300')
        text,_=self.make(source,top_surface=True)
        between=text.split('G0 Z1.02 F300',1)[1].split('G0 X45 Y46 F3000',1)[0]
        self.assertIn('R2-TEXTURE top clearance',between)

    def test_missing_top_marker_fails_without_published_file(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'part.gcode'
            source.write_text(SOURCE.replace(';TYPE:Top surface',';TYPE:Sparse infill'))
            with self.assertRaisesRegex(ValueError,'no supported top surface'):
                tx.apply_texture(str(source),out_dir=d,mode='BUMPS',top_surface=True)
            self.assertEqual([source],list(Path(d).iterdir()))

    def test_durable_queue_snapshot_preserves_top_and_runs(self):
        from test_queue_intake import IntakeTests
        from r2_durable_queue import DurableQueue
        import r2_queue_intake as intake
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir()
            (root/'part.gcode').write_text(SOURCE)
            rig,queue=IntakeTests().rig(root)
            rig.p['save_variables']['variables']['preview_file']='part.gcode'
            rig.cmd('TEXTURE_APPLY MODE=BUMPS PATTERN=GRID TOP=1')
            request=queue.pending.get_nowait();self.assertEqual(1,request[2]['texture_top'])
            intake.persist(*request)
            db=DurableQueue(d);self.addCleanup(db.close)
            jid,kind,snapshot=db.queued()[0]
            payload=pp._intake_payload('texture',snapshot,str(root))
            self.assertTrue(payload['args']['top_surface'])
            self.assertEqual('intake:texture',kind)
            frozen=intake.resolve_snapshot(str(root),payload['source_copy'])
            out,info=tx.apply_texture(frozen,out_dir=str(root),**payload['args'])
            self.assertEqual(2,info['top_moves']);self.assertTrue(Path(out).is_file())

    def test_toolchain_preserves_top_and_generates_relief(self):
        import toolchain,toolchain_steps
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'part.gcode';source.write_text(SOURCE)
            params=toolchain.params_from_vars('texture',{'texture_top':1,'texture_mode':'BUMPS','texture_pattern':'GRID','texture_scale':10,'texture_zsize':10,'texture_amp':.35})
            self.assertEqual(1,params['top_surface'])
            preset=toolchain.preset_from_jobs([{'tool':'texture','params':params}],'test')
            ok,errors=toolchain.validate_preset(preset);self.assertTrue(ok,errors)
            dest=Path(d)/'result.gcode'
            toolchain_steps.system_step_runner('texture',params)({},str(source),str(dest))
            self.assertIn('R2-TEXTURE top start',dest.read_text())

    def test_perspective_renderer_uses_actual_nonplanar_output(self):
        from r2_path_preview import gcode_segments, render_png, PNG
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'part.gcode';src.write_text(SOURCE)
            out,info=tx.apply_texture(str(src),out_dir=d,mode='BUMPS',bump_pattern='GRID',top_surface=True)
            segments,warnings=gcode_segments(out)
            heights={round(point[2],3) for a,b in segments for point in (a,b) if 1.001<point[2]<=1.12}
            self.assertGreater(len(heights),2)
            self.assertTrue(render_png(segments,128,incomplete=bool(warnings)).startswith(PNG))
            self.assertEqual(2,info['top_moves'])
