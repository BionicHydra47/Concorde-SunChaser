"""Source and geometry audit for one fixed science-bay view. No OpenGL startup."""
from pathlib import Path
import json,hashlib,sys
import numpy as np
HOME=Path(__file__).resolve().parent
PT=HOME.parents[2]
PROD=PT.parent/'Concorde-Production'
MODEL=PROD/'Atelier-001/D10-rig'
PLANE=PROD/'concorde/editor/locked/CloudA/airframe'
PUPIL=PROD/'SunChaser/Pupil06/object-full.json'
REF=PT/'vnext/release-vnext04/phase2/lens'
parts=json.loads((MODEL/'rig.json').read_bytes())['parts']
mesh=np.load(MODEL/'mesh.npy',mmap_mode='r')
tri=mesh[:,:18].reshape(-1,3,6)[:,:,:3]
P=json.loads(PUPIL.read_bytes())
C,N,U,V=[np.asarray(P[q]) for q in ('centre','normal','U','V')]
def indices(name):
 p=next(q for q in parts if q['name']==name)
 return slice(p['start'],p['start']+p['n'])
def hits(o,d,ids):
 a,b,c=tri[ids].astype('f8').transpose(1,0,2)
 e1=b-a;e2=c-a;t=o-a;h=np.cross(d,e2);det=(e1*h).sum(1)
 inv=np.where(abs(det)>1e-14,1./np.maximum(abs(det),1e-20)*np.sign(det),0.)
 q=np.cross(t,e1);u=(t*h).sum(1)*inv;v=(q*d).sum(1)*inv;r=(q*e2).sum(1)*inv
 keep=(u>=-1.e-8)&(v>=-1.e-8)&(u+v<=1.+1e-8)&(r>0)&(r<2.4)&(abs(det)>1.e-14)
 sort=np.argsort(r[keep]);return ids[keep][sort],r[keep][sort]
def same():
 plane=np.fromfile(PLANE/'plane.bin','<f').reshape(-1,25)
 v=plane[:,:18].reshape(-1,3,6)[:,:,:3]
 centers=v.mean(1)
 near=(plane[:,24]>.91)&(np.linalg.norm(centers-C,axis=1)<.06)&(np.abs((centers-C)@N)<.0038)
 a=plane[near];b=mesh[indices('Science/station1/roof1')]
 def sha(data):return hashlib.sha256(np.ascontiguousarray(data).tobytes()).hexdigest()
 def sortedrows(data):return sorted(row.tobytes() for row in data)
 print('master flight faces',len(a),'D10',len(b),'same_order',np.array_equal(a,b),'multiset',sortedrows(a)==sortedrows(b))
 assert len(a)==len(b)==642 and sortedrows(a)==sortedrows(b)
 return dict(plane_642_sha256=sha(a),model_642_sha256=sha(b),same_order=bool(np.array_equal(a,b)),identical_triangles=True)
def main():
 h=same()
 assert len(parts)==805 and len(tri)==1126392
 names=[p['name'] for p in parts]
 group=np.repeat(np.arange(len(parts)),[p['n'] for p in parts])
 lo=tri.min(1);hi=tri.max(1)
 ids=np.where((hi[:,0]>-7.85)&(lo[:,0]<-7.25)&(hi[:,1]>-.40)&(lo[:,1]<.31)&(hi[:,2]>-.6))[0]
 results=[]
 for u,v in [(0,0),(.02,0),(-.02,0),(0,.02),(0,-.02),(.06,0),(-.06,0),(0,.08),(-.10,0),(.15,.10),(.25,0)]:
  o=C+N*.10+U*u+V*v;ix,rr=hits(o,-N,ids);out=[]
  for i,t in zip(ix,rr):
   hit=dict(name=names[group[i]],point=(o-t*N).round(6).tolist(),d_mm=round((float(t)-.10)*1000.,3),face=int(i))
   if not out or abs(out[-1]['d_mm']-hit['d_mm'])>.002 or out[-1]['name']!=hit['name']:out.append(hit)
  print(u,v,[(q['name'],q['d_mm']) for q in out[:9]])
  results.append(dict(du_mm=u*1000,dv_mm=v*1000,hits=out))
 summary=dict(aperture=C.tolist(),axis=N.tolist(),match=h,original=str(REF),parts=[q for q in parts if q['name'].startswith('Science/station1/')],ray_tests=results)
 (HOME/'alignment.json').write_text(json.dumps(summary,ensure_ascii=False,indent=1),encoding='utf8')
if __name__=='__main__':main()

