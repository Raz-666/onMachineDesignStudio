#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Release .30 regressions: real UI protocol, range fields, audio routing/import.

Offline only: WebSocket, ALSA and printer status are test doubles. No hardware
or Moonraker connection, and no installed configuration is changed.
"""
from pathlib import Path
import ast
import os
import subprocess
import tempfile
import unittest
import wave

from test_calibration_and_pause_guards import load_macro, render_gcode

ROOT = Path(__file__).resolve().parents[1]


class ReleaseRegressions(unittest.TestCase):
    def test_websocket_protocol_and_http_fallback(self):
        html = (ROOT / 'web/index.html').read_text()
        script = html.split('<script>', 1)[1].split('</script>', 1)[0]
        syntax = subprocess.run(['node', '--check'], input=script, text=True, capture_output=True)
        self.assertEqual(0, syntax.returncode, syntax.stderr)
        ws = script[script.index('let WS=null,'):script.index('async function pollAll()')]
        js = r'''
const assert=require('node:assert/strict');
let LIVE=true, P=null, LASTMSG='', polls=0, applies=0;
const location={protocol:'https:',host:'printer.example'};
const EMBEDDED_MENU_JSON={live_objects:['gcode_macro _STATE','extruder','save_variables']};
const badge={};const $=()=>badge;
const mkPrinter=x=>JSON.parse(JSON.stringify(x));
const applyLive=()=>applies++; const notifIngest=x=>{LASTMSG=x;};
const pollAll=()=>polls++;
let timers=[], next=1;
const setTimeout=(fn,ms)=>{const id=next++;timers.push({id,fn,ms});return id;};
const clearTimeout=id=>{timers=timers.filter(t=>t.id!==id);};
class WebSocket{
 constructor(url){this.url=url;this.readyState=0;WebSocket.last=this;}
 send(text){this.request=JSON.parse(text);}
 close(){this.readyState=3;if(this.onclose)this.onclose();}
}
''' + ws + r'''
wsConnect(); const first=WebSocket.last;
assert.equal(first.url,'wss://printer.example/websocket');
first.readyState=1;first.onopen();
assert.equal(WS_OK,false);assert.equal(first.request.jsonrpc,'2.0');
assert.equal(first.request.id,1);
assert.deepEqual(Object.keys(first.request.params.objects),EMBEDDED_MENU_JSON.live_objects);
first.onmessage({data:'invalid JSON'});assert.equal(WS_OK,false);
const msg=x=>first.onmessage({data:JSON.stringify(x)});
msg({id:1,result:{status:{'gcode_macro _STATE':{mode:'printing',layer:2},
 extruder:{temperature:200,target:210},save_variables:{variables:{material:'PLA',sound_on:true}}}}});
assert.equal(WS_OK,true);assert.equal(timers.filter(t=>t.ms===3000).length,0);
msg({method:'notify_status_update',params:[{extruder:{temperature:201},
 save_variables:{variables:{sound_on:false}},display_status:{message:'Ready'}},123]});
assert.equal(P.extruder.temperature,201);assert.equal(P.extruder.target,210);
assert.equal(P['gcode_macro _STATE'].layer,2);
assert.equal(P.save_variables.variables.material,'PLA');
assert.equal(P.save_variables.variables.sound_on,false);assert.equal(LASTMSG,'Ready');
assert.equal(applies,2);
first.close();assert.equal(WS_OK,false);assert.equal(polls,1);
wsConnect(); const second=WebSocket.last;
second.readyState=1;second.onopen();
const timeout=timers.find(t=>t.ms===3000);assert.ok(timeout);timeout.fn();
assert.equal(WS,null);assert.equal(WS_OK,false);assert.equal(polls,2);
// A stale callback cannot poison the next connection's snapshot.
wsConnect(); first.onmessage({data:JSON.stringify({id:1,result:{status:{extruder:{target:0}}}})});
assert.equal(WS_OK,false);
const third=WebSocket.last;third.onmessage({data:JSON.stringify({id:1,error:{code:-32601}})});
assert.equal(WS,null);assert.equal(polls,3);
console.log('WebSocket protocol, initial status, nested deltas, timeout, errors and stale callbacks PASS');
'''
        result = subprocess.run(['node', '-'], input=js, text=True, capture_output=True)
        self.assertEqual(0, result.returncode, result.stderr)

    def test_range_fields_render_as_numeric_and_clamp(self):
        for total in (0, 2, 4, 200):
            printer = {'save_variables': {'variables': {'range_start': 350, 'range_end': 999}},
                       'gcode_macro _STATE': {'total_layers': total}}
            for field in ('from', 'to'):
                cfg = (ROOT / 'menus/lcd_menues.cfg').read_text()
                section = cfg.split('[menu __main __preprint __mods __rng __' + field + ']', 1)[1].split('\n[', 1)[0]
                expression = next(ln.split(':', 1)[1].strip() for ln in section.splitlines() if ln.startswith('input:'))
                from jinja2 import Environment
                rendered = Environment(variable_start_string='{', variable_end_string='}').from_string(expression).render(printer=printer)
                value = int(rendered)  # stray `} if ...` must never reach the LCD parser
                if total > 3:
                    self.assertLessEqual(value, total - (field == 'from'))

    def test_audio_import_does_not_undo_lcd_choice(self):
        body = load_macro('macros/01_state.cfg', 'gcode_macro _INIT_DEFAULTS')
        sv = {'audio_source': 'beep', 'audio_profile_source': 'hdmi'}
        printer = {'save_variables': {'variables': sv}, 'gcode_macro _R2_CONFIG': {'audio_source': 'hdmi'},
                   'gcode_macro _STATE': {}}
        lines = render_gcode(body, printer)
        self.assertFalse(any(ln.startswith('SAVE_VARIABLE VARIABLE=audio_source ') for ln in lines))
        printer['gcode_macro _R2_CONFIG']['audio_source'] = 'klinke'
        lines = render_gcode(body, printer)
        self.assertIn('SAVE_VARIABLE VARIABLE=audio_source VALUE=\'"klinke"\'', lines)
        # A saved string must survive Klipper's literal_eval, not be a bare name.
        saved = next(ln.split('VALUE=', 1)[1] for ln in lines if ln.startswith('SAVE_VARIABLE VARIABLE=audio_source '))
        import shlex
        self.assertEqual('klinke', ast.literal_eval(shlex.split(saved)[0]))

    def test_audio_wave_and_explicit_device(self):
        import shutil
        with tempfile.TemporaryDirectory(prefix='audio-regression-') as tmp:
            tmp = Path(tmp)
            script = tmp / 'r2_audio_play.sh'
            shutil.copy(ROOT / 'tools/r2_audio_play.sh', script)
            shutil.copy(ROOT / 'tools/r2_audio_synth.py', tmp / 'r2_audio_synth.py')
            player = tmp / 'aplay'
            player.write_text('#!/bin/sh\nif [ "$1" = "-L" ]; then printf "sysdefault:CARD=Headphones\\nhdmi:CARD=vc4hdmi0\\n"; else printf "%s\\n" "$@" > "$AUDIO_ARGS"; for arg do last="$arg"; done; cp "$last" "$AUDIO_WAV"; fi\n')
            player.chmod(0o755)
            env = dict(os.environ, PATH=str(tmp) + ':' + os.environ['PATH'], AUDIO_ARGS=str(tmp / 'args'), AUDIO_WAV=str(tmp / 'captured.wav'))
            for source, device in [('klinke', 'sysdefault:CARD=Headphones'), ('hdmi', 'hdmi:CARD=vc4hdmi0')]:
                result = subprocess.run(['bash', str(script), source + ' 1000 20 0 10 500 20'], env=env, capture_output=True, text=True)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertIn(device, (tmp / 'args').read_text())
                with wave.open(str(tmp / 'captured.wav')) as audio:
                    self.assertEqual((1, 2, 22050), (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()))
                    frames = audio.readframes(audio.getnframes())
                    self.assertTrue(all(x == 0 for x in frames[882:1322]))
                    self.assertGreater(len(set(frames[:441])), 2)
            bad = subprocess.run(['bash', str(script), 'hdmi 1000;touch 20'], env=env, capture_output=True)
            self.assertNotEqual(0, bad.returncode)

    def test_audio_wizard_eof_and_check_mode_do_not_write(self):
        with tempfile.TemporaryDirectory(prefix='audio-wizard-') as tmp:
            command = 'source tools/r2_setup_lib.sh; r2_lib_init "$1" "$PWD" test "$2" ""; r2_audio_wizard'
            for mode in ('0', '1'):
                result = subprocess.run(['bash', '-c', command, 'test', tmp, mode], input='', text=True, capture_output=True, cwd=ROOT)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertEqual([], list(Path(tmp).iterdir()))


if __name__ == '__main__':
    unittest.main(verbosity=2)
