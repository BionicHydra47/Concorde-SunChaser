"""CPU-only camera-to-triangle clearance and composition audit."""
from path import *
import json
def dist2(p):
 a,b,c=np.swapaxes(p,0,1)
 dot=lambda a,b:(a*b).sum(1)
 ab=b-a;ac=c-a;bc=c-b
 def edge(p,v):
  q=p+v*(np.clip(-dot(p,v)/np.maximum(1e-18,dot(v,v)),0.,1.))[:,None]
  return dot(q,q)
 n=np.cross(ab,ac);nn=dot(n,n)
 # Origin's projection lies on the face when all three oriented edge tests agree.
 on=(dot(np.cross(ab,-a),n)>=0)&(dot(np.cross(bc,-b),n)>=0)&(dot(np.cross(-ac,-c),n)>=0)&(nn>1e-17)
 inside=dot(a,n)**2/np.maximum(nn,1e-17)
 return np.where(on,inside,np.minimum(edge(a,ab),np.minimum(edge(b,bc),edge(c,-ac))))
def clearance(rig,frames):
 data=[]
 for f in frames:
  tr=transforms(rig,f)
  eye=curve(EYES,f)
  lo=np.array([x['bounds'][0] for x in rig.parts])
  hi=np.array([x['bounds'][1] for x in rig.parts])
  q=np.einsum('kji,kj->ki',tr[:,:3,:3],eye[None,:]-tr[:,:3,3])
  d=np.linalg.norm(q-np.clip(q,lo,hi),axis=-1)
  nearest=None;best=2.
  for i in d.argsort():
   if d[i]>best:break
   p=rig.parts[i]
   vv=rig.mesh[p['start']:p['start']+p['n'],:18].reshape(-1,3,6)[:,:,:3]-q[i][None,None,:]
   # reject triangles outside local box
   sel=np.all((vv.min(1)<=best)&(vv.max(1)>=-best),axis=1)
   if not np.any(sel):continue
   dist=float(np.sqrt(dist2(vv[sel])).min())
   if dist<best:nearest=rig.names[i];best=dist
  data.append(dict(f=float(f),xyz=eye.round(5).tolist(),part=nearest,clearance_capped_2m=best))
 return data
if __name__=='__main__':
 # Edge, vertex, face and degenerate segment cases.
 cases=np.array([[[1,-1,0],[1,1,0],[3,0,0]],[[1,0,0],[1,1,0],[2,1,0]],[[1,1,2],[-1,1,2],[0,-1,2]],[[-1,0,0],[1,0,0],[0,0,0]]],float)
 assert np.allclose(dist2(cases),[1.,1.,4.,0.])
 rig=cine.Animated10(SRC/'D10-rig')
 samples=clearance(rig,np.arange(0,296.01,.5))
 print(sorted(samples,key=lambda x:x['clearance_capped_2m'])[:4])
 print([(x['f'],x['part'],round(x['clearance_capped_2m'],3)) for x in samples[::6] if x['part']])
 (ROOT/'clearance.json').write_text(json.dumps(samples,indent=1))

