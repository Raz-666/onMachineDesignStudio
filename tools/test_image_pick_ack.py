#!/usr/bin/env python3
"""Browser pick acknowledgement using the real Klipper template/parser harness."""
from pathlib import Path
import tempfile
import unittest

import r2_postproc as pp
import r2_queue_intake as intake
from test_release43_flow_sd import Rig


class ImagePickAck(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.rig = Rig(self.temp.name)
        self.rig.register('_SOUND_LIB', lambda c: None, extended=True)
        self.rig.register('NOTIFY', lambda c: None, extended=True)
        self.requests = []
        self.rig.register('_GEN_QUEUE_INTAKE', lambda c: self.requests.append(dict(c.get_command_parameters())), extended=True)
        self.rig.p['gcode_macro _STATE']['mode'] = 'idle'
        self.sv = self.rig.p['save_variables']['variables']
        self.sv.update(texture_mode='BUMPS', texture_pattern='MAP', texture_map='', preview_file='vase.gcode')
        self.sdm = self.rig.p['gcode_macro _SDM']
        (self.root/'folder').mkdir()
        (self.root/'folder/photo one.png').write_bytes(b'image one')
        (self.root/'other.jpg').write_bytes(b'image two')

    def choose(self, path, name):
        self.sdm['sd_path'] = path
        self.sdm['sd_view'] = ['F:'+name]
        self.rig.cmd('SDNAV_GO INDEX=0')
        return self.sv.get('img_pick_request', '')

    def try_map(self):
        self.requests.clear()
        self.rig.cmd('TEXTURE_APPLY FILE=vase.gcode MODE=BUMPS PATTERN=MAP')
        return self.requests[-1]['MAP'] if self.requests else None

    def test_nested_collision_uses_confirmed_actual_name(self):
        (self.root/'photo one.png').write_bytes(b'protected')
        request=self.choose('folder','photo one.png')
        self.assertEqual('1|folder/photo one.png',request)
        self.assertIsNone(self.try_map())
        self.assertEqual('',intake._confirmed_browser_image(self.sv))
        cmd=pp._image_pick_request_command(str(self.root),request)
        self.assertEqual(b'protected',(self.root/'photo one.png').read_bytes())
        self.assertEqual(b'image one',(self.root/'photo one_1.png').read_bytes())
        self.rig.cmd(cmd)
        import hashlib
        self.assertEqual('1|'+':'.join(map(str,pp._image_revision(self.root/'photo one_1.png')))+'|'+hashlib.sha256(b'image one').hexdigest()+'|photo one_1.png',self.sv['img_pick_result'])
        self.assertEqual('photo one_1.png',self.try_map())
        self.assertEqual('photo one_1.png',intake._confirmed_browser_image(self.sv))

    def test_new_selection_invalidates_old_and_late_completion_is_ignored(self):
        first=self.choose('folder','photo one.png')
        old_command=pp._image_pick_request_command(str(self.root),first)
        second=self.choose('','other.jpg')
        self.assertEqual('2|other.jpg',second)
        self.rig.cmd(old_command)
        self.assertNotIn('img_pick_result',self.sv)
        self.assertIsNone(self.try_map())
        self.rig.cmd(pp._image_pick_request_command(str(self.root),second))
        self.assertEqual('other.jpg',self.try_map())
        self.rig.cmd(old_command)
        import hashlib
        self.assertEqual('2|'+':'.join(map(str,pp._image_revision(self.root/'other.jpg')))+'|'+hashlib.sha256(b'image two').hexdigest()+'|other.jpg',self.sv['img_pick_result'])
        self.assertEqual('other.jpg',self.try_map())

    def test_failed_copy_and_restart_do_not_restore_stale_selection(self):
        first=self.choose('','other.jpg')
        self.rig.cmd(pp._image_pick_request_command(str(self.root),first))
        self.assertEqual('other.jpg',self.try_map())
        request=self.choose('folder','missing.png')
        command=pp._image_pick_request_command(str(self.root),request)
        self.assertIn('STATUS=ERROR',command)
        self.rig.cmd(command)
        self.assertIsNone(self.try_map())
        self.assertEqual('',intake._confirmed_browser_image(self.sv))
        # On restart the watcher primes this exact request, it does not replay it.
        self.assertEqual(request,pp._prime_nonces(dict(self.sv))['img_pick_request'])
        self.assertIsNone(self.try_map())
        retry=self.choose('','other.jpg')
        self.rig.cmd(pp._image_pick_request_command(str(self.root),retry))
        self.assertEqual('other.jpg',self.try_map())

    def test_legacy_unacknowledged_pick_is_not_fallback_explicit_map_is_unchanged(self):
        self.sv['img_pick_file']='legacy.png'
        self.assertIsNone(self.try_map())
        self.assertEqual('',intake._confirmed_browser_image(self.sv))
        self.sv['texture_map']='manual.png'
        self.assertEqual('manual.png',self.try_map())
        self.requests.clear()
        self.rig.cmd('TEXTURE_APPLY FILE=vase.gcode MODE=BUMPS PATTERN=MAP MAP=explicit.png')
        self.assertEqual('explicit.png',self.requests[-1]['MAP'])

    def test_visible_texture_menu_cycles_root_images_and_clears_explicit(self):
        from test_release43_flow_sd import ENV
        import configparser
        cfg = configparser.RawConfigParser(interpolation=None, strict=False)
        cfg.read(Path(__file__).resolve().parents[1]/'menus/lcd_menues.cfg')
        body = cfg.get('menu __main __preprint __mods __tex __map', 'gcode')
        self.sdm['litho_files'] = ['other.jpg', 'photo one.png']
        self.sv['texture_map'] = 'explicit.png'
        self.rig.g.run_script_from_command(ENV.from_string(body).render(printer=self.rig.p))
        self.assertEqual('',self.sv['texture_map'])
        self.rig.g.run_script_from_command(ENV.from_string(body).render(printer=self.rig.p))
        first=self.sv['img_pick_request']
        self.assertEqual('1|other.jpg',first)
        self.rig.g.run_script_from_command(ENV.from_string(body).render(printer=self.rig.p))
        self.assertEqual('2|photo one.png',self.sv['img_pick_request'])
        self.rig.cmd(pp._image_pick_request_command(str(self.root),first))
        self.assertIsNone(self.try_map())
        (self.root/'photo one.png').write_bytes(b'root image')
        self.rig.cmd(pp._image_pick_request_command(str(self.root),self.sv['img_pick_request']))
        self.assertEqual('photo one.png',self.try_map())

    def test_destination_swap_before_revision_binding_is_not_confirmed(self):
        import os
        from unittest.mock import patch
        request=self.choose('folder','photo one.png')
        real_link=os.link
        def swap(source,target,**kwargs):
            real_link(source,target,**kwargs)
            dest=self.root/target
            dest.unlink()
            dest.write_bytes(b'other owner')
        with patch.object(pp.os,'link',side_effect=swap):
            command=pp._image_pick_request_command(str(self.root),request)
        self.assertIn('STATUS=ERROR',command)
        self.rig.cmd(command)
        self.assertIsNone(self.try_map())
        self.assertEqual(b'other owner',(self.root/'photo one.png').read_bytes())
        self.assertEqual([],list(self.root.glob('.r2-img-*.tmp')))

    def test_texture_menu_web_matches_lcd_for_clear_and_cycle(self):
        import configparser, json, subprocess
        from test_release43_flow_sd import ENV
        root=Path(__file__).resolve().parents[1]
        cfg=configparser.RawConfigParser(interpolation=None,strict=False)
        cfg.read(root/'menus/lcd_menues.cfg')
        body=cfg.get('menu __main __preprint __mods __tex __map','gcode')
        cases=[]
        for selected in ('', 'explicit.png'):
            p={'save_variables':{'variables':{'texture_map':selected}}}
            expected=[line.strip() for line in ENV.from_string(body).render(printer=p).splitlines() if line.strip()]
            cases.append({'printer':p,'expected':expected,'lines':body.splitlines()})
        html=(root/'web/index.html').read_text()
        a,b='// ==== R201 live evaluator','// ==== end R201 live evaluator ===='
        js=html[html.index(a):html.index(b)+len(b)]
        js+='\nconst cases='+json.dumps(cases)+';\n'+"""
for(const c of cases){
 const out=renderGcode(c.lines,c.printer,42);
 const got=out===null?null:out.map(x=>x.trim()).filter(Boolean);
 if(JSON.stringify(got)!==JSON.stringify(c.expected))throw Error(JSON.stringify({c,got}));
}
"""
        result=subprocess.run(['node','-'],input=js,text=True,capture_output=True)
        self.assertEqual(0,result.returncode,result.stderr)

    def test_actual_watcher_block_dispatches_only_new_requests(self):
        import ast
        source = Path(pp.__file__).read_text()
        watch = next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='watch')
        blocks = [n for n in ast.walk(watch) if isinstance(n,ast.Try) and n.body and
                  isinstance(n.body[0],ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_pick_request' for t in n.body[0].targets)]
        self.assertEqual(1,len(blocks))
        code=compile(ast.fix_missing_locations(ast.Module(body=blocks,type_ignores=[])),'<watcher>', 'exec')
        calls=[]
        env={'rv':{'img_pick_request':'1|other.jpg'},'last_img_pick_request':None,
             'directory':str(self.root),'_image_pick_request_command':pp._image_pick_request_command,
             '_moonraker_gcode':lambda cmd,**kwargs: calls.append(cmd) or True}
        exec(code,env);exec(code,env)
        self.assertEqual(1,len(calls))
        self.assertIn('SEQ=1 STATUS=OK',calls[0])
        # During busy filtering the request is absent: neither process nor consume it.
        env['rv']={};exec(code,env)
        self.assertEqual('1|other.jpg',env['last_img_pick_request'])
        env['rv']={'img_pick_request':'2|other.jpg'};exec(code,env)
        self.assertEqual(2,len(calls))

    def test_bad_names_and_malformed_state_fail_closed(self):
        for bad in ('x;M112.png','x#tag.jpg','x".png',"x'quote.png",'x\nfoo.png'):
            with self.subTest(name=bad):
                self.sdm['sd_path']='';self.sdm['sd_view']=['F:'+bad]
                self.rig.cmd('SDNAV_GO INDEX=0')
                self.assertNotIn('img_pick_request',self.sv)
        self.sv.update(img_pick_request='garbage',img_pick_result='1|other.jpg')
        self.assertIsNone(self.try_map())
        self.choose('','other.jpg')
        self.assertEqual('garbage',self.sv['img_pick_request'])
        for value in ('0|foo.png','-1|foo.png','1|','1\n|foo.png'):
            with self.subTest(request=value), self.assertRaises(ValueError):
                pp._image_pick_request_command(str(self.root),value)
        for result in tuple('1|1:2:3:4:5|'+'a'*64+'|'+name for name in ('../file.png','evil;M112.png','link/other.jpg','foo.txt','foo\tbar.png')) + ('1|broken|other.jpg', '1|1:2:3:4:5|not-a-hash|other.jpg'):
            with self.subTest(result=result):
                self.sv.update(img_pick_request='1|other.jpg',img_pick_result=result,texture_map='')
                self.assertIsNone(self.try_map())
                self.assertEqual('',intake._confirmed_browser_image(self.sv))


if __name__ == '__main__':
    unittest.main(verbosity=2)
