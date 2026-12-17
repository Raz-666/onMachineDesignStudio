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
