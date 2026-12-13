#!/usr/bin/env python3
"""Legacy import/CLI entry point for the single r2_postproc implementation.

Execute the canonical source in this module's own namespace. This preserves
private attributes, monkeypatching and independently loaded module state for
existing callers, unlike a star import. The file must remain beside the engine.
"""
from importlib.util import spec_from_file_location as _compat_spec
from pathlib import Path as _CompatPath

R2_POSTPROC_COMPAT_SHIM = 1
__file__ = str(_CompatPath(__file__).resolve().with_name('r2_postproc.py'))
# The normal Python loader can reuse the canonical bytecode cache, avoiding a
# full source compilation on every legacy import on a memory-constrained Pi.
_compat_loader = _compat_spec('r2_postproc', __file__).loader
exec(_compat_loader.get_code('r2_postproc'), globals())
