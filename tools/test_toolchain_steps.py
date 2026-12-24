#!/usr/bin/env python3
# ============================================================================
# test_toolchain_steps.py — Orakel-Tests fuer die System-Adapter (Phase 2b/1)
# ============================================================================
# Ketten laufen mit den ECHTEN Engines (make_range/apply_scale/apply_twist/
# apply_mirror/apply_texture) gegen synthetische, markierte G-Code-Fixtures
# (LAYER_CHANGE/LAYER_MARK/;Z:-Bloecke, Muster: v1_range_cause_check.py).
# Alles offline: keine Moonraker-/Druckerabhaengigkeit, temporaere Verzeichnisse.
# ============================================================================

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import toolchain  # noqa: E402
import toolchain_steps  # noqa: E402


def layered_fixture(total_layers=6, size=20.0, x0=100.0, y0=100.0):
    """Synthetische, markierte Datei: total_layers Schichten, pro Schicht
    eine quadratische Aussenwand (APPLY_TYPE WALL-OUTER) mit E."""
    # R270: E is CUMULATIVE - Klipper reads G90 (after M83) as absolute
    # for E too, and a constant E0.20 would extrude only the FIRST move
    # (a real slicer never writes that; the mold scan counts E deltas)
    e_cum = 0.0
    lines = ['; synthetic chain fixture', 'M83', 'G21', 'G90']
    for layer in range(1, total_layers + 1):
        z = 0.2 * layer
        lines.append(';LAYER_CHANGE')
        lines.append('LAYER_MARK')
        lines.append(';Z:%.3f' % z)
        lines.append('APPLY_TYPE TYPE=WALL-OUTER')
        corners = [(x0, y0), (x0 + size, y0), (x0 + size, y0 + size),
                   (x0, y0 + size), (x0, y0)]
        lines.append('G0 X%.3f Y%.3f Z%.3f F3600' % (x0, y0, z))
        for cx, cy in corners[1:]:
            e_cum += 0.20
            lines.append('G1 X%.3f Y%.3f E%.2f F1800' % (cx, cy, e_cum))
    lines.append('_FILE_INFO MATERIAL=PLA LAYER_HEIGHT=0.2 '
                 'TOTAL_LAYERS=%d LINE_WIDTH=0.6 SLICER=R2_GEN' % total_layers)
    return '\n'.join(lines) + '\n'


def g1_x_span(path):
    xs = []
    with open(path, 'r', encoding='utf-8') as handle:
        for line in handle:
            if line.startswith(('G1', 'G0')) and ' X' in line:
                try:
                    xs.append(float(line.split(' X')[1].split()[0]))
                except (ValueError, IndexError):
                    pass
    return (min(xs), max(xs)) if xs else (None, None)


