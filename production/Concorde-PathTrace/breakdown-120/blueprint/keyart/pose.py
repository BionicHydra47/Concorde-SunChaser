"""Shared 6K cover lens and exact projection. Coordinates are in D10 rig metres."""
import sys,math
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent))
import numpy as np
import move
from move import cine,V,SRC
SHAPE=(6144,3456)
# yaw, elevation, upward angle of longitudinal axis, distance, D10 tick.
ANGLES={
 'A':(34.,31.,11.,154.,114.),
 'B':(36.,31.,15.,112.,114.),
 'C':(41.,33.,16.,142.,114.),
 'D':(31.,32.,13.,105.,114.),
 'E':(33.,27.,13.,96.,114.),
 'F':(37.,31.,18.,130.,82.),
 'G':(32.,31.7,12.3,121.,114.),
 'H':(32.5,31.5,11.8,133.,114.)
}
def posed(rig,transform,step=32768):
    buf=rig.vertex
    for begin in range(0,len(buf),step):
        part=buf[begin:begin+step]
        ids=part[:,0,13].astype('i')
        affine=transform[ids]
        verts=part[:,:,:3]@affine[:,:3,:3].transpose(0,2,1)+affine[:,None,:3,3]
        yield begin,verts,affine
class Pose:
    def __init__(self,rig,name):
        yaw,tilt,climb,d,t=ANGLES[name]
        self.name=name
        self.rig_time=t
        self.focal_distance=d
        roll=math.degrees(math.atan(math.tan(math.radians(yaw))*math.sin(math.radians(tilt))))+climb
        self.basis=M=cine.basis(yaw,tilt,roll).astype('f8')
        self.eye=V(5.,.0,0.)+M[2]*d
        self.tr=rig.calc(t)
        lo=np.full(2,np.inf)
        hi=-lo.copy()
        near=1.e8;far=-1.
        for begin,vertices,affine in posed(rig,self.tr):
            q=(vertices.reshape(-1,3).astype('f8')-self.eye)@M.T
            z=-q[:,2:]
            near=min(near,z.min());far=max(far,z.max())
            q=q[:,:2]/z
            lo=np.minimum(lo,q.min(axis=0))
            hi=np.maximum(hi,q.max(axis=0))
        assert near>2.
        self.near=float(near);self.far=float(far)
        a=SHAPE[0]/SHAPE[1]
        self.focal=2./max((hi-lo)*np.array([1/.897,a/.878]))
        self.cx,self.cy=-(hi+lo)*.5*self.focal*np.array([1.,a])
        self.meta=dict(name=name,D10_tick=t,yaw=yaw,elevation=tilt,roll=roll,climb=climb,
              position=self.eye.tolist(),fov=math.degrees(math.atan(1/self.focal))*2,
              closest=self.near,farthest=self.far,
              coverage_box=((hi-lo)*self.focal*.5*np.array([1.,a])).round(5).tolist())
    def camera(self,size=SHAPE,shift=(0.,0.),pupil=(0.,0.),aperture=.005):
        w,h=size
        a=w/h
        jx,jy=shift
        px,py=np.asarray(pupil)*aperture
        m=self.basis
        eye=self.eye+px*m[0]+py*m[1]
        view=np.eye(4)
        view[:3,:3]=m
        view[:3,3]=-m@eye
        n=.035;f=328.;s=self.focal
        proj=np.array([[s,0.,-self.cx-jx*2./w-px*s/self.focal_distance,0.],
                       [0.,s*a,-self.cy-jy*2./h-py*s*a/self.focal_distance,0.],
                       [0.,0.,-(f+n)/(f-n),-2.*f*n/(f-n)],[0.,0.,-1.,0.]])
        return (proj@view).astype('f4'),eye.astype('f4'),m.astype('f4'),float(s)
