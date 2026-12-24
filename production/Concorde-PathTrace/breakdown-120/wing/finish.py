"""4K continuous sequence and 5K stills from the same camera."""
from render import *
import argparse, gc, hashlib,functools
KEYS=[0,59,118]
EXPOSURE=.0675
@functools.lru_cache(maxsize=1)
def config():
 return {n:pathsha(ROOT/n) for n in ['render.py','lights.py','camera.py','wing_mesh.py','surface.glsl','sampling.py','detail.npy','finish.py','density.py','density.cpp','volume.npy']}
def save(st,folder,k,n,start,shutter,slot=None):
 folder.mkdir(exist_ok=True)
 key=slot if slot else f'{k:04d}'
 path=folder/(key+'.png')
 stamp=folder/(key+'.json')
 tag=config()
 if path.exists() and stamp.exists():
  old=json.loads(stamp.read_text())
  if old['configuration']==tag and old['sha256']==pathsha(path) and old['taps']==n and old['shutter']==shutter and old['frame']==k and old['size']==[st.w,st.h]:
   print(k,'cached',flush=True);return
 t=time.monotonic()
 im=st.draw(k,n,shutter)
 sec=time.monotonic()-t
 assert im.mode=='RGB' and im.size==(st.w,st.h)
 im.save(path,compress_level=2)
 vp,eye=view(k,st.w,st.h)
 a=np.asarray(im)
 report=dict(frame=k,size=im.size,taps=n,shutter=shutter,high_resolution_light_samples=st.light_n*4,eye=eye.tolist(),
   transform=vp.tolist(),configuration=tag,sha256=pathsha(path),contrast=float(a[::6,::6].std()),render_s=round(sec,4),
   gl=st.c.info['GL_RENDERER'])
 stamp.write_text(json.dumps(report,indent=2))
 print(key,round(sec,3),'total',round(time.monotonic()-start,3),flush=True)
def run():
 p=argparse.ArgumentParser()
 p.add_argument('--diagnostic',action='store_true')
 p.add_argument('--production',action='store_true')
 p.add_argument('--stills',action='store_true')
 p.add_argument('--start',type=int,default=0)
 p.add_argument('--stop',type=int,default=119)
 p.add_argument('--taps',type=int)
 p.add_argument('--folder')
 args=p.parse_args()
 dest=ROOT/(args.folder or ('second' if args.diagnostic else ('prints' if args.stills else 'final4k')))
 assert dest.resolve().is_relative_to(ROOT) and dest.resolve()!=ROOT
 w,h=(5120,2144) if args.stills else (3840,1608)
 sm=3
 n=args.taps or (32 if args.diagnostic else 64)
 start=time.monotonic()
 st=Render(w,h,sm);st.light_n=24
 assert st.c.error=='GL_NO_ERROR'
 if args.diagnostic:
  for i in KEYS: save(st,dest,i,n,start,EXPOSURE,'native_'+str(i))
  save(st,dest,59,n,start,0.,'native_static')
 elif args.stills:
  for i in KEYS: save(st,dest,i,n,start,0.)
 else:
  for i in range(args.start,args.stop): save(st,dest,i,n,start,EXPOSURE)
 assert st.c.error=='GL_NO_ERROR'
 if args.production:
  assert not args.diagnostic and not args.stills and not args.folder
  st.c.finish(); st.c.release();del st
  gc.collect()
  w,h=5120,2144
  still=Render(w,h,sm);still.light_n=24
  for i in KEYS: save(still,ROOT/'prints',i,80,start,0.)
  assert still.c.error=='GL_NO_ERROR'
if __name__=='__main__':run()
