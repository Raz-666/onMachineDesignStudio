"""Output-derived perspective previews and metadata are staged safely."""
import base64, re, tempfile, unittest
from pathlib import Path
from PIL import Image
from r2_preview_data import is_preview
from r2_preview_publish import prepare
from r2_path_preview import gcode_segments
from gcode_meta import finalize

class PreviewPublication(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.src=self.root/'stage.gcode'
        self.src.write_text('G90\nM83\nG1 X0 Y0 Z0.2\nG1 X10 E1\nG1 Y10 E1\nG1 Z2\nG1 X0 E1\n')
    def test_generated_thumbnail_is_perspective_and_meta_remains_idempotent(self):
        self.assertEqual('meta',finalize(str(self.src),force_generated=True))
        target=str(self.root/'final.gcode')
        pairs,notes=prepare([(str(self.src),target)],str(self.root))
        self.assertEqual([],notes);self.assertEqual(2,len(pairs));self.assertEqual(target+'.png.gcode',pairs[1][1])
        self.assertTrue(is_preview(pairs[1][0]))
        content=self.src.read_text();m=re.search(r'; thumbnail begin 128x128 (\d+)\n((?:; [A-Za-z0-9+/=]+\n)+); thumbnail end',content)
        self.assertIsNotNone(m);data=base64.b64decode(''.join(line[2:] for line in m[2].splitlines()))
        from io import BytesIO
        self.assertEqual((128,128),Image.open(BytesIO(data)).size)
        self.assertIn(b'R2-PREVIEW',data)
        self.assertEqual('same',finalize(str(self.src),force_generated=True))
    def test_partial_has_visible_marker_and_reports_warning(self):
        self.src.write_text('START_PRINT\nG90\nM83\nG1 X0 Y0 Z1\nG1 X10 E1\n')
        pairs,notes=prepare([(str(self.src),str(self.root/'out.gcode'))],str(self.root))
        self.assertEqual(2,len(pairs));self.assertIn('partial',[note[0] for note in notes])
        self.assertEqual((235,145,30),Image.open(pairs[-1][0]).convert('RGB').getpixel((0,0)))
    def test_obj_unsupported_geometry_is_visibly_partial_and_original_unchanged(self):
        raw = b'v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\ncurv 0 1 1 2 3\n'
        self.src.write_bytes(raw)
        target = str(self.root/'out.obj.gcode')
        pairs, notes = prepare([(str(self.src), target)], str(self.root))
        self.assertEqual(2, len(pairs))
        self.assertIn('partial', [n[0] for n in notes])
        self.assertIn('OBJ', ' '.join(n[2] for n in notes))
        self.assertEqual((235,145,30), Image.open(pairs[-1][0]).convert('RGB').getpixel((0,0)))
        self.assertEqual(raw, self.src.read_bytes())

    def test_obj_unsupported_vertex_form_omits_preview(self):
        raw = b'v 2 0 0 0.5\nv 1 0 0\nv 0 1 0\nf 1 2 3\n'
        self.src.write_bytes(raw)
        pairs, notes = prepare([(str(self.src), str(self.root/'out.obj.gcode'))], str(self.root))
        self.assertEqual(1, len(pairs))
        self.assertIn('omitted', [n[0] for n in notes])
        self.assertEqual(raw, self.src.read_bytes())

    def test_output_collision_is_never_adopted(self):
        other=self.root/'other';other.write_bytes(b'user content')
        first=str(self.root/'out.gcode');pairs,notes=prepare([(str(self.src),first),(str(other),first+'.png.gcode')],str(self.root))
        self.assertEqual(2,len(pairs));self.assertTrue(any(n[0]=='omitted' for n in notes));self.assertEqual(b'user content',other.read_bytes())
    def test_unmarked_png_gcode_filename_is_not_a_preview_filter(self):
        target=str(self.root/'foreign.png.gcode')
        pairs,notes=prepare([(str(self.src),target)],str(self.root))
        self.assertEqual(target+'.png.gcode',pairs[1][1])
        self.assertTrue(is_preview(pairs[1][0]))

    def test_sealed_sibling_replay_and_foreign_collision(self):
        from r2_preview_publish import ensure_sibling
        source_before=self.src.read_bytes();target=str(self.src)
        self.assertEqual([],ensure_sibling(target,target))
        sidecar=Path(target+'.png.gcode');self.assertTrue(is_preview(sidecar))
        saved=sidecar.read_bytes();self.assertEqual([],ensure_sibling(target,target))
        self.assertEqual(saved,sidecar.read_bytes());self.assertEqual(source_before,self.src.read_bytes())
        sidecar.unlink();sidecar.write_text('user upload')
        notes=ensure_sibling(target,target)
        self.assertTrue(any(n[0]=='omitted' for n in notes));self.assertEqual('user upload',sidecar.read_text())
        self.assertEqual(source_before,self.src.read_bytes())

    def test_zhop_never_invents_an_uncertain_layer(self):
        self.src.write_text('G90\nM83\nG1 X0 Y0 Z1\nG10\nG1 Z3\nG11\nG1 X10 E1\nG1 Z2\nG1 X20 E1\n')
        seg,w=gcode_segments(self.src);self.assertTrue(w)
        self.assertEqual(1,len(seg));self.assertEqual(2,seg[0][0][2])
    def test_matched_retract_can_recover_known_layer(self):
        self.src.write_text('G90\nM83\nG1 X0 Y0 Z1\nG10\nG1 Z2\nG1 Z1\nG11\nG1 X10 E1\n')
        seg,w=gcode_segments(self.src);self.assertEqual(1,len(seg));self.assertEqual((0,0,1),seg[0][0]);self.assertTrue(w)

class PreviewRevision(unittest.TestCase):
    def test_mutation_during_render_never_publishes_stale_sibling(self):
        import os
        from unittest.mock import patch
        import r2_preview_publish as preview
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'part.gcode';source.write_text('G90\nM83\nG1 X0 Y0 Z1\nG1 X10 E1\n')
            real=preview.prepare
            def edit_after_render(*args,**kwargs):
                result=real(*args,**kwargs)
                other=Path(d)/'replacement';other.write_text('G90\nM83\nG1 X0 Y0 Z1\nG1 X20 E1\n')
                os.replace(other,source)
                return result
            with patch.object(preview,'prepare',side_effect=edit_after_render):
                notes=preview.ensure_sibling(str(source),str(source))
            self.assertTrue(any('source changed' in n[2] for n in notes))
            self.assertFalse(Path(str(source)+'.png.gcode').exists())
            self.assertIn('X20',source.read_text())

    def test_changed_source_does_not_overwrite_existing_sibling(self):
        from unittest.mock import patch
        import r2_preview_publish as preview
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'part.gcode';source.write_text('G90\nM83\nG1 X0 Y0 Z1\nG1 X10 E1\n')
            side=Path(str(source)+'.png.gcode');side.write_bytes(b'user data')
            real=preview.prepare
            def modify(*args,**kwargs):
                result=real(*args,**kwargs)
                with source.open('a') as f:f.write('G1 X20 E1\n')
                return result
            with patch.object(preview,'prepare',side_effect=modify):
                notes=preview.ensure_sibling(str(source),str(source))
            self.assertTrue(any('source changed' in n[2] for n in notes))
            self.assertEqual(b'user data',side.read_bytes())

    def test_source_removed_after_render_omits_sidecar(self):
        from unittest.mock import patch
        import r2_preview_publish as preview
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'part.gcode';source.write_text('G90\nM83\nG1 X0 Y0 Z1\nG1 X10 E1\n')
            real=preview.prepare
            def delete(*args,**kwargs):
                result=real(*args,**kwargs);source.unlink();return result
            with patch.object(preview,'prepare',side_effect=delete):
                notes=preview.ensure_sibling(str(source),str(source))
            self.assertTrue(any('source changed' in n[2] for n in notes))
            self.assertFalse(Path(str(source)+'.png.gcode').exists())
