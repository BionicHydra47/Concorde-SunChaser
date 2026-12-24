from wing_mesh import *
def view(q,w,h,dx=0,dy=0,cam=None):
 u=q/118.
 t=u-.09*math.sin(2*math.pi*u)
 if cam is None:
  az=44.-25.*t
  el=30.-17*t
  roll=-8.+6*t
  width=5.38-2.58*t
  point=V(-11.92+1.06*t,-5.1+1.10*t,-.47-.012*t)
  distance=6.54-3.18*t
 else:az,el,roll,width,point,distance=cam
 a,b,c=np.deg2rad([az,el,roll])
 back=V(np.sin(a)*np.cos(b),-np.cos(a)*np.cos(b),np.sin(b))
 right=V(np.cos(a),np.sin(a),0);up=np.cross(back,right)
 axes=np.array([right*np.cos(c)-up*np.sin(c),up*np.cos(c)+right*np.sin(c),back])
 eye=point+back*distance
 tr=np.eye(4);tr[:3,:3]=axes;tr[:3,3]=-axes@eye
 near=.08;far=60
 proj=np.array([[2*distance/width,0,-2*dx/w,0],[0,2*distance*w/h/width,-2*dy/h,0],[0,0,-(far+near)/(far-near),-2*far*near/(far-near)],[0,0,-1,0]])
 return (proj@tr).astype('f'),eye
