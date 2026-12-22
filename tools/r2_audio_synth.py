#!/usr/bin/env python3
"""Original expressive robot voice; no film recordings or external dependencies.

Custom tunes retain supplied notes/rhythm; named events use original host phrases
and expressive pitch curves. An optional locally generated WAV cache avoids Pi
synthesis latency; missing entries produce the same voice. No film samples.
"""
import math
import struct
import wave

RATE = 22050


def synthesize(tokens, output, *, character=False):
    if not tokens or len(tokens) % 2:
        raise ValueError('Expected frequency/duration pairs')
    pairs = list(zip(tokens[::2], tokens[1::2]))
    if any(not 0 <= f <= 8000 or not 0 <= d <= 5000 for f, d in pairs):
        raise ValueError('Frequency must be 0..8000 Hz; duration 0..5000 ms')
    if sum(d for _, d in pairs) > 8000:
        raise ValueError('Phrase exceeds 8 seconds')
    pcm = bytearray()
    for index, (freq, duration) in enumerate(pairs):
        n = round(RATE * duration / 1000)
        phase = 0.0
        for i in range(n):
            t = i / RATE
            x = i / max(1, n - 1)
            if not freq:
                value = 0.0
            else:
                # Brief syllables chirp upward; longer ones answer with a
                # falling/arching inflection. Never a static musical square.
                if character:
                    # Voice-like pitch swoops, warble and rounded harmonics;
                    # deterministic per syllable, not sampled film audio. The
                    # contour alternates while the supplied notes still define
                    # each event's recognizable shape.
                    direction = (1, -1, 1, -1, -1)[index % 5]
                    bend = direction * (0.18 * (2*x-1) + 0.055 * math.sin(math.pi*x))
                    vibrato = (0.018 * math.sin(2*math.pi*6.3*t + index*.8)
                               + 0.008 * math.sin(2*math.pi*12.7*t))
                else:
                    # Custom numerical tunes retain their established sound.
                    bend = (0.13 * (x - 0.5) if duration < 100 else
                            0.13 * math.sin(math.pi * x) - 0.10 * x)
                    vibrato = 0.012 * math.sin(2 * math.pi * 7.2 * t)
                pitch = freq * (1 + bend + vibrato)
                phase += 2 * math.pi * pitch / RATE
                fm = (0.48 if character else 0.30) * math.sin(phase * 0.5)
                voice = (math.sin(phase + fm)
                         + 0.17 * math.sin(2 * phase + 0.3)
                         + 0.05 * math.sin(3 * phase)) / 1.22
                # 6 ms attack / 12 ms release, no abrupt full-volume edges.
                env = min(1.0, i / (RATE * .006),
                          (n - 1 - i) / (RATE * .012))
                env = math.sin(max(0, env) * math.pi / 2) ** 2
                breath = 0.92 + .08 * math.sin(2 * math.pi * 11 * t)
                value = 0.48 * env * breath * voice
            pcm.extend(struct.pack('<h', round(max(-1, min(1, value)) * 32767)))
    with wave.open(str(output), 'wb') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(RATE)
        wav.writeframes(pcm)


def cache_directory():
    """Version cache by both synthesis code and phrase definitions."""
    import hashlib
    import os
    from pathlib import Path
    here=Path(__file__).resolve().parent
    digest=hashlib.sha256((here/'r2_audio_synth.py').read_bytes()+(here/'r2_voice_library.py').read_bytes()).hexdigest()[:20]
    root=Path(os.environ.get('XDG_CACHE_HOME') or Path.home()/'.cache')
    return root/'r2-robot-audio'/digest


def _bounded_cache_read(path, limit):
    import os
    import stat
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
            raise ValueError('unsafe cache entry')
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            data = stream.read(limit + 1)
        if len(data) > limit:
            raise ValueError('unsafe cache entry')
        return data
    finally:
        os.close(fd)


def render_named(name, output, *, theme=False, variant=None):
    """Copy a cached phrase, or synthesize if a cache is unavailable.

    Names are checked against the library before forming a path. A single
    choice is used for both paths, keeping fallback and cache consistent.
    """
    import hashlib
    import json
    import random
    from r2_voice_library import PHRASES, phrase_tokens
    if name not in PHRASES:
        raise ValueError('Unknown voice: ' + str(name))
    choices=PHRASES[name]
    index=random.SystemRandom().randrange(len(choices)) if variant is None else int(variant)%len(choices)
    themed=bool(theme and name=='r2_start')
    wav=cache_directory()/('%s-%d%s.wav' % (name,index,'-theme' if themed else ''))
    try:
        manifest=wav.parent/'manifest.json'
        metadata=json.loads(_bounded_cache_read(manifest,65536))
        raw=_bounded_cache_read(wav,RATE*16+44)
        if metadata['schema']!='r2-robot-audio/1' or metadata['files'][wav.name]!=hashlib.sha256(raw).hexdigest():
            raise ValueError('invalid cache entry')
        with open(output,'wb') as dst:dst.write(raw)
    except (OSError,ValueError,KeyError,TypeError):
        synthesize(phrase_tokens(name,index,themed),output,character=True)


if __name__ == '__main__':
    import sys
    if len(sys.argv) >= 4 and sys.argv[2] == 'voice':
        if len(sys.argv) not in (4, 5) or (len(sys.argv) == 5 and sys.argv[4] != 'theme'):
            raise SystemExit('Expected output voice NAME [theme]')
        render_named(sys.argv[3],sys.argv[1],theme=len(sys.argv)==5)
    else:
        synthesize([int(t) for t in sys.argv[2:]], sys.argv[1])
