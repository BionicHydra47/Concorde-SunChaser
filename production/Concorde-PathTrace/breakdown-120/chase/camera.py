"""CONCORDE 001 / Eclipse intercept. One continuous camera, in aircraft coordinates."""
from pathlib import Path
import math,sys,hashlib,json,functools
import numpy as np
from PIL import Image,ImageDraw
from math import radians,sin,cos
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
SRC=ROOT/'vnext/release-vnext04/phase2/flight'
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'vnext/pursuit'))
import route
N=297
W,H=2560,1072
MESH=ROOT.parent/'Concorde-Production/concorde/editor/locked/CloudA/airframe/plane.bin'
KEY=[0,16,32,45,59,76,88,102,118,133,149,163,178,191,207,222,238,255,277,296]
def digest(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ss(a,b,t):
    u=min(1.,max(0.,(t-a)/(b-a)))
    return u*u*(3.-2.*u)
@functools.lru_cache(None)
def data(i):
    d=json.loads((SRC/f'frames/F{i:04d}.json').read_text('utf-8-sig'))
    assert d['native'] and d['frame']==i and d['geometry_triangles']==486632
    return d
def norm(v):return v/np.linalg.norm(v)
def source(t):return 775.25+156.25*t/202.0
def state(t):
    s=source(t)
    k=max(775,int(s));v=data(k)['camera'];v1=data(k+1)['camera']
    def get(q):return np.asarray(v[q])*(1.-(s-k))+np.asarray(v1[q])*(s-k)
    u=norm(get('worldX'));w=norm(np.cross(u,get('worldY')));v0=np.cross(w,u)
    sun=get('sunWorld');P=get('worldPlane');U=get('umbraCenter')
    distance=(np.linalg.norm((P-17.*sun[:2]/sun[2]-U)/route.RADII)-1.)*125.
    return dict(worldX=u,worldY=v0,worldZ=w,worldPlane=P,umbraCenter=U,sunWorld=sun,
                sun=sun@np.stack([u,v0,w]),signed_km=distance,secs=t/24.,phase=0,
                throttle=.52+.18*(1.-ss(0.,96.,t)),clock=get('shootTime'))
# Time/frame; camera x y z; target x y z; tan(horizontal half-FOV); lens bank.
# Rig: origin at belly datum, +X forward, +Y port, +Z dorsal. All distances in metres.
PATH=np.array([
 [0,    -47., -9.5, -1.30,   -16., -.43, 2.55,  .705, -3.5],
 [25,   -51.,-19.2,  1.20,   -12., -.4, 2.03,  .654, .5],
 [59.4, -45.,-36.5,  8.45,   -7.5, -.4, .90,  .551,  3.5],
 [89.1, -28.,-33.2, 11.47,   -3.3,-1.8, .55,  .653,  4.8],
 [118.8,-14.,-18.9,  8.75,     .5,-1.0, .45,  .837,  5.3],
 [147.,   1., -9.3,  5.1,     8.0, .3, .50,   .850,  2.1],
 [172.,  16.,-12.65, 3.80,   19.0, .2, .30,   .770, -5.5],
 [202.,  31.,-22.7,  8.03,   12.1, 0., .63,   .723, -15.0],
 [237.6, 48.,-30.4, 16.40,    8.1, 0., .50,   .516, -14.6],
 [267.,  62.,-39.3, 11.6,     6.6, 0., .45,   .383, -9.9],
 [296.,  74.,-45.1,  8.0,     6.3, 0., .55,   .309, -4.4],
],float)
def spline(keys):
    xs=keys[:,0];ys=keys[:,1:]
    dx=np.diff(xs)
    slopes=np.diff(ys,axis=0)/dx[:,None]
    a=np.eye(len(xs));rhs=np.zeros_like(ys)
    for i in range(1,len(xs)-1):
        a[i,i-1:i+2]=[dx[i-1],2*(dx[i-1]+dx[i]),dx[i]]
        rhs[i]=6.*(slopes[i]-slopes[i-1])
    M=np.linalg.solve(a,rhs)
    def fn(x):
        i=int(np.clip(np.searchsorted(xs,x)-1,0,len(xs)-2));h=dx[i]
        v=(x-xs[i])/h;u=1.-v
        return u*ys[i]+v*ys[i+1]+((u**3-u)*M[i]+(v**3-v)*M[i+1])*(h*h/6.)
    return fn
track=spline(PATH)
def pose(t):
    state0=state(t)
    q=track(t)
    cam=q[:3];target=q[3:6];scale=q[6];roll=radians(q[7])
    # Orientation blends aircraft-relative camera roll with inertial stabilization.
    fw=norm(target-cam)
    up0=norm(np.array([0.,0.,.66])+.34*state0['worldZ'])
    right=norm(np.cross(fw,up0));up=norm(np.cross(right,fw))
    right,up=right*cos(roll)+up*sin(roll),up*cos(roll)-right*sin(roll)
    return dict(state0,cam=cam,fw=fw,right=right,up=up,scale=scale)
def camera_cpu():
    # CPU only. Project all primary vertices for framing estimates; not a render source.
    body=np.memmap(MESH,'<f','r').reshape(-1,25)
    points=body[:,:18].reshape(-1,3,6)[:,:,:3].reshape(-1,3)
    ids=np.arange(0,len(points),9)
    x=points[ids].astype(float)
    board=Image.new('RGB',(4*443,5*211),(15,19,27));writer=ImageDraw.Draw(board)
    rows=[]
    w,h=443,186
    last=None
    for t in range(N):
        s=pose(t); m=np.stack([s['right'],s['up'],s['fw']])
        assert np.max(np.abs(m@m.T-np.eye(3)))<1e-10
        pt=(x-s['cam'])@m.T
        ok=pt[:,2]>.05
        uv=pt[:,:2]/np.maximum(pt[:,2:3],.05)*(w*.5/s['scale'])*np.array([1.,-1.])+[w/2,h/2]
        i=((uv[:,0]>=0)&(uv[:,0]<w)&(uv[:,1]>=0)&(uv[:,1]<h)&ok)
        nose,depth=route.project(s,route.FUSE,w,h)
        dr=np.linalg.norm(x-s['cam'],axis=1)
        trackRight=np.dot(s['right'],np.array([1.,0.,0.]))
        rows.append([t,*np.round(uv[ok].min(0),2),*np.round(uv[ok].max(0),2),round(dr.min(),2),
                     round(s['signed_km'],4),round(float(i.mean()),3),*np.round(nose[0],2),round(trackRight,4)])
        if t not in KEY:continue
        r=KEY.index(t)
        xx,yy=(r%4)*w,(r//4)*211
        rays=np.mgrid[0:h,0:w].transpose(1,2,0).astype(float)
        D0=s['fw']+s['scale']*((2.*rays[:,:,1:2]-w)/w*s['right']+(h-2.*rays[:,:,0:1])/w*s['up'])
        zen=(D0@s['worldZ'])/np.linalg.norm(D0,axis=2)+.073
        c=np.zeros((h,w,3),np.uint8);c[:]=np.where(zen[:,:,None]<0.,[95,72,57],[23,39,71])
        c[np.abs(zen)<.004]=[255,176,80]
        pix=uv[i].astype(np.int32)
        c[pix[:,1],pix[:,0]]=[220,224,225]
        board.paste(Image.fromarray(c),(xx,yy))
        writer.text((xx+3,yy+h+2),f'{t:03d}    {t/24:.2f}s    {s["signed_km"]:+.2f} km    closest {dr.min():.1f} m',fill='#F0DAB9')
    board.save(D/'camera-cpu.jpg',quality=94)
    np.savetxt(D/'camera.csv',rows,delimiter=',',header='t,xMin,yMin,xMax,yMax,nearest_m,dist_umbra_km,vertex_frac_active,noseX,noseY,axisX',fmt='%.5f')
    print('closest camera to vertex',min(i[5] for i in rows),'minimum active',min(i[7] for i in rows))
if __name__=='__main__':camera_cpu()


