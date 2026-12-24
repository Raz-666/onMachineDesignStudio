"""Host-side bridge for non-print planning/model exports. No auto-selection."""
from pathlib import Path
from r2_botanicals import export_plan


def run_export(kind, variables, directory, nozzle, bed, tick=lambda:None, trusted_source=None):
    root=Path(directory).resolve()
    if kind=='botanicals':
        path,data=export_plan(root,str(variables.get('botanical_plant','rose')),
                              str(variables.get('botanical_posture','gerade')),
                              int(variables.get('botanical_quantity',1)),nozzle,
                              float(variables.get('bricks_layer_h',.16)),bed)
        return [str(path),str(path.with_name('assembly.pdf')),
                str(path.with_name('reference-audit.json'))], 'Botanicals ORIGINAL REPLICA BLOCKED: reference audit only - original set/model, parts and assembly needed, no substitute STL or print selected'
    if kind == 'botanicals_native':
        # Explicitly separate from original-fidelity audit; never present the
        # stylized R2 models as catalogue replicas or printable G-code.
        import tempfile
        from r2_botanical_mesh import export_native_kit
        parent = root / 'Bricks' / 'Botanicals' / 'R2-Eigenentwurf'
        if not parent.resolve().is_relative_to(root):
            raise ValueError('Botanicals output escapes gcodes root')
        parent.mkdir(parents=True, exist_ok=True)
        plant = str(variables.get('botanical_plant', 'rose'))
        posture = str(variables.get('botanical_posture', 'gerade'))
        quantity = int(variables.get('botanical_quantity', 1))
        layer = float(variables.get('bricks_layer_h', .16))
        # Restrict temporary prefix independently of caller/config values.
        from r2_botanical_mesh import SPECS
        if plant not in SPECS:
            raise ValueError('Unknown native plant')
        run = Path(tempfile.mkdtemp(prefix=plant + '-', dir=parent))
        try:
            tick()
            manifest = export_native_kit(run, plant, posture, quantity, nozzle, layer, bed, tick=tick)
            tick()
            # SVG remains alongside the PDF but is not a queue output: image
            # protection deliberately rejects image paths in the job validator.
            files = [run / 'kit.json', run / 'assembly.pdf', run / 'assembly.txt']
            files.extend(run / p['file'] for p in manifest['parts'])
            files.extend(run / p['file'] for p in manifest['plate_layout']['plates'])
            return [str(p) for p in files], (
                'R2 Botanicals Eigenentwurf: STL und Montage erstellt, '
                'kein Original-Nachbau, Slicer und Passungspruefung erforderlich')
        except BaseException:
            # This uniquely created directory belongs only to the current job.
            # Never leave its partial kit masquerading as a completed export.
            import shutil
            shutil.rmtree(run, ignore_errors=True)
            raise
    if kind=='blocks':
        src=Path(trusted_source).resolve() if trusted_source is not None else (root/str(variables.get('blocks_src',''))).resolve()
        if (trusted_source is None and not src.is_relative_to(root)) or not src.is_file() or src.suffix.lower()!='.gcode':
            raise ValueError('Blocks source must be a G-code file inside the gcodes folder')
        mode=str(variables.get('blocks_output','PRINT')).upper()
        if mode=='MODEL':
            from gcode_to_blocks import BlockSettings, GCodeBlockConverter
            cfg=BlockSettings(src,*[float(variables.get('blocks_'+a,3)) for a in 'xyz'],root,
                              str(variables.get('blocks_include_all',False)).lower() in ('true','1'))
            path=GCodeBlockConverter(cfg).exportiere_stl(tick=tick)
            return [str(path),str(path.with_name('report.json'))], 'Blocks STL erstellt - Modell im Slicer oeffnen'
        if mode!='PRINT':raise ValueError('Blocks Ausgabe unbekannt')
        from r2_blocks_print import make_print
        path,info=make_print(src,root/'Blocks',*[float(variables.get('blocks_'+a,3)) for a in 'xyz'],
                             nozzle=nozzle,bed=bed,material=str(variables.get('material','PLA')),
                             include_all=str(variables.get('blocks_include_all',False)).lower() in ('true','1'),tick=tick)
        return [path], 'Blocks Druckdatei bereit - kein Autostart, nur gestuetzte Voxel akzeptiert'
    raise ValueError('Unknown export kind')
