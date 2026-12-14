"""Host-side bridge for non-print planning/model exports. No auto-selection."""
from pathlib import Path
from r2_botanicals import export_plan


def run_export(kind, variables, directory, nozzle, bed, tick=lambda:None):
    root=Path(directory).resolve()
    if kind=='botanicals':
        path,data=export_plan(root,str(variables.get('botanical_plant','rose')),
                              str(variables.get('botanical_posture','gerade')),
                              int(variables.get('botanical_quantity',1)),nozzle,
                              float(variables.get('bricks_layer_h',.16)),bed)
        return [str(path),str(path.with_name('assembly.pdf')),
                str(path.with_name('reference-audit.json'))], 'Botanicals ORIGINAL REPLICA BLOCKED: reference audit only - original set/model, parts and assembly needed, no substitute STL or print selected'
    if kind=='blocks':
        src=(root/str(variables.get('blocks_src',''))).resolve()
        if not src.is_relative_to(root) or not src.is_file() or src.suffix.lower()!='.gcode':
            raise ValueError('Blocks source must be a G-code file inside the gcodes folder')
        from r2_blocks_print import make_print
        path,info=make_print(src,root/'Blocks',*[float(variables.get('blocks_'+a,3)) for a in 'xyz'],
                             nozzle=nozzle,bed=bed,material=str(variables.get('material','PLA')),
                             include_all=str(variables.get('blocks_include_all',False)).lower() in ('true','1'),tick=tick)
        return [path], 'Blocks Druckdatei bereit - kein Autostart, nur gestuetzte Voxel akzeptiert'
    raise ValueError('Unknown export kind')
