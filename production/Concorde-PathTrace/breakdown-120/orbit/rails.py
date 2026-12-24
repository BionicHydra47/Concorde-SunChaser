"""Additional rigid motion for the reverse hero view. No image-layer repositioning."""
import numpy as np
from math import sin,cos,radians
def deck(name):
 a=name.split('/')
 if a[0]=='Fin':return 'Fin'
 if a[0]!='Wing':return None
 kind=a[2].replace('-return','').rstrip('0123456789')
 if kind in ['lattice','spar','cap','jack']:kind='ribs'
 return a[1]+'/'+kind
# Projected metre targets in the final camera gate. X is automatically retained.
# One pivot per wing section ensures the tissue of struts remains intact.
DATA={
 'Port/dorsal':(-30,-10.72,-1.3),
 'Port/ribs':(-17,-12.90,0.),
 'Port/ventral':(-34,-15.70,-.3),
 'Port/droop':(-24,-12.3,-1.),
 'Port/elevon':(-26,-12.4,.55),
 'Starboard/dorsal':(-17,15.21,-5.),
 'Starboard/ribs':(-14,12.38,-3.),
 'Starboard/ventral':(-24,11.35,-4.1),
 'Starboard/droop':(-18,13.3,-4.),
 'Starboard/elevon':(-24,11.7,-3.),
 'Fin':(0,11.20,4.35)
}
def init(rig,M,orig,dest):
 ss=[deck(n) for n in rig.names]
 idxs={}
 for name,(angle,y,x) in DATA.items():
  ids=np.array([i for i,n in enumerate(ss) if n==name])
  points=[]
  for i in ids:
   part=rig.parts[i]
   v=rig.mesh[part['start']:part['start']+part['n'],:18].reshape(-1,6)[:,:3]
   q=v@orig[i,:3,:3].T+orig[i,:3,3]+dest[i]
   points.append(q)
  v=np.concatenate(points)
  pivot=(v.max(axis=0)+v.min(axis=0))*.5
  a=radians(angle)
  R=M.T@np.array([[1.,0,0],[0.,cos(a),-sin(a)],[0.,sin(a),cos(a)]])@M
  yv=((v-pivot)@R.T+pivot)@M.T
  projection=yv[:,1]*172./(172.-yv[:,2])
  adjust=y-(projection.min()+projection.max())*.5
  move=M.T@np.array([x,adjust,0.])
  idxs[name]=(ids,angle,pivot,move)
 return idxs
def tilt(rig,t,m,frac,M):
 src,rails,times=rig._orbit
 if t<=171:return m
 if not hasattr(rig,'_rails'):rig._rails=init(rig,M,src,rails)
 for ids,angle,pivot,move in rig._rails.values():
  v=frac[ids[0]]
  if not v:continue
  a=radians(v*angle)
  R=M.T@np.array([[1.,0,0],[0.,cos(a),-sin(a)],[0.,sin(a),cos(a)]])@M
  m[ids,:3,:3]=R@src[ids,:3,:3]
  m[ids,:3,3]=(src[ids,:3,3]+rails[ids]-pivot)@R.T+pivot-rails[ids]*(1.-v)+move*v
 return m

