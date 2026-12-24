"""CPU verification of projected anchors against final D11-derived render triangles."""
from pathlib import Path
import numpy as np, ctypes as ct, sys, subprocess, json, math
DIR=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(DIR.parent))
from camera import view,ROOT,R,ASSET,X,Y,Z,pathsha
sys.path.insert(0,str(ASSET))
from bvh import make_tree
W,H=3840,1608
frames=np.arange(119)
def build():
 msvc=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.39.33519')
 sdk=Path(r'C:\Program Files (x86)\Windows Kits\10')
 bin=msvc/'bin/Hostx64/x64'
 inc=[msvc/'include',*[sdk/'Include/10.0.22621.0'/k for k in ('ucrt','shared','um')]]
 lib=[msvc/'lib/x64',*[sdk/'Lib/10.0.22621.0'/k/'x64' for k in ('ucrt','um')]]
 subprocess.run([str(bin/'cl.exe'),'/nologo','/O2','/EHsc','/MD','/std:c++17','/LD',*['/I'+str(p) for p in inc],'check.cpp','/link',*['/libpath:'+str(p) for p in lib]],cwd=DIR,check=True)
def vertices():
 # Original D11 hexahedron centre. Reproduce wing_mesh.py's rail() convention.
 def centroid(v):
  p=v[:12,:18].reshape(-1,6)[:,:3]
  return p[0]+.5*((p[5]-p[0])+(p[1]-p[0])+(p[6]-p[0]))
 m=np.load(R/'mesh.npy',mmap_mode='r');j=json.loads((R/'rig.json').read_text())
 points={}
 for record in j['parts']:
  name=record['name']
  if not name.startswith('Wing/Starboard/'):continue
  n=name.split('/')[-1]
  g=m[record['start']:record['start']+record['n']]
  if n.startswith('capplates') and int(n[-2:])<5:
   for k in range(0,len(g),84):
    points[n+'.'+str(k//84)]=centroid(g[k:])+.018*X+(.018+.057+.0068*.32)*Z
  if n.startswith('lattice'):
   for k in range(0,len(g),108):
    up=centroid(g[k:]);lo=centroid(g[k+12:])
    if up[0]<-5.5 and -8.5<up[1]:
     points[n+'.'+str(k//108)]=.5*(up+lo)-(.03+.014*.77)*Y
 return points
def projector(points,frames=frames):
 poses=[view(k,W,H) for k in frames]
 mat=np.array([q[0] for q in poses],float)
 eye=np.array([q[1] for q in poses],float)
 target=np.array(points,dtype='d').reshape(-1,3)
 t=np.c_[target,np.ones(len(target))]@np.swapaxes(mat,1,2)
 pos=(t[:,:,:2]/np.maximum(t[:,:,3:],.00001))*np.array([1920,-804])+np.array([1920,804])-.5
 return pos,eye
def check(settings,frame=frames):
 if not (DIR/'check.dll').exists() or (DIR/'check.cpp').stat().st_mtime>(DIR/'check.dll').stat().st_mtime:build()
 fn=ct.CDLL(str(DIR/'check.dll')).depth
 fn.argtypes=[ct.c_int]*2+[ct.c_void_p]*6;fn.restype=None
 actual=np.load(ROOT/'detail.npy',mmap_mode='r')
 p=np.ascontiguousarray(actual[:,:,:3])
 tree,order=make_tree(p.mean(1),p,None,6)
 faces=np.ascontiguousarray(p[order],'d')
 points=np.array(list(settings.values()),'d')
 pos,eye=projector(points,frame)
 goals=np.tile(points,(len(frame),1))
 eyes=np.ascontiguousarray(np.repeat(eye,len(points),axis=0),'d')
 delta=np.zeros(len(eyes),'f');t=np.zeros(len(eyes),np.int32)
 fn(len(eyes),len(tree),*[a.ctypes.data for a in [tree,faces,eyes,goals,delta,t]])
 hit=np.where(t<0,-1,order[t])
 return pos,delta.reshape(pos.shape[:2]),hit.reshape(pos.shape[:2]),actual
if __name__=='__main__':
 spec=vertices()
 pos,delta,hit,actual=check(spec)
 candidates={}
 for i,(key,point) in enumerate(spec.items()):
  x,y=pos[:,i].T
  part=actual[hit[:,i],0,6]
  ok=(x>160)&(x<3680)&(y>120)&(y<1488)&(abs(delta[:,i])<.007)
  # Only the cap or socket itself may occlude its visible centre.
  ok &=(part==3 if key.startswith('cap') else np.isin(part,[10,5]))
  start=np.flatnonzero(np.diff(np.r_[0,ok,0])==1)
  stop=np.flatnonzero(np.diff(np.r_[0,ok,0])==-1)
  if len(start)==0:continue
  ix=(stop-start).argmax()
  a,b=start[ix],stop[ix]
  if b-a<38:continue
  candidates[key]=[int(a),int(b-1)]
  print(key,a,b-1,'from',pos[a,i].round(1),'via',pos[(a+b)//2,i].round(1),'to',pos[b-1,i].round(1),'max error mm:',round(float(abs(delta[a:b,i]).max())*1000,3), np.unique(part[a:b]))
 (DIR/'candidates.json').write_text(json.dumps(candidates,indent=2))
