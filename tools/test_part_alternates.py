#!/usr/bin/env python3
"""Bounded, evidence-labelled hobby replacements; no network required."""
import hashlib
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import r2_part_alternates as alternatives
import r2_practical as practical
from r2_catalog import CatalogError, CatalogMappingUnavailable
from test_catalog_unknown_mapping import Source, TRIANGLE


def fixture():
    output=io.BytesIO()
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('part_relationships.csv',
            'rel_type,child_part_num,parent_part_num\n'
            'A,requested,alternate\nM,requested,absent\nR,requested,assembly\n'
            'P,decorated,base\nA,requested,alternate\nA,alternate,requested\n')
    return output.getvalue()


class RelationshipAlternates(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.env=patch.dict(os.environ,{'R2_PRACTICAL_HOME':self.temp.name})
        self.env.start();self.addCleanup(self.env.stop)
        self.raw=fixture()
        self.pin=patch.object(alternatives,'SHA256',hashlib.sha256(self.raw).hexdigest())
        self.pin.start();self.addCleanup(self.pin.stop)
        self.file=Path(self.temp.name)/'input.zip';self.file.write_bytes(self.raw)

    def row(self,part):
        return dict(id=part,color='4',quantity=2,data={'part_num':part})

    def test_explicit_install_and_verified_directional_lookup(self):
        self.assertEqual((),alternatives.alternatives('requested'))
        dest=alternatives.install(self.file)
        self.assertEqual(dest,alternatives.install(self.file))
        self.assertEqual((('M','absent'),('A','alternate')),alternatives.alternatives('requested'))
        self.assertEqual((('A','requested'),),alternatives.alternatives('alternate'))
        self.assertEqual((('P','base'),),alternatives.alternatives('decorated'))
        self.assertNotIn('assembly',repr(alternatives.alternatives('requested')))
        dest.write_bytes(b'damaged')
        self.assertEqual((),alternatives.alternatives('requested'))
        with self.assertRaisesRegex(ValueError,'exists and differs'):alternatives.install(self.file)

    def test_real_source_pipeline_tries_next_and_reports_non_original(self):
        alternatives.install(self.file)
        source=Source(error='Rebrickable key missing - run catalogue setup in terminal',files={'alternate.dat':TRIANGLE})
        mesh,info=practical.source_mesh(source,self.row('requested'),lambda:None)
        self.assertEqual(1,len(mesh))
        self.assertEqual(('requested','alternate'),(info['requested_part'],info['base_part']))
        self.assertEqual('practical-alternate-mold',info['kind'])
        self.assertTrue(info['original_mapping_unverified']);self.assertFalse(info['exact_source_alias'])
        self.assertEqual('A',info['relationship_source']['relation'])
        self.assertEqual(alternatives.SHA256,info['relationship_source']['sha256'])
        notes=practical.substitution_notes([dict(quantity=2,color='4',geometry=info)])
        self.assertIn('alternative Form alternate',notes[0]);self.assertIn('Passung nicht geprueft',notes[0])
        self.assertEqual(3,len(source.lookups))

    def test_selected_alternate_survives_durable_planning_and_data_removal(self):
        import ast,copy,json
        from r2_durable_queue import DurableQueue
        from test_queue_lifecycle_block import QueueLifecycle,FUNCTIONS
        from test_catalog_preparation_queue import SETTINGS
        alternatives.install(self.file)
        root=Path(self.temp.name)/'gcodes';root.mkdir()
        journal=DurableQueue(self.temp.name);self.addCleanup(journal.close)
        state,_,_,env=QueueLifecycle().make_queue(root)
        state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
        node=copy.deepcopy(FUNCTIONS['_submit_brick_plates'])
        exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])), '<planner>', 'exec'),env)
        surface=b'0 Author: Fixture\n3 16 0 0 0 20 0 0 0 20 20\n'
        source=Source(error='Rebrickable key missing - setup',files={'alternate.dat':surface})
        with patch.object(practical,'checked_engine',return_value=Path(self.temp.name)):
            result=practical.build(source,[self.row('requested')],str(root),submit_plates=env['_submit_brick_plates'],**SETTINGS)
        report=Path(result[0]);doc=json.loads(report.read_text())
        self.assertEqual([],doc['missing_parts']);self.assertEqual(1,len(journal.queued()))
        self.assertEqual('alternate',doc['rows'][0]['geometry']['base_part'])
        self.assertIn('Passung nicht geprueft',(report.parent/'README.md').read_text())
        alternatives.archive_path().unlink()
        journal.close();journal=DurableQueue(self.temp.name);self.addCleanup(journal.close)
        self.assertEqual(1,len(journal.queued()))
        from r2_queue_intake import resolve_snapshot
        self.assertTrue(Path(resolve_snapshot(str(root),journal.queued()[0][2]['source_copy'])).is_file())

    def test_mixed_original_alternate_missing_and_retry_survive_restart(self):
        import ast,copy,json
        from r2_durable_queue import DurableQueue
        from test_queue_lifecycle_block import QueueLifecycle,FUNCTIONS
        from test_catalog_preparation_queue import SETTINGS
        from r2_queue_intake import resolve_snapshot
        class Mixed(Source):
            def json(self,url,force=False):
                self.lookups.append(url)
                if '/parts/offline/' in url:raise CatalogError('Catalogue HTTP 503 - old cache retained')
                raise CatalogError('Rebrickable key missing - run catalogue setup in terminal')
        alternatives.install(self.file)
        surface=b'0 Author: Fixture\n3 16 0 0 0 20 0 0 0 20 20\n'
        source=Mixed(files={'alternate.dat':surface,'original.dat':surface})
        rows=[self.row('requested'),self.row('original'),self.row('missing'),self.row('offline')]
        root=Path(self.temp.name)/'gcodes';root.mkdir()
        journal=DurableQueue(self.temp.name);self.addCleanup(journal.close)
        state,_,_,env=QueueLifecycle().make_queue(root)
        state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
        node=copy.deepcopy(FUNCTIONS['_submit_brick_plates'])
        exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])), '<mixed planner>', 'exec'),env)
        with patch.object(practical,'checked_engine',return_value=Path(self.temp.name)):
            result=practical.build(source,rows,str(root),submit_plates=env['_submit_brick_plates'],
                                   defer_remote=True,**SETTINGS)
        report=Path(result[0]);doc=json.loads(report.read_text())
        self.assertEqual(['requested','original'],[r['id'] for r in doc['rows']])
        self.assertEqual('alternate',doc['rows'][0]['geometry']['base_part'])
        self.assertEqual('ldraw-same-id-unverified-mapping',doc['rows'][1]['geometry']['kind'])
        self.assertEqual([('missing',2,'mapping-unverified')],[(r['part'],r['quantity'],r['source_status']) for r in doc['missing_parts']])
        self.assertEqual([('offline',2,'WAITING')],[(r['part'],r['quantity'],r['status']) for r in doc['pending_parts']])
        self.assertIn('Passung nicht geprueft',(report.parent/'README.md').read_text())
        self.assertFalse(doc['complete_requested_bom'])
        queued=journal.queued(); plate=next(item for item in queued if item[1]=='bricksplate')
        copied=Path(resolve_snapshot(str(root),plate[2]['source_copy']));before=copied.read_bytes()
        alternatives.archive_path().unlink();journal.close();journal=DurableQueue(self.temp.name);self.addCleanup(journal.close)
        after=journal.queued();self.assertEqual({i[0] for i in queued},{i[0] for i in after})
        restored=next(item for item in after if item[1]=='bricksplate')
        self.assertEqual(before,Path(resolve_snapshot(str(root),restored[2]['source_copy'])).read_bytes())

    def test_pattern_relation_is_explicit_and_missing_does_not_become_verified(self):
        alternatives.install(self.file)
        source=Source(error='Rebrickable key missing - run catalogue setup in terminal',files={'base.dat':TRIANGLE})
        _,info=practical.source_mesh(source,self.row('decorated'),lambda:None)
        self.assertEqual('practical-undecorated-base',info['kind'])
        self.assertEqual('P',info['relationship_source']['relation'])
        with self.assertRaises(CatalogMappingUnavailable):
            practical.source_mesh(Source(error='Rebrickable key missing - run catalogue setup in terminal'),self.row('requested'),lambda:None)

    def test_network_outage_remains_retryable_without_using_alternate(self):
        alternatives.install(self.file)
        source=Source(error='Catalogue HTTP 503 - old cache retained',files={'alternate.dat':TRIANGLE})
        with self.assertRaisesRegex(CatalogError,'503'):
            practical.source_mesh(source,self.row('requested'),lambda:None)
        self.assertEqual(1,len(source.lookups))

    def test_conflicting_concurrent_install_never_overwrites_or_leaks_tempfiles(self):
        real_link=os.link
        dest=alternatives.archive_path()
        def race(source,target,**kwargs):
            Path(target).write_bytes(b'user data')
            return real_link(source,target,**kwargs)
        with patch.object(alternatives.os,'link',side_effect=race):
            with self.assertRaisesRegex(ValueError,'exists and differs'):
                alternatives.install(self.file)
        self.assertEqual(b'user data',dest.read_bytes())
        self.assertEqual([],list(dest.parent.glob('.relationships-*')))
        self.assertEqual((),alternatives.alternatives('requested'))

    def test_simultaneous_identical_installs_are_idempotent(self):
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=4) as pool:
            installed=list(pool.map(lambda _:alternatives.install(self.file),range(4)))
        self.assertEqual([installed[0]]*4,installed)
        self.assertEqual(self.raw,installed[0].read_bytes())
        self.assertEqual([],list(installed[0].parent.glob('.relationships-*')))
        self.assertEqual((('M','absent'),('A','alternate')),alternatives.alternatives('requested'))

    def test_unsafe_or_oversized_archive_is_nonblocking_and_ignored(self):
        dest=alternatives.archive_path();dest.parent.mkdir(parents=True)
        for mode in ('symlink','fifo','oversized'):
            with self.subTest(mode=mode):
                if mode=='symlink':dest.symlink_to(self.file)
                elif mode=='fifo':os.mkfifo(dest)
                else:dest.write_bytes(b'x'*(alternatives.MAX_ARCHIVE+1))
                self.assertEqual((),alternatives.alternatives('requested'))
                with self.assertRaisesRegex(ValueError,'exists and differs'):
                    alternatives.install(self.file)
                self.assertEqual([],list(dest.parent.glob('.relationships-*')))
                dest.unlink()
        link=Path(self.temp.name)/'input-link.zip';link.symlink_to(self.file)
        with self.assertRaises(OSError):alternatives.install(link)

    def test_invalid_zip_structure_never_reaches_destination(self):
        def zipbytes(members):
            target=io.BytesIO()
            with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
                for name,body in members:z.writestr(name,body)
            return target.getvalue()
        fixtures=(b'not zip',zipbytes([('wrong.csv','x')]),
                  zipbytes([('part_relationships.csv','wrong,header\na,b\n')]),
                  zipbytes([('part_relationships.csv','rel_type,child_part_num,parent_part_num\n'),('extra','x')]))
        for raw in fixtures:
            with self.subTest(size=len(raw)):
                self.file.write_bytes(raw)
                with patch.object(alternatives,'SHA256',hashlib.sha256(raw).hexdigest()):
                    with self.assertRaises((ValueError,zipfile.BadZipFile)):
                        alternatives.install(self.file)
                    self.assertFalse(alternatives.archive_path().exists())

    def test_setup_and_readonly_check_target_running_service_user(self):
        import subprocess
        tools=Path(self.temp.name)/'bin';tools.mkdir();log=Path(self.temp.name)/'sudo.log'
        def executable(name,body):
            path=tools/name;path.write_text('#!/bin/sh\n'+body+'\n');path.chmod(0o755)
        executable('systemctl','printf "%s\\n" service-user')
        executable('id','case "$1" in -un) echo invoking-user ;; -u) [ "$2" = service-user ] && echo 1001 || exit 1 ;; esac')
        executable('sudo','printf "%s\\n" "$*" >> "$SUDO_LOG"; exit 73')
        executable('node','exit 0')
        env=dict(os.environ,PATH=str(tools)+':'+os.environ['PATH'],SUDO_LOG=str(log))
        script=Path(__file__).with_name('setup_practical.sh')
        for mode,next_mode in (([], '--assets-only'),(['--check'],'--check-user')):
            log.unlink(missing_ok=True)
            result=subprocess.run(['bash',str(script),*mode],env=env,capture_output=True,text=True,timeout=15)
            self.assertEqual(73,result.returncode,result.stdout+result.stderr)
            lines=log.read_text().splitlines()
            self.assertIn('-n -H -u service-user bash '+str(script)+' '+next_mode,lines[-1])
            if mode:self.assertEqual(1,len(lines))  # check never tries apt

    def test_loaded_service_without_user_targets_root_not_sudo_invoker(self):
        import subprocess
        tools=Path(self.temp.name)/'bin';tools.mkdir();log=Path(self.temp.name)/'sudo.log'
        scripts={'systemctl':'case "$*" in *LoadState*) echo loaded ;; esac',
                 'id':'case "$1" in -un) echo invoking-user ;; -u) [ "$2" = root ] && echo 0 || exit 1 ;; esac',
                 'sudo':'printf "%s\\n" "$*" > "$SUDO_LOG"; exit 73'}
        for name,body in scripts.items():
            path=tools/name;path.write_text('#!/bin/sh\n'+body+'\n');path.chmod(0o755)
        env=dict(os.environ,PATH=str(tools)+':'+os.environ['PATH'],SUDO_LOG=str(log),SUDO_USER='other-user')
        result=subprocess.run(['bash',str(Path(__file__).with_name('setup_practical.sh')),'--check'],
                              env=env,capture_output=True,text=True,timeout=15)
        self.assertEqual(73,result.returncode,result.stdout+result.stderr)
        self.assertIn('-u root ',log.read_text())

    def test_setup_refuses_unknown_service_user_without_installing_as_invoker(self):
        import subprocess
        tools=Path(self.temp.name)/'bin';tools.mkdir()
        for name,body in (('systemctl','echo missing-user'),('id','[ "$1" = -un ] && echo invoking-user || exit 1'),
                          ('sudo','echo SHOULD-NOT-RUN; exit 99')):
            path=tools/name;path.write_text('#!/bin/sh\n'+body+'\n');path.chmod(0o755)
        env=dict(os.environ,PATH=str(tools)+':'+os.environ['PATH'])
        result=subprocess.run(['bash',str(Path(__file__).with_name('setup_practical.sh')),'--check'],
                              env=env,capture_output=True,text=True,timeout=15)
        self.assertEqual(1,result.returncode)
        self.assertIn('service user not found',result.stdout)
        self.assertNotIn('SHOULD-NOT-RUN',result.stdout)

    def test_untrusted_archive_never_installs(self):
        self.file.write_bytes(b'not the pinned archive')
        with self.assertRaisesRegex(ValueError,'checksum'):
            alternatives.install(self.file)
        self.assertFalse(alternatives.archive_path().exists())


if __name__=='__main__':unittest.main(verbosity=2)
