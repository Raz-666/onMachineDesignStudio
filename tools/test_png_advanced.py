"""16-bit and Adam7 PNG decoding, independent construction and real outputs."""
import io
from pathlib import Path
import struct
import tempfile
import unittest
import zlib

from PIL import Image
import r2_postproc as pp


def chunk(kind, data):
    return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)


PASSES = [(0,0,8,8),(4,0,8,8),(0,4,4,8),(2,0,4,4),(0,2,2,4),(1,0,2,2),(0,1,1,2)]
CHANNELS = {0:1,2:3,3:1,4:2,6:4}


def fixture(width, height, depth, color, interlace):
    channels = CHANNELS[color]; maximum = (1 << depth)-1
    def vals(x,y):
        if color == 3: return ((x+3*y) % min(1<<depth, 8),)
        if depth < 8: return ((x+2*y) % (maximum+1),)
        # Include translucent, opaque and fully transparent samples, and
        # low bits to exercise 16-bit big endian and alpha arithmetic.
        base = [(x*7391+y*1739+1111*(i+1)) % (maximum+1) for i in range(channels)]
        if color in (4,6): base[-1] = [0,maximum//2,maximum][(x+y)%3]
        return tuple(base)
    def encode_pixels(row):
        if depth == 16: return b''.join(struct.pack('>H',v) for pixel in row for v in pixel)
        if depth == 8: return bytes(v for pixel in row for v in pixel)
        out=bytearray((len(row)*depth+7)//8)
        for i,pixel in enumerate(row): out[i*depth//8] |= pixel[0] << (8-depth-(i*depth)%8)
        return bytes(out)
    raw=bytearray(); passlist=PASSES if interlace else [(0,0,1,1)]
    for index,(x0,y0,dx,dy) in enumerate(passlist):
        xs=list(range(x0,width,dx)); ys=list(range(y0,height,dy))
        if not xs or not ys: continue
        prev=None; bpp=max(1,(channels*depth+7)//8)
        for j,y in enumerate(ys):
            row=encode_pixels([vals(x,y) for x in xs]); prev=prev or bytes(len(row))
            f=(j+index)%5; raw.append(f)
            for k,v in enumerate(row):
                a=row[k-bpp] if k>=bpp else 0; b=prev[k]; c=prev[k-bpp] if k>=bpp else 0
                if f==0: pred=0
                elif f==1: pred=a
                elif f==2: pred=b
                elif f==3: pred=(a+b)//2
                else:
                    pa,pb,pc=abs(b-c),abs(a-c),abs(a+b-2*c)
                    pred=a if pa<=pb and pa<=pc else b if pb<=pc else c
                raw.append((v-pred)&255)
            prev=row
    extra=b''
    if color==3:
        count=min(1<<depth,8)
        extra=chunk(b'PLTE',bytes(v for n in range(count) for v in (n*31,n*23,n*17)))
        extra+=chunk(b'tRNS',bytes([0,128]+[255]*max(0,count-2))[:count])
    elif color==0:
        extra=chunk(b'tRNS',struct.pack('>H',0))
    elif color==2:
        extra=chunk(b'tRNS',struct.pack('>HHH',0,0,0))
    header=chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,depth,color,0,0,int(interlace)))
    data=b'\x89PNG\r\n\x1a\n'+header+extra+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')
    return data


class AdvancedPNG(unittest.TestCase):
    def test_adam7_and_regular_all_valid_depths_with_subsampling(self):
        for color,depths in [(0,(1,2,4,8,16)),(2,(8,16)),(3,(1,2,4,8)),(4,(8,16)),(6,(8,16))]:
            for depth in depths:
                for width,height in ((1,1),(3,2),(11,9)):
                    with self.subTest(color=color,depth=depth,size=(width,height)):
                        normal=fixture(width,height,depth,color,False)
                        progressive=fixture(width,height,depth,color,True)
                        w,h,expected=pp._png_to_rgb(normal)
                        self.assertEqual((w,h,expected),pp._png_to_rgb(progressive))
                        # For 8-bit and packed files, compare an independent decoder.
                        if depth != 16:
                            ref=Image.open(io.BytesIO(progressive)).convert('RGBA')
                            comp=Image.alpha_composite(Image.new('RGBA',ref.size,'white'),ref).convert('RGB')
                            self.assertEqual([p for row in expected for p in row],list(comp.getdata()))
                        w2,h2,small=pp._png_to_rgb(progressive,max_dim=4)
                        step=max(1,(max(width,height)+3)//4)
                        self.assertEqual((w2,h2),((width+step-1)//step,(height+step-1)//step))
                        self.assertEqual(small,[[expected[y][x] for x in range(0,width,step)] for y in range(0,height,step)])

    def test_16bit_transparency_and_alpha_uses_full_precision(self):
        # white over partially transparent red; samples are big-endian.
        values=(0x1234,0x789a,0xdef0,0x80ff)
        hdr=chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,16,6,0,0,0))
        body=chunk(b'IDAT',zlib.compress(b'\0'+struct.pack('>HHHH',*values)))
        raw=b'\x89PNG\r\n\x1a\n'+hdr+body+chunk(b'IEND',b'')
        alpha=values[-1]
        exp=tuple(((v*alpha+65535*(65535-alpha)+32767)//65535)>>8 for v in values[:3])
        self.assertEqual([[exp]],pp._png_to_rgb(raw)[2])

    def test_16bit_samples_and_transparency_against_numeric_reference(self):
        for color in (0,2,4,6):
            data=fixture(11,9,16,color,True)
            _,_,rows=pp._png_to_rgb(data)
            for x,y in ((0,0),(1,2),(7,8)):
                channels=CHANNELS[color]
                val=[(x*7391+y*1739+1111*(i+1)) % 65536 for i in range(channels)]
                if color in (4,6): val[-1]=[0,32767,65535][(x+y)%3]
                if color == 0: rgb=[val[0]]*3; alpha=0 if val[0]==0 else 65535
                elif color == 2: rgb=val; alpha=0 if val==[0,0,0] else 65535
                elif color == 4: rgb=[val[0]]*3; alpha=val[1]
                else: rgb=val[:3];alpha=val[3]
                expected=tuple(((v*alpha+65535*(65535-alpha)+32767)//65535)>>8 for v in rgb)
                self.assertEqual(expected,rows[y][x],(color,x,y))

    def test_queued_stencil_uses_saved_interlaced_image_after_restart(self):
        import ast, copy
        from test_queue_intake import IntakeTests
        from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS
        import r2_queue_intake as intake
        from r2_durable_queue import DurableQueue
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();src=root/'img.png'
            src.write_bytes(fixture(11,9,16,6,True))
            rig,q=IntakeTests().rig(root)
            rig.p['save_variables']['variables'].update(stencil_steps=1,stencil_size=40)
            rig.cmd('_GEN_QUEUE_INTAKE KIND=stencil SOURCE="img.png"')
            intake.persist(*q.pending.get_nowait())
            db=DurableQueue(d);self.addCleanup(db.close)
            jid,kind,snap=db.queued()[0]
            payload=pp._intake_payload('stencil',snap,str(root))
            db.upgrade_intake(jid,'stencil',payload)
            src.unlink();db.close();db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            nodes=[copy.deepcopy(FUNCTIONS[k]) for k in ('_submit_stencil_plates','_durable_job')]
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<interlaced queue>','exec'),env)
            jid,kind,payload=db.queued()[0]
            env['_spawn_job']('Stencil',jid,env['_durable_job'](kind,payload),replay_id=jid)
            key=state['job_ids'][jid]
            with self.assertRaises(StopWorker): env['_job_worker']()
            result=reg.get(key)
            self.assertEqual('succeeded',result['state'],result)
            self.assertTrue(all(Path(p).is_file() for p in result['outputs']))

    def test_bad_interlace_payload_or_oversized_dimensions_fail(self):
        def image(w,h,body):
            return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,16,6,0,0,1))+
                    chunk(b'IDAT',zlib.compress(body))+chunk(b'IEND',b''))
        for data in (image(11,9,b'\0'),image(60000,60000,b'\0')):
            with self.assertRaises(ValueError): pp._png_to_rgb(data,4)

    def test_texture_map_scales_16bit_gray_and_respects_transparent_sample(self):
        from unittest import mock
        import r2_texture as texture
        width=4
        hdr=chunk(b'IHDR',struct.pack('>IIBBBBB',width,1,16,0,0,0,0))
        samples=(0, 0x4000, 0x8000, 0xffff)
        data=(b'\x89PNG\r\n\x1a\n'+hdr+chunk(b'tRNS',struct.pack('>H',0x4000))+
              chunk(b'IDAT',zlib.compress(b'\0'+struct.pack('>HHHH',*samples)))+chunk(b'IEND',b''))
        with tempfile.TemporaryDirectory() as d:
            image=Path(d)/'gray.png';image.write_bytes(data)
            src,_=pp.make_labels(['SRC'],out_dir=d); observed=[]
            def capture(im):
                observed.extend(im.getpixel((x,0)) for x in range(width))
                raise RuntimeError('observed')
            with mock.patch.object(texture,'_map_prepare',side_effect=capture), self.assertRaisesRegex(RuntimeError,'observed'):
                texture.apply_texture(src,out_dir=d,mode='BUMPS',bump_pattern='MAP',map_file=str(image))
            self.assertEqual([0,255,128,255],observed)

    def test_actual_stencil_accepts_adam7_and_16_bit(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'interlaced.png';src.write_bytes(fixture(11,9,16,6,True))
            result,info=pp.make_stencil(str(src),steps=1,size_mm=40,out_dir=d)
            self.assertTrue(Path(result).is_file())
            self.assertTrue(info['files'])


if __name__=='__main__': unittest.main()
