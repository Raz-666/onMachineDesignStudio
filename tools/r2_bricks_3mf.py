"""Deterministic 3MF plates: original part meshes as separate build instances.

No repair/slicing. Missing source RGB remains unknown, not a guessed material.
RB (Rebrickable) and LDraw color namespaces are never silently equated.
"""
import hashlib
import math
import re
from pathlib import Path
import zipfile
import xml.etree.ElementTree as ET

CORE = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
CONTENT = 'http://schemas.openxmlformats.org/package/2006/content-types'
REL = 'http://schemas.openxmlformats.org/package/2006/relationships'
ET.register_namespace('', CORE)


def _element(parent, tag, attrs=None, text=None):
    node = ET.SubElement(parent, '{%s}%s' % (CORE, tag), attrs or {})
    if text is not None:
        node.text = str(text)
    return node


def _number(value):
    value = float(value)
    if not math.isfinite(value):
        raise ValueError('Non-finite 3MF coordinate')
    return format(value, '.17g')


def instance_transform(bounds, placement):
    """3MF row-vector affine matrix; matches the OBJ transform exactly."""
    lo, hi = bounds
    tx, ty = placement['x']+2, placement['y']+2
    if placement['rotated']:
        # (x,y,z) -> (-y+hi_y+tx, x-lo_x+ty, z-lo_z)
        return [0,1,0, -1,0,0, 0,0,1, hi[1]+tx, ty-lo[0], -lo[2]]
    return [1,0,0, 0,1,0, 0,0,1, tx-lo[0], ty-lo[1], -lo[2]]


def write_plate(path, rows, meshes, instances, placements, tick=lambda: None):
    """Write one self-contained OPC package; caller owns staging/cleanup."""
    if len(instances) != len(placements) or not instances:
        raise ValueError('3MF instance/placement mismatch')
    model = ET.Element('{%s}model' % CORE, {'unit':'millimeter', 'xml:lang':'en-US'})
    _element(model, 'metadata', {'name':'Title'}, 'Original-source Bricks plate (model only)')
    _element(model, 'metadata', {'name':'Description'},
             'No slicing, support, assembly or print-readiness claim. See sibling manifest.json for original IDs, colors, source licenses and diagnostics.')
    resources = _element(model, 'resources')
    object_ids = {}
    # IDs share one resource namespace. Reserve 1000+ for material resources.
    material_id = 1000
    for row_index in sorted({i['row'] for i in instances}):
        tick()
        row = rows[row_index]
        oid = len(object_ids)+1
        object_ids[row_index] = oid
        obj = _element(resources, 'object', {'id':str(oid), 'type':'model',
            'name':'Part %s | RB color %s' % (row['id'], row['color']),
            'partnumber':str(row['id'])})
        geometry=row.get('geometry',{})
        palette=geometry.get('fixed_face_palette',{})
        face_codes=['16']*len(meshes[row_index])
        cursor=0
        for run in geometry.get('face_color_runs',[]):
            if run['start']!=cursor or not isinstance(run['count'],int) or run['count']<1:
                raise ValueError('Invalid source face-color runs')
            end=cursor+run['count']
            if end>len(face_codes):raise ValueError('Source face-color run exceeds triangle count')
            face_codes[cursor:end]=[str(run['ldraw_color'])]*run['count'];cursor=end
        if cursor and cursor!=len(face_codes):raise ValueError('Incomplete source face-color mapping')
        rgb=row.get('data',{}).get('color_rgb')
        materials=dict(palette)
        if rgb:
            if not re.fullmatch(r'[0-9A-Fa-f]{6}',str(rgb)):raise ValueError('Invalid RB source RGB')
            if not row.get('data',{}).get('color_is_trans',False):materials['16']='#'+rgb.upper()+'FF'
        indices={}
        if materials:
            material_id+=1
            bases=_element(resources,'basematerials',{'id':str(material_id)})
            for code,color in sorted(materials.items()):
                if not re.fullmatch(r'#[0-9A-Fa-f]{8}',color):raise ValueError('Invalid source palette RGBA')
                indices[code]=len(indices)
                _element(bases,'base',{'name':('RB '+str(row['color'])) if code=='16' else 'LDraw '+code,'displaycolor':color})
        # Material resources must precede objects that reference their IDs.
        resources.remove(obj);resources.append(obj)
        material_indices=indices
        mesh = _element(obj, 'mesh')
        verts = _element(mesh, 'vertices')
        faces = _element(mesh, 'triangles')
        # Exact coordinate deduplication, not quantization or shape repair.
        lookup = {}
        for n, triangle in enumerate(meshes[row_index]):
            if n % 256 == 0:
                tick()
            indices = []
            for point in triangle:
                point = tuple(point)
                if point not in lookup:
                    lookup[point] = len(lookup)
                    _element(verts, 'vertex', {k:_number(v) for k,v in zip('xyz',point)})
                indices.append(lookup[point])
            attrs={'v%d'%(i+1):str(v) for i,v in enumerate(indices)}
            code=face_codes[n]
            if code!='16' and code not in material_indices:
                raise ValueError('Fixed face color has no verified source palette')
            if code in material_indices:
                attrs.update(pid=str(material_id),p1=str(material_indices[code]),p2=str(material_indices[code]),p3=str(material_indices[code]))
            _element(faces, 'triangle', attrs)
    build = _element(model, 'build')
    for instance, placement in zip(instances, placements):
        tick()
        row = rows[instance['row']]
        _element(build, 'item', {'objectid':str(object_ids[instance['row']]),
            'transform':' '.join(_number(v) for v in instance_transform(row['source_bounds_mm'], placement))})
    types = ET.Element('{%s}Types'%CONTENT)
    ET.SubElement(types, '{%s}Default'%CONTENT, {'Extension':'rels','ContentType':'application/vnd.openxmlformats-package.relationships+xml'})
    ET.SubElement(types, '{%s}Default'%CONTENT, {'Extension':'model','ContentType':'application/vnd.ms-package.3dmanufacturing-3dmodel+xml'})
    rels = ET.Element('{%s}Relationships'%REL)
    ET.SubElement(rels, '{%s}Relationship'%REL, {'Target':'/3D/3dmodel.model','Id':'rel0',
        'Type':'http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel'})
    members = {'[Content_Types].xml':types, '_rels/.rels':rels, '3D/3dmodel.model':model}
    with zipfile.ZipFile(path, 'x', zipfile.ZIP_DEFLATED) as archive:
        for name, tree in members.items():
            tick()
            info = zipfile.ZipInfo(name, (1980,1,1,0,0,0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, ET.tostring(tree, encoding='utf-8', xml_declaration=True))
    return dict(file=Path(path).name, sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(),
                mesh_objects=len(object_ids), build_instances=len(instances), unit='millimeter',
                color_policy='Separate RB target-color plates; source fixed face colors retained. Unknown target RGB stays unassigned; no inferred RB/LDraw mapping.')
