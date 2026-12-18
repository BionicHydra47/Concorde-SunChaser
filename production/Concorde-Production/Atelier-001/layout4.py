from stage4 import *
# Screen rhythm only sets the TARGET of each whole engine at the wide reveal.
# All target locations are converted to fixed 3D coordinates for a parallax-preserving camera orbit.
WIDE=(34,31,20.0,84,V(5.0,0,.15),169)
OPEN=(34,24,20,58,V(2,0,.2),120)
class Layout(Rig):
 def __init__(self,folder):
  super().__init__(folder)
  self.old=self.moves.copy();self.sp0=self.spins.copy()
  self.names=[p['name'] for p in self.parts]
  self.cls=np.asarray([n.split('/')[0] for n in self.names])
  self.layout()
 def layout(self,cam=WIDE,kind=0):
  self.moves=self.old.copy(); self.spins=self.sp0.copy()
  az,el,roll,width,at,dist=cam
  basis0=basis(az,el,roll)
  r,u,d=basis0
  def project(point):
   q=basis0@(np.array(point)-at)
   return q[:2]*dist/(dist-q[2])
  def inv(point,xy,depth=None):
   q=basis0@(np.array(point)-at)
   if depth is not None:q[2]=depth
   q[:2]=np.array(xy)*(dist-q[2])/dist
   return basis0.T@q+at
  coordsets=[[(11.3,8.7),(15.45,13.3),(5.5,-8.5),(9.2,-13.33)],
   [(11.3,8.5),(15.45,13.35),(5.5,-9.16),(9.2,-13.78)],
   [(11.8,8.9),(16.3,13.65),(5.7,-9.15),(9.5,-13.71)],
   [(11.8,8.9),(16.3,13.65),(5.7,-9.15),(9.5,-13.71)]]
  coords=coordsets[kind]
  self.share=np.zeros((len(self.parts),3),'f')
  for i,n in enumerate(self.names):
   p=n.replace('-return','').split('/')
   if p[0]=='Olympus':
    k=int(p[2]);s=1 if p[1]=='Port' else -1;ix=k+int(s==-1)*2
    joint=V(-13.43,s*(4.927+(k*2-1)*.716),-1.54)
    drift=V(.53*(k*2-1),s*.94*(k*2-1),-.68*(k*2-1))
    t=inv(joint,coords[ix],(-9-2*k) if s==1 else (12+4*k))
    # Staged rail: separate pods off the wing before any lateral fan-out.
    self.moves[i,0]=V(.3,s*3.14,-3.42)
    self.share[i]=t-joint-drift-self.moves[i,0]
    if 'fairing' in n:self.moves[i,1,2]=drift[2]+(self.moves[i,1,2]-drift[2])*.87;self.moves[i,2]*=.8
   if p[0]=='Wing':
    s=1 if p[1]=='Port' else -1
    self.moves[i,0]+=r*(-2.1 if s==-1 else -4.1)+u*(.07 if s==-1 else 2.91)
    if 'dorsal' in n or 'ventral' in n:
     up='dorsal' in n; k=int(p[2][-1])
     self.spins[i,0]=[-17,-18,-11,-23][kind] if up else [-22,-44,-26,-41][kind]
     self.moves[i,2]+=r*((k-1)*.96-.48)+u*(-.56 if up else .33)
     if s==-1:
      self.moves[i,1]+=u*(-2.5 if up else -.35)
      self.moves[i,2]+=r*(-3.1 if up else -1.31)
     else:
      self.moves[i,1]+=u*(.36 if up else -.98)
      self.moves[i,2]+=r*(.24 if up else 1.8)
   if p[0]=='Body':
    if 'starboard' in n:self.moves[i,1]+=u*(-1.18)
    if 'port' in n:self.moves[i,1]+=u*(.18)+r*.82
    if 'crown' in n:self.moves[i,1]+=u*(1.13)+r*(-.35)
    if 'conduit' in n:self.moves[i,2]+=u*(-.28)
    if 'rack' in n:self.moves[i,2]+=V(.11,-.05,.08)
   if p[0]=='Gear':
    k=int(p[1])
    if k==0:self.moves[i,0]+=r*6.64+u*(-1.9)
    elif k in (1,2):
     self.moves[i,0]+=r*(1.4+k*1.55)+u*(-4.11 if k==2 else -3.09)
    else:self.moves[i,0]+=r*(-6.3)+u*(-.23)
   if p[0]=='Science' and 'roof' in n:
    self.moves[i,2]+=u*1.41
    self.moves[i,1]+=r*(-.35)+u*(1.13)
 def calc(self,f):
  w=self.wave
  a=step(32+w*3,75+w*4,f)-step(173-w*4,213-w*3,f)
  b=step(55+w*6,91+w*4,f)-step(157-w*4,192-w*6,f)
  c=step(73+w*7,107+w*4,f)-step(141-w*4,180-w*5,f)
  off=(self.moves*np.stack([a,b,c],1)[:,:,None]).sum(1)+self.share*b[:,None]
  m=np.tile(np.eye(4,dtype='f'),(len(self.parts),1,1))
  m[:,:3,:3]=rotation(self.spins*b[:,None])
  m[:,:3,3]=off+self.pivots-(m[:,:3,:3]@self.pivots[:,:,None])[:,:,0]
  return m
if __name__=='__main__':
 dest=R/'D04';rig=Layout(dest)
 st=Stage(rig,(3840,1608))
 for i,c in enumerate([WIDE,(28,31,18,86,V(4,0,0),186),(36,35,23,85,V(5,0,0),173),(38,31,22,84,V(4,0,0),155)]):
  rig.layout(c,i)
  pic=st.draw(121,False,c)
  pic.resize((1920,804),Image.Resampling.LANCZOS).save(dest/('reveal%d.png'%i))
 for i,c in enumerate([OPEN,(-36,-15,-3,61,V(-3,0,-.65),105),(-58,-15,3,31,V(-13,-2,-1.5),63),(-68,-15,0,18,V(-16,-3.22,-1.5),47)]):
  pic=st.draw(0,False,c)
  pic.resize((1280,536),Image.Resampling.LANCZOS).save(dest/('match%d.png'%i))

