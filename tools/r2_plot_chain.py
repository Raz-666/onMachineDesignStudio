"""Freeze pen-start controls in a toolchain output, never mutate global settings.

This adapter models ordinary absolute XY pen moves, not motion hidden inside
arbitrary macros or the machine's pre-existing Klipper gcode offsets.
"""
import math
from pathlib import Path
import re

_WORD = re.compile(r'([XYZEF])\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))', re.I)
_GCODE = re.compile(r'^G(\d+)(.*)$', re.I)
_START = re.compile(r'^_PLOT_START(?:\s|$)', re.I)
_PARAM = re.compile(r'^([A-Z][A-Z0-9_]*)=([^\s]+)$', re.I)


def freeze_plot(source, target, params, bed, tick=None):
    lines=Path(source).read_text(encoding='utf-8').splitlines()
    values={k:float(params.get(k,100 if k=='speed' else 0)) for k in ('speed','x','y','z')}
    bounds=tuple(float(v) for v in bed)
    if not all(math.isfinite(v) for v in values.values()):raise ValueError('Non-finite plot override')
    if len(bounds)!=4 or not all(math.isfinite(v) for v in bounds) or bounds[0]>bounds[2] or bounds[1]>bounds[3]:
        raise ValueError('Invalid plot bed bounds')
    found=0
    for n,raw in enumerate(lines):
        if tick and n % 2048 == 0:tick()
        code,sep,comment=raw.partition(';')
        code=code.strip()
        if not code:continue
        if _START.match(code):
            words=code.split()[1:];parsed={}
            for word in words:
                m=_PARAM.fullmatch(word)
                if not m or m[1].upper() in parsed:raise ValueError('Invalid plot start parameters')
                parsed[m[1].upper()]=m[2]
            if parsed.get('EXTRUDE')!='0':raise ValueError('Plot chain supports pen files only')
            words=[word for word in words if word.split('=',1)[0].upper() not in ('SPEED','X','Y','Z')]
            lines[n]='_PLOT_START '+' '.join(words+ [k.upper()+'='+(str(int(v)) if v.is_integer() else repr(v)) for k,v in values.items()])
            if sep:lines[n]+=' ;'+comment
            found+=1
            continue
        cmd=code.split(None,1)[0].upper()
        if cmd in ('SET_GCODE_OFFSET','SET_KINEMATIC_POSITION','RESTORE_GCODE_STATE'):
            raise ValueError('Plot chain requires absolute, unshifted pen file')
        m=_GCODE.match(code)
        if not m:continue
        command=int(m[1]);rest=m[2]
        if command in (0,1):
            if not found:raise ValueError('Plot movement before pen start')
            words={};pos=0
            while pos<len(rest):
                if rest[pos].isspace():pos+=1;continue
                word=_WORD.match(rest,pos)
                if not word:raise ValueError('Unsupported plot movement syntax at line %d'%(n+1))
                axis=word[1].upper();value=float(word[2]);pos=word.end()
                if axis in words or not math.isfinite(value):raise ValueError('Invalid plot movement at line %d'%(n+1))
                words[axis]=value
            if 'E' in words:raise ValueError('Pen chain cannot contain extrusion')
            for axis,i in (('X',0),('Y',1)):
                if axis in words and not bounds[i]<=words[axis]+values[axis.lower()]<=bounds[i+2]:
                    raise ValueError('Shifted plot exceeds bed')
        elif command in (21,90) and not rest.strip():
            continue
        else:
            raise ValueError('Plot chain requires absolute, unshifted linear pen moves')
    if found!=1:raise ValueError('Plot chain input must have exactly one pen start')
    if tick:tick()
    Path(target).write_text('\n'.join(lines)+'\n',encoding='utf-8')
