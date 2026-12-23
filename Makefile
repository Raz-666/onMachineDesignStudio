PYTHON ?= python3
BASE ?= HEAD

.PHONY: check-fast check-changed check-release

# These are offline development aids, not substitutes for full CI.
check-fast:
	$(PYTHON) tools/check_changed.py --tier fast --base "$(BASE)"

check-changed:
	$(PYTHON) tools/check_changed.py --tier changed --base "$(BASE)"

# Explicitly requires RELEASE_ZIP, EXPECTED_SHA256 and VERSION from the caller.
# Expensive, read-only with respect to the selected ZIP; runs offline tests.
check-release:
	PYTHON="$(PYTHON)" RELEASE_ZIP="$(RELEASE_ZIP)" EXPECTED_SHA256="$(EXPECTED_SHA256)" VERSION="$(VERSION)" bash tools/run_release_checks.sh
