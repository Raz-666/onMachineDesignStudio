#!/usr/bin/env python3
# ============================================================================
# toolchain_steps.py — die ECHTEN System-Werkzeuge als step_runner (Phase 2b/1)
# ============================================================================
# Jeder Adapter ruft die echte Engine des Systems und überführt deren Ausgabe
# auf den vom PLAN geforderten Ausgabe-Pfad:
#
#   range   -> r2_postproc.make_range (r2_postproc.py:1937, Rückgabe out,n)
#   scale   -> r2_postproc.apply_scale (:23861, Prozent -> Faktor, sxt/syt-
#              Taper, E wird je Zug mitgerechnet, auf dem Bett zentriert)
#   twist   -> r2_postproc.apply_twist (:24186, Grad um Z)
#   mirror  -> r2_postproc.apply_mirror (:24442, Achse; LCD-Index 0=X, 1=Y —
#              lcd_menues.cfg:3981)
#   texture -> r2_texture.apply_texture (r2_texture.py:672, BUMPS-Modus mit
#              Muster/Skalen/Tiefe/Richtung/Seed; zsize=0 -> None wie im
#              Watcher, r2_postproc.py:28276)
#
# Die Engines benennen ihre Ausgaben selbst (z. B. <stem>_L10-40.gcode) —
# der Plan diktiert Vnn_<stem>.gcode. Der lineare Adapter veröffentlicht
# ohne Überschreiben mittels Hardlink und entfernt danach seinen Quellnamen. Engine-Metadaten
# Zwischenstände bleiben privat; Range überspringt die aufwendige Metadaten-
# Erstellung. Erst die finale Ausgabe bekommt Thumbnail/Metadaten vom Worker.
#
# Bewusst NICHT drin (Phase 2b/2): Watcher-Nonce, Makro, LCD, _spawn_job,
# Moonraker-Meldungen, Ausgabemodus-Registrierung. Diese Adapter sind die
# offline prüfbare Brücke zwischen run_chain() und dem System.
#
# Import der Engines ist LAZY (R91-Regel) und per importlib aus dem Repo-Pfad
# (Muster: tools/v1_range_cause_check.py::load_pp) — kein Paket nötig.
# ============================================================================

import importlib.util
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PP = None
_TEX = None

# Echte Adapter. Mehrfachausgaben laufen über run_branching_chain; die
# ältere lineare Adapter-API verarbeitet dagegen nur ein Ergebnis pro Schritt.
SYSTEM_TOOLS = ('range', 'scale', 'texture', 'twist', 'mirror', 'mold',
                  'mold_blank', 'blocks', 'cake', 'plot', 'filefix')


def _engines():
    """Lazy-Import der aktiven Engines (kostet nichts, solange nicht gebraucht)."""
    global _PP, _TEX
    if _PP is None:
        # Reuse the active watcher module so its STOP flag and yield state are
        # shared with chain steps. A second import silently created another
        # _JOB_STATE and made cooperative cancellation ineffective.
        engine = os.path.realpath(os.path.join(_ROOT, 'tools', 'r2_postproc.py'))
        for candidate in (sys.modules.get('__main__'), sys.modules.get('r2_postproc')):
            if candidate and os.path.realpath(getattr(candidate, '__file__', '') or '') == engine:
                _PP = candidate
                break
        if _PP is None:
            spec = importlib.util.spec_from_file_location('r2_postproc_steps', engine)
            _PP = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(_PP)
    if _TEX is None:
        spec2 = importlib.util.spec_from_file_location(
            'r2_texture_steps', os.path.join(_ROOT, 'tools', 'r2_texture.py'))
        _TEX = importlib.util.module_from_spec(spec2)
        spec2.loader.exec_module(_TEX)
    return _PP, _TEX


def _pick(params, *names, default=None):
    """Akzeptiert Anker-Namen (start) UND Menü-Namen (range_start)."""
    for name in names:
        if name in params and params[name] is not None:
            return params[name]
    return default


