"""Coordinates in D10 rig space. F118 extrapolates the next orbit by exactly one frame."""
from match import *
import match
def clip01(t):return min(1.,max(t,0.))
def fade(t):
 u=clip01(t);return u*u*(3.-2.*u)
def chassis(f):
 if f>=58.5:return 114.
 return float(curve([(-1,29.),(0,31.),(6,43.),(17,59.),(29,76.),(48,94.),(58,111.),(59,114.)],f)[0])
def transforms(rig,f=0):
 if f>=58.5:
  if not hasattr(rig,'complete'):rig.complete=rig.calc(114.)
  return rig.complete
 return rig.calc(chassis(f))
def draft_wide(f):
 # Deliberate counter-roll as the leading edge peels away, ending on a very shallow locked move.
 t=chassis(f)
 a,b,r,w,at,d=cine.timeline8(t)
 u=clip01(f/59.)
 k=fade((f-22)/42)
 a+=5.5*(1-u)**2+4.3*k
 b+=4.9*(1-u)+1.6*k
 r+=3.0*(1-u)+3.40*k
 w*=.934+.112*fade(f/25)+.038*k
 if f>43:
  # Keep the track C1 across the full-open section.
  cam=curve([(43,40.3,33.4,24.1,94.,6.,.1,.42,173.),
             (59,39.4,32.9,23.3,92.5,5.7,0.,.21,169.),
             (84,34.8,30.9,20.2,87.7,4.97,0.,-.08,166.),
             (102,32.3,30.8,18.4,89.,5.39,.13,-.42,174.),
             (112,32.5,31.6,20.2,88.2,6.18,.40,-1.19,181.),
             (119,34.8,30.9,20.2,88.8,4.97,.19,.07,172.)],f)
  m=fade((f-43)/12.)
  a,b,r,w,tx,ty,tz,d=np.array([a,b,r,w,*at,d])*(1-m)+cam*m
  at=V(tx,ty,tz)
 at=at-cine.basis(a,b,r)[1]*.91*(1.-fade((f-6)/23.))
 eye=at+cine.basis(a,b,r)[2]*d
 lens=np.array([a,b,r,2.*math.degrees(math.atan(w/(2.*d))),d,.024])
 if f>=117.50:return curve(EYES,f-119),curve(LENS,f-119)
 return eye,lens
from functools import lru_cache
@lru_cache(maxsize=12)
def focal(f):
 e,l=draft_wide(f)
 at=e-cine.basis(*l[:3])[2]*l[4]
 w=2*l[4]*math.tan(l[3]*math.pi/360)
 return np.r_[l[:3],w,at,l[4],l[5]]
def wide(frame):
 # Match the position, aim, scale and angular velocity of the next shot.
 start=98.
 if frame<=start or frame>=117.50:return draft_wide(frame)
 L=118.-start
 u=(frame-start)/L
 a=focal(start);s=(focal(start+.01)-focal(start-.01))/.02
 b=focal(118.);v=(focal(118.01)-focal(117.99))/.02
 q=a*(1.-u)**2*(1.+2.*u)+b*u*u*(3.-2.*u)+L*u*(1.-u)*(s*(1.-u)-v*u)
 el,tilt,roll,w,tx,ty,tz,d,r=q
 eye=np.array([tx,ty,tz])+cine.basis(el,tilt,roll)[2]*d
 return eye,np.r_[el,tilt,roll,2.*math.degrees(math.atan(w/(2.*d))),d,r]
def interior(f):
 t=(f-119.)/58.
 q=fade(t); x=21.-11.31*(.54*t+.46*q)
 # This path rides the centreline between the paired instrument racks. No intersecting panels removed.
 y=.125*math.sin(t*math.pi*1.70+.78)
 z=.115+.094*math.cos(t*math.pi*1.44)
 eye=V(x,y,z)
 lens=np.array([89.+.68*math.sin(t*math.pi*1.70+.78)*1.84,1.72+.88*math.cos(t*math.pi*1.44),-22+39*q,73.2-6.*t,4.85-.87*t,.00115])
 return eye,lens
def camera(f,aspect=160/67,jx=0.,jy=0.,ox=0.,oy=0.):
 if 117.5<=f<118.5:return match.camera(f-119,aspect,jx,jy,ox,oy)
 eye,lens=wide(f) if f<118.5 else interior(f)
 yaw,tilt,roll,fov,dof,r=lens
 M=cine.basis(yaw,tilt,roll).astype(float)
 eye=eye+M.T@np.array([ox*r,oy*r,0.])
 view=np.eye(4);view[:3,:3]=M;view[:3,3]=-M@eye
 n=.035;b=328.
 focal=1./math.tan(math.radians(.5*fov))
 proj=np.array([[focal,0,0,0],[0,focal*aspect,0,0],[0,0,-(b+n)/(b-n),-2.*n*b/(b-n)],[0,0,-1,0]])
 proj[0,2]=-(r*ox*focal/dof+jx);proj[1,2]=-(r*oy*focal*aspect/dof+jy)
 return (proj@view).astype('f'),eye.astype('f'),M.astype('f'),focal
def shutter(k):
 if k>=119:return .018+.007*math.cos((k-119.)/58.*2.*math.pi)
 if k>=108:return .082-.047*fade((k-108.)/10.)
 return .058-.035*fade((k-4)/12.)+.059*fade((k-31)/14.)
def taps(k):
 if k<31:return 72
 if k<119:return 84
 return 124
