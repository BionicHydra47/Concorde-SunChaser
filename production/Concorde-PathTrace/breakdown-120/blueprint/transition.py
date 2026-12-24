"""Minimum-acceleration shoulder before the in-flight camera. Inputs and output are real projections."""
from check_path import *
import annotations as ann
from move import draft_wide
import move
baseline=draft_wide
def focal(f):
 e,l=baseline(f)
 at=e-cine.basis(*l[:3])[2]*l[4]
 w=2*l[4]*math.tan(l[3]*math.pi/360)
 return np.r_[l[:3],w,at,l[4],l[5]]
def solve(frame,start):
 if frame<=start or frame>=117.98:return baseline(frame)
 L=118.-start
 u=(frame-start)/L
 a=focal(start);s=(focal(start+.01)-focal(start-.01))/.02
 b=focal(118.);v=(focal(118.01)-focal(117.99))/.02
 q=a*(1.-u)**2*(1.+2.*u)+b*u*u*(3.-2.*u)+L*u*(1.-u)*(s*(1.-u)-v*u)
 el,tilt,roll,w,tx,ty,tz,d,r=q
 eye=np.array([tx,ty,tz])+cine.basis(el,tilt,roll)[2]*d
 return eye,np.r_[el,tilt,roll,2.*math.degrees(math.atan(w/(2.*d))),d,r]
if __name__=='__main__':
 for start in [95,98,100,101,102,103,104,105,106,107,108]:
  move.wide=lambda f:solve(f,start)
  lim=max(max(abs(q) for q in extents(k)) for k in range(start,119))
  rows=ann.bridge()
  print(start,'lim',lim,'a',max(q['p95_acceleration'] for q in rows if q['k']>=start),'vel',[round(q['p95_speed']) for q in rows[-20:]])
 move.wide=wide
 ann.bridge()
