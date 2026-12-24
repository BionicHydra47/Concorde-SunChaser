"""Save a scene-colour image and coverage in straight, matching 8- and 16-bit PNGs."""
import struct,zlib,json,hashlib
import numpy as np
from PIL import Image

def digest(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def chunk(fp,kind,body):
    fp.write(struct.pack('>I',len(body)))
    fp.write(kind);fp.write(body)
    fp.write(struct.pack('>I',zlib.crc32(body,zlib.crc32(kind))))

def png16(stream,rgba,alpha=False):
    h,w=rgba.shape[:2]
    step=2 if alpha else 8
    stream.write(b'\x89PNG\r\n\x1a\n')
    chunk(stream,b'IHDR',struct.pack('>IIBBBBB',w,h,16,0 if alpha else 6,0,0,0))
    if not alpha:chunk(stream,b'sRGB',b'\x00')
    encoder=zlib.compressobj(3)
    for start in range(0,h,32):
        rows=rgba[start:start+32]
        data=rows[:,:,3] if alpha else rows
        raw=data.astype('>u2',order='C',copy=True).view(np.uint8).reshape(len(rows),-1)
        # Standard PNG Sub filter, in bytes, handles long transparent scan lines cheaply.
        filtered=np.empty((len(rows),step*w+1),dtype=np.uint8)
        filtered[:,0]=1
        filtered[:,1:1+step]=raw[:,:step]
        filtered[:,1+step:]=raw[:,step:]-raw[:,:-step]
        block=encoder.compress(filtered.tobytes())
        if block:chunk(stream,b'IDAT',block)
    chunk(stream,b'IDAT',encoder.flush())
    chunk(stream,b'IEND',b'')

def save(directory,sensor,info):
    h,w=sensor.shape[:2];spp=info['samples']
    # Data is already straight colour. Convert subsample counts independently,
    # retaining all nonzero coverage down to a single sample.
    values=np.array([(k*65535+spp//2)//spp for k in range(spp+1)],dtype='u2')
    to8=((np.arange(65536,dtype='u4')+128)//257).astype('u1')
    assert to8[values[0]]==0 and to8[values[1]]>0
    pieces=[]
    rgba=sensor.copy()
    hits=np.bincount(sensor[:,:,3].ravel(),minlength=spp+1)
    rgba[:,:,3]=values[sensor[:,:,3]]
    for filename,alpha in [('rgba16.png',False),('alpha16.png',True)]:
        with (directory/filename).open('wb') as fp:png16(fp,rgba,alpha)
        pieces.append(filename)
    rgba8=to8[rgba]
    del rgba
    main=Image.fromarray(rgba8)
    alpha=main.getchannel('A')
    box=alpha.getbbox()
    margins=[box[0],box[1],w-box[2],h-box[3]]
    assert margins[0]>.045*w and margins[2]>.045*w
    assert margins[1]>.056*h and margins[3]>.056*h
    for im,filename in [(main,'straight.png'),(main.convert('RGB'),'color.png'),(alpha,'alpha.png')]:
        im.save(directory/filename,compress_level=3)
        pieces.append(filename)
    info['edge_margins_ltrb']=margins
    info['coverage_histogram']=hits.tolist()
    info['outputs_sha256']={n:digest(directory/n) for n in pieces}
    info['straight_color']=True
    info['coverage']='subpixel sample hits, rounded to nearest normalized code point'
    (directory/'receipt.json').write_text(json.dumps(info,indent=2),encoding='utf8')
    # The small review composites below do not feed the final files.
    test=main.resize((1536,864),Image.Resampling.LANCZOS)
    for name,bg in [('light','#ddd8cf'),('dark','#0a111d')]:
        p=Image.new('RGB',test.size,bg)
        p.paste(test,mask=test.getchannel('A'))
        p.save(directory/(name+'.jpg'),quality=96,subsampling=0)
