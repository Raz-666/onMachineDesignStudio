import ast,json,unittest
from unittest.mock import patch
from r2_catalog import CatalogError
from r2_practical import source_mesh
import r2_postproc as postproc
from test_release49_bricks_gcode import prism,source
from shapely.geometry import box

class CatalogImprovements(unittest.TestCase):
    def test_lcd_missing_is_safe_and_has_page_data(self):
        script=postproc._catalog_missing_script([{'part':'3001";M112','color':'4','quantity':2}])
        value=script.splitlines()[0].split("VALUE=",1)[1]
        self.assertEqual(['2x 3001M112 C4'],json.loads(ast.literal_eval(value)))
        self.assertEqual(3,len(script.splitlines()))
    def test_same_id_works_without_catalogue_key(self):
        http=source(prism(box(0,0,8,8)))
        with patch.object(http,'json',side_effect=CatalogError('Rebrickable key missing - setup')):
            mesh,provenance=source_mesh(http,{'id':'fixture','data':{'part_num':'fixture'}},lambda:None)
        self.assertTrue(mesh);self.assertEqual('ldraw-same-id-unverified-mapping',provenance['kind'])

    def test_practical_support_follows_selected_mode(self):
        from r2_practical import cura_settings
        from test_catalog_preparation_queue import SETTINGS
        for mode in ('OFF','BED','MODEL'):
            cfg=cura_settings(dict(SETTINGS,support_mode=mode))
            self.assertEqual(mode!='OFF',cfg['support_enable'])
            self.assertEqual('everywhere' if mode=='MODEL' else 'buildplate',cfg['support_type'])

    def test_strict_same_id_replay_records_unverified_mapping(self):
        import tempfile
        from pathlib import Path
        from r2_frozen_catalog import capture_part,Replay
        from r2_bricks_gcode import build
        from test_release49_bricks_gcode import basket,settings
        http=source(prism(box(0,0,8,8)))
        with patch.object(http,'json',side_effect=CatalogError('Rebrickable key missing')):
            frozen=Replay(capture_part(http,basket()[0],settings()))
        with tempfile.TemporaryDirectory() as d:
            files=build(frozen,basket(),d,**settings())
            proof=json.loads(Path(files[-1]).read_text())['parts'][0]['geometry']
            self.assertFalse(proof['mapping_verified'])
