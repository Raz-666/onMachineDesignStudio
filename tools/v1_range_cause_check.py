#!/usr/bin/env python3
"""Range recovery for older cake outputs with incomplete layer metadata."""
import tempfile
from pathlib import Path
import r2_postproc as pp

def main():
    with tempfile.TemporaryDirectory() as d:
        src,_=pp.make_shape(shape='POLY', size_x=40, size_y=40, corners=8,
                            height=20, walls=1, base=3, layer_h=.2, out_dir=d)
        old=['; R177 cake cut: legacy sparse layer metadata']
        n=0
        for line in Path(src).read_text().splitlines():
            if line == 'LAYER_MARK':
                n+=1
                if n>4: continue
            old.append(line.replace('TOTAL_LAYERS=100','TOTAL_LAYERS=700'))
        cut=Path(d)/'old_cut.gcode';cut.write_text('\n'.join(old)+'\n')
        out,layers=pp.make_range(str(cut),20,25,out_dir=d)
        assert layers==6 and Path(out).exists()
        assert sum(x.split(';',1)[0].strip()=='LAYER_MARK'
                   for x in Path(out).read_text().splitlines())==6
        print('Range: recovered legacy cut with sparse markers; 6 layers OK')
    return 0
if __name__=='__main__':raise SystemExit(main())
