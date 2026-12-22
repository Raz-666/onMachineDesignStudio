#!/usr/bin/env python3
"""Create a versioned local cache of original robot-voice PCM WAVs.

Run during setup or explicitly in the Klipper user's account. The player
synthesizes on demand if this optional cache is missing. No film recordings or
external source files are used. Existing different files are never replaced.
"""
import hashlib
import json
import os
from pathlib import Path
import tempfile
from r2_audio_synth import synthesize, cache_directory, _bounded_cache_read, RATE
from r2_voice_library import PHRASES, phrase_tokens


def build(directory):
    directory=Path(directory)
    if directory.is_symlink():raise ValueError('unsafe audio cache directory')
    directory.mkdir(parents=True,exist_ok=True)
    written=[]
    with tempfile.TemporaryDirectory(prefix='.r2-audio-',dir=directory) as private:
        private=Path(private)
        for name, choices in PHRASES.items():
            for variant in range(len(choices)):
                for theme in ((False,True) if name=='r2_start' else (False,)):
                    filename='%s-%d%s.wav' % (name,variant,'-theme' if theme else '')
                    target=private/filename
                    synthesize(phrase_tokens(name,variant,theme),target,character=True)
                    written.append(target)
        manifest={'schema':'r2-robot-audio/1','rate':22050,'channels':1,'bits':16,
                  'files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in written}}
        receipt=private/'manifest.json'
        receipt.write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n',encoding='utf-8')
        # Manifest last: readers never treat a partial build as a complete
        # cache. Existing mismatched files are preserved, not overwritten.
        for source in written+[receipt]:
            dest=directory/source.name
            try:os.link(source,dest,follow_symlinks=False)
            except FileExistsError:
                try:
                    same = _bounded_cache_read(dest, 65536 if dest.name == 'manifest.json' else RATE*16+44) == source.read_bytes()
                except (OSError, ValueError):
                    same = False
                if not same:
                    raise ValueError('audio cache entry exists and differs: '+str(dest))
    return [directory/p.name for p in written]


if __name__=='__main__':
    target=cache_directory()
    files=build(target)
    print('Generated %d WAVs in %s' % (len(files),target))
