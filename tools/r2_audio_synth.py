#!/usr/bin/env python3
"""Original expressive robot voice; no film recordings or external dependencies.

Custom tunes retain supplied notes/rhythm; named events use their own host phrases.
Adds continuous pitch curves, vibrato,
subtle FM and rounded harmonics instead of full-scale 8-bit square waves.
"""
import math
import struct
import wave

RATE = 22050


def synthesize(tokens, output):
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
                bend = (0.13 * (x - 0.5) if duration < 100 else
                        0.13 * math.sin(math.pi * x) - 0.10 * x)
                vibrato = 0.012 * math.sin(2 * math.pi * 7.2 * t)
                pitch = freq * (1 + bend + vibrato)
                phase += 2 * math.pi * pitch / RATE
                fm = 0.30 * math.sin(phase * 0.5)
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


if __name__ == '__main__':
    import sys
    if len(sys.argv) >= 4 and sys.argv[2] == 'voice':
        from r2_voice_library import phrase_tokens
        if len(sys.argv) not in (4, 5) or (len(sys.argv) == 5 and sys.argv[4] != 'theme'):
            raise SystemExit('Expected output voice NAME [theme]')
        synthesize(phrase_tokens(sys.argv[3], theme=len(sys.argv) == 5), sys.argv[1])
    else:
        synthesize([int(t) for t in sys.argv[2:]], sys.argv[1])
