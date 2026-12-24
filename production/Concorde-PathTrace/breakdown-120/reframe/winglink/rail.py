"""Consistent dolly. Exact first-order splice to the independent D11 wing camera."""
from scout import basis,interpolate,unitq,smooth
from sources import *
INPUT=read(HERE.parent/'port/flank/D_airframe.json')['camera']
LENS=basis([16.,33.0,16.])
FOCUS=V(-14.36,-5.6,-.56)
WIDTH=27.6
DIST=34.8
RATE=.63
def camera(k):
 # Preserve first-order position, orientation, angle of view and convergence at F475.
 # At the front, root and leading edge both travel toward the spar just forward of the nacelles.
 t=unitq(k/59.)
 q=(k-59.)*(1.-.18*math.pi)/118.
 target=basis([44.-25.*q,30.-17.*q,-8.+6.*q])
 d=RATE*t+(3.-2.*RATE)*t**2+(RATE-2.)*t**3
 M=interpolate(LENS,target,smooth(t))
 e=HERO+V(1.06,1.10,-.012)*q
 h=e+(FOCUS-e)*(1.-d)**1.68
 dist=DIST*((6.54-3.18*q)/DIST)**d
 width=WIDTH*((5.38-2.58*q)/WIDTH)**d
 return M,h,h+M[2]*dist,dist,width
def matrix(k,w=3840,h=1608,x=0.,y=0.):
 B,focus,eye,d,width=camera(k)
 V=np.eye(4);V[:3,:3]=B;V[:3,3]=-B@eye
 n=.08;f=60.
 P=np.array([[2*d/width,0,-2*x/w,0],[0,2*d*w/h/width,-2*y/h,0],[0,0,-(f+n)/(f-n),-2*f*n/(f-n)],[0,0,-1,0]])
 return (P@V).astype('f'),eye
def strip(k):return -18.05+16.1*smooth((k-2.)/39.)
def project(mat,points):
 pts=np.asarray(points)
 a=pts@mat[:,:3].T+mat[:,3]
 return a[...,:2]/a[...,3:]*np.array([1920,-804])+np.array([1919.5,803.5])
def at_entry(pts):
 a=np.asarray(pts)-INPUT['cam']
 d=a@INPUT['fw']
 return np.stack([a@INPUT['right'],-a@np.array(INPUT['up'])],axis=-1)*(1920./INPUT['scale'])/d[...,None]+[1919.5,803.5]
NOZZLES=V([-19.36,-4.211,-.751],[-19.36,-5.643,-.751])
if __name__=='__main__':
 assert np.allclose(matrix(59)[0],view(0,3840,1608)[0],rtol=0,atol=1e-6)
 points=np.array([*NOZZLES,HERO,[-10.84,-4.46,-.33]])
 print('F415',at_entry(points).round(2))
 for k in list(range(0,59,4))+[57,58,59]:
  m,e=matrix(k)
  print(k,round(strip(k),2),np.round(project(m,points)).astype(int).reshape(-1),round(camera(k)[-1],2))
 print('59 max abs',abs(matrix(59)[0]-view(0,3840,1608)[0]).max())
