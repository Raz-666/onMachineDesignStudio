"""Full selected regression cluster in both dependency environments, lossless logs."""
from common import *
import subprocess,concurrent.futures,io,tarfile
suites={'profile-writers':('106_profile_writers',15),'profile-load':('105_profile_load',17),'iron-context':('104_iron_context',26),'iron':('79_iron_sd',24),'temp-context':('103_temp_context',25),'temp':('78_temp_sd',26),'legacy-flow':('_override_flow_regressions',17),'flow-context':('102_flow_context',25),'retract-context':('101_retract_context',24),'retract':('77_retract_sd',23),'pa-context':('100_pa_context',20),'pa':('76_pa_sd',21),'context':('99_smooth_context',20),'smooth':('67_smooth_sd',20),'priority':('98_retraction_priority',21),'material':('97_material_profiles',14),'clear':('96_clear_overrides',14),'toggle':('95_retract_toggle',15),'persist':('94_persist_retraction',14),'fonts':('_packed_font_sources',3),'start':('93_retraction_start',20),'drive':('92_drive_profile',18),'apply':('91_apply_retraction',18),'interceptor':('90_retraction_interceptor',18),'live':('89_live_retraction',20),'extra':('88_unretract_extra',15),'plans':('87_calibration_layer_plans',13),'hooks':('86_calibration_tower_hooks',13),'belt':('85_belt_tension',17),'z':('84_calibration_z',13),'motion':('83_calibration_motion',14),'cleanup':('82_calibration_cleanup',14),'stop':('81_calibration_stop',13),'heat':('80_calibration_heat',13)}
def one(env,python):
 rows=[];ver=subprocess.check_output([python,'-c','import shapely;print(shapely.__version__)'],text=True).strip()
 for key,(suite,count)in suites.items():
  name=key+'-'+env+'.txt';script='tools/test'+suite+'.py'if suite.startswith('_')else'tools/test_release'+suite+'.py'
  with (L/name).open('w')as f:r=subprocess.run([python,script],stdout=f,stderr=subprocess.STDOUT)
  assert r.returncode==0,(env,key);assert ('Ran %d tests'%count).encode()in(L/name).read_bytes()and(L/name).read_bytes().rstrip().endswith(b'OK')
  rows.append(dict(suite=key,methods=count,exit_code=r.returncode));print(env,key,'PASS',flush=True)
 return dict(environment=env,shapely=ver,results=rows,total_methods=sum(x['methods']for x in rows))
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as pool:rows=list(pool.map(lambda a:one(*a),[('default',str(ROOT/'.venv/bin/python')),('shapely18',str(ROOT/'.cache/venv18/bin/python'))]))
assert all(r['total_methods']==603 for r in rows);jsonfile('dual-environment-results.json',rows)
buf=io.BytesIO();index={}
with tarfile.open(fileobj=buf,mode='w',format=tarfile.USTAR_FORMAT)as tar:
 for suite in suites:
  for env in ('default','shapely18'):
   name=suite+'-'+env+'.txt';raw=(L/name).read_bytes();index[name]=dict(bytes=len(raw),sha256=sha(raw));info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o644;info.mtime=0;tar.addfile(info,io.BytesIO(raw))
blob=lzma.compress(buf.getvalue(),preset=9)
with tarfile.open(fileobj=io.BytesIO(lzma.decompress(blob)),mode='r:')as tar:
 assert len(tar.getnames())==68
 for name in index:assert tar.extractfile(name).read()==(L/name).read_bytes()
(E/'native-dual-logs.tar.xz').write_bytes(blob);jsonfile('native-dual-logs-index.json',dict(container_sha256=sha(blob),members=index,lossless_byte_verified=True));print('603 methods per environment; 68 full logs byte-compared PASS',flush=True)
