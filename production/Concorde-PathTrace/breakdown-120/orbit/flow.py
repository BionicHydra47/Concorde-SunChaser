"""Estimate moving foreground displacement from the current and next camera projections on CPU."""
from path import *
from cpu import build
import ctypes as ct,json
def audit(width=400):
 if not (ROOT/'layout.dll').exists():build()
 fn=ct.CDLL(str(ROOT/'layout.dll')).layout
 fn.argtypes=[ct.c_int]*3+[ct.c_void_p]*6;fn.restype=None
 rig=cine.Animated10(SRC/'D10-rig')
 ids=np.array([[p['start'],p['n']] for p in rig.parts],dtype='i4')
 w,h=width,round(width*1072/2560)
 X=np.linspace(1/w-1.,1.-1/w,w)
 Y=np.linspace(1.-1/h,1/h-1.,h)
 xx,yy=np.meshgrid(X,Y)
 rows=[]
 for k in range(0,297,4):
  vp,eye,rot,foc=camera(k,w/h)
  tr=transforms(rig,k)
  mat=np.ascontiguousarray(vp@tr,'f');tr=np.ascontiguousarray(tr,'f')
  z=np.zeros((h,w),'f');buf=np.empty((h,w,3),'u1');buf[:]=[8,15,25]
  fn(w,h,len(ids),*[x.ctypes.data for x in (rig.mesh,ids,mat,z,buf,tr)])
  mask=z>.0
  x=xx[mask];y=yy[mask]
  world=np.stack([x/foc,y*h/(w*foc),-np.ones_like(x)],1)@rot
  v=eye+world/z[mask,None]
  p=camera(k+1,w/h)[0]
  q=v@p[:,:3].T+p[:,3]
  fx=q[:,0]/q[:,3]-x;fy=q[:,1]/q[:,3]-y
  ds=np.hypot(fx*1280,fy*536)
  rho=round(float(mask.mean()),4)
  rows.append(dict(k=k,fill=rho,displacement_px=np.round(np.percentile(ds,[25,50,75,90,95,99]),2).tolist()))
 print('min fill',min(rows,key=lambda p:p['fill']))
 for begin,end in [(0,48),(48,84),(84,124),(124,161),(161,202),(202,231),(231,266),(266,297)]:
  data=[s['displacement_px'] for s in rows if begin<=s['k']<end]
  print(begin,end,np.round(np.mean(data,axis=0),1),'max',np.round(np.max(data,axis=0),1),flush=True)
 (ROOT/'motion.json').write_text(json.dumps(rows,indent=1),encoding='utf-8')
if __name__=='__main__':audit()

