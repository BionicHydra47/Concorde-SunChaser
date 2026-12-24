"""Smooth camera and rigid mesh transforms for a single uninterrupted orbit."""
from pathlib import Path
import rails as hero
import sys,math
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
SRC=ROOT.parents[2]/'Concorde-Production/Atelier-001'
sys.path.insert(0,str(SRC))
import cine10 as cine
from cine10 import V,gl
import numpy as np
def curve(keys,t):
 # Monotone Hermite on unevenly spaced keys, with independent extrema per channel.
 a=np.array(keys,float)
 dt=np.diff(a[:,0])
 dv=np.diff(a[:,1:],axis=0)/dt[:,None]
 slopes=np.zeros_like(a[:,1:])
 for i in range(1,len(a)-1):
  p=2.*dt[i]+dt[i-1];q=dt[i]+2.*dt[i-1]
  sel=dv[i-1]*dv[i]>1e-13
  slopes[i,sel]=(p+q)/(p/dv[i-1,sel]+q/dv[i,sel])
 slopes[0]=dv[0];slopes[-1]=dv[-1]
 i=max(0,min(len(a)-2,int(np.searchsorted(a[:,0],t)-1)))
 u=(t-a[i,0])/dt[i]
 return a[i,1:]*(1-u)**2*(1+2*u)+a[i+1,1:]*u*u*(3-2*u)+dt[i]*u*(1-u)*((1-u)*slopes[i]-u*slopes[i+1])
# Eye in the exploded rig's world frame. X extends to the nose. Z is up.
EYES=[
 (0, 89.2,-121.0,88.4),
 (18,84.0,-82.7,51.5),
 (42,63.,-34.0,13.4),
 (63,48.,-18.9,4.5),
 (82,36.,-15.5,.17),
 (104,24.0,-14.55,-1.0),
 (124,13.4,-15.8,-1.4),
 (150,1.1,-14.85,-1.67),
 (167,-8.1,-14.9,-1.35),
 (182,-16.3,-14.55,-1.31),
 (196,-23.6,-14.15,-1.77),
 (209,-30.5,-13.6,-2.5),
 (227,-42.6,-5.1,-5.2),
 (250,-51.7,29.5,6.3),
 (273,-56.,89.,54.5),
 (296,-62.30,133.62,88.59),
]
# Frame, yaw, tilt, roll, horizontal angle of view, focus distance, aperture radius.
LENS=[
 (0,34.8,30.9,20.2,28.95,172,.03),
 (18,43.9,24.0,15.5,38.0,121,.04),
 (42,60.,12.2,4.,60.2,61.9,.06),
 (63,77.2,6.,-7.5,72.,32.5,.05),
 (84,90.,3.4,-15.4,78.2,13.0,.025),
 (101,88.,2.,-7.,85.,6.65,.014),
 (125,65.,-1.45,7.,72.,9.45,.015),
 (151,74.,-3.2,6.,78.,8.5,.012),
 (167,80.,-6.7,-6.,83.,5.5,.005),
 (181,30.,-11.2,-12.5,90.0,4.5,.004),
 (197,-34.,-16.0,-15.,91.,8.,.01),
 (212,-63.,-11.5,-12.,81.,15.5,.03),
 (229,-87.,-8.,-3.,67.,37.,.05),
 (251,-120.7,8.,8.,69.,59.,.055),
 (273,-147.9,27.30,14.1,45.5,113.,.045),
 (296,-155.,31.,15.0,32.55,172.,.032),
]
def camera(f,aspect=160/67,jx=0.,jy=0.,ox=0.,oy=0.):
 eye=curve(EYES,f)
 yaw,tilt,roll,fov,dof,r=curve(LENS,f)
 M=cine.basis(yaw,tilt,roll).astype(float)
 eye=eye+M.T@np.array([ox*r,oy*r,0.])
 view=np.eye(4);view[:3,:3]=M;view[:3,3]=-M@eye
 n=.035;b=328.
 focal=1./math.tan(math.radians(.5*fov))
 proj=np.array([[focal,0,0,0],[0,focal*aspect,0,0],[0,0,-(b+n)/(b-n),-2.*n*b/(b-n)],[0,0,-1,0]])
 proj[0,2]=-(r*ox*focal/dof+jx);proj[1,2]=-(r*oy*focal*aspect/dof+jy)
 return (proj@view).astype('f'),eye.astype('f'),M.astype('f'),focal
def retarget(rig):
 # Individual rigid rails move the large major assemblies to their opposite-side presentation.
 M=cine.basis(205.,31.,15.)
 src=rig.calc(114.)
 dest=np.zeros((len(rig.parts),3),'f')
 times=np.zeros((len(rig.parts),2),'f')
 for k,name in enumerate(rig.names):
  p=name.split('/')
  t=(219.,282.)
  x=y=z=0.
  if p[0]=='Body':
   if 'port' in p[2]:y=-1.8
   if 'starboard' in p[2]:y=2.15
   if 'crown' in p[2]:y=2.65
   if 'keel' in p[2]:y=-3.45
   if p[1]=='01' and ('port' in p[2] or 'starboard' in p[2] or 'crown' in p[2] or 'keel' in p[2]):x=-.65
  elif p[0]=='Science':
   if 'roof' in p[2]:x=-6.;y=4.1
  elif p[0]=='Fin':
   x=8.;y=2.25;z=-15.
  elif p[0]=='Wing':
   if p[1]=='Starboard':
    t=(207.,272.)
    x=4.5;z=-6.;y=3.75
    if p[2].startswith('dorsal'):y+=1.1
    if p[2].startswith('ventral'):y+=.7
    if p[2].startswith('droop'):y+=.6
   else:
    t=(172.,251.)
    x=6.;z=-10.;y=-6.45
    if p[2].startswith('dorsal'):y-=1.45
    if p[2].startswith('ventral'):y+=1.15
  elif p[0]=='Olympus':
   if p[1]=='Port':
    t=(158.,241.)
    if p[2]=='0':x=-3.45;y=11.65;z=-9.
    else:x=-8.6;y=11.1;z=-12.
   else:
    t=(156.,245.)
    if p[2]=='0':x=-11.;y=7.55;z=-1.0
    else:x=-9.5;y=7.8;z=-1.0
  elif p[0]=='Gear':
   x,y,z=[(-18.,-.5,1.),(25.,-3.,0.),(23.,-3.,0.),(3.,-5.,0.)][int(p[1])]
  dest[k]=M.T@V(x,y,z)
  times[k]=t
 return src,dest,times
def transforms(rig,f=0):
 if not hasattr(rig,'_orbit'):rig._orbit=retarget(rig)
 original,rails,times=rig._orbit
 m=original.copy()
 v=cine.step(times[:,0],times[:,1],f)
 m[:,:3,3]+=rails*v[:,None]
 return hero.tilt(rig,f,m,v,cine.basis(205.,31.,15.))

