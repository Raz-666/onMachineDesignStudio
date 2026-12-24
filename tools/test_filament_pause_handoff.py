"""Offline template checks for the filament-change pause handoff; no hardware."""
import copy
import unittest
from test_calibration_and_pause_guards import load_macro, render_gcode

class FilamentPauseHandoff(unittest.TestCase):
    def setUp(self):
        self.begin = load_macro('macros/09_pause_filament.cfg', 'gcode_macro _CHANGE_FILAMENT_BEGIN')
        self.entry = load_macro('macros/09_pause_filament.cfg', 'gcode_macro CHANGE_FILAMENT')
        self.p = {'gcode_macro _STATE': {'mode':'filament', 'pause_park_ready':True, 'pause_reason':'filament change'},
                  'save_variables': {'variables':{}}, 'extruder': {'target':210}, 'configfile': {'settings': {'extruder': {'min_extrude_temp':170}}}, 'toolhead': {'homed_axes':'xyz'},
                  'pause_resume': {'is_paused':True}, 'virtual_sdcard': {'is_active':False, 'file_path':'job.gcode'},
                  'print_stats': {'state':'printing', 'filename':'job.gcode'}}
    def unload(self, p, params=None):
        return any(x.startswith('G1 E-') for x in render_gcode(self.begin,p,params))
    def test_print_handoff_is_fresh_and_requires_complete_park_and_native_pause(self):
        p=copy.deepcopy(self.p);p['gcode_macro _STATE']['mode']='printing'
        lines=render_gcode(self.entry,p)
        self.assertLess(lines.index('PAUSE REASON="filament change"'),lines.index('UPDATE_DELAYED_GCODE ID=_CHANGE_FILAMENT_AFTER_PAUSE DURATION=1'))
        self.assertTrue(self.unload(self.p, {'FROM_PAUSE':'1'}))
        for section,key,value in [('gcode_macro _STATE','pause_park_ready',False),('pause_resume','is_paused',False),('virtual_sdcard','is_active',True),('gcode_macro _STATE','pause_reason','other'),('toolhead','homed_axes','xy')]:
            p=copy.deepcopy(self.p);p[section][key]=value
            self.assertFalse(self.unload(p, {'FROM_PAUSE':'1'}), (section,key))
    def test_existing_pause_idle_and_flow_guards(self):
        p=copy.deepcopy(self.p);p['gcode_macro _STATE']['mode']='paused'
        self.assertTrue(self.unload(p))
        p['gcode_macro _FLOW_SD']={'active':True}
        self.assertFalse(self.unload(p))
        p=copy.deepcopy(self.p);p['gcode_macro _STATE']['mode']='idle';p['print_stats']['state']='standby';p['virtual_sdcard']['file_path']=''
        self.assertTrue(self.unload(p))
        p['virtual_sdcard']['file_path']='held.gcode'
        self.assertFalse(self.unload(p))
    def test_pause_marks_ready_only_after_park(self):
        lines=load_macro('macros/09_pause_filament.cfg','gcode_macro PAUSE')
        self.assertLess(lines.index('VARIABLE=pause_park_ready VALUE=False'),lines.index('_PARK_HEAD'))
        self.assertGreater(lines.index('VARIABLE=pause_park_ready VALUE=True'),lines.index('_PARK_HEAD'))

if __name__ == '__main__': unittest.main()