def _relocate(engine_out, out_path):
    """Engine-Ausgabe -> Plan-Pfad (Verschieben, kein Kopieren)."""
    if os.path.abspath(engine_out) != os.path.abspath(out_path):
        # No overwrite if another writer claimed the planned path.
        os.link(engine_out, out_path, follow_symlinks=False)
        os.unlink(engine_out)
    return out_path


def system_step_runner(tool, params, bed=None, nozzle=.4, multi=False, plate_index=None, plan_only=False, texture_map=None):
    """Baut einen step_runner(step, in_path, out_path) für ein echtes Werkzeug.

    bed=(x0, y0, x1, y1) ist optional — ohne Angabe fragt der Adapter
    _bed_limits am Eingabepfad (Kette aus printer.cfg / Ender-3-Default,
    r2_postproc.py:6010). Fehler der Engine (ValueError mit Ursache/Abhilfe)
    fliegen weiter — run_chain macht daraus einen fehlgeschlagenen Schritt
    mit nachvollziehbarem Zwischenstand.
    """
    if tool not in SYSTEM_TOOLS:
        raise ValueError('kein System-Adapter fuer %r (verfuegbar: %s)'
                         % (tool, ', '.join(SYSTEM_TOOLS)))
    pp, tex = _engines()

    def runner(step, in_path, out_path):
        workspace = os.path.dirname(os.path.abspath(out_path))
        limits = bed or pp._bed_limits(in_path)

        if tool == 'range':
            out, _layers = pp.make_range(
                in_path,
                int(_pick(params, 'start', 'range_start')),
                int(_pick(params, 'end', 'range_end')),
                floor=int(_pick(params, 'floor', 'range_floor', default=0) or 0),
                top=int(_pick(params, 'top', 'range_top', default=0) or 0),
                brim=int(_pick(params, 'brim', 'range_brim', default=0) or 0),
                floor_hole=float(_pick(params,'floor_hole','range_floor_hole',default=0) or 0),
                top_hole=float(_pick(params,'top_hole','range_top_hole',default=0) or 0),
                floor_hole_kind=str(_pick(params,'floor_hole_kind','range_floor_hole_kind',default='ROUND')),
                top_hole_kind=str(_pick(params,'top_hole_kind','range_top_hole_kind',default='ROUND')),
                floor_hole_sides=int(_pick(params,'floor_hole_sides','range_floor_hole_sides',default=6)),
                top_hole_sides=int(_pick(params,'top_hole_sides','range_top_hole_sides',default=6)),
                floor_shape='outline' if int(_pick(params,'floor_shape','range_floor_shape',default=0)) else 'hull',
                top_shape='outline' if int(_pick(params,'top_shape','range_top_shape',default=0)) else 'hull',
                floor_fill='solid' if int(_pick(params,'floor_fill','range_floor_fill',default=0)) else 'grid',
                top_fill='solid' if int(_pick(params,'top_fill','range_top_fill',default=1)) else 'grid',
                out_dir=workspace, finalize=False)
            _relocate(out, out_path)

        elif tool == 'scale':
            sx = float(_pick(params, 'x', 'scale_x', default=100)) / 100.0
            sy = float(_pick(params, 'y', 'scale_y', default=100)) / 100.0
            sxt = float(_pick(params, 'top_x', 'scale_top_x',
                              default=0) or 0) / 100.0
            syt = float(_pick(params, 'top_y', 'scale_top_y',
                              default=0) or 0) / 100.0
            extra=[]
            for i in (2,3,4):
                if int(params.get('p%d_on'%i,0)):
                    extra.append(dict(pos=float(params.get('p%d_pos'%i,{2:25,3:50,4:75}[i])),
                         x=float(params.get('p%d_x'%i,100))/100., y=float(params.get('p%d_y'%i,100))/100.,
                         curve=str(params.get('p%d_curve'%i,'bezier'))))
            mx=float(_pick(params,'mid_x','scale_xy_mid_x',default=0) or 0)/100.
            my=float(_pick(params,'mid_y','scale_xy_mid_y',default=0) or 0)/100.
            mp=float(_pick(params,'mid_pos','scale_xy_mid_pos',default=50))
            mc=str(_pick(params,'mid_curve','scale_xy_mid_curve',default='bezier') or 'bezier')
            if extra and (mx or my):
                t=mp/100.
                extra.append(dict(pos=mp,x=mx or (sx+((sxt or sx)-sx)*t),
                                  y=my or (sy+((syt or sy)-sy)*t),curve=mc))
                mx=my=0.
            if extra:
                from r2_scale_profile import normalize_points
                extra=normalize_points(extra)
            out, _info = pp.apply_scale(
                in_path, sx=sx, sy=sy,
                scale_xy_points=extra or None,
                scale_xy_top_curve=(str(params['top_curve']) if params.get('top_curve') is not None else None),
                sxt=sxt if sxt else None, syt=syt if syt else None,
                scale_xy_mid_x=mx, scale_xy_mid_y=my,
                scale_xy_mid_pos=float(_pick(params, 'mid_pos',
                                             'scale_xy_mid_pos',
                                             default=50)),
                scale_xy_curve=str(_pick(params, 'mid_curve',
                                         'scale_xy_mid_curve',
                                         default='bezier') or 'bezier'),
                out_dir=workspace, bed=limits)
            _relocate(out, out_path)

        elif tool == 'twist':
            out, _info = pp.apply_twist(
                in_path,
                deg=float(_pick(params, 'deg', 'twist_deg', default=30.0)),
                out_dir=workspace, bed=limits)
            _relocate(out, out_path)

        elif tool == 'mirror':
            axis = _pick(params, 'axis', 'mirror_axis', default='x')
            if isinstance(axis, bool):
                raise ValueError('mirror: Achse ist X oder Y (oder LCD-Index '
                                 '0/1), kein Boolean')
            if isinstance(axis, int):
                # LCD-Index: 0 = X, 1 = Y (menus/lcd_menues.cfg:3981)
                axis = ('x', 'y')[axis] if axis in (0, 1) else 'x'
            out, _info = pp.apply_mirror(
                in_path, axis=str(axis).lower(),
                out_dir=workspace, bed=limits)
            _relocate(out, out_path)

        elif tool == 'filefix':
            import shutil
            # out_path lives solely in the hidden chain workspace. No metadata
            # or SD publication until the whole chain has succeeded.
            shutil.copyfile(in_path, out_path)
            pp._job_tick()
            pp._apply_filefix_stage(out_path, {'what':str(params.get('what','RETRACT')).upper(),
                'cap':float(params.get('cap',12)), 'speed':float(params.get('speed',0)),
                'accel':int(params.get('accel',8000))})
            pp._job_tick()

        elif tool == 'blocks':
            from r2_blocks_print import make_print
            out, _info = make_print(in_path, workspace, **{a:float(params.get(a,3)) for a in 'xyz'}, nozzle=nozzle, bed=limits,tick=pp._job_tick)
            _relocate(out,out_path)

        elif tool == 'cake':
            from r2_cake import cut_cake
            part=str(params.get('part','UPPER')).upper()
            if part not in ('UPPER','LOWER'):raise ValueError('Cake chain needs one explicit half, not BOTH')
            paths,_info=cut_cake(in_path,out_dir=workspace,pitch=float(params.get('pitch',0)),
                roll=float(params.get('roll',0)),z_offset=float(params.get('zoff',5)),
                part=part,reorient=bool(params.get('reorient',1)),bed=limits,
                tick=lambda: pp._job_tick(step=25))
            if len(paths)!=1:raise ValueError('Unexpected Cake output set')
            _relocate(paths[0],out_path)

        elif tool == 'plot':
            from r2_plot_chain import freeze_plot
            freeze_plot(in_path,out_path,params,limits,tick=pp._job_tick)

        elif tool == 'mold':
            # Multi-output calls are handled by the branch-capable runner.
            part = str(_pick(params, 'part', 'mold_part',
                             default='TOP') or 'TOP').upper()
            if part == 'BOTH' and not multi and plate_index is None and not plan_only:
                raise ValueError('mold: part=BOTH schreibt ZWEI Dateien '
                                 '(Unten + Oben) und bleibt in Ketten '
                                 'gesperrt - part TOP oder BOTTOM waehlen '
                                 '(beide Haelften: das Generator-Menue)')
            funnel = str(_pick(params, 'funnel', 'mold_funnel',
                               default='CONICAL') or 'CONICAL').upper()
            plane = str(_pick(params, 'plane', 'mold_plane',
                              default='AUTO') or 'AUTO').upper()
            # Sector pieces are returned as independent branches in multi mode.
            try:
                sectors271 = int(float(_pick(params, 'sectors',
                                             'mold_sectors',
                                             default=0) or 0))
            except (TypeError, ValueError):
                sectors271 = 0
            if sectors271 and not multi and plate_index is None and not plan_only:
                raise ValueError('mold: sectors=%d schreibt ein Stueck-'
                                 'Set (3/4-part, mehrere Dateien) - im '
                                 'Generator-Menue __gen __mold bauen, '
                                 'nicht in der Kette' % sectors271)
            out, _info = pp.make_mold(
                in_path,
                wall=float(_pick(params, 'wall', 'mold_wall', default=5.0)),
                gap=float(_pick(params, 'gap', 'mold_gap', default=0.15)),
                pour_d=float(_pick(params, 'pour', 'mold_pour',
                                   default=8.0)),
                funnel='NONE' if funnel == 'NONE' else 'CONICAL',
                vent_d=float(_pick(params, 'vent', 'mold_vent',
                                   default=2.5)),
                pin_d=float(_pick(params, 'pin', 'mold_pin', default=3.0)),
                draft=float(_pick(params, 'draft', 'mold_draft',
                                  default=0.0)),
                surface=str(_pick(params, 'surface', 'mold_surface',
                                  default='STANDARD')
                            or 'STANDARD').upper(),
                part=part,
                plane=('OFF' if plane == 'OFF'
                       else ('MID' if plane == 'MID' else 'AUTO')),
                z_off=float(_pick(params, 'zoff', 'mold_zoff', default=0.0)),
                layout=str(_pick(params, 'layout', 'mold_layout', default='AUTO') or 'AUTO').upper(),
                sectors=sectors271, out_dir=workspace, bed=limits, nozzle=nozzle,
                plan_only=plan_only, plate_index=plate_index)
            if plan_only:return _info
            if multi:
                return [os.path.join(workspace, name) for name in _info['files']]
            _relocate(out, out_path)

        elif tool == 'mold_blank':
            # R273 (J2 bite 2): parametric blank mold - the chain input
            # is IGNORED (the blank is its own source; it lands in the
            # workspace as the silhouette reference). Queue plans select
            # each BOTH/sector plate independently. The pocket dims default
            # per shape (dia-10 / w-12 /
            # h-12); only the depth rides in the chain.
            part = str(_pick(params, 'part', 'mold_part',
                             default='TOP') or 'TOP').upper()
            if part == 'BOTH' and not multi and plate_index is None and not plan_only:
                raise ValueError('mold_blank: part=BOTH schreibt ZWEI '
                                 'Dateien (Unten + Oben) und bleibt in '
                                 'Ketten gesperrt - part TOP oder BOTTOM '
                                 'waehlen (beide Haelften: das '
                                 'Generator-Menue __gen __mold __blank)')
            try:
                sectors273 = int(float(_pick(params, 'sectors',
                                             'mold_sectors',
                                             default=0) or 0))
            except (TypeError, ValueError):
                sectors273 = 0
            if sectors273 and not multi and plate_index is None and not plan_only:
                raise ValueError('mold_blank: sectors=%d schreibt ein '
                                 'Stueck-Set (3/4-part, mehrere Dateien) '
                                 '- im Generator-Menue __gen __mold '
                                 '__blank bauen, nicht in der Kette'
                                 % sectors273)
            shape273 = str(_pick(params, 'shape', 'mold_blank_shape',
                                 default='MEDALLION')
                           or 'MEDALLION').upper()
            plane273 = str(_pick(params, 'plane', 'mold_plane',
                                 default='OFF') or 'OFF').upper()
            out, _info = pp.make_mold_blank(
                shape=shape273,
                dia=float(_pick(params, 'dia', 'mold_blank_dia',
                                default=40.0)),
                thick=float(_pick(params, 'thick', 'mold_blank_thick',
                                  default=8.0)),
                width=float(_pick(params, 'width', 'mold_blank_w',
                                  default=60.0)),
                height=float(_pick(params, 'height', 'mold_blank_h',
                                   default=40.0)),
                corner=float(_pick(params, 'corner', 'mold_blank_corner',
                                   default=4.0)),
                length=float(_pick(params, 'length', 'mold_blank_len',
                                   default=90.0)),
                bar_w=float(_pick(params, 'bar_w', 'mold_blank_bw',
                                  default=40.0)),
                bar_h=float(_pick(params, 'bar_h', 'mold_blank_bh',
                                  default=25.0)),
                taper=float(_pick(params, 'taper', 'mold_blank_taper',
                                  default=0.85)),
                pocket_t=float(_pick(params, 'pocket_t', 'mold_blank_pt',
                                     default=2.0)),
                wall=float(_pick(params, 'wall', 'mold_wall', default=5.0)),
                surface=str(_pick(params, 'surface', 'mold_surface',
                                  default='STANDARD')
                            or 'STANDARD').upper(),
                part=part,
                plane=('OFF' if plane273 == 'OFF'
                       else ('MID' if plane273 == 'MID' else 'AUTO')),
                sectors=sectors273, out_dir=workspace, bed=limits, nozzle=nozzle,
                tick=lambda: pp._job_tick(step=25), plan_only=plan_only, plate_index=plate_index)
            if plan_only:return _info
            if multi:
                return [os.path.join(workspace, name) for name in _info['files']]
            _relocate(out, out_path)

        elif tool == 'texture':
            zsize = _pick(params, 'zsize_mm', 'texture_zsize', default=0)
            # 26.37 DISPLACE: delta_mm/texture_delta > 0 = echtes
            # Displacement (Delta-Tiefe, Flow wird mitgefuehrt)
            _delta273 = float(_pick(params, 'delta_mm', 'texture_delta',
                                    default=0) or 0)
            mode=str(_pick(params,'mode','texture_mode',default='AUTO') or 'AUTO').upper()
            if mode=='AUTO':mode='DISPLACE' if _delta273>0 else 'BUMPS'
            out, _info = tex.apply_texture(
                in_path,
                out_dir=workspace,
                mode=mode,
                fuzzy_thick=float(_pick(params,'fuzzy_thick','texture_fuzzy_thick',default=.3)),
                fuzzy_density=float(_pick(params,'fuzzy_density','texture_fuzzy_density',default=100)),
                map_file=texture_map,
                map_mode=str(_pick(params,'map_mode','texture_map_mode',default='TILE')).upper(),
                map_pos=str(_pick(params,'map_pos','texture_map_pos',default='CENTER')).upper(),
                tilt=str(_pick(params,'tilt','texture_tilt',default='OFF')).upper() in ('ON','1','TRUE','YES'),
                blur=float(_pick(params,'blur','texture_blur',default=0)),
                top_surface=str(_pick(params,'top_surface','texture_top',default=0)).lower() in ('1','true','on','yes'),
                bump_pattern=str(_pick(params, 'pattern', 'bump_pattern',
                                       default='GRID')).upper(),
                bump_scale=float(_pick(params, 'scale_mm', 'texture_scale',
                                       default=10.0)),
                bump_amp=(float(_delta273) if mode=='DISPLACE'
                          else float(_pick(params, 'depth_mm', 'texture_amp',
                                           default=0.35))),
                direction=str(_pick(params, 'direction', 'texture_dir',
                                    default='OUT')).upper(),
                seed=int(float(_pick(params, 'seed', 'texture_seed',
                                     default=91))),
                zsize=float(zsize) if zsize else None,
                bed=limits, tick=lambda: pp._job_tick(step=25))
            _relocate(out, out_path)

        return None

    return runner


