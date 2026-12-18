from layout4 import *
import stage4 as st
def timeline(f):
 # one uninterrupted move; pre-roll frozen for exact paper registration
 q=step(12,102,f);lead=step(22,72,f);hold=step(76,163,f)
 pull=step(26,81,f)
 re=step(158,215,f);sweep=step(173,241,f);push=step(199,242,f)
 az=34+3.3*q-6.6*hold-11*re-88*sweep
 el=24+8.2*q-3.75*hold-10*re-34*sweep
 roll=20+1.95*q-4.5*hold-8.5*re-9.5*sweep
 width=58+28.7*pull-1.45*hold-19.*re-47*push
 at=V(2,0,.2)+V(3.2,0,-.15)*pull-V(.73,0,.38)*hold-V(4.6,0,.5)*re-V(16.35,3.08,.8)*push
 dist=120+52*pull-36*re-82*push
 return az,el,roll,width,at,dist
class Animated(Layout):
 def __init__(self,folder):
  super().__init__(folder)
  self.sig=np.array([int(hashlib.sha256(n.replace('-return','').encode()).hexdigest()[:4],16)/65535. for n in self.names])
  self.det=np.array([('roof' in n) for n in self.names])
  self.wing=(self.cls=='Wing');self.motor=(self.cls=='Olympus')
  self.mechanism=(self.cls=='Gear')
  self.keel=(self.cls=='Body')
  self.tail=(self.cls=='Fin')
  self.roof=(self.cls=='Science')
 def calc(self,f):
  w=self.wave;sig=self.sig
  spread=self.motor*-.67+self.wing*.68+self.keel*.12
  # F36 • complete outline, F95 • plateau, F137 • first catch, F190–203 • hard shell lock, F206 • optical seat.
  a=step(31+w*2+spread*5,65+w*2+spread*9,f)
  b=step(48+w*4+spread*4,81+w*3+spread*6,f)
  c=step(65+w*3+sig*3,89+w*2+sig*3,f)
  slide=step(41,86,f)
  fine=step(137+sig*6+w*3,163+sig*8+w*3,f)
  panel=step(160+sig*3+self.wing*4+self.motor*4,191+sig*3+self.wing*2,f)
  # Shifting pods return to their own side before rising.
  rail=step(158,190,f)
  start=184+self.wing*3+self.tail*1.52-self.mechanism*9-self.motor*2+sig*2
  lock=201+self.wing*2-self.motor*1.4-self.mechanism*2+sig*1.28
  close=step(start,lock,f)
  c-=np.where(self.det,step(170+sig*2,198+sig*4,f),fine)
  b-=np.where(self.det,step(186+sig*3,206,f),panel)
  a-=np.where(self.det,step(190,206,f),close)
  off=(self.moves*np.stack([a,b,c],1)[:,:,None]).sum(1)+self.share*(slide-rail)
  m=np.tile(np.eye(4,dtype='f'),(len(self.parts),1,1))
  m[:,:3,:3]=rotation(self.spins*b[:,None])
  m[:,:3,3]=off+self.pivots-(m[:,:3,:3]@self.pivots[:,:,None])[:,:,0]
  return m

if __name__=='__main__':
 st.pose=timeline;st.Rig=Animated
 st.main()

