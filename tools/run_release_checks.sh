#!/usr/bin/env bash
# Explicit, expensive OFFLINE release-oriented checks. The GitHub workflow has
# additional tests and remains the authoritative full CI; this script does
# not assert installation, authenticity, machine safety or hardware readiness.
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHON="${PYTHON:-python3}"
: "${RELEASE_ZIP:?set RELEASE_ZIP to the explicitly selected candidate ZIP}"
: "${EXPECTED_SHA256:?set EXPECTED_SHA256 from an independent trusted record}"
: "${VERSION:?set VERSION to the expected R2-... version}"
echo '==== read-only archive preflight (not authentication)'
"$PYTHON" tools/r2_release_preflight.py "$RELEASE_ZIP" --sha256 "$EXPECTED_SHA256" --version "$VERSION"
echo '==== comprehensive review checks (may fail on unresolved doc findings)'
PYTHON="$PYTHON" bash tools/run_review_checks.sh
echo '==== extensive local release checks'
for test in macro_render_test.py r197_gen_sweep.py audit_sweep.py r91_simulate.py r168_stampcheck.py r232_preset_audit.py systemtest.py megatest.py; do
    echo "==== $test"
    "$PYTHON" "tools/$test"
done
echo 'PASS local release-oriented checks; full CI and physical acceptance remain separate.'
