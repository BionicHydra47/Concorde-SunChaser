"""Station side reveal, local 0000-0088. Run only through ../gpu.py."""
import json, time, argparse, hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from deliver import ROOT,SRC,View,settings,points,transforms,digest
from saddle import VARIANT
TARGET=ROOT/'final4k'
RECEIPTS=ROOT/'receipts'
SPP=128
def sources():
 files=[ROOT/n for n in ('studio.py','deliver.py','production.py','studio.glsl','wall.glsl','sampler.py','finish4k.glsl','halo4k.glsl','saddle.py','trim.py')]
 files+=[SRC/n for n in ('trace10.glsl','cine10.py','stella.py','bvh.py','forge8.py','works10.py','D10-rig/rig.json','D10-rig/mesh.npy')]
 files+=[ROOT/VARIANT/n for n in ('mesh.npy','rig.json','trim.json','bvh/points.npy','bvh/trees.npy','bvh/bounds.npy')]
 return {str(p):digest(p) for p in files}
def fingerprint(s):
 return hashlib.sha256(json.dumps(s,sort_keys=True).encode('utf-8')).hexdigest()
def ready(k,code):
 p=TARGET/f'{k:04d}.png';r=RECEIPTS/f'{k:04d}.json'
 if not p.exists() and not r.exists():return False
 if not r.is_file():raise ValueError('Unverified frame found '+str(p))
 m=json.loads(r.read_bytes())
 assert m['source']==code and m['frame']==k and m['sha256']==digest(p),str(p)
 return True
def run(first,last,tracks=False):
 assert 0<=first<=last<=88
 TARGET.mkdir(exist_ok=True);RECEIPTS.mkdir(exist_ok=True)
 src=sources()
 code=fingerprint(src)
 stamp=ROOT/'render-inputs.json'
 if stamp.exists():assert json.loads(stamp.read_bytes())['digest']==code
 else:stamp.write_text(json.dumps(dict(files=src,digest=code),indent=2))
 keys=[k for k in range(first,last+1) if not ready(k,code)]
 if keys:
  view=View(3840,VARIANT)
  assert np.array_equal(transforms(view.scene),np.tile(np.eye(4),(805,1,1)))
  for k in keys:
   if (ROOT.parent/'STOP').exists():raise SystemExit(37)
   t=time.perf_counter()
   pose,v,span=settings(k+149)
   img=view.draw(pose,v,SPP,span,frame=k)
   assert img.size==(3840,1608) and img.mode=='RGB'
   p=TARGET/f'{k:04d}.png';tmp=RECEIPTS/f'{k:04d}.inprogress'
   img.save(tmp,format='PNG',compress_level=2)
   with Image.open(tmp) as im:
    assert im.size==img.size and im.mode==img.mode and im.tobytes()==img.tobytes()
   meta=dict(source=code,frame=k,global_frame=k+149,pose=pose,reveal=v,section=span,width=3840,height=1608,samples=SPP,
             gpu=view.c.info['GL_RENDERER'],sha256=digest(tmp),bytes=tmp.stat().st_size,took=round(time.perf_counter()-t,2))
   tmp.rename(p)
   (RECEIPTS/f'{k:04d}.json').write_text(json.dumps(meta,indent=1))
   print('render',k,'time',meta['took'],'size',meta['bytes'],'sha',meta['sha256'][:16],flush=True)
   if k==88:img.crop((1200,81,2640,1575)).save(ROOT/'mounted-native.png')
  del view
 if tracks:points(VARIANT)
if __name__=='__main__':
 parser=argparse.ArgumentParser()
 parser.add_argument('first',type=int)
 parser.add_argument('last',type=int)
 parser.add_argument('--tracks',action='store_true')
 args=parser.parse_args()
 run(**vars(args))
