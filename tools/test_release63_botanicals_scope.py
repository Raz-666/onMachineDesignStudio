#!/usr/bin/env python3
"""Whole-theme discovery must not silently fall back to three/46 chosen sets."""
import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from r2_catalog import CatalogError
from r2_botanicals_scope import discover
import verify_bricks_sets as verifier


class BotanicalScope(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.themes=self.write('themes.csv',['id','name','parent_id'],[
            ['1','Botanicals',''],['2','Micro sets','1'],['3','Other','']])
        self.sets=self.write('sets.csv',['set_num','name','theme_id','num_parts','year'],[
            ['100-1','Main flower','1',20,2025],['101-1','Micro flower','2',5,2026],
            ['102-1','Legacy flower','3',8,2021],['103-1','Other toy','3',10,2024],
            ['104-1','Bundle or unavailable inventory','1',0,2025]])
        self.configured={'100-1':'Blume','102-1':'Altbestand','105-1':'Nicht im Snapshot'}

    def write(self,name,header,rows):
        p=self.root/name
        with p.open('w',newline='') as f:w=csv.writer(f);w.writerow(header);w.writerows(rows)
        return p

    def scope(self):return discover(self.sets,self.themes,self.configured)

    def test_theme_descendants_and_legacy_configured_are_all_kept(self):
        s=self.scope();self.assertEqual(s['set_count'],5)
        self.assertEqual({r['set_num']for r in s['sets']},{'100-1','101-1','102-1','104-1','105-1'})
        self.assertEqual(s['theme_ids'],['1','2'])
        self.assertEqual({r['set_num']:r['inclusion']for r in s['sets']}['101-1'],'THEME')

    def test_scope_is_not_source_validation_or_print_approval(self):
        s=self.scope();self.assertEqual(s['fully_verified_sets'],0);self.assertEqual(s['physical_approved_sets'],0)
        self.assertFalse(s['live_catalogue_acceptance']);self.assertFalse(s['all_current_official_sets_claimed'])
        self.assertTrue(all(not r['physical_approval']for r in s['sets']))
        self.assertEqual([r['status']for r in s['sets']if r['set_num']=='105-1'],['MISSING_SNAPSHOT_ENTRY'])

    def test_zero_part_bundle_is_not_discarded_or_marked_complete(self):
        r=next(r for r in self.scope()['sets']if r['set_num']=='104-1')
        self.assertEqual(r['catalogue_parts'],0);self.assertEqual(r['status'],'NOT_VERIFIED')

    def test_inputs_are_bound_by_hash_without_urls_or_images_as_approval(self):
        s=self.scope()
        self.assertEqual(s['inputs'][0]['sha256'],hashlib.sha256(self.sets.read_bytes()).hexdigest())
        self.assertNotIn('img_url',json.dumps(s));self.assertEqual(self.scope(),s)

    def test_missing_theme_does_not_silently_keep_only_configured_sets(self):
        self.themes.write_text('id,name,parent_id\n1,Not botanical,\n')
        with self.assertRaisesRegex(CatalogError,'theme absent'):self.scope()

    def test_cyclic_and_missing_parents_refused(self):
        for data in ['id,name,parent_id\n1,Botanicals,2\n2,X,1\n','id,name,parent_id\n1,Botanicals,404\n']:
            self.themes.write_text(data)
            with self.assertRaisesRegex(CatalogError,'parent'):self.scope()

    def test_duplicate_theme_and_set_ids_refused(self):
        with self.themes.open('a')as f:f.write('1,Duplicate,\n')
        with self.assertRaisesRegex(CatalogError,'Duplicate theme'):self.scope()
        self.themes.write_text('id,name,parent_id\n1,Botanicals,\n2,Child,1\n3,Other,\n')
        with self.sets.open('a')as f:f.write('100-1,Duplicate,1,20,2025\n')
        with self.assertRaisesRegex(CatalogError,'Duplicate catalogue set'):self.scope()

    def test_missing_columns_bad_numbers_and_incomplete_rows_refused(self):
        for data in ['set_num,name\n100-1,Flower\n',
                     'set_num,name,theme_id,num_parts,year\n100-1,Flower,1,-1,2025\n',
                     'set_num,name,theme_id,num_parts,year\n100-1,Flower,1,4,no\n',
                     'set_num,name,theme_id,num_parts,year\n100-1,Flower,1\n']:
            self.sets.write_text(data)
            with self.assertRaises(CatalogError):self.scope()

    def test_byte_row_and_distinct_path_budgets(self):
        with patch('r2_botanicals_scope.MAX_SCOPE_BYTES',1):
            with self.assertRaises(CatalogError):self.scope()
        with patch('r2_botanicals_scope.MAX_SCOPE_ROWS',1):
            with self.assertRaises(CatalogError):self.scope()
        with self.assertRaises(CatalogError):discover(self.sets,self.sets,{})

    def test_scope_only_cli_reports_missing_inventory_without_attempting_geometry(self):
        inventories=self.write('inventories.csv',['id','version','set_num'],[[7,1,'100-1'],[8,1,'101-1']])
        colors=self.write('colors.csv',['id','name','rgb','is_trans'],[[4,'Red','FF0000','False']])
        parts=self.write('parts.csv',['inventory_id','part_num','color_id','quantity','is_spare'],[[7,3001,4,20,'False']])
        target=self.root/'scope.json'
        args=['verify','--all-botanicals','--scope-only','--sets-csv',str(self.sets),'--themes-csv',str(self.themes),
              '--inventories',str(inventories),'--colors',str(colors),'--inventory-parts',str(parts),
              '--library',str(self.root/'no_library_needed'),'--output',str(target)]
        with patch('sys.argv',args),patch('r2_botanicals_scope.discover',return_value=self.scope()),patch.object(verifier,'verify',side_effect=AssertionError('no geometry in scope audit')):
            self.assertEqual(verifier.main(),2)
        s=json.loads(target.read_text());self.assertEqual(s['sets_with_inventory'],1)
        self.assertEqual(s['fully_verified_sets'],0)
        self.assertEqual({r['set_num']:r['status']for r in s['sets']}['101-1'],'MISSING_INVENTORY')
        with patch('sys.argv',args),patch('r2_botanicals_scope.discover',return_value=self.scope()):
            with self.assertRaisesRegex(CatalogError,'exists'):verifier.main()


if __name__=='__main__':unittest.main()
