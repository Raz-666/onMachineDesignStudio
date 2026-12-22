#!/usr/bin/env bash
# Prepare Bricks assets for the r2-postproc service user, not a root/admin
# account that invoked setup. Downloads are checksum-verified and optional
# data failures do not undo an otherwise successful update.
set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
MODE="${1:-install}"
case "$MODE" in install|--assets-only|--check|--check-user) ;; *) echo '[!] Invalid Bricks setup mode'; exit 2 ;; esac
# The watcher is /usr/bin/python3, which can differ from a shell venv.
PYTHON=/usr/bin/python3
[ -x "$PYTHON" ] || PYTHON=python3
if [ "$MODE" = install ]; then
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
fi
if [ "$MODE" != --assets-only ] && [ "$MODE" != --check-user ]; then
    SERVICE_USER="$(systemctl show r2-postproc.service -p User --value 2>/dev/null || true)"
    if [ -z "$SERVICE_USER" ]; then
        # A loaded system service with no User= runs as root. Only fall back
        # to the invoking account when the unit is not installed/visible yet.
        SERVICE_LOAD="$(systemctl show r2-postproc.service -p LoadState --value 2>/dev/null || true)"
        if [ "$SERVICE_LOAD" = loaded ]; then SERVICE_USER=root
        else SERVICE_USER="${SUDO_USER:-$(id -un)}"; fi
    fi
    if ! id -u "$SERVICE_USER" >/dev/null 2>&1; then
        echo "[!] Bricks Praxis: service user not found: $SERVICE_USER"
        exit 1
    fi
    if [ "$SERVICE_USER" != "$(id -un)" ]; then
        if ! command -v sudo >/dev/null 2>&1; then
            echo "[!] Bricks Praxis: cannot switch to service user $SERVICE_USER (sudo missing)."
            exit 1
        fi
        NEXT=--assets-only
        [ "$MODE" = --check ] && NEXT=--check-user
        exec sudo -n -H -u "$SERVICE_USER" bash "$0" "$NEXT"
    fi
fi
if [ "$MODE" = --check ] || [ "$MODE" = --check-user ]; then
    "$PYTHON" -c 'import sys; sys.path.insert(0,sys.argv[1]); from r2_practical import checked_engine; checked_engine()' "$DIR" >/dev/null 2>&1 && \
        echo '[ok] Bricks Praxis slicer available for service user' || { echo '[i] Bricks Praxis slicer not installed for service user'; exit 1; }
    exit 0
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
# Optional catalogue relationship evidence for labelled practical substitutes.
# Setup only; never downloads while a printer job is being planned.
if ! "$PYTHON" -c "import sys; sys.path.insert(0,sys.argv[1]); from r2_part_alternates import archive_path, _read_archive, _validated; _validated(_read_archive(archive_path()))" "$DIR" >/dev/null 2>&1; then
    echo '[i] Bricks Praxis: optional pinned relationship data for alternative parts'
    "$PYTHON" "$DIR/r2_part_alternates.py" --download || \
        echo '[i] Optional relationship data unavailable; other parts remain usable.'
fi
if ! "$PYTHON" -c 'import shapely, PIL' >/dev/null 2>&1; then
    echo '[!] Some geometry/image dependencies are still missing.'
    exit 1
fi
echo '[ok] Bricks Praxis slicer and image/geometry dependencies ready' 
