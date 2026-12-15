#!/usr/bin/env bash
# Prepare the on-machine Bricks slicer for the user running the update.
# Pinned archives are checksum-verified by the Python installers. A network or
# package-manager failure must not undo an otherwise successful R2 update.
set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
# The watcher is /usr/bin/python3, which can differ from a shell venv.
PYTHON=/usr/bin/python3
[ -x "$PYTHON" ] || PYTHON=python3
missing=()
command -v node >/dev/null 2>&1 || missing+=(nodejs)
"$PYTHON" -c 'import shapely' >/dev/null 2>&1 || missing+=(python3-shapely)
"$PYTHON" -c 'import PIL' >/dev/null 2>&1 || missing+=(python3-pil)
if [ "${#missing[@]}" -gt 0 ]; then
    echo "[i] Installing missing Bricks/image dependencies: ${missing[*]}"
    if command -v apt-get >/dev/null 2>&1 && command -v sudo >/dev/null 2>&1; then
        sudo -n apt-get update -qq && sudo -n apt-get install -y "${missing[@]}" || \
            echo '[!] Dependency installation failed; rerun setup when online and sudo is available.'
    else
        echo '[!] No automatic package manager available; install the listed packages.'
    fi
fi
if ! command -v node >/dev/null 2>&1; then
    echo '[!] Bricks Praxis not ready: install nodejs, then rerun update.sh or setup.sh.'
    exit 1
fi
if ! "$PYTHON" -c "import sys; sys.path.insert(0,sys.argv[1]); from r2_practical import checked_engine; checked_engine()" "$DIR" >/dev/null 2>&1; then
    echo '[i] Bricks Praxis: installing pinned Cura slicer into the user data directory'
    if ! "$PYTHON" "$DIR/r2_practical.py" setup; then
        echo '[!] Bricks Praxis slicer download failed; rerun update.sh or setup.sh when online.'
        exit 1
    fi
fi
# Extra licensed LDraw parts improve coverage but are not mandatory for all jobs.
if ! "$PYTHON" -c "import sys; sys.path.insert(0,sys.argv[1]); from r2_practical_sources import root; assert (root()/'receipt.json').is_file()" "$DIR" >/dev/null 2>&1; then
    echo '[i] Bricks Praxis: installing pinned supplemental source parts'
    "$PYTHON" "$DIR/r2_practical_sources.py" || \
        echo '[!] Supplemental Bricks parts unavailable; other catalogue parts remain usable.'
fi
if ! "$PYTHON" -c 'import shapely, PIL' >/dev/null 2>&1; then
    echo '[!] Some geometry/image dependencies are still missing.'
    exit 1
fi
echo '[ok] Bricks Praxis slicer and image/geometry dependencies ready' 
