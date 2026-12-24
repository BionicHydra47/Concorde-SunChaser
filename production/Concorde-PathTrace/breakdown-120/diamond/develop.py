"""Film scanner aperture limited to the projected lunar limb. Foreground matte untouched outside this strip."""
from pathlib import Path
import json
import argparse,time
from concurrent.futures import ThreadPoolExecutor
import hashlib
import numpy as np
from PIL import Image, ImageFilter
from rail import HOME,cam,sample,ramp
negative=HOME/'negative'
prints=HOME/'frames'
records=HOME/'record'
checks=HOME/'print-qc'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def lowpass(pic,meta,force=None):
    r=float(meta['radius']);x,y=meta['eye'];coc=meta['clear_stop']
    # Sensor-plane low pass. Physical size of the close-up pupil determines its footprint.
    std=.50+.67*ramp(.40,14.,coc) if force is None else force
    yy,xx=np.ogrid[:1072,:2560]
    dist=np.abs(np.hypot((xx+.5-x).astype('f'),(yy+.5-y).astype('f'))-r)
    inner=3.+.003*r+.55*coc
    outer=inner+4.+.15*coc
    rampf=np.minimum(1.,np.maximum(0.,(outer-dist)/(outer-inner)))
    mask=Image.fromarray((255.*rampf*rampf*(3.-2.*rampf)+.5).astype('uint8'))
    rgb=pic.convert('RGB')
    blur=rgb.filter(ImageFilter.GaussianBlur(radius=std))
    out=Image.composite(blur,rgb,mask)
    return out,mask,std
def try_it(i):
    crop=(1610,361,2220,492)
    pic=Image.open(prints/f'{i:04d}.png')
    meta=json.loads((records/f'{i:04d}.json').read_text('utf8'))
    im=Image.new('RGB',(1220,262*4))
    for j,r in enumerate([0.,.76,1.03,1.4]):
        f,mask,k=lowpass(pic,meta,r)
        im.paste(f.crop(crop).resize((1220,262)),(0,262*j))
    im.save(HOME/'aperture-test.png')

def process(i):
    key=f'{i:04d}'
    dst=prints/(key+'.png')
    src=negative/(key+'.png')
    inp=negative/(key+'.json')
    p=checks/(key+'.json')
    if not inp.is_file():
        # Bootstrap a preserved negative from just-rendered local outputs.
        q=records/(key+'.json')
        rec=json.loads(q.read_text('utf8'))
        if not src.is_file():
            assert dst.is_file() and digest(dst)==rec['sha256']
            src.write_bytes(dst.read_bytes())
        assert digest(src)==rec['sha256']
        inp.write_bytes(q.read_bytes())
    r=json.loads(inp.read_text('utf8'))
    assert digest(src)==r['sha256']
    if p.is_file():
        c=json.loads(p.read_text('utf8'))
        assert c['raw']==r['sha256'] and digest(dst)==c['output'] and c['script']==digest(Path(__file__))
        return c
    if dst.exists():assert digest(dst)==r['sha256'],dst
    old=Image.open(src)
    assert old.mode=='RGB' and old.size==(2560,1072)
    im,m,s=lowpass(old,r)
    temp=checks/(key+'.part')
    im.save(temp,format='PNG',compress_level=2)
    with Image.open(temp) as u:
        assert u.mode=='RGB' and u.size==(2560,1072)
        assert u.tobytes()==im.tobytes()
    a=np.asarray(im);b=np.asarray(old)
    yx=np.any(a!=b,axis=2)
    assert not np.any(yx & (np.asarray(m)==0))
    result=dict(t=i,output=digest(temp),raw=r['sha256'],script=digest(Path(__file__)),sigma=s,n=int(yx.sum()),diff_outside=0,
        visible_flux=r['coverage']['visible_flux'],camera=dict(eye=r['eye'],radius=r['radius'],nose=r['nose'],bead=r['bead']))
    temp.replace(dst)
    p.write_text(json.dumps(result,indent=1,allow_nan=False),encoding='utf8')
    return result
def run():
    parser=argparse.ArgumentParser()
    parser.add_argument('--start',type=int,default=0);parser.add_argument('--stop',type=int,default=238)
    parser.add_argument('--test',action='store_true')
    args=parser.parse_args()
    if args.test:return try_it(11)
    assert 0<=args.start<args.stop<=238
    for p in (negative,checks,prints):p.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        for q in pool.map(process,range(args.start,args.stop)):
            if q['t']%12==0 or q['t']==args.stop-1:print(q['t'],q['n'],q['sigma'],flush=True)
if __name__=='__main__':run()
