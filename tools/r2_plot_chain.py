"""Freeze pen-start controls in a toolchain output, never mutate global settings."""
import math
from pathlib import Path
import re


def freeze_plot(source,target,params,bed):
    text=Path(source).read_text();lines=text.splitlines();found=0
    values={k:float(params.get(k,100 if k=='speed' else 0)) for k in ('speed','x','y','z')}
    if not all(math.isfinite(v) for v in values.values()):raise ValueError('Non-finite plot override')
    if any(re.match(r'\s*(G91|G92|G2|G3|SET_GCODE_OFFSET)\b',line) for line in lines):raise ValueError('Plot chain requires absolute, unshifted pen file')
    for n,line in enumerate(lines):
        line=line.split(';',1)[0].strip()
        if re.match(r'^G[01]\s',line) and re.search(r'\bE[-+\d.]',line):raise ValueError('Pen chain cannot contain extrusion')
        if line.startswith('_PLOT_START '):
            if not re.search(r'\bEXTRUDE=0\b',line):raise ValueError('Plot chain supports pen files only')
            lines[n]=re.sub(r'\s+(?:SPEED|X|Y|Z)=[^\s]+','',line)+' '+ ' '.join(k.upper()+'=%g'%v for k,v in values.items());found+=1
        elif re.match(r'\s*G[01]\s',line):
            for axis,i in (('X',0),('Y',1)):
                m=re.search(r'\b'+axis+r'([-+\d.]+)',line.split(';')[0])
                if m and not bed[i]<=float(m[1])+values[axis.lower()]<=bed[i+2]:raise ValueError('Shifted plot exceeds bed')
    if found!=1:raise ValueError('Plot chain input must have exactly one pen start')
    Path(target).write_text('\n'.join(lines)+'\n')
