"""ATELIER 001 | camera and timing change after the first screening."""
from motion5 import *
import stage4 as st
FSTOP=234
def ignition():
 o=V(-22.63,-5.92,-1.33);t=V(-19.9,-5.19,-1.48);v=o-t
 distance=np.linalg.norm(v)
 return np.rad2deg(np.arctan2(v[0],-v[1])),np.rad2deg(np.arcsin(v[2]/distance)),-np.rad2deg(.066),float(distance*.792),t,float(distance)
def timeline6(f):
 q=step(12,102,f);hold=step(76,163,f)
 pull=step(25,81,f)
 re=step(156,207,f);sw=step(192,230,f);raise_=step(215,235,f)
 az=34+3.3*q-6.6*hold-23*re-83*sw
 el=24+8.2*q-3.75*hold-6*re-39*step(198,221,f)+19.5*raise_
 roll=20+1.95*q-4.5*hold-9*re-14*sw+1.75*raise_
 z=step(201,229,f)
 width=58+28.7*pull-1.45*hold-21.*re
 at=V(2,0,.2)+V(3.2,0,-.15)*pull-V(.73,0,.38)*hold-V(4.6,0,.28)*re
 dist=120+52*pull-36*re
 goal=ignition()
 if f>198:
  # Log-lens move through the final row of airfoils, carrying forward motion across the cut.
  u=np.clip((f-198)/36,0,1)
  swing=step(198,231,f)
  expo=(.53*u*u*(3-2*u)+.47*u*u*u*u)
  width=width**(1-expo)*goal[3]**expo
  dist=dist**(1-expo)*goal[5]**expo
  at=at*(1-swing)+goal[4]*swing
  a=step(223,234,f)
  az=az*(1-a)+goal[0]*a;el=el*(1-a)+goal[1]*a;roll=roll*(1-a)+goal[2]*a
  if f>=234:
   # The extra handle continues a short distance down the optical axis.
   d=1-.115*step(234,246,f);dist*=d;width*=d
 return az,el,roll,width,at,dist
class Animated6(Animated):
 def __init__(self,folder):
  super().__init__(folder)
  self.modulate()
 def modulate(self):
  az,el,roll,width,at,dist=WIDE
  r,u,d=basis(az,el,roll)
  def inv(xy,depth):
   x,y=xy
   return at+depth*d+(r*x+u*y)*(dist-depth)/dist
  coords=[(14.6,8.95),(11.85,13.08),(8.8,-8.95),(8.62,-13.32)]
  depths=[-20,-29,13,21]
  for i,n in enumerate(self.names):
   p=n.replace('-return','').split('/')
   if p[0]=='Olympus':
    k=int(p[2]);s=1 if p[1]=='Port' else -1;ix=k+int(s==-1)*2
    joint=V(-13.43,s*(4.927+(k*2-1)*.716),-1.54)
    drift=V(.53*(k*2-1),s*.94*(k*2-1),-.68*(k*2-1))
    t=inv(coords[ix],depths[ix])
    self.share[i]=t-joint-drift-self.moves[i,0]
   if p[0]=='Gear':
    k=int(p[1])
    if k==0:self.moves[i,0]+=r*2.63
    if k in (1,2):self.moves[i,0]+=r*(-1.45 if k==2 else -.35)+u*(-1.70 if k==2 else -.27)
    if k==3:self.moves[i,0]+=r*-2.6+u*1.3
   if p[0]=='Wing':
    s=1 if p[1]=='Port' else -1
    self.moves[i,0]+=r*(-.8 if s==1 else -.3)+u*(-.8 if s==1 else -.56)
    if 'dorsal' in n and s==1:self.spins[i,0]=-12
    if 'dorsal' in n and s==-1:
     self.spins[i,0]=-18.2;self.moves[i,2]+=u*(-.27)
    if 'droop' in n:
     self.moves[i,2]+=u*(.83 if s==1 else -.89)+r*.27
    if p[2].startswith('ventral'):self.spins[i,0]=-42
   if p[0]=='Science' and 'roof' in n:
    self.moves[i,2]+=u*1.28
 def calc(self,f):
  w=self.wave;sig=self.sig
  spread=self.motor*-.67+self.wing*.68+self.keel*.12
  a=step(31+w*2+spread*5,65+w*2+spread*9,f)
  b=step(48+w*4+spread*4,81+w*3+spread*6,f)
  c=step(65+w*3+sig*3,89+w*2+sig*3,f)
  slide=step(41,86,f)
  fine=step(137+sig*6+w*3,163+sig*8+w*3,f)
  panel=step(155+sig*3+self.wing*4+self.motor*4,185+sig*3+self.wing*2,f)
  rail=step(158,188,f)
  start=181+self.wing*3+self.tail*1.52-self.mechanism*9-self.motor*2+sig*2
  lock=197+self.wing*1.83-self.motor*1.4-self.mechanism*2+sig*1.28
  close=step(start,lock,f)
  c-=np.where(self.det,step(171+sig*2,201+sig*3,f),fine)
  b-=np.where(self.det,step(190+sig*3,206,f),panel)
  a-=np.where(self.det,step(191,206,f),close)
  off=(self.moves*np.stack([a,b,c],1)[:,:,None]).sum(1)+self.share*(slide-rail)
  m=np.tile(np.eye(4,dtype='f'),(len(self.parts),1,1))
  m[:,:3,:3]=rotation(self.spins*b[:,None])
  m[:,:3,3]=off+self.pivots-(m[:,:3,:3]@self.pivots[:,:,None])[:,:,0]
  return m
def material6(fs):
 return fs.replace('uniform vec3 eye,sun;', 'uniform vec3 eye,sun;uniform float clock_;').replace('frag=vec4(base,1);',"""
 float passage=smoothstep(169.,204.,clock_)*(1.-smoothstep(204.,219.,clock_));
 float spot=exp(-pow((p.x-(-14.+.392*(clock_-185.)))*.269,2.))*exp(-pow((p.y+.05)*.62,2.));
 float window=smoothstep(1.49,1.53,local.z)*step(abs(local.y),.35)*step(abs(local.x+6.91),4.6);
 float metalBand=smoothstep(.32,.83,met);
 float keyMove=exp(-pow((p.x+17.-(clock_-76.)*.48)/9.4,2.));
 base+=vec3(.71,.37,.109)*passage*spot*(window*(.62+.73*metalBand)+.13*sat(N.z));
 base+=vec3(.78,.51,.316)*metalBand*(.07+.56*keyMove)*max(.0,N.z);
 float warm=smoothstep(217.,234.,clock_);
 base=mix(base,base*vec3(1.09,.72,.53)+vec3(.024,.009,.005),warm);
 frag=vec4(base,1);
 """)
class Stage6(Stage):
 def draw(self,f,*a,**k):
  self.gpu['clock_']=float(f)
  return super().draw(f,*a,**k)
if __name__=='__main__':
 st.pose=timeline6;st.Rig=Animated6;st.FS=material6(st.FS);st.Stage=Stage6;st.main()