def system_runner_for_plan(plan, bed=None, nozzle=.4, texture_map=None):
    """Bequemlichkeit: step_runner-Map fuer einen Plan (je Schritt ein Adapter)."""
    runners = {}
    for step in plan['steps']:
        runners[step['job']] = system_step_runner(
            step['tool'], step.get('params', {}), bed=bed, nozzle=nozzle, texture_map=texture_map)
    return runners


def plan_step_runner(plan, bed=None, nozzle=.4, selected_first=None, texture_map=None):
    """R259 (Phase 2b/2): EIN step_runner fuer den GESAMTEN Plan.

    run_chain(step, in_path, out_path) verlangt ein einzelnes Callable —
    hier wird je Schritt auf den Adapter seines Werkzeugs weitergeleitet
    (gemischte Ketten: Scale -> Twist -> Mirror -> ...). bed=(x0,y0,x1,y1)
    wird EINMAL von aussen uebergeben (der Watcher misst es am ORIGINAL-
    Eingabepfad) und gilt fuer alle Schritte.
    """
    runners = system_runner_for_plan(plan, bed=bed, nozzle=nozzle, texture_map=texture_map)
    if selected_first is not None:
        step=plan['steps'][0]
        runners[step['job']]=system_step_runner(step['tool'],step.get('params',{}),bed=bed,nozzle=nozzle,plate_index=selected_first)

    def runner(step, in_path, out_path):
        return runners[step['job']](step, in_path, out_path)

    return runner


