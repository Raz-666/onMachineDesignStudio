#!/usr/bin/env python3
"""Read-only source inventory, NOT a calibration acceptance/runtime verifier."""
import configparser
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
CASES = (
    ('Flow', 'flow', 'FLOW_PRINT_CREATE', '_FLOW_SD_BEGIN', 'FLOW_CAL_APPLY', 'flow_cal_result'),
    ('Smooth', 'smooth', 'SMOOTH_PRINT_CREATE', '_SMOOTH_SD_BEGIN', 'SMOOTH_SD_RESULT', 'smooth_sd_result'),
    ('PA', 'pa', 'PA_PRINT_CREATE', '_PA_SD_BEGIN', 'PA_SD_RESULT', 'pa_sd_result'),
    ('Retract', 'retract', 'RETRACT_PRINT_CREATE', '_RETRACT_SD_BEGIN', 'RETRACT_SD_RESULT', 'retract_sd_result'),
    ('Temp', 'temp', 'TEMP_PRINT_CREATE', '_TEMP_SD_BEGIN', 'TEMP_SD_RESULT', 'temp_sd_result'),
    ('Iron', 'iron', 'IRON_PRINT_CREATE', '_IRON_SD_BEGIN', 'IRON_SD_RESULT', 'iron_sd_result'),
)


def inventory(root=ROOT):
    root = Path(root)
    config = configparser.RawConfigParser(interpolation=None)
    path = 'macros/12_maintenance.cfg'
    raw = (root / path).read_bytes()
    config.read_string(raw.decode())
    rows = []
    sources = {path: hashlib.sha256(raw).hexdigest()}
    menu = (root / 'menus/lcd_menues.cfg').read_text()
    sources['menus/lcd_menues.cfg'] = hashlib.sha256(menu.encode()).hexdigest()
    for tool, stem, create, begin, result, key in CASES:
        names = (create, begin, result)
        bodies = {n: config.get('gcode_macro ' + n, 'gcode') for n in names}
        if tool in ('Smooth', 'PA', 'Retract', 'Temp', 'Iron'):
            bodies[result] += '\n' + config.get('gcode_macro _' + tool.upper() + '_SD_CONTEXT', 'gcode')
        if tool == 'Flow':
            bodies[result] += '\n' + config.get('gcode_macro _FLOW_CAL_CONTEXT', 'gcode')
        producer = 'tools/r2_' + stem + '_sd.py'
        sources[producer] = hashlib.sha256((root / producer).read_bytes()).hexdigest()
        # Literal key names only: deliberately no template evaluation, imports
        # of generators, inferred transitive guarantees, or machine commands.
        assignments = [line for line in bodies[begin].splitlines()
                       if 'SET_GCODE_VARIABLE ' in line and 'VARIABLE=' + stem + '_result ' in line]
        fields = sorted(set(re.findall(r"'([a-z_]+)'\s*:", '\n'.join(assignments))))
        commands = re.findall(r'^\s*([A-Z][A-Z0-9_]+)(?:\s|$)', bodies[result], re.M)
        rows.append(dict(tool=tool, create=create, begin=begin, result=result,
                         storage_key=key, producer=producer,
                         result_model='manual_wall_measurement' if tool == 'Flow' else 'completed_sd_sweep',
                         stored_sweep_fields=fields,
                         direct_result_commands=sorted(set(commands)),
                         lcd_calls_result=bool(re.search(r'\b' + re.escape(result) + r'\b', menu)),
                         source_reads_storage_key=key in bodies[result],
                         runtime_verified=False,
                         context_validity='INDIVIDUAL_REVIEW_REQUIRED'))
    return dict(schema='r2-calibration-result-inventory/1',
                warning='Static source observations only; no runtime, context-validity or hardware acceptance.',
                source_sha256=dict(sorted(sources.items())), tools=rows,
                next_contract='C39-13: result context/provenance and stale-result rejection across material/hardware changes')


if __name__ == '__main__':
    print(json.dumps(inventory(), ensure_ascii=False, sort_keys=True, indent=2))
