"""Bounded PLANAR TEXMAP appearance handoff, never physical material separation.

Only PNG diffuse decals with in-range UVs. Unknown base RGB with partial alpha,
other projections/gloss maps and malformed blocks fail closed. No geometry repair.
"""
import hashlib
import io
import math
import re
from r2_catalog import CatalogError

BASE='https://library.ldraw.org/library/official/'
MAX_IMAGES=16
MAX_BYTES=8*1024*1024
MAX_PIXELS=4*1024*1024
MAX_IMAGE_PIXELS=1024*1024


def planar(tokens, point, source,base=BASE):
    # 0 !TEXMAP START|NEXT PLANAR x1 y1 z1 x2 y2 z2 x3 y3 z3 image.png
    if len(tokens)!=14 or tokens[3]!='PLANAR':
        raise CatalogError('Only diffuse PLANAR TEXMAP without gloss map is supported')
    name=tokens[13].replace('\\','/').lower()
    if not re.fullmatch(r'[a-z0-9_-]+\.png',name):
        raise CatalogError('Unsafe or unsupported TEXMAP image reference')
    try:coords=list(map(float,tokens[4:13]))
    except ValueError:raise CatalogError('Invalid TEXMAP coordinates') from None
    if any(not math.isfinite(v) or abs(v)>=1e7 for v in coords):
        raise CatalogError('Invalid TEXMAP coordinates')
    a,b,c=[point(coords[i:i+3]) for i in (0,3,6)]
    e=[b[i]-a[i] for i in range(3)];f=[c[i]-a[i] for i in range(3)]
    ee=sum(v*v for v in e);ff=sum(v*v for v in f);ef=sum(e[i]*f[i] for i in range(3))
    det=ee*ff-ef*ef
    if not math.isfinite(det) or det<=1e-12*ee*ff or ee==0 or ff==0:
        raise CatalogError('Degenerate TEXMAP projection')
    return dict(origin=a,e=e,f=f,ee=ee,ff=ff,ef=ef,det=det,
                url=base+source.split('/')[0]+'/textures/'+name,declared_in=source)


def uv(mapping, point):
    v=[point[i]-mapping['origin'][i] for i in range(3)]
    ve=sum(v[i]*mapping['e'][i] for i in range(3));vf=sum(v[i]*mapping['f'][i] for i in range(3))
    u=(ve*mapping['ff']-vf*mapping['ef'])/mapping['det']
    t=(vf*mapping['ee']-ve*mapping['ef'])/mapping['det']
    # LDraw upper-left origin -> 3MF lower-left. Projection, not geometry snapping.
    if not all(math.isfinite(x) and -1e-9<=x<=1+1e-9 for x in (u,t)):
        raise CatalogError('TEXMAP UV outside supported image rectangle')
    return [max(0.,min(1.,u)),1-max(0.,min(1.,t))]


def prepare(http, rows, tick=lambda:None):
    """Load once, composite alpha over verified face color, return private assets.

    rows is the frozen copied basket, not the user's persistent source list.
    JSON provenance contains hashes/UVs only, never PNG bytes or private paths.
    """
    if not any(r.get("geometry",{}).get("texture_faces") for r in rows):return {}
    try:from PIL import Image
    except ImportError:raise CatalogError("PLANAR texture export needs Pillow - no decoration discarded") from None
    result={};raws={};cache={};total=0
    for index,row in enumerate(rows):
        tick();geometry=row.get('geometry',{});faces=geometry.get('texture_faces',[])
        if not faces:continue
        row_assets={};descriptors=[]
        for face in faces:
            tick();url=face['url']
            if not re.fullmatch(r'https://library\.ldraw\.org/library/(official|unofficial)/(parts|p)/textures/[a-z0-9_-]+\.png',url):
                raise CatalogError('Unsafe TEXMAP source URL')
            if url not in raws:
                if len(raws)>=MAX_IMAGES:raise CatalogError('TEXMAP image count budget exceeded')
                raw=http.get(url)
                if not raw or len(raw)>MAX_BYTES or total+len(raw)>MAX_BYTES:
                    raise CatalogError('TEXMAP compressed image budget exceeded')
                total+=len(raw);raws[url]=raw
            raw=raws[url];code=face['color']
            rgb=geometry.get('fixed_face_palette',{}).get(code)
            if code=='16':
                target=row.get('data',{})
                rgb=('#'+target['color_rgb']+'FF') if target.get('color_rgb') and not target.get('color_is_trans') else None
            if rgb is not None and not re.fullmatch(r'#[0-9a-fA-F]{8}',rgb):
                raise CatalogError('Invalid TEXMAP backing RGB')
            key=(url,rgb)
            if key not in cache:
                try:
                    with Image.open(io.BytesIO(raw)) as im:
                        if (im.format!='PNG' or getattr(im,'n_frames',1)!=1 or max(im.size)>4096 or im.width*im.height>MAX_IMAGE_PIXELS
                            or sum(v['pixels'][0]*v['pixels'][1] for v in cache.values())+im.width*im.height>MAX_PIXELS):
                            raise CatalogError('TEXMAP needs bounded single-frame PNG')
                        im.load();rgba=im.convert('RGBA');profile=im.info.get('icc_profile')
                    # 3MF display colors are sRGB. Convert profiled source pixels before
                    # alpha compositing, rather than stripping a potentially different gamut.
                    if profile:
                        from PIL import ImageCms
                        try:
                            converted=ImageCms.profileToProfile(rgba.convert('RGB'),
                                ImageCms.ImageCmsProfile(io.BytesIO(profile)),ImageCms.createProfile('sRGB'),outputMode='RGB')
                            converted.putalpha(rgba.getchannel('A'));rgba=converted
                        except (OSError,ValueError,ImageCms.PyCMSError):
                            raise CatalogError('Unsupported TEXMAP color profile') from None
                    tick();alpha=rgba.getchannel('A').getextrema()
                    if alpha!=(255,255):
                        if not rgb or rgb[-2:].upper()!='FF':
                            raise CatalogError('Transparent TEXMAP needs verified opaque backing RGB')
                        backing=tuple(int(rgb[i:i+2],16) for i in (1,3,5,7))
                        rgba=Image.alpha_composite(Image.new('RGBA',rgba.size,backing),rgba)
                    # Strip unrelated metadata; original input hash remains explicit.
                    clean=Image.frombytes('RGBA',rgba.size,rgba.tobytes())
                    stream=io.BytesIO();clean.save(stream,format='PNG');png=stream.getvalue()
                except CatalogError:raise
                except (OSError,ValueError,Image.DecompressionBombError,ImportError):
                    raise CatalogError('Invalid TEXMAP PNG') from None
                if len(png)>MAX_BYTES or sum(len(v['png']) for v in cache.values())+len(png)>MAX_BYTES:
                    raise CatalogError('TEXMAP derived image budget exceeded')
                digest=hashlib.sha256(png).hexdigest()
                cache[key]=dict(png=png,key=digest,url=url,source_sha256=hashlib.sha256(raw).hexdigest(),
                    rendered_sha256=digest,pixels=list(clean.size),backing_rgba=rgb if alpha!=(255,255) else None,
                    alpha_composited=alpha!=(255,255),source_icc_converted_to_srgb=bool(profile))
            asset=cache[key];row_assets[face['triangle']]=dict(asset=asset,uv=face['uv'])
            if not any(d['rendered_sha256']==asset['rendered_sha256'] for d in descriptors):
                descriptors.append({k:v for k,v in asset.items() if k not in ('png','key')})
        geometry['texture_images']=descriptors;geometry['texture_appearance_retained']=True
        result[index]=row_assets
    return result
