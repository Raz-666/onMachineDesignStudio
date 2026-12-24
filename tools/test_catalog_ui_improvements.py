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

class BricksHelpContract(unittest.TestCase):
    def test_catalog_help_matches_partial_and_generic_paths(self):
        from pathlib import Path
        text=(Path(__file__).resolve().parents[1]/'menus/lcd_menues.cfg').read_text()
        help_text=text.split('[menu __main __gen __bricks __online __help]',1)[1].split('[menu ',1)[0]
        self.assertIn('Verfuegbare Teile werden vorbereitet',help_text)
        self.assertIn('fehlende und Fehler im Bericht',help_text)
        self.assertIn('gekennzeichnete Alternativen',help_text)
        self.assertIn('Generic-Katalog und Figuren sind separat',help_text)
        self.assertNotIn('keine Teilausgabe',help_text)
        self.assertNotIn('Ersatzformen bleiben inaktiv',help_text)

class RCColorVisibility(unittest.TestCase):
    def test_empty_source_is_honest_and_real_color_detail_is_reachable(self):
        import tempfile
        from pathlib import Path
        from r2_catalog import Store
        from r2_catalog_service import push_ui, run_action
        with tempfile.TemporaryDirectory() as d:
            store=Store(Path(d)/'catalog');sent=[]
            try:
                empty=push_ui(store,'rc','colors',0,'',sent.append)
                self.assertEqual(empty['total'],0)
                self.assertIn('no colour entries','\n'.join(sent))
                store.put('rc','colors','blue','Source Blue',{'name':'Source Blue'})
                sent.clear();data=push_ui(store,'rc','colors',0,'',sent.append)
                self.assertEqual(data['total'],1)
                # Resolve the token for the populated view, not the earlier empty one.
                from r2_catalog_service import get_token
                token=next(p.stem for p in (store.root/'views').glob('*.json')
                           if get_token(store.root,'views',p.stem)['rows'])
                sent.clear()
                run_action({'catalog_domain':'rc','catalog_kind':'colors',
                            'catalog_action':'detail','catalog_token':token,
                            'catalog_slot':0}, d, sent.append, store=store, http=object())
                self.assertIn('Source Blue','\n'.join(sent))
                self.assertEqual(store.basket('rc'),[])
            finally: store.close()

    def test_rc_color_lcd_rows_use_detail_not_brick_color_action(self):
        from pathlib import Path
        text=(Path(__file__).resolve().parents[1]/'menus/lcd_menues.cfg').read_text()
        color=text.split('[menu __main __gen __rc __colors]',1)[1].split('[menu ',1)[0]
        self.assertNotIn('enable: {False}',color)
        rows=text.split('[menu __main __gen __rc __view __p0]',1)[1].split('[menu __main __gen __rc __count]',1)[0]
        self.assertEqual(8,rows.count("'detail' if printer['gcode_macro _CATALOG_UI'].kind == 'colors'"))