def run_branching_chain(plan, workspace, input_path, bed, nozzle=.4, tick=None, selected_first=None, texture_map=None):
    """Run each following step on every Cake output, in private directories.

    All branches must validate; nothing escapes the workspace here. Caller
    publishes the returned final paths only after all branches have completed.
    """
    import toolchain
    from r2_cake import cut_cake
    error = toolchain.default_validator(input_path)
    if error:
        raise ValueError('invalid chain source: %s' % error)
    current = [input_path]
    for index, step in enumerate(plan['steps'], 1):
        produced = []
        for branch, source in enumerate(current, 1):
            if tick:
                tick()
            directory = os.path.join(workspace, 'step%dbranch%d' % (index, branch))
            os.makedirs(directory)
            params = step.get('params', {})
            if index==1 and selected_first is not None:
                destination=os.path.join(directory,'result.gcode')
                system_step_runner(step['tool'],params,bed=bed,nozzle=nozzle,plate_index=selected_first)(step,source,destination)
                results=[destination]
            elif step['tool'] == 'cake' and str(params.get('part', 'UPPER')).upper() == 'BOTH':
                results, _ = cut_cake(source, out_dir=directory,
                    pitch=float(params.get('pitch', 0)), roll=float(params.get('roll', 0)),
                    z_offset=float(params.get('zoff', 5)), part='BOTH',
                    reorient=bool(params.get('reorient', 1)), bed=bed, tick=tick)
            elif step['tool'] in ('mold', 'mold_blank'):
                destination = os.path.join(directory, 'result.gcode')
                results = system_step_runner(step['tool'], params, bed=bed, nozzle=nozzle, multi=True)(
                    step, source, destination)
            else:
                destination = os.path.join(directory, 'result.gcode')
                system_step_runner(step['tool'], params, bed=bed, nozzle=nozzle, texture_map=texture_map)(
                    step, source, destination)
                results = [destination]
            if not results:
                raise ValueError('chain step %d branch %d produced no files' % (index, branch))
            for result in results:
                if (os.path.commonpath((os.path.realpath(directory), os.path.realpath(result)))
                        != os.path.realpath(directory) or os.path.islink(result)):
                    raise ValueError('chain engine returned a path outside its private workspace')
                error = toolchain.default_validator(result)
                if error:
                    raise ValueError('chain step %d branch %d invalid: %s' % (index, branch, error))
                produced.append(result)
        current = produced
    return current
