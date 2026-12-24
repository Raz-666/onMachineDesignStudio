#!/usr/bin/env python3
"""Block-relief conversion: MODEL export or supported-column print output.

Uses R2's modal Shadow parser instead of the upload's missing-axis relative-move
bug. Only deposited toolpaths are voxelized, not a reconstructed solid CAD body.
Auxiliary structures are excluded by explicit slicer feature evidence and must
be generated again by the slicer. Untagged data requires explicit include_all.
"""
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import tempfile
from r2_shadow import Shadow

MAX_CELLS=150000
MAX_STEPS=2000000
MAX_BYTES=100*1024*1024
FEATURE=re.compile(r'^\s*;\s*(?:TYPE|FEATURE|STRUCTURE)\s*:\s*(.+)',re.I)
AUX=('SUPPORT','SKIRT','BRIM','WIPE','TOWER','PRIME')


@dataclass
class BlockSettings:
    eingabe_gcode: Path
    x_mm: float=3.0
    y_mm: float=3.0
    z_mm: float=3.0
    gcodes_ordner: Path|None=None
    include_all: bool=False

    def __post_init__(self):
        self.eingabe_gcode=Path(self.eingabe_gcode)
        for axis in ('x_mm','y_mm','z_mm'):
            value=float(getattr(self,axis))
            if not math.isfinite(value) or not 1 <= value <= 8:
                raise ValueError('Block sides must be 1..8 mm')
            setattr(self,axis,round(value*10)/10)
        self.gcodes_ordner=Path(self.gcodes_ordner or self.eingabe_gcode.parent)

    def get_settings_menue_daten(self):
        return dict(x_mm=self.x_mm,y_mm=self.y_mm,z_mm=self.z_mm,
                    min_seite_mm=1.,max_seite_mm=8.,schrittweite_mm=.1,
                    export='STL model or supported-column print; overhangs need slicing')


