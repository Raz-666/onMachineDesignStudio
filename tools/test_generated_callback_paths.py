"""Actual watcher callbacks return their real subfolder artifacts, including sets."""
import ast
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
import r2_postproc as pp
from r2_job_service import validate_job_output
from test_queue_lifecycle_block import FUNCTIONS, QueueLifecycle, StopWorker


class CallbackPaths(unittest.TestCase):
    def test_actual_colorpic_callback_is_announced_only_after_queue_validation(self):
        for valid in (True,False):
            with self.subTest(valid=valid), tempfile.TemporaryDirectory() as d:
                root=Path(d); outdir=root/'ColorPic';outdir.mkdir()
                output=outdir/'one.gcode';output.write_text('G90\nG1 X1\n' if valid else '')
                state,reg,messages,env=QueueLifecycle().make_queue(d)
                info=dict(file=output.name,width=30,height=30,bands=2,band_mm=1,
                          thickness=2,layers=10,colors=['black','white'])
                node=deepcopy(FUNCTIONS['_colorpic_job120'])
                node.args.defaults=[ast.Constant(None) for _ in node.args.defaults]
                env['make_colorpic']=lambda *a,**kw:(str(output),info)
                exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),
                             '<real ColorPic callback>', 'exec'),env)
                env['_spawn_job']('ColorPic','key',lambda:env['_colorpic_job120'](
                    'image.png',{'out_dir':str(outdir)},'image.png',{'gen_out':1}))
                jid=state['job_ids']['key']
                with self.assertRaises(StopWorker): env['_job_worker']()
                self.assertEqual('succeeded' if valid else 'failed',reg.get(jid)['state'])
                self.assertEqual(valid,any('_SELECT_FILE' in msg for msg in messages))
                self.assertEqual(valid,any('ColorPic ready' in msg for msg in messages))

    def test_callback_artifacts_and_selection_point_to_generated_folder(self):
        common_mold=dict(files=['one.gcode','two.gcode'],split='XY',z_p=1,
                         layers_bot=2,layers_top=2,vents=[],blank={'shape':'round'})
        cases=[
            ('_litho_job89','make_lithophane','Litho',dict(file='one.gcode',handle_file='two.gcode',kind='stamp-flat',width=30,height=30,layers=2,thickness=1,levels=0),2),
            ('_colorpic_job120','make_colorpic','ColorPic',dict(file='one.gcode',width=30,height=30,bands=2,band_mm=1,thickness=2,layers=10,colors=['black','white']),1),
            ('_mold_job270','make_mold','Molds',dict(common_mold),2),
            ('_mold_blank_job273','make_mold_blank','Molds',dict(common_mold),2),
            ('_bricks_job121','make_bricks','Bricks',dict(file='one.gcode',plate_files=['one.gcode','two.gcode'],count=1,layers=2,thickness=1),2),
            ('_kit_job125','make_brick_kit','Kit',dict(file='one.gcode',plates=['one.gcode','two.gcode'],parts=2,parts_per_plate=[1,1],bands=2,band_mm=1,colors=2,layers=4),2),
            ('_fig_job126','make_figures','Figures',dict(file='one.gcode',plate_files=['one.gcode','two.gcode'],count=1,mode='SINGLE',scale=100,layers=2,height_mm=20,parts=1),2),
        ]
        for callback,producer,folder,info,count in cases:
            with self.subTest(callback=callback), tempfile.TemporaryDirectory() as d:
                root=Path(d);outdir=root/folder;outdir.mkdir()
                for name in ('one.gcode','two.gcode'):
                    (outdir/name).write_text('G90\nG1 X1\n')
                node=deepcopy(FUNCTIONS[callback])
                node.args.defaults=[ast.Constant(None) for _ in node.args.defaults]
                messages=[]
                env=dict(vars(pp),directory=d,rv={'gen_out':1},
                         _moonraker_gcode=lambda text,*a,**kw:messages.append(text),
                         _job_report=lambda text,*a,**kw:messages.append(text) or True)
                env[producer]=lambda *a,**kw:(str(outdir/'one.gcode'),info)
                exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),
                             '<actual callback>','exec'),env)
                args={arg.arg:({'out_dir':str(outdir),'pin_d':4} if arg.arg=='params'
                                else {'gen_out':1} if arg.arg=='rvq' else 'source')
                      for arg in node.args.args}
                outputs=env[callback](**args)
                self.assertEqual(count,len(outputs))
                self.assertTrue(all(Path(p).parent==outdir for p in outputs),outputs)
                self.assertTrue(all(validate_job_output(p,root_dir=d)['ok'] for p in outputs))
                self.assertIn(folder+'/one.gcode',''.join(messages))

if __name__=='__main__': unittest.main()
