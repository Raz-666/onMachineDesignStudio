#!/usr/bin/env python3
"""Reproducible, process-owned source/tagged fixtures for PDF measurements.

No generated samples need to be present in the checkout. Both documents use
exactly the same synthetic slicer corpus and the current real postprocessor.
"""
from pathlib import Path
import shutil


def make_statprobe_pair(directory):
    from samples.make_statprobe import build
    from r2_postproc import process

    root = Path(directory)
    root.mkdir(parents=True, exist_ok=True)
    source = root / 'statprobe.gcode'
    tagged = root / 'statprobe_tagged.gcode'
    build(str(source))
    shutil.copyfile(source, tagged)
    result = process(str(tagged))
    if result.get('skipped'):
        raise RuntimeError('Synthetic PDF sample was unexpectedly skipped')
    text = tagged.read_text(encoding='utf-8')
    if 'APPLY_TYPE TYPE=' not in text or 'LAYER_MARK' not in text:
        raise RuntimeError('PDF sample has no actual feature/layer measurements')
    return str(source), str(tagged)
