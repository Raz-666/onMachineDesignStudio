"""Output identity across operation chains, branch jobs and queue snapshots."""
import unittest
import toolchain
from r2_output_names import b_suffix, insert_marker, scale_marker, twist_marker

class ChainNames(unittest.TestCase):
    def test_applied_markers_newest_first_and_repeated(self):
        jobs=[{'tool':'scale','params':{'x':100,'y':100,'mid_x':165,'mid_y':165,'top_x':85,'top_y':85}},
              {'tool':'texture','params':{'pattern':'RIDGES','scale_mm':10,'zsize_mm':10,'depth_mm':.35,'preset_tag':'Wellblech'}},
              {'tool':'texture','params':{'pattern':'SEAM_ZIP','scale_mm':10,'zsize_mm':10,'depth_mm':.35,'preset_tag':'NahtZipp'}},
              {'tool':'twist','params':{'deg':-45}}]
        stem=toolchain.output_stem('alter_Name.gcode',jobs)
        self.assertEqual('alter-Name-Tm45-TexNahtZipp-TexWellblech-S100165085',stem)
        self.assertEqual('alter-Name-Tm45B-TexNahtZipp-TexWellblech-S100165085.gcode',b_suffix(stem+'.gcode'))
        self.assertEqual('alter-Name-Mx-Tm45B-TexNahtZipp-TexWellblech-S100165085',insert_marker(b_suffix(stem+'.gcode'),'Mx'))
    def test_split_step_progress_retains_prior_history_and_plate_selection(self):
        first=[{'tool':'range','params':{'start':2,'end':8}},{'tool':'mold','params':{}}]
        stem=toolchain.output_stem('vase-T15.gcode',first,selected_first=None)
        self.assertEqual('vase-Mold-R2to8-T15',stem)
        stem=toolchain.output_stem('vase-R2to8-T15',[first[1]],selected_first=2)
        self.assertEqual('vase-Mold3-R2to8-T15',stem)
        self.assertEqual('vase-CutU-Mold3-R2to8-T15',toolchain.output_stem(stem,[{'tool':'cake','params':{'part':'UPPER'}}]))
    def test_scale_y_only_middle_and_signed_twist(self):
        self.assertEqual('S100100165',scale_marker(1,1,mid_y=1.65))
        self.assertEqual('S100150200200',scale_marker(1,1,2,2,mid_y=2,mid_pos=50))
        self.assertEqual('Tm45',twist_marker(-45));self.assertEqual('T45',twist_marker(45))
        self.assertEqual('T0p1',twist_marker(.1));self.assertEqual('Tm0p25',twist_marker(-.25))
        self.assertEqual('vase-Mx-Tm0p25B',insert_marker(b_suffix('vase-Tm0p25.gcode'),'Mx'))
    def test_preset_tag_roundtrip_is_bounded_and_safe(self):
        p=toolchain.params_from_vars('texture',{'texture_pattern':'RIDGES','texture_scale':10,'texture_zsize':10,'texture_amp':.35,'texture_preset_name':'Naht-Rinde sanft'})
        self.assertEqual('NahtRindeSanft',p['preset_tag'])
        jobs=[{'tool':'texture','params':p}]
        parsed,err=toolchain.chain_from_string(toolchain.chain_to_string(jobs))
        self.assertIsNone(err);self.assertEqual(jobs,parsed);self.assertTrue(toolchain.validate_chain(parsed)[0])
        self.assertEqual('',toolchain.params_to_vars('texture',{'pattern':'MAP'})['texture_preset_name'])
        p['preset_tag']='bad,tag'
        self.assertFalse(toolchain.validate_chain(jobs)[0])

    def test_long_repeated_history_stays_usable_and_collision_safe(self):
        steps=[{'tool':'texture','params':{'pattern':'GRID','scale_mm':10,'zsize_mm':10,'depth_mm':.3,'preset_tag':'KorbgeflechtStark'}}]*25
        name=toolchain.output_stem('Part.gcode',steps)
        self.assertLessEqual(len((name+'.gcode').encode()),240)
        self.assertIn('-Hist',name)
        next_name=toolchain.output_stem(name,[{'tool':'twist','params':{'deg':-10}}])
        self.assertIn('-Tm10-',next_name);self.assertIn('Hist',next_name)
        self.assertIn('-Tm10B-',b_suffix(next_name+'.gcode'))
