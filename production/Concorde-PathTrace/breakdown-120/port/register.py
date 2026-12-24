"""Geometric cross-check of the clear entrance. This is an independent pinhole model;
the GPU integrates across lens, exposure time and the full triangle assembly."""
import numpy as np, math
from port import C,X,Y,N,camera,g,HERE
def dot(a,b):
 return np.einsum('...i,...i->...',a,b)
def norm(d):
 return d/np.sqrt(dot(d,d))[...,None]
def raypos(x,d,z):
 return x+((z-x[...,2])/d[...,2])[...,None]*d
def crown(x,d,z,r):
 center=np.array([0.,0.,z-r])
 p=x-center
 hit=dot(d,p)
 q=-hit-np.sqrt(np.maximum(r*r-dot(p,p)+hit*hit,0.))
 v=x+q[...,None]*d
 return v,norm(v-center)
def snell(d,n,eta):
 c=-dot(d,n)
 rad=1.-eta**2*(1.-c**2)
 return eta*d+(eta*c-np.sqrt(np.maximum(0.,rad)))[...,None]*n,rad>=0
def probe(i):
 a=camera(float(i))
 c,s=a['cam'],a['scale']
 # Camera frame expressed in the element's local millimetric basis.
 R=np.stack((X,Y,N),axis=1)
 center=((c-C)*1000)@R
 fw=a['fw']@R;ri=a['right']@R;up=a['up']@R
 y,x=np.mgrid[0:268,0:640]
 rays=norm(fw+((x+.5-320.)*s/320.)[...,None]*ri+((134.-y-.5)*s/320.)[...,None]*up)
 p=raypos(center,rays,1.1)
 mask=np.linalg.norm(p[...,:2],axis=-1)<=55.4
 rays=rays[mask];p=p[mask]
 n=268*640
 if len(rays)==0:return dict(coverage=0.,visible=0.)
 h1,n1=crown(raypos(p,rays,7.),rays,2.45,281.)
 w1,v1=snell(rays,n1,1/1.48)
 h2,n2=crown(h1+.006*w1,w1,-.68,274.)
 w2,v2=snell(w1,n2,1.48)
 r1=np.linalg.norm(raypos(h2,w2,-9.)[:,:2],axis=1)
 r2=np.linalg.norm(raypos(h2,w2,-19.8)[:,:2],axis=1)
 clear=(w2[:,2]<-.16)&v1&v2&(r1<53.6)&(r2<51.65)
 # From the script's documented physical scan in the glass frame.
 t=max(0,min(1,(i-111.)/55.));edge=-66.+132.*t*t*(3.-2.*t)
 on=(h1[:,:2]@np.array([.967,.254]))<=edge
 result=dict(coverage=round(float(clear.sum()/n),6),visible=round(float((on&clear).sum()/n),6))
 if clear.any():
  thick=np.linalg.norm((h2-h1)[clear],axis=1)
  result.update(ray_travel_min_mm=round(float(thick.min()),4),ray_travel_max_mm=round(float(thick.max()),4))
 return result
def check():
 import json
 g['SZ']=(3840,1608)
 p={f:probe(f) for f in [0,43,59,80,90,110,119,128,134,140,146,150,158,165,177,189,200,214,225,237]}
 assert p[110]['visible']==0. and p[165]['visible']==p[165]['coverage']
 assert p[237]['coverage']==1 and p[237]['visible']==1
 assert abs(p[237]['ray_travel_min_mm']-3.13)<.01
 (HERE/'predicted-bore.json').write_text(json.dumps(p,indent=2))
 return p
if __name__=='__main__': print(check())