class GCodeBlockConverter:
    def __init__(self,settings,feature_zuordnung=None):
        self.cfg=settings
        self.feature_zuordnung=feature_zuordnung or {}
        self.objekt_bloecke=set()
        self.skipped_aux=0
        self.unknown_features=0

    def scanne_bloecke(self,tick=lambda:None):
        cfg=self.cfg
        if cfg.eingabe_gcode.stat().st_size>MAX_BYTES:
            raise ValueError('Source exceeds 100 MiB')
        self.objekt_bloecke.clear();self.skipped_aux=0;self.unknown_features=0
        parser=Shadow(klipper_passive=True,verified_r2_passive=True)
        feature='';steps_total=0;bytes_read=0;debt=0.;digest=hashlib.sha256()
        sx,sy,sz=cfg.x_mm,cfg.y_mm,cfg.z_mm
        with cfg.eingabe_gcode.open('rb') as fh:
            for number,raw in enumerate(iter(lambda: fh.readline(1024*1024+1), b''),1):
                if number%256==1:tick()
                if len(raw)>1024*1024:
                    raise ValueError('Line exceeds 1 MiB')
                bytes_read+=len(raw)
                if bytes_read>MAX_BYTES: raise ValueError('Source grew past byte limit')
                digest.update(raw)
                line=raw.decode('utf-8',errors='replace')
                tag=FEATURE.match(line)
                if tag: feature=tag.group(1).upper()
                record=parser.process(line,number)
                if record['kind']=='unknown':
                    raise ValueError(f'Unsupported/unknown command at line {number}: {record.get("reason")}')
                if record['kind']=='arc':
                    raise ValueError('Arc input must be linearized first')
                if record['kind']!='move': continue
                de=record.get('commanded_e_delta_mm')
                if de is None:
                    if re.search(r'\bE[+-]?[\d.]',line.split(';')[0],re.I):
                        raise ValueError(f'Unknown extrusion state at line {number}')
                    continue
                if de<0:
                    debt+=-de;continue
                depositing=max(0.,de-debt);debt=max(0.,debt-de)
                if depositing<=1e-8: continue
                start,end=record.get('start_mm'),record.get('end_mm')
                if not start or not end or any(v is None for v in (*start.values(),*end.values())):
                    raise ValueError(f'Unknown XYZ at extrusion line {number}')
                a=tuple(start[k] for k in 'XYZ');b=tuple(end[k] for k in 'XYZ')
                distance=math.dist(a,b)
                if distance<1e-8: continue  # unretract/prime in place is not a block
                f=str(self.feature_zuordnung.get(number,feature)).upper()
                if not cfg.include_all:
                    if not f:
                        self.unknown_features+=1
                        raise ValueError('Missing feature tags; explicitly include_all or provide feature mapping')
                    if any(t in f for t in AUX):
                        self.skipped_aux+=1;continue
                    # Comments are evidence only: an explicit object role is required.
                    if not any(t in f for t in ('WALL','PERIMETER','INFILL','SURFACE','BRIDGE','GAP FILL','SOLID','SKIN')):
                        raise ValueError('Unclassified feature (refusing to guess object vs support): '+f)
                # Remove any portion consumed by unretraction on a moving segment.
                fraction=min(1.,depositing/de)
                a=tuple(b[i]-(b[i]-a[i])*fraction for i in range(3))
                steps=max(1,math.ceil(math.dist(a,b)/(min(sx,sy,sz)*.25)))
                steps_total+=steps
                if steps_total>MAX_STEPS: raise ValueError('Voxel sampling budget exceeded')
                for step in range(steps+1):
                    t=step/steps
                    point=tuple(a[i]+(b[i]-a[i])*t for i in range(3))
                    if any(not math.isfinite(v) or abs(v)>10000 for v in point):
                        raise ValueError('Invalid coordinate')
                    self.objekt_bloecke.add(tuple(math.floor(point[i]/(sx,sy,sz)[i]) for i in range(3)))
                    if len(self.objekt_bloecke)>MAX_CELLS: raise ValueError('Voxel cell budget exceeded')
        if not self.objekt_bloecke: raise ValueError('No object deposition found')
        self.source_sha256=digest.hexdigest()
        return self.objekt_bloecke

    def exportiere_stl(self,tick=lambda:None):
        self.scanne_bloecke(tick=tick)
        cells=self.objekt_bloecke
        # Right-handed outward quads; internal faces removed.
        faces=[((-1,0,0),[(0,0,0),(0,0,1),(0,1,1),(0,1,0)]),
               ((1,0,0),[(1,0,0),(1,1,0),(1,1,1),(1,0,1)]),
               ((0,-1,0),[(0,0,0),(1,0,0),(1,0,1),(0,0,1)]),
               ((0,1,0),[(0,1,0),(0,1,1),(1,1,1),(1,1,0)]),
               ((0,0,-1),[(0,0,0),(0,1,0),(1,1,0),(1,0,0)]),
               ((0,0,1),[(0,0,1),(1,0,1),(1,1,1),(0,1,1)])]
        origin=tuple(min(c[i] for c in cells) for i in range(3))
        size=(self.cfg.x_mm,self.cfg.y_mm,self.cfg.z_mm)
        out=self.cfg.gcodes_ordner/'Blocks'
        if not out.resolve().is_relative_to(self.cfg.gcodes_ordner.resolve()):
            raise ValueError('Blocks output escapes gcodes root')
        out.mkdir(parents=True,exist_ok=True)
        run=Path(tempfile.mkdtemp(prefix='model-',dir=out));path=run/'blocks.stl'
        try:
            count=0
            with path.open('wb') as fh:
                fh.write(b'R2 Blocks MODEL ONLY: re-slice, supports must be regenerated'.ljust(80,b'\0'))
                fh.write(struct.pack('<I',0))
                for index,c in enumerate(sorted(cells)):
                    if index%128==0:tick()
                    for normal,vertices in faces:
                        if tuple(c[i]+normal[i] for i in range(3)) in cells: continue
                        v=[tuple((c[i]-origin[i]+p[i])*size[i] for i in range(3)) for p in vertices]
                        for ids in ((0,1,2),(0,2,3)):
                            fh.write(struct.pack('<12fH',*normal,*v[ids[0]],*v[ids[1]],*v[ids[2]],0));count+=1
                fh.seek(80);fh.write(struct.pack('<I',count))
            report=dict(schema='r2-blocks-model/1',source_sha256=self.source_sha256,
                        cells=len(cells),triangles=count,block_mm=size,skipped_aux_segments=self.skipped_aux,
                        include_all=self.cfg.include_all,print_ready=False,
                        limitations=['Toolpath occupancy, not an exact solid reconstruction.',
                                     'Input feature tags are unverified evidence, not geometry proof.',
                                     'Corner/edge-only voxel contacts may be non-manifold; inspect/repair in slicer.',
                                     'No original supports replayed. Re-slice and regenerate supports.',
                                     'Unknown commands and arcs refused. Source opened read-only.'])
            (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
            return path

        except BaseException:
            import shutil
            shutil.rmtree(run,ignore_errors=True)
            raise

    def erzeuge_block_gcode(self, *, nozzle=.4, layer_h=None, material='PLA',
                             bed=(0,0,220,220), tick=lambda:None):
        """Use the integrated Blocks print generator, not the retired writer.

        The returned path is a new file; the source is unchanged. As with the
        display/queue route, unsupported overhanging cells require STL slicing.
        """
        from r2_blocks_print import make_print
        path,_ = make_print(self.cfg.eingabe_gcode, self.cfg.gcodes_ordner/'Blocks',
                            self.cfg.x_mm, self.cfg.y_mm, self.cfg.z_mm,
                            layer_h=layer_h, nozzle=nozzle, material=material,
                            bed=bed, include_all=self.cfg.include_all, tick=tick,
                            feature_zuordnung=self.feature_zuordnung)
        return Path(path)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source');p.add_argument('--out',required=True)
    for axis in 'xyz': p.add_argument('--'+axis,type=float,default=3.)
    p.add_argument('--include-all',action='store_true')
    p.add_argument('--print',dest='print_output',action='store_true',help='Generate supported-column G-code instead of STL')
    p.add_argument('--nozzle',type=float,default=.4)
    p.add_argument('--layer-height',type=float,default=None)
    a=p.parse_args()
    converter=GCodeBlockConverter(BlockSettings(a.source,a.x,a.y,a.z,Path(a.out),a.include_all))
    print(converter.erzeuge_block_gcode(nozzle=a.nozzle,layer_h=a.layer_height) if a.print_output else converter.exportiere_stl())
