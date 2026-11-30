#!/usr/bin/env bash
# R2_AUDIO_PLAY - play a short beep tone on the host audio output (R286 L1)
#   Used by the M300 macro when audio_source is klinke (3.5mm jack) or hdmi.
#   Takes "{freq_hz} {duration_ms}" as arguments (matches the M300 S/P params).
#
#   Generates a small 8-bit mono WAV in /tmp and plays it with whatever
#   player is available: aplay (ALSA), paplay (PulseAudio), or ffplay.
#   No-op (silent, exit 0) when no player is present - M300 must never
#   block the printer on a missing audio output.
#
#   Setup: the gcode_shell_command wrapper is registered by r2_setup_lib.sh
#   and calls this script with the PARAMS string "{S} {P}".
set -u

FREQ="${1:-1000}"
DUR_MS="${2:-100}"

# clamp to sane values
FREQ=$((FREQ > 0 ? FREQ : 1000))
DUR_MS=$((DUR_MS > 0 ? DUR_MS : 100))
# keep the tone short so a queue of M300s never stalls the print
[ "$DUR_MS" -gt 2000 ] && DUR_MS=2000

WAV="/tmp/r2_audio_play_$$.wav"

# --- generate an 8-bit mono PCM WAV with a sine tone (no external deps) ---
python3 - "$WAV" "$FREQ" "$DUR_MS" <<'PY'
import math, struct, sys
path, freq, dur_ms = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
rate = 22050
n = int(rate * dur_ms / 1000)
with open(path, 'wb') as f:
    f.write(b'RIFF')
    f.write(struct.pack('<I', 36 + n))
    f.write(b'WAVEfmt ')
    f.write(struct.pack('<IHHIIHH', 16, 1, 1, rate, rate, 1, 8))
    f.write(b'data')
    f.write(struct.pack('<I', n))
    for i in range(n):
        # 8-bit WAV is unsigned; 128 = silence center
        v = 128 + int(90 * math.sin(2 * math.pi * freq * i / rate))
        f.write(struct.pack('B', max(0, min(255, v))))
PY

# --- play it with the first available player ---
PLAYED=0
if command -v aplay >/dev/null 2>&1; then
    aplay -q -T raw -f u8 -c 1 -r 22050 "$WAV" >/dev/null 2>&1 && PLAYED=1
elif command -v paplay >/dev/null 2>&1; then
    paplay "$WAV" >/dev/null 2>&1 && PLAYED=1
elif command -v ffplay >/dev/null 2>&1; then
    ffplay -nodisp -autoexit -loglevel quiet "$WAV" >/dev/null 2>&1 && PLAYED=1
fi

rm -f "$WAV"
# always exit 0 - a missing audio output must never block the printer
exit 0
