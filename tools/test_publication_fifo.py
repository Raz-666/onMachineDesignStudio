"""Special files must fail closed without blocking generator recovery."""
import os
import subprocess
import sys
import textwrap
import unittest


@unittest.skipUnless(hasattr(os, 'mkfifo'), 'requires FIFO support')
class PublicationFIFO(unittest.TestCase):
    def run_case(self, code):
        program = '''
import os, tempfile, json, hashlib
from pathlib import Path
import r2_durable_output as output
import r2_durable_tree as tree
import r2_strict_plate_recovery as strict
import r2_queue_intake as intake
with tempfile.TemporaryDirectory() as directory:
    root=Path(directory)
    jid='a'*32
''' + textwrap.indent(textwrap.dedent(code), '    ')
        result = subprocess.run([sys.executable, '-c', program], capture_output=True,
                                text=True, timeout=8, env=os.environ.copy())
        self.assertEqual(0, result.returncode, result.stderr)

    def test_fifo_staged_output_is_rejected_before_publication(self):
        self.run_case('''
source=root/'source'; os.mkfifo(source)
target=root/'A-Shape.gcode'
try: output.publish(directory,jid,[(str(source),str(target))])
except ValueError: pass
else: raise AssertionError('FIFO accepted')
assert not target.exists()
assert output.recover(directory,jid) is None
''')

    def test_fifo_receipt_is_rejected_without_waiting(self):
        self.run_case('''
source=root/'source'; source.write_text('complete')
class Stop(BaseException): pass
from unittest.mock import patch
with patch.object(output.os, 'link', side_effect=Stop()):
    try: output.publish(directory,jid,[(str(source),str(root/'A-Shape.gcode'))])
    except Stop: pass
receipt=root/'.r2-output-jobs'/jid/'receipt.json'
receipt.unlink(); os.mkfifo(receipt)
try: output.recover(directory,jid)
except ValueError: pass
else: raise AssertionError('FIFO receipt accepted')
assert not (root/'A-Shape.gcode').exists()
''')

    def test_fifo_queue_snapshot_and_frame_list_are_rejected(self):
        for which in ('snapshot', 'frame'):
            with self.subTest(which=which):
                self.run_case('''
path=root/('snapshot' if %r == 'snapshot' else '.r2-frame-jobs.json')
os.mkfifo(path)
try:
    if %r == 'snapshot': intake._stable_snapshot_digest(str(path))
    else: intake.load_frame_list(directory)
except ValueError: pass
else: raise AssertionError('FIFO accepted')
assert path.exists()
''' % (which, which))

    def test_queue_source_replaced_by_fifo_during_acceptance_is_rejected(self):
        self.run_case('''
from unittest.mock import patch
source=root/'source.gcode'; source.write_text('G90\\n')
revision=intake._revision
swapped=[]
def replace(*args,**kwargs):
    result=revision(*args,**kwargs)
    if not swapped:
        swapped.append(True); source.unlink(); os.mkfifo(source)
    return result
with patch.object(intake,'_revision',side_effect=replace):
    try: intake._copy_snapshot(directory,'source.gcode',jid,'source')
    except ValueError: pass
    else: raise AssertionError('changed FIFO accepted')
assert source.exists()
''')

    def test_fifo_tree_file_and_asset_are_rejected(self):
        for asset in (False, True):
            with self.subTest(asset=asset):
                self.run_case('''
work=Path(tree.prepare(directory,jid,'blocks'))
regular=work/'result.json'; regular.write_text('{}')
fifo=work/'unsafe'; os.mkfifo(fifo)
outputs=[str(regular)] if %r else [str(fifo)]
try: tree.commit(directory,jid,'blocks',outputs)
except ValueError: pass
else: raise AssertionError('FIFO accepted')
assert not (root/'Blocks'/('Auftrag-'+jid)).exists()
''' % asset)

    def test_fifo_strict_manifest_and_plate_are_rejected(self):
        for which in ('manifest', 'plate'):
            with self.subTest(which=which):
                self.run_case('''
plan='Teileplan-'+jid
folder=root/'Bricks'/plan/'Platte-00001'/'Bricks'/'OriginalGcode-V1'
folder.mkdir(parents=True)
plate=folder/'V1_Bricks_C4_P1.gcode'; plate.write_text('G90\\n')
manifest=folder/'manifest.json'
manifest.write_text(json.dumps({'plates':[{'file':plate.name,'gcode_sha256':hashlib.sha256(plate.read_bytes()).hexdigest()}]}))
unsafe=manifest if %r == 'manifest' else plate
unsafe.unlink(); os.mkfifo(unsafe)
try: strict.recover(directory,{'plan':plan,'number':1,'job_id':jid})
except ValueError: pass
else: raise AssertionError('FIFO accepted')
assert unsafe.exists()
''' % which)


if __name__ == '__main__':
    unittest.main()
