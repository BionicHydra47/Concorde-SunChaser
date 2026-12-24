"""CPU-only lens blocking. True D10 triangles and depth, inexpensive preview shading."""
from pose import *
from PIL import Image,ImageDraw
import json,time
def unit(v):
    return v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1.e-12)

def preview(rig,lens,size=(1120,630)):
    vp,eye,M,focal=lens.camera(size)
    w,h=size
    depth=np.zeros(w*h,dtype='u8')
    for begin,vertices,affine in posed(rig,lens.tr,16384):
        pr=vertices@vp[:,:3].T+vp[:,3]
        z=1./pr[:,:,3]
        u=(pr[:,:,0]*z+1.)*(w*.5)-.5
        v=(1.-pr[:,:,1]*z)*(h*.5)-.5
        x0=np.ceil(u.min(1)).astype('i4')
        x1=np.floor(u.max(1)).astype('i4')
        y0=np.ceil(v.min(1)).astype('i4')
        y1=np.floor(v.max(1)).astype('i4')
        nx=x1-x0+1
        num=nx*(y1-y0+1)
        ids=np.repeat(np.arange(len(u)),num)
        if not len(ids):continue
        k=np.arange(len(ids))-(num.cumsum()-num)[ids]
        x=x0[ids]+k%nx[ids]
        y=y0[ids]+k//nx[ids]
        ax=u[:,1]-u[:,0];ay=v[:,1]-v[:,0]
        bx=u[:,2]-u[:,0];by=v[:,2]-v[:,0]
        s=x-u[ids,0];t=y-v[ids,0]
        det=ax*by-bx*ay
        inv=1./np.where(abs(det)>1.e-9,det,1.)
        b=(s*by[ids]-t*bx[ids])*inv[ids]
        c=(t*ax[ids]-s*ay[ids])*inv[ids]
        keep=(b>=0)&(c>=0)&(b+c<=1.)&(abs(det[ids])>1.e-9)
        j=ids[keep];b=b[keep];c=c[keep]
        iz=z[j,0]*(1.-b-c)+z[j,1]*b+z[j,2]*c
        value=(np.rint(iz*1.e10).astype('u8')<<np.uint64(24))+(j+begin+1).astype('u8')
        np.maximum.at(depth,y[keep]*w+x[keep],value)
    visible=np.nonzero(depth)[0]
    tris=(depth[visible] & np.uint64(0xffffff)).astype('i4')-1
    part=rig.vertex[tris,0,13].astype('i')
    rot=lens.tr[part,:3,:3]
    norm=rig.vertex[tris,:,3:6].mean(1)
    N=unit(np.einsum('nij,nj->ni',rot,norm))
    P=np.einsum('nij,nj->ni',rot,rig.vertex[tris,:,:3].mean(1))+lens.tr[part,:3,3]
    V=unit(eye-P)
    N*=np.where((V*N).sum(1)[:,None]>=0,1.,-1.)
    R=2*(V*N).sum(1,keepdims=True)*N-V
    dye=rig.mesh[tris,18:21]
    met=rig.mesh[tris,21:22]
    Y=R@np.array([[.04],[-.42],[.91]],'f')
    NdL=np.maximum(.0,N@np.array([[-.27],[-.50],[.82]],'f'))
    fres=(1.-abs(N*V).sum(1,keepdims=True).clip(0,1))**1.7
    c=dye*(.17+.61*NdL)*(1-.68*met)
    c+=np.array([.15,.23,.39])*(.15+fres+.24*NdL)
    c+=np.exp(-((Y-.75)*5.)**2)*np.array([.76,.58,.43])*(.3+met)
    c+=np.exp(-((Y+.63)*7.)**2)*np.array([.37,.58,.78])*(.25+met)
    isengine=np.array([n.startswith('Olympus/') for n in rig.names])[part]
    c[isengine]+=np.array([.185,.047,.01])
    c=(np.clip((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.)**.45455*255).astype('u1')
    pixels=np.empty((w*h,3),'u1')
    pixels[:]=[10,17,29]
    pixels[visible]=c
    return Image.fromarray(pixels.reshape(h,w,3))
if __name__=='__main__':
    t=time.perf_counter()
    rig=cine.Animated10(SRC/'D10-rig')
    names=list(sys.argv[1:]) or list(ANGLES)
    frame=Image.new('RGB',(1604,480*((len(names)+1)//2)),'#080b10')
    dr=ImageDraw.Draw(frame)
    manifest={}
    for i,name in enumerate(names):
        lens=Pose(rig,name)
        print(name,lens.meta,round(time.perf_counter()-t,2),flush=True)
        im=preview(rig,lens)
        im.save('block-'+name+'.png',compress_level=1)
        x=i%2*804;y=i//2*480
        frame.paste(im.resize((800,450),Image.Resampling.LANCZOS),(x,y))
        dr.text((x+6,y+458),f"{name}      {ANGLES[name][2]:g} degrees     {ANGLES[name][3]:g} m",fill='white')
        manifest[name]=lens.meta
    frame.save('angles-'+''.join(names)+'.jpg',subsampling=0,quality=95)
    (ROOT/('angles-'+''.join(names)+'.json')).write_text(json.dumps(manifest,indent=2))
    print('done',round(time.perf_counter()-t,2))
