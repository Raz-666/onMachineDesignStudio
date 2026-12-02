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
MATERIALS = 'http://schemas.microsoft.com/3dmanufacturing/material/2015/02'
ET.register_namespace('m',MATERIALS)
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


def write_plate(path, rows, meshes, instances, placements, tick=lambda: None, texture_assets=None):
    """Write one self-contained OPC package; caller owns staging/cleanup."""
    if len(instances) != len(placements) or not instances:
        raise ValueError('3MF instance/placement mismatch')
    model = ET.Element('{%s}model' % CORE, {'unit':'millimeter', 'xml:lang':'en-US'})
    _element(model, 'metadata', {'name':'Title'}, 'Original-source Bricks plate (model only)')
    _element(model, 'metadata', {'name':'Description'},
             'No slicing, support, assembly or print-readiness claim. See sibling manifest.json for original IDs, colors, source licenses and diagnostics.')
    resources = _element(model, 'resources')
    object_ids = {};texture_assets=texture_assets or {};images={};texture_ids={}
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
        base_material_id=material_id
        texture_properties={};groups={}
        expected={f['triangle'] for f in geometry.get('texture_faces',[])}
        if expected!=set(texture_assets.get(row_index,{})):
            raise ValueError('Source texture faces lack complete appearance assets')
        for triangle,decoration in sorted(texture_assets.get(row_index,{}).items()):
            tick()
            if not 0<=triangle<len(meshes[row_index]):raise ValueError('Invalid texture triangle index')
            asset=decoration['asset'];key=asset['key'];coords=decoration['uv']
            if len(coords)!=3 or any(len(p)!=2 or any(not math.isfinite(v) or not 0<=v<=1 for v in p) for p in coords):
                raise ValueError('Invalid texture UV')
            if key not in images:
                if key!=hashlib.sha256(asset['png']).hexdigest():raise ValueError('Texture hash mismatch')
                images[key]=asset['png'];material_id+=1;texture_ids[key]=material_id
                ET.SubElement(resources,'{%s}texture2d'%MATERIALS,dict(id=str(material_id),
                    path='/3D/Textures/'+key+'.png',contenttype='image/png',tilestyleu='clamp',tilestylev='clamp',filter='linear'))
            if key not in groups:
                material_id+=1
                group=ET.SubElement(resources,'{%s}texture2dgroup'%MATERIALS,dict(id=str(material_id),texid=str(texture_ids[key])))
                groups[key]=(material_id,group)
            gid,group=groups[key];start=len(group)
            for u,v in coords:ET.SubElement(group,'{%s}tex2coord'%MATERIALS,dict(u=_number(u),v=_number(v)))
            texture_properties[triangle]=dict(pid=str(gid),p1=str(start),p2=str(start+1),p3=str(start+2))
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
                attrs.update(pid=str(base_material_id),p1=str(material_indices[code]),p2=str(material_indices[code]),p3=str(material_indices[code]))
            if n in texture_properties:attrs.update(texture_properties[n])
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
    if images:
        model.set('requiredextensions','m')
        ET.SubElement(types,'{%s}Default'%CONTENT,dict(Extension='png',ContentType='image/png'))
        image_rels=ET.Element('{%s}Relationships'%REL)
        for n,key in enumerate(images):
            ET.SubElement(image_rels,'{%s}Relationship'%REL,dict(Target='/3D/Textures/'+key+'.png',
                Id='texture%d'%n,Type='http://schemas.microsoft.com/3dmanufacturing/2013/01/3dtexture'))
            members['3D/Textures/'+key+'.png']=images[key]
        members['3D/_rels/3dmodel.model.rels']=image_rels
    with zipfile.ZipFile(path, 'x', zipfile.ZIP_DEFLATED) as archive:
        for name, tree in members.items():
            tick()
            info = zipfile.ZipInfo(name, (1980,1,1,0,0,0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, tree if isinstance(tree,bytes) else ET.tostring(tree, encoding='utf-8', xml_declaration=True))
    return dict(file=Path(path).name, sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(),
                mesh_objects=len(object_ids), build_instances=len(instances), embedded_texture_images=len(images), unit='millimeter',
                color_policy='Separate RB target-color plates; source fixed face colors retained. Unknown target RGB stays unassigned; no inferred RB/LDraw mapping.')
