"""Shared additive filename migration (26.36).

Pilot writers: Range and Texture. Legacy generators are intentionally not
silently renamed. New: Tool-V01a-Object--parameters--older-tags.gcode.
Publication is a no-clobber hard link of a fully written sibling temporary file.
Unsupported filesystems fail closed, never fall back to replacing user data.
"""
import os
from pathlib import Path
import re
import tempfile

TOOLS = ('Range', 'Texture', 'Blocks', 'Frames')
NEW_NAME = re.compile(r'^(Range|Texture|Blocks|Frames)-V([0-9]+)([a-z]+)-([A-Za-z0-9.-]+)\.gcode$')
LEGACY_HEAD = re.compile(r'^(?:00_)?V([0-9]+)[a-z]?_(.+)$')
LEGACY_TAIL = re.compile(r'^00_(.+)_V([0-9]+)[a-z]?\.gcode$')


def component(text, fallback='MODEL'):
    for a,b in {'ä':'ae','ö':'oe','ü':'ue','Ä':'Ae','Ö':'Oe','Ü':'Ue','ß':'ss'}.items():
        text=str(text).replace(a,b)
    clean=re.sub(r'[^A-Za-z0-9.-]+','-',str(text))
    return re.sub('-+','-',clean).strip('.-') or fallback


def version_of(name):
    name=Path(name).name
    m=NEW_NAME.fullmatch(name)
    if m:return int(m[2])
    m=LEGACY_HEAD.fullmatch(name)
    if m and name.endswith('.gcode'):return int(m[1])
    m=LEGACY_TAIL.fullmatch(name)
    return int(m[2]) if m else None


def next_version(directory):
    # Do not turn permission/I/O failure into a guessed version 1.
    return 1+max((version_of(p.name) or 0 for p in Path(directory).iterdir()),default=0)


def source_parts(source):
    """Object stem + ordered prior operations; unrecognized names stay object text.

    Preserve full object names, never the old Range ten-character truncation.
    Known suffix tags are moved behind the current operation's parameters.
    No parsing of arbitrary uppercase words as tool names.
    """
    base=Path(source).name
    m=NEW_NAME.fullmatch(base)
    if m:
        chunks=m[4].split('--')
        return chunks[0], (['TX'] if m[1]=='Texture' else [])+chunks[1:]
    if base.lower().endswith('.gcode'):base=base[:-6]
    m=LEGACY_HEAD.fullmatch(base)
    if m:base=m[2]
    elif base.startswith('00_'):
        base=re.sub(r'_V[0-9]+[a-z]?$','',base[3:])
    tags=[]
    while True:
        m=re.search(r'_(TX|L[0-9]+-[0-9]+|CUT-[UL])$',base)
        if not m:break
        tags.insert(0,m[1]);base=base[:m.start()]
    return component(base),tags


def make_name(tool, version, source, parameters=(), variant='a'):
    if tool not in TOOLS or isinstance(version,bool) or not isinstance(version,int) or version<1:
        raise ValueError('Unknown tool or invalid output version')
    if not re.fullmatch('[a-z]+',variant):raise ValueError('Invalid output variant')
    stem,history=source_parts(source)
    # Double hyphens are structural delimiters; object punctuation is escaped
    # by component(), so a source named 'Part-L2-5' is not mistaken for history.
    name=tool+'-V%02d%s-'%(version,variant)+stem
    for tag in list(parameters)+history:name+='--'+component(tag)
    name+='.gcode'
    # Fail explicitly rather than collide by truncating long object names.
    if len(name.encode())>240:raise ValueError('Generated filename exceeds 240 bytes; shorten source name')
    return name


def letters(number):
    """1=a, 26=z, 27=aa: unbounded deterministic collision variants."""
    out=''
    while number:
        number,rem=divmod(number-1,26);out=chr(97+rem)+out
    return out


class Output:
    """Private build, then atomic no-overwrite publication; old files untouched."""
    def __init__(self,directory,name):
        if not NEW_NAME.fullmatch(name):raise ValueError('Invalid new output name')
        self.directory=Path(directory);self.name=name;self.path=None;self.published=None
    def __enter__(self):
        fd,path=tempfile.mkstemp(prefix='.r2pending-',suffix='.r2tmp',dir=self.directory)
        os.close(fd);self.path=path
        return self
    def publish(self):
        if self.published:return self.published
        with open(self.path,'rb') as f:os.fsync(f.fileno())
        match=NEW_NAME.fullmatch(self.name)
        # Start at a even if the caller supplied a later variant. All existing
        # variants, directories and dangling symlinks block their own slot.
        for i in range(1,10001):
            name=f'{match[1]}-V{int(match[2]):02d}{letters(i)}-{match[4]}.gcode'
            target=self.directory/name
            try:os.link(self.path,target)
            except FileExistsError:continue
            self.published=str(target)
            return self.published
        raise FileExistsError('10,000 output variants occupied; no files overwritten')
    def __exit__(self,kind,error,tb):
        if self.path:
            try:os.unlink(self.path)
            except FileNotFoundError:pass
