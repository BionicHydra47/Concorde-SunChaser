"""One fixed lens per option. Normalised drive q is identical on the outward and return passes."""
from assets import *
class Lens:
    def __init__(self,name):
        a,b,r,w,at,d=cine.timeline8(114)
        if name in ('B','W','T','I','J','K'):
            # Keep the master release angle. Slightly tighter static frame.
            w=80.3
            at=cine.V(4.35,.0,.16)
        if name=='C':
            # Preserve the first D10 view's angle, with a single wider lens.
            a,b,r,_,_,d=cine.timeline8(13)
            at=cine.V(4.90,.0,-1.79)
            w=80.5
        self.data=dict(name=name,yaw=float(a),elev=float(b),roll=float(r),span=float(w),
                       aim=at.tolist(),range=float(d),fov=math.degrees(2*math.atan(w/(2*d))))
        self.basis=cine.basis(a,b,r).astype('f8')
        self.eye=np.asarray(at)+d*self.basis[2]
        self.range=float(d)
        # Off-axis telephoto gate. The eye and axes stay exactly at the full-body stop.
        zoom,cx,cy={'W':(2.46,1420.,583.),'T':(3.,1440.,800.),
                    'I':(2.6,1421.67,830.5),'J':(2.6,1421.67,957.84),
                    'K':(2.6,1421.67,891.)}.get(name,(1.,1920.,804.))
        self.shift=(zoom*(cx/1920.-1.),zoom*(1.-cy/804.))
        self.focal=2*d/w*zoom
        self.data.update(magnification=zoom,centre_in_B=[cx,cy],lens_shift=list(self.shift),
               fov=math.degrees(2*math.atan(1./self.focal)),span=float(w/zoom))
    def project(self,size=(3840,1608),shift=(0.,0.),pupil=(0.,0.)):
        w,h=size;s=self.focal;d=self.range
        M=self.basis
        px,py=np.array(pupil)*.0014
        eye=self.eye+px*M[0]+py*M[1]
        view=np.eye(4);view[:3,:3]=M;view[:3,3]=-M@eye
        n=.035;f=328.
        P=np.array([[s,0.,-2*shift[0]/w-s*px/d,0.],
                    [0.,s*w/h,-2*shift[1]/h-s*w*py/(d*h),0.],
                    [0.,0.,-(f+n)/(f-n),-2*f*n/(f-n)],[0.,0.,-1.,0.]])
        P[0,2]+=self.shift[0];P[1,2]+=self.shift[1]
        return (P@view).astype('f4'),eye.astype('f4'),M.astype('f4'),s
def smooth(x):
    x=np.clip(x,0.,1.)
    return x*x*x*(10.+x*(6.*x-15.))
# Each range is a motor command on the original model. Three D10 local offsets,
# one dedicated engine rail; the second offset also drives the existing pivots.
RANGES={
    'Body':((.09,.565),(.38,.81),(.69,1.)),
    'Wing':((.015,.43),(.39,.80),(.70,.99)),
    'Gear':((0.,.36),(.31,.62),(.53,.82)),
    'Science':((.09,.565),(.38,.81),(.69,1.)),
    'Fin':((.045,.495),(.42,.78),(.65,.92)),
    'Olympus':((.0,.32),(.465,.805),(.735,1.)),
}
class Track:
    def __init__(self,rig):
        self.rig=rig
        self.closed=rig.calc(13.)
        self.open=rig.calc(114.)
        assert np.array_equal(self.closed,rig.calc(202.))
        assert np.array_equal(self.closed,rig.calc(26.))
        assert np.array_equal(self.open,rig.calc(95.))
        self.timing=np.asarray([RANGES[name] for name in rig.cls])
        self.lo=self.timing[:,:,0];self.span=self.timing[:,:,1]-self.lo
        assert np.array_equal(self.full(0.),self.closed)
        assert np.array_equal(self.full(1.),self.open)
    def full(self,q):
        rig=self.rig
        progress=smooth((q-self.lo)/self.span)
        slide=smooth((q-.17)/.59)
        off=(rig.moves*progress[:,:,None]).sum(1)+rig.share*slide
        m=np.tile(np.eye(4,dtype='f'),(len(rig.parts),1,1))
        m[:,:3,:3]=cine.rotation(rig.spins*progress[:,1:2])
        m[:,:3,3]=off+rig.pivots-(m[:,:3,:3]@rig.pivots[:,:,None])[:,:,0]
        return m
    def pose(self,name,q):
        q=float(np.clip(q,0.,1.))
        if name=='A':return self.rig.calc(26.+69.*q)
        return self.full(q)
def progress(frame,leave,spread,return_start,lock):
    assert leave<spread<=return_start<lock
    return max(0.,min(1.,(frame-leave)/(spread-leave),(lock-frame)/(lock-return_start)))
def command(f,hang=.19):
    if f<238:return max(0.,min(1.,f/75.))
    if f>=282:return hang*(1.-smooth((f-296.)/4.))
    return 1.-.234*smooth((f-238)/14.)-.304*smooth((f-247)/20.)-(.462-hang)*smooth((f-260)/22.)
def diagnostic():
    r=cine.Animated10(PROD/'D10-rig')
    test=Track(r)
    for choice in 'ABC':
        lens=Lens(choice)
        vp=lens.project()[0]
        print(lens.data)
        for q in (0.,.25,.5,.75,1.):
            m=test.pose(choice,q)
            low=np.full(2,np.inf)
            high=-low.copy()
            for j in range(0,len(r.vertex),32768):
                p=r.vertex[j:j+32768]
                a=m[p[:,0,13].astype('i')]
                verts=p[:,:,:3]@a[:,:3,:3].transpose(0,2,1)+a[:,None,:3,3]
                h=verts@vp[:,:3].T+vp[:,3]
                xy=(h[:,:,:2]/h[:,:,3:]).reshape(-1,2)
                low=np.minimum(low,xy.min(0))
                high=np.maximum(high,xy.max(0))
            print(q,np.round(np.r_[low,high],4),(high-low).round(3)*.5)
if __name__=='__main__':diagnostic()