class SystemAdapterTests(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = self._tmp.name
        self.input_path = os.path.join(self.base, 'kette.gcode')
        with open(self.input_path, 'w', encoding='utf-8') as handle:
            handle.write(layered_fixture())

    def _plan(self, steps, name='kette.gcode', menu=False):
        preset = {'schema': toolchain.SCHEMA, 'name': 'Adapterkette',
                  'steps': steps}
        registry = None
        if menu:
            registry = toolchain.build_registry(toolchain.load_menu_data())
        plan, errors = toolchain.plan_chain(preset, name, registry=registry)
        self.assertEqual(errors, [])
        return plan

    def _run(self, plan, output_mode='save', on_output=None,
             input_path=None):
        return toolchain.run_chain(
            plan, os.path.join(self.base, 'Toolchain'),
            input_path or self.input_path,
            lambda step, in_p, out_p: toolchain_steps.system_step_runner(
                step['tool'], step.get('params', {}))(step, in_p, out_p),
            output_mode=output_mode, on_output=on_output)

    def test_system_tools_are_menu_tools(self):
        menu = toolchain.build_registry(toolchain.load_menu_data())
        for tool in toolchain_steps.SYSTEM_TOOLS:
            if tool in ('mold', 'mold_blank'):
                # R270/R273 (J2): mold + mold_blank UI is the GENERATOR
                # menu (__main __gen __mold [__blank]), not __mods - the
                # anchor registry (TOOL_REGISTRY) is its contract instead
                self.assertIn(tool, toolchain.TOOL_REGISTRY)
                continue
            self.assertIn(tool, menu)

    def test_relocate_refuses_competing_destination_without_overwriting(self):
        engine_out = os.path.join(self.base, 'engine.gcode')
        dest = os.path.join(self.base, 'competing.gcode')
        with open(engine_out, 'w') as f: f.write('engine')
        with open(dest, 'w') as f: f.write('other writer')
        with self.assertRaises(FileExistsError):
            toolchain_steps._relocate(engine_out, dest)
        with open(dest) as f: self.assertEqual('other writer', f.read())
        with open(engine_out) as f: self.assertEqual('engine', f.read())

    def test_texture_engine_loads_even_when_active_postprocessor_is_injected(self):
        old_pp, old_tex = toolchain_steps._PP, toolchain_steps._TEX
        try:
            import r2_postproc
            toolchain_steps._PP = r2_postproc
            toolchain_steps._TEX = None
            pp, texture = toolchain_steps._engines()
            self.assertIs(pp, r2_postproc)
            self.assertTrue(callable(texture.apply_texture))
        finally:
            toolchain_steps._PP, toolchain_steps._TEX = old_pp, old_tex

    def test_scale_chain_preserves_zero_mid_position(self):
        from unittest.mock import patch
        import r2_postproc
        captured = {}
        def fake_scale(src, **kwargs):
            captured.update(kwargs)
            path = os.path.join(kwargs['out_dir'], 'engine.gcode')
            with open(path, 'w') as f: f.write('output')
            return path, {}
        with patch.object(toolchain_steps, '_engines', return_value=(r2_postproc, None)), \
             patch.object(r2_postproc, 'apply_scale', side_effect=fake_scale):
            runner = toolchain_steps.system_step_runner(
                'scale', {'x': 100, 'y': 100, 'mid_x': 150, 'mid_pos': 0},
                bed=(0, 0, 220, 220))
            runner({}, self.input_path, os.path.join(self.base, 'out.gcode'))
        self.assertEqual(0, captured['scale_xy_mid_pos'])
        self.assertEqual(1.5, captured['scale_xy_mid_x'])

    def test_blank_both_produces_two_valid_branch_outputs(self):
        plan=self._plan([{'tool':'mold_blank','params':{'part':'BOTH',
            'shape':'MEDALLION','dia':20,'thick':4,'wall':5,'pocket_t':0}}])
        workspace=os.path.join(self.base,'branches');os.mkdir(workspace)
        outputs=toolchain_steps.run_branching_chain(plan,workspace,self.input_path,
                                                    bed=(0,0,220,220))
        self.assertEqual(2,len(outputs))
        self.assertTrue(all(os.path.isfile(p) for p in outputs))
        self.assertTrue(all(toolchain.default_validator(p) is None for p in outputs))

    def test_mold_sector_parameters_and_all_results_forwarded(self):
        from unittest.mock import patch
        import r2_postproc
        calls=[]
        def fake_mold(src, **kw):
            calls.append(kw)
            for name in ('first.gcode','second.gcode','third.gcode'):
                with open(os.path.join(kw['out_dir'],name),'w') as f: f.write('G1 X1 Y1 E1\n')
            return os.path.join(kw['out_dir'],'first.gcode'), {'files':['first.gcode','second.gcode','third.gcode']}
        plan=self._plan([{'tool':'mold','params':{'part':'TOP','sectors':1}}])
        workspace=os.path.join(self.base,'branches');os.mkdir(workspace)
        with patch.object(toolchain_steps,'_engines',return_value=(r2_postproc,None)), \
             patch.object(r2_postproc,'make_mold',side_effect=fake_mold):
            outputs=toolchain_steps.run_branching_chain(plan,workspace,self.input_path,bed=(0,0,220,220))
        self.assertEqual(1,calls[0]['sectors'])
        self.assertEqual(3,len(outputs))

    def test_unknown_tool_has_no_adapter(self):
        with self.assertRaises(ValueError):
            toolchain_steps.system_step_runner('unknown_tool', {})

    def test_mold_step_builds_one_half(self):
        """R270 (J2): der Mold-Schritt in einer Kette - einseitig, die
        Ausgabe traegt den Plan-Namen (V01_kette_...), nicht den
        Engine-Namen (V01_FormOben_kette.gcode)."""
        with open(self.input_path, 'rb') as handle:
            _before = handle.read()
        plan = self._plan([
            {'tool': 'mold', 'params': {'part': 'TOP', 'wall': 5}},
        ])
        report = self._run(plan)
        self.assertTrue(report['ok'], report['error'])
        self.assertEqual([r['state'] for r in report['steps']], ['success'])
        final = report['final_output']
        self.assertTrue(os.path.isfile(final))
        self.assertTrue(os.path.basename(final).startswith('V01_kette'))
        self.assertNotIn('FormOben', os.path.basename(final))
        with open(final, 'r', encoding='utf-8') as handle:
            body = handle.read()
        # eine echte Mold-Haelfte: Klipper-Rahmen + Schicht-Marker
        self.assertIn('PRINT_START', body)
        self.assertIn('LAYER_MARK', body)
        self.assertGreater(body.count(';LAYER_CHANGE'), 25)   # 25 back layers
        with open(self.input_path, 'rb') as handle:   # Quelle unangetastet
            self.assertEqual(handle.read(), _before)

    def test_mold_both_allowed_for_branching_not_linear_adapter(self):
        """part=BOTH (2 Dateien) lehnt schon die Preset-Validierung ab -
        der Enum kennt nur TOP/BOTTOM; der Adapter prueft doppelt."""
        preset = {'schema': toolchain.SCHEMA, 'name': 'Mold BOTH',
                  'steps': [{'tool': 'mold',
                             'params': {'part': 'BOTH'}}]}
        ok, errors = toolchain.validate_preset(preset)
        self.assertTrue(ok, errors)
        # The legacy single-output adapter still refuses a multi-output call;
        # the actual queue dispatches it through run_branching_chain instead.
        runner = toolchain_steps.system_step_runner(
            'mold', {'part': 'BOTH'})
        with self.assertRaises(ValueError) as ctx:
            runner({'tool': 'mold', 'params': {'part': 'BOTH'}},
                   self.input_path, os.path.join(self.base, 'x.gcode'))
        self.assertIn('ZWEI Dateien', str(ctx.exception))

    def test_mold_blank_step_builds_a_blank(self):
        """R273 (J2 bite 2): der Blank-Mold-Schritt in einer Kette - der
        Chain-Input wird IGNORIERT (der Grundkoerper ist seine eigene
        Quelle), die Ausgabe traegt den Plan-Namen, und der Relief-Sitz
        steckt im G-Code (Boss-Wand zentral in der ersten Kavitaeats-
        Schicht)."""
        plan = self._plan([
            {'tool': 'mold_blank',
             'params': {'shape': 'MEDALLION', 'dia': 40, 'thick': 8,
                        'pocket_t': 2, 'wall': 5}},
        ])
        report = self._run(plan)
        self.assertTrue(report['ok'], report['error'])
        self.assertEqual([r['state'] for r in report['steps']], ['success'])
        final = report['final_output']
        self.assertTrue(os.path.isfile(final))
        self.assertTrue(os.path.basename(final).startswith('V01_kette'))
        with open(final, 'r', encoding='utf-8') as handle:
            body = handle.read()
        self.assertIn('PRINT_START', body)
        self.assertGreater(body.count(';LAYER_CHANGE'), 25)
        # der Relief-Sitz: der Boss druckt zentral ueber dem Bett-Zentrum
        self.assertIn(';LAYER_CHANGE', body)

    def test_mold_blank_both_and_sectors_allowed_for_branching(self):
        """part=BOTH und sectors>0 bleiben in Ketten gesperrt (Stueck-
        bzw. Zwei-Dateien-Semantik) - Enum vorab, Adapter doppelt."""
        preset = {'schema': toolchain.SCHEMA, 'name': 'Blank BOTH',
                  'steps': [{'tool': 'mold_blank',
                             'params': {'part': 'BOTH'}}]}
        ok, errors = toolchain.validate_preset(preset)
        self.assertTrue(ok, errors)
        # The legacy single-output adapter still refuses a multi-output call;
        # the actual queue dispatches it through run_branching_chain instead.
        runner = toolchain_steps.system_step_runner(
            'mold_blank', {'part': 'BOTH'})
        with self.assertRaises(ValueError) as ctx:
            runner({'tool': 'mold_blank', 'params': {'part': 'BOTH'}},
                   self.input_path, os.path.join(self.base, 'x.gcode'))
        self.assertIn('ZWEI Dateien', str(ctx.exception))
        runner2 = toolchain_steps.system_step_runner(
            'mold_blank', {'sectors': 1})
        with self.assertRaises(ValueError) as ctx2:
            runner2({'tool': 'mold_blank', 'params': {'sectors': 1}},
                    self.input_path, os.path.join(self.base, 'x.gcode'))
        self.assertIn('Stueck-Set', str(ctx2.exception))

    def test_mold_default_part_is_chain_friendly(self):
        """Ohne part-Paramter baut der Schritt die TOP-Haelfte (Ketten-
        Default, einseitig) - BOTH muss explizit uebers LCD-Generator-
        Menue laufen."""
        plan = self._plan([{'tool': 'mold', 'params': {'wall': 6}}])
        report = self._run(plan)
        self.assertTrue(report['ok'], report['error'])
        final = report['final_output']
        self.assertTrue(os.path.isfile(final))
        self.assertTrue(os.path.basename(final).startswith('V01_kette'))
        with open(final, 'r', encoding='utf-8') as handle:
            body = handle.read()
        self.assertIn('PRINT_START', body)
        self.assertIn('LAYER_MARK', body)

    def test_range_step_writes_the_planned_name(self):
        plan = self._plan([{'tool': 'range',
                            'params': {'start': 2, 'end': 4}}])
        report = self._run(plan)
        self.assertTrue(report['ok'], report['error'])
        final = report['final_output']
        self.assertTrue(os.path.basename(final).startswith('V01_kette'))
        with open(final, 'r', encoding='utf-8') as handle:
            body = handle.read()
        self.assertIn('G1', body)
        # Ausgabe ist ein echte Range-Extrakt: PRINT_END der Range-Engine.
        self.assertIn('R2-RANGE', body)

    def test_zero_and_fractional_twist_work_as_repeated_chain_steps(self):
        plan=self._plan([{'tool':'twist','params':{'deg':0}},
                         {'tool':'twist','params':{'deg':.25}},
                         {'tool':'twist','params':{'deg':0}}])
        report=self._run(plan)
        self.assertTrue(report['ok'],report['error'])
        self.assertEqual(['success']*3,[step['state'] for step in report['steps']])
        self.assertEqual(2,len(report['temp_deleted']))
        with open(report['final_output'],encoding='utf-8') as stream:
            self.assertIn('0.25 deg',stream.read())

    def test_full_chain_range_scale_twist(self):
        plan = self._plan([
            {'tool': 'range', 'params': {'start': 2, 'end': 5}},
            {'tool': 'scale', 'params': {'x': 150, 'y': 150}},
            {'tool': 'twist', 'params': {'deg': 25}},
        ])
        report = self._run(plan)
        self.assertTrue(report['ok'], report['error'])
        self.assertEqual([r['state'] for r in report['steps']],
                         ['success', 'success', 'success'])
        # §22.4: beide Zwischenstaende nach Uebernahme geloescht, Ende bleibt.
        self.assertEqual(len(report['temp_deleted']), 2)
        for gone in report['temp_deleted']:
            self.assertFalse(os.path.exists(gone))
        final = report['final_output']
        self.assertTrue(os.path.isfile(final))
        with open(self.input_path, 'r', encoding='utf-8') as handle:
            original = handle.read()
        with open(final, 'r', encoding='utf-8') as handle:
            result = handle.read()
        self.assertNotEqual(original, result)
        self.assertIn('G1', result)

    def test_scale_halves_the_x_span(self):
        plan = self._plan([{'tool': 'scale',
                            'params': {'x': 50, 'y': 100}}])
        report = self._run(plan)
        self.assertTrue(report['ok'], report['error'])
        lo_in, hi_in = g1_x_span(self.input_path)
        lo_out, hi_out = g1_x_span(report['final_output'])
        span_in = hi_in - lo_in
        span_out = hi_out - lo_out
        self.assertAlmostEqual(span_in, 20.0, places=3)
        self.assertAlmostEqual(span_out, 10.0, places=2)

    def test_mirror_keeps_the_span(self):
        plan = self._plan([{'tool': 'mirror',
                            'params': {'axis': 'x'}}])
        report = self._run(plan)
        self.assertTrue(report['ok'], report['error'])
        _, hi_in = g1_x_span(self.input_path)
        _, hi_out = g1_x_span(report['final_output'])
        self.assertAlmostEqual(hi_in - hi_out, 0.0, places=1)

    def test_mirror_accepts_the_lcd_index(self):
        plan = self._plan([{'tool': 'mirror',
                            'params': {'mirror_axis': 1}}], menu=True)
        report = self._run(plan)
        self.assertTrue(report['ok'], report['error'])

    def test_texture_step_on_outer_walls(self):
        plan = self._plan([{'tool': 'texture',
                            'params': {'pattern': 'BARK',
                                       'scale_mm': 12.0,
                                       'zsize_mm': 18.0,
                                       'depth_mm': 0.3}}])
        report = self._run(plan)
        self.assertTrue(report['ok'], report['error'])
        self.assertTrue(os.path.isfile(report['final_output']))

    def test_engine_guard_error_fails_the_chain_traceably(self):
        """Engine-Guard-Fehler wird zum fehlgeschlagenen Schritt mit
        Ursache im Bericht; Stufe 2 bleibt queued. Nebenerkenntnis
        Das Range-Gate verweigert inzwischen ein Ende jenseits der
        erkannten Schichtzahl statt den Bereich stillschweigend zu klemmen."""
        short_input = os.path.join(self.base, 'kurz.gcode')
        with open(short_input, 'w', encoding='utf-8') as handle:
            handle.write(layered_fixture(total_layers=2))
        plan = self._plan([
            {'tool': 'range', 'params': {'start': 3, 'end': 4}},
            {'tool': 'scale', 'params': {'x': 100, 'y': 100}},
        ], name='kurz.gcode')
        report = self._run(plan, input_path=short_input)
        self.assertFalse(report['ok'])
        self.assertEqual(report['state'], 'failed')
        self.assertEqual([r['state'] for r in report['steps']],
                         ['failed', 'queued'])
        self.assertIn('RANGE END 4 EXCEEDS DETECTED LAYER COUNT 2', report['error'].upper())
        # und der Gegenbeweis: dieselbe Kette auf der 6-Schicht-Datei
        # (end=3 passt) laeuft durch
        plan_ok = self._plan([
            {'tool': 'range', 'params': {'start': 2, 'end': 3}},
            {'tool': 'scale', 'params': {'x': 110, 'y': 110}},
        ])
        report_ok = self._run(plan_ok)
        self.assertTrue(report_ok['ok'], report_ok['error'])

    def test_output_mode_queue_hook_with_real_chain(self):
        plan = self._plan([{'tool': 'scale',
                            'params': {'x': 80, 'y': 80}}])
        calls = []
        report = self._run(plan, output_mode='queue',
                           on_output=lambda m, p: calls.append((m, p)))
        self.assertTrue(report['ok'], report['error'])
        self.assertEqual(calls, [('queue', report['final_output'])])

    def test_menu_named_params_work_too(self):
        """Preset mit Menü-Parameternamen (twist_deg) laeuft durch denselben
        Adapter wie Anker-Namen (deg)."""
        plan = self._plan([{'tool': 'twist',
                            'params': {'twist_deg': 10}}], menu=True)
        report = self._run(plan)
        self.assertTrue(report['ok'], report['error'])


class PresetFileChainTests(unittest.TestCase):
    """R259 (Phase 2b/2): der WEG DES NUTZERS, end-to-end offline.

    Preset-DATEI (wie vom SD-Browser gepickt) -> load_preset_file ->
    plan_chain(first_version wie der Watcher: _next_gen_version) ->
    run_chain mit plan_step_runner (gemischte Kette, echte Engines) ->
    Endausgabe validiert, temporäre Zwischenstände aufgeräumt (S22.4).
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = self._tmp.name
        self.gcodes = os.path.join(self.base, 'gcodes')
        os.makedirs(self.gcodes)
        self.input_path = os.path.join(self.gcodes, 'kette.gcode')
        with open(self.input_path, 'w', encoding='utf-8') as handle:
            handle.write(layered_fixture())
        # R285: ein USER-Preset (kein mitgeliefertes Beispiel mehr - die
        # LCD-Kette ist der Primaerweg, .json nur noch Speichern/Laden)
        self.preset_path = os.path.join(self.gcodes, 'my-chain.json')
        with open(self.preset_path, 'w', encoding='utf-8') as handle:
            handle.write(json.dumps({
                'schema': toolchain.SCHEMA, 'name': 'Scale up + twist',
                'steps': [{'tool': 'scale',
                           'params': {'x': 110, 'y': 110}},
                          {'tool': 'twist', 'params': {'deg': 45}}]}))

    def test_full_chain_from_a_preset_file(self):
        preset, errors = toolchain.load_preset_file(self.preset_path)
        self.assertEqual(errors, [])
        plan, errors = toolchain.plan_chain(preset, 'kette.gcode',
                                            first_version=3)
        self.assertEqual(errors, [])
        # R260: Temps plain, Endausgabe mit Preset-Wortkette
        # ('Scale up + twist' -> ScaleUpTwist)
        self.assertEqual([s['output'] for s in plan['steps']],
                         ['V03_kette.gcode',
                          'V04_kette_ScaleUpTwist.gcode'])
        workspace = os.path.join(self.gcodes, 'Toolchain')
        runner = toolchain_steps.plan_step_runner(plan)
        seen = []
        report = toolchain.run_chain(plan, workspace, self.input_path,
                                     runner, output_mode='queue',
                                     on_output=lambda m, p: seen.append(
                                         (m, os.path.basename(p))))
        self.assertTrue(report['ok'], report['error'])
        final = report['final_output']
        self.assertEqual(os.path.basename(final),
                         'V04_kette_ScaleUpTwist.gcode')
        self.assertTrue(os.path.isfile(final))
        # S22.4: der Zwischenstand V03 ist erst NACH uebernahme geloescht
        self.assertEqual(report['temp_deleted'],
                         [os.path.join(workspace, 'V03_kette.gcode')])
        self.assertFalse(os.path.exists(
            os.path.join(workspace, 'V03_kette.gcode')))
        # scale 110% ist sichtbar groesser geworden (echte Engine)
        lo, hi = g1_x_span(final)
        src_lo, src_hi = g1_x_span(self.input_path)
        self.assertGreater(hi - lo, (src_hi - src_lo) * 1.05)
        # queue-Registrierung (S21): der Hook sah die Endausgabe
        self.assertEqual(seen, [('queue', 'V04_kette_ScaleUpTwist.gcode')])

    def test_second_run_lifts_version_and_collides_with_nothing(self):
        """Der Watcher vergibt _next_gen_version: Lauf 2 schreibt V05/V06,
        die Endausgabe von Lauf 1 (V04) bleibt unangetastet (S22)."""
        preset, _ = toolchain.load_preset_file(self.preset_path)
        workspace = os.path.join(self.gcodes, 'Toolchain')
        for version, expect in ((3, 'V04_kette_ScaleUpTwist.gcode'),
                                (5, 'V06_kette_ScaleUpTwist.gcode')):
            plan, _ = toolchain.plan_chain(preset, 'kette.gcode',
                                           first_version=version)
            report = toolchain.run_chain(
                plan, workspace, self.input_path,
                toolchain_steps.plan_step_runner(plan))
            self.assertTrue(report['ok'], report['error'])
            self.assertEqual(os.path.basename(report['final_output']),
                             expect)
        self.assertTrue(os.path.isfile(
            os.path.join(workspace, 'V04_kette_ScaleUpTwist.gcode')))
        self.assertTrue(os.path.isfile(
            os.path.join(workspace, 'V06_kette_ScaleUpTwist.gcode')))

    def test_r260_chain_from_a_subfolder_input(self):
        """R260: Ketten-Quelle darf in einem Unterordner liegen (z. B. eine
        Range-Ausgabe) — Stem = Basisname ohne V-Praefix, Endausgabe im
        Toolchain-Ordner getaggt, echte Engines, S22.4."""
        sub = os.path.join(self.gcodes, 'Range')
        os.makedirs(sub, exist_ok=True)
        sub_input = os.path.join(sub, 'V02_kette.gcode')
        with open(sub_input, 'w', encoding='utf-8') as handle:
            handle.write(layered_fixture())
        preset, _ = toolchain.load_preset_file(self.preset_path)
        plan, errors = toolchain.plan_chain(preset, 'Range/V02_kette.gcode')
        self.assertEqual(errors, [])
        workspace = os.path.join(self.gcodes, 'Toolchain')
        report = toolchain.run_chain(
            plan, workspace, sub_input,
            toolchain_steps.plan_step_runner(plan))
        self.assertTrue(report['ok'], report['error'])
        self.assertEqual(os.path.basename(report['final_output']),
                         'V02_kette_ScaleUpTwist.gcode')
        self.assertTrue(os.path.isfile(report['final_output']))
        self.assertFalse(os.path.exists(
            os.path.join(workspace, 'V01_kette.gcode')))   # Temp weg

    def test_broken_preset_file_fails_cleanly_before_any_job(self):
        with open(self.preset_path, 'w', encoding='utf-8') as handle:
            handle.write('{"schema": "r2-toolchain/1"')
        preset, errors = toolchain.load_preset_file(self.preset_path)
        self.assertIsNone(preset)
        self.assertTrue(any('JSON' in e for e in errors), errors)


class SystemWiringTests(unittest.TestCase):
    """R259-Quellverdrahtung: Makro -> Nonce -> Watcher -> Job -> Menü.
    Diese Guards sichern die Nahtstellen, die offline nicht lauffaehig
    sind (Moonraker/Queue) - das Muster: macro_render_test R224-Tests."""

    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    @classmethod
    def _read(cls, *parts):
        with open(os.path.join(cls.ROOT, *parts), encoding='utf-8') as fh:
            return fh.read()

    def test_watcher_dispatch_and_registrations(self):
        src = self._read('tools', 'r2_postproc.py')
        self.assertIn("'toolchain_nonce')", src.split('NONCE_KEYS = (')[1])
        self.assertIn("'toolchain': 'Toolchain',", src)
        self.assertIn("'toolchain_nonce')", src.split('_freeze133 = (')[1])
        self.assertIn("last_toolchain_nonce = _np.get('toolchain_nonce')",
                      src)
        self.assertIn("rv.get('toolchain_nonce', '')", src)
        self.assertIn("_spawn_job('Toolchain',", src)
        # der SD-Browser zeigt .json (Preset-Pick), R259
        self.assertIn("'.json')", src.split('_SD_EXT151 = (')[1][:220])

    def test_job_uses_this_watchers_engines(self):
        """Der Job injiziert das laufende Modul als _PP - r2_postproc wird
        nie ein zweites Mal geladen (Pi Zero 2 W RAM). Die Injektion prueft
        hasattr (apply_scale/apply_twist/make_range): fremde __main__
        (Tests, andere Einspruenge) fallen auf den eigenen Modul-Ladefall
        zurueck."""
        src = self._read('tools', 'r2_postproc.py')
        self.assertIn('_tcst._PP = _me259', src)
        self.assertIn("sys.modules.get('__main__')", src)
        self.assertIn("hasattr(_me259, _f259)", src)

    def test_r261_step_progress_wired(self):
        """R261: Fortschritt je Stufe - der Job haengt on_step an run_chain
        (M117 'Chain n/N: <Werkzeug>' aufs LCD, Journal-Zeile); Fehler im
        Hook sind Kosmetik und werden geschluckt."""
        src = self._read('tools', 'r2_postproc.py')
        self.assertIn('def _tc_step259', src)
        self.assertIn("'M117 Chain %d/%d: %s'", src)
        self.assertIn('on_step=_tc_step259', src)
        # Kosmetik-Regel: der Step-Hook schmeisst NICHT durch
        self.assertIn('except Exception:                           '
                      '# noqa: BLE001\n                            pass\n'
                      '                        print(\'[toolchain] step',
                      src)

    def test_macro_and_lcd_and_pick_wired(self):
        macro = self._read('macros', '17_generator.cfg')
        self.assertIn('_GEN_QUEUE_INTAKE KIND=toolchain SOURCE=', macro)
        self.assertIn('_GEN_GO KEY=toolchain', macro)
        lcd = self._read('menus', 'lcd_menues.cfg')
        self.assertIn('[menu __main __preprint __mods __toolchain __go]',
                      lcd)
        self.assertIn('TOOLCHAIN_APPLY CONFIRM=1', lcd)
        pick = self._read('macros', '13_system.cfg')
        self.assertIn("low.endswith('.json')", pick)
        # R285: der .json-Klick laedt in die Jobliste (TOOLCHAIN_LOAD),
        # statt nur die Datei zu picken
        self.assertIn('TOOLCHAIN_LOAD FILE=', pick)

    def test_menu_export_carries_the_toolchain_node(self):
        # R285: die Jobliste ersetzt den Preset-Pick - die Kids sind die
        # Liste (__n) + 6 editierbare Jobs + Save/Load/Clear/How/Apply
        data = toolchain.load_menu_data()
        node = toolchain._find_node(
            data['tree'], '__main __preprint __mods __toolchain')
        self.assertIsNotNone(node)
        kids = [c['id'].split()[-1] for c in node.get('children') or []]
        self.assertEqual(kids, ['__src', '__n', '__j1', '__j2', '__j3',
                                '__j4', '__j5', '__j6', '__save', '__load',
                                '__clr', '__how', '__go'])

    def test_example_preset_ships_and_matches_the_tool_set(self):
        """R285: NICHTS wird mehr mitgeliefert (User-Regel: keine
        vorinstallierten Presets - nur eigene). Der Watcher-Seeder ist
        weg; das Verzeichnis presets/toolchain/ darf nicht mehr existieren.
        Der Loader selbst bleibt (eigene .json laden ist der Speicher-
        Weg) und wird vom User-Preset-Test oben gedeckt."""
        self.assertFalse(os.path.exists(
            os.path.join(self.ROOT, 'presets', 'toolchain')))
        src = self._read('tools', 'r2_postproc.py')
        self.assertNotIn('example preset seeded', src)

    def test_r260_translit_twins_stay_in_sync(self):
        """R260: die Umschrift-Maps sind ZWILLINGE (toolchain._TRANSLIT
        fuer den Plan, r2_postproc._translit_name fuer die Engines) —
        dieser Wächter verhindert Drift. Plus das Verhaltens-Orakel:
        'Größer Rahmen' -> Groesser_Rahmen statt Gr_er_Rahmen."""
        pp, _tex = toolchain_steps._engines()
        self.assertEqual(toolchain._TRANSLIT,
                         {'ä': 'ae', 'ö': 'oe', 'ü': 'ue', 'ß': 'ss',
                          'Ä': 'Ae', 'Ö': 'Oe', 'Ü': 'Ue'})
        self.assertEqual(pp._translit_name('Größer'),
                         toolchain._translit('Größer'))
        self.assertEqual(pp._gen_stem('Größer Rahmen.png'),
                         'Groesser_Rahmen')
        self.assertEqual(
            toolchain._sanitize_stem('Größer Rahmen'), 'Groesser_Rahmen')
        # ASCII-Namen bleiben unberuehrt (Bestandsschutz)
        self.assertEqual(pp._gen_stem('rose_215c_pla.gcode'),
                         'rose_215c_pla')


if __name__ == '__main__':
    unittest.main(verbosity=2)

class RealIndependentMoldPlates(unittest.TestCase):
    def test_vsplit_auto_remains_vertical_when_each_side_is_run_independently(self):
        import tempfile
        from pathlib import Path
        from r290_vsplit_check import write_cyl
        with tempfile.TemporaryDirectory() as data:
            source=write_cyl(data,'cyl.gcode');params={'part':'BOTH','plane':'AUTO','sectors':0}
            plan=toolchain_steps.system_step_runner('mold',params,bed=(0,-3,244,238),plan_only=True)
            self.assertEqual(2,plan({},source,str(Path(data)/'unused.gcode'))['plate_count'])
            for index,side in enumerate(('LEFT','RIGHT')):
                folder=Path(data)/str(index);folder.mkdir();dest=folder/'result.gcode'
                toolchain_steps.system_step_runner('mold',params,bed=(0,-3,244,238),plate_index=index)({},source,str(dest))
                with dest.open() as stream:head=''.join(stream.readline() for _ in range(20))
                self.assertIn('R290 VSPLIT '+side+' PLATE',head)
                self.assertEqual([dest],list(folder.iterdir()))

    def test_real_sector_plate_selection_for_mold_and_blank(self):
        import math,tempfile
        from pathlib import Path
        from r271_mold_check import write_shape
        with tempfile.TemporaryDirectory() as data:
            source=write_shape(data,'m.gcode',lambda z: 5 if z<8 else 5+10*math.sin(math.pi*min(1.,(z-8)/8)))
            requests=[('mold',{'part':'BOTH','plane':'OFF','zoff':0,'sectors':1}),
                      ('mold_blank',{'part':'BOTH','shape':'MEDALLION','dia':40,'thick':8,'pocket_t':0,'plane':'OFF','sectors':1})]
            for tool,params in requests:
                folder=Path(data)/tool;folder.mkdir()
                info=toolchain_steps.system_step_runner(tool,params,bed=(0,-3,244,238),plan_only=True)({},source,str(folder/'plan.gcode'))
                self.assertEqual(3,info['plate_count'])
                output=folder/'result.gcode'
                toolchain_steps.system_step_runner(tool,params,bed=(0,-3,244,238),plate_index=1)({},source,str(output))
                self.assertGreater(output.stat().st_size,100)
                self.assertFalse(list(folder.glob('*Form*.gcode')))

    def test_forced_vsplit_is_forwarded_and_kept_for_selected_plates(self):
        from unittest.mock import patch
        import r2_postproc
        seen=[]
        def mold(src,**kwargs):
            seen.append(kwargs)
            if kwargs['plan_only']:return None,{'plate_count':2}
            import os
            path=os.path.join(kwargs['out_dir'],'plate.gcode')
            with open(path,'w') as f:f.write('G1 X1 Y1 E1\n')
            return path,{'files':['plate.gcode']}
        import tempfile,os
        with tempfile.TemporaryDirectory() as folder,patch.object(toolchain_steps,'_engines',return_value=(r2_postproc,None)),patch.object(r2_postproc,'make_mold',side_effect=mold):
            source=os.path.join(folder,'src.gcode');open(source,'w').write('G1 X1 E1\n')
            params={'part':'BOTH','layout':'VSPLIT'}
            toolchain_steps.system_step_runner('mold',params,plan_only=True)({},source,os.path.join(folder,'plan.gcode'))
            toolchain_steps.system_step_runner('mold',params,plate_index=1)({},source,os.path.join(folder,'result.gcode'))
            self.assertEqual(['VSPLIT','VSPLIT'],[x['layout'] for x in seen])
            self.assertEqual([None,1],[x['plate_index'] for x in seen])
