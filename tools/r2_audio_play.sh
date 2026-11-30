#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Raz-666 and contributors
# =====================================================================================
#  r2_audio_play.sh - R286 L1: Expressive robot audio playback for the Raspberry host output.
#
#  Called from the M300 macro via the shell-command extension when
#  save_variables.audio_source is 'klinke' or 'hdmi' (the MCU piezo path is
#  left for 'beep'):
#
#     RUN_SHELL_COMMAND CMD=R2_AUDIO_PLAY PARAMS="1568 40 1245 30 0 150"
#
#  PARAMS = a list of "frequency_hz duration_ms" pairs. A frequency of 0 means
#  a pause of that many ms (matching the _SOUND_LIB tune format
#  "freq:dur,freq:dur,...").  The SAME tunes the piezo beeper plays are used -
#  only the modulation is replaced by expressive 16-bit audio playback.
#
#  What it does:
#    1) synthesizes an 16-bit (signed PCM) WAV from the frequency/duration
#       list - a curved-pitch harmonic voice with a soft attack/decay envelope (click-free,
#       original electronic robot character), mono, 22050 Hz.
#    2) plays it through the Pi's audio output (aplay first, then paplay,
#       then ffplay as fallbacks). If no player is available it falls back
#       to reporting failure (no silent success). Temporary WAVs are cleaned up.
#
#  Location independence: derives its own directory; the caller passes the
#  absolute command path via [gcode_shell_command R2_AUDIO_PLAY] (setup.sh
#  bakes it in - same pattern as R2_PERSIST).
#
#  Safety: numeric pairs or whitelisted named voices; argv only, no eval.
# =====================================================================================
set -u

SELF_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WAV_DIR="${SELF_DIR}/.audio_cache"
mkdir -p "$WAV_DIR" 2>/dev/null || true

# --- parse PARAMS (from one quoted argument OR separate KIAUH arguments, or stdin) --------------------------------
ARGS="$*"
if [ -z "$ARGS" ]; then
    ARGS="$(cat 2>/dev/null)"
fi
# split on whitespace
read -r -a TOKENS <<< "$ARGS"
SOURCE=default
case "${TOKENS[0]:-}" in
    klinke|hdmi) SOURCE="${TOKENS[0]}"; TOKENS=("${TOKENS[@]:1}") ;;
esac

if [ "${#TOKENS[@]}" -eq 0 ]; then
    echo "[R2_AUDIO_PLAY] no frequency/duration pairs given - nothing to play"
    exit 0
fi

# validate: every token must be a non-negative integer (no injection)
if [ "${TOKENS[0]:-}" != "voice" ]; then
for t in "${TOKENS[@]}"; do
    case "$t" in
        ''|*[!0-9]*)
            echo "[R2_AUDIO_PLAY] invalid token '$t' - refusing (must be a number)"
            exit 1
            ;;
    esac
done
fi

# Use a private temporary WAV: simultaneous calls must not overwrite playback.
WAV_PATH="$(mktemp "${WAV_DIR}/r2_voice.XXXXXX.wav")" || exit 1
trap 'rm -f "$WAV_PATH"' EXIT
python3 "${SELF_DIR}/r2_audio_synth.py" "$WAV_PATH" "${TOKENS[@]}" || exit 1

if [ ! -s "$WAV_PATH" ]; then
    echo "[R2_AUDIO_PLAY] WAV synthesis failed - no audio"
    exit 1
fi

# --- play it (try players in order) ----------------------------------------------
played=0
if command -v aplay >/dev/null 2>&1; then
    DEVICE=""
    if [ "$SOURCE" = "klinke" ]; then
        DEVICE="${R2_AUDIO_KLINKE_DEVICE:-$(aplay -L 2>/dev/null | awk '/^[^[:space:]].*(Headphones|headphones|bcm2835)/ {print; exit}')}"
    elif [ "$SOURCE" = "hdmi" ]; then
        DEVICE="${R2_AUDIO_HDMI_DEVICE:-$(aplay -L 2>/dev/null | awk '/^[^[:space:]].*(HDMI|hdmi)/ {print; exit}')}"
    fi
    if [ "$SOURCE" = "default" ]; then
        aplay -q "$WAV_PATH" && played=1
    elif [ -n "$DEVICE" ]; then
        aplay -q -D "$DEVICE" "$WAV_PATH" && played=1
    fi
fi
if [ "$SOURCE" = "default" ] && [ "$played" -ne 1 ] && command -v paplay >/dev/null 2>&1; then
    paplay "$WAV_PATH" && played=1
fi
if [ "$SOURCE" = "default" ] && [ "$played" -ne 1 ] && command -v ffplay >/dev/null 2>&1; then
    ffplay -nodisp -autoexit -loglevel quiet "$WAV_PATH" && played=1
fi

if [ "$played" -eq 1 ]; then
    echo "[R2_AUDIO_PLAY] played ${#TOKENS[@]} values via host audio"
else
    echo "[R2_AUDIO_PLAY] Playback unavailable (temporary WAV ${WAV_PATH} will be removed) for ${SOURCE} - check alsa-utils and aplay -L (optional R2_AUDIO_KLINKE_DEVICE / R2_AUDIO_HDMI_DEVICE)"
    exit 1
fi
exit 0
