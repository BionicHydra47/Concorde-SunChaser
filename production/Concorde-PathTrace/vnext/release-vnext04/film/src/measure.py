"""Independent RGB measurements; no frame inheritance in the renderer."""
import numpy as np
def lum(a):
    return a.astype('f')@np.array([.2126,.7152,.0722],dtype='f')
def sample(im,x,y):
    x=np.clip(x-.5,0.,im.shape[1]-1.00001)
    y=np.clip(y-.5,0.,im.shape[0]-1.00001)
    i=np.floor(x).astype(int);j=np.floor(y).astype(int);dx=x-i;dy=y-j
    return (im[j,i]*(1-dx)+im[j,i+1]*dx)*(1-dy)+(im[j+1,i]*(1-dx)+im[j+1,i+1]*dx)*dy
def disk(a,guess,search=8.,fullwidth=2560):
    """Fit a moving dark limb from RGB gradient peaks; down-weight bead and flare."""
    scale=a.shape[1]/fullwidth
    x,y,r=np.asarray(guess)*scale
    a0=np.linspace(0.,2.*np.pi,768,endpoint=False)
    ca=np.cos(a0);sa=np.sin(a0)
    rr=r+np.linspace(-search*scale,search*scale,193)
    vv=sample(lum(a),x+ca[:,None]*rr,y+sa[:,None]*rr)
    lag=max(1,int(round(96./(search*scale))))
    g=vv[:,2*lag:]-vv[:,:-2*lag]
    q=np.argmax(g,axis=1)
    idx=np.arange(len(q));v=g[idx,q];k=np.clip(q,1,g.shape[1]-2)
    l=g[idx,k-1];m=g[idx,k];h=g[idx,k+1]
    bias=np.clip((h-l)/(2*(2*m-l-h)+1.e-8),-.5,.5)
    pos=rr[lag:-lag][q]+bias*(rr[1]-rr[0])
    valid=(v>5)&(q>0)&(q<g.shape[1]-1)
    X=x+ca*pos;Y=y+sa*pos
    for _ in range(5):
        P=np.stack([2*X,2*Y,np.ones_like(X)],axis=1)
        cx,cy,d=np.linalg.lstsq(P[valid],(X**2+Y**2)[valid],rcond=None)[0]
        rad=np.sqrt(d+cx*cx+cy*cy)
        e=np.hypot(X-cx,Y-cy)-rad
        valid&=(abs(e)<max(.48,np.median(np.abs(e[valid]))*4.7))
    assert valid.sum()>150
    return dict(center_radius=np.array([cx,cy,rad])/scale,retained_rays=valid.sum(),sigma_px=np.std(e[valid])/scale)
def ring_lut(a,moon,port):
    m=np.asarray(moon)*a.shape[1]/2560.
    theta=np.linspace(0,2*np.pi,1024,endpoint=False)[:,None]
    rr=m[2]*(1.+np.arange(-8.,120.)/port[2])
    L=sample(lum(a),m[0]+np.cos(theta)*rr,m[1]+np.sin(theta)*rr)
    return np.clip(L.mean(axis=0)+.5,0,255).astype('uint8')[None,:]
def relative_limb(a,b,nominal):
    """Measure actual inverse warp F1439<-F1440 on a 2-D annulus. The
    fit starts at zero and sees neither the camera delta nor gate path."""
    scale=a.shape[1]/2560.
    u,v,r=np.asarray(nominal)*scale
    yy,xx=np.mgrid[:a.shape[0],:a.shape[1]]+.5
    keep=abs(np.hypot(xx-u,yy-v)-r)<14.*scale
    x=xx[keep];y=yy[keep]
    src=lum(b);target=lum(a)[keep]
    def residual(q):
        p=(x-u)*r/(r+q[2])+u-q[0]
        z=(y-v)*r/(r+q[2])+v-q[1]
        return sample(src,p,z)-target
    fit=np.zeros(3)
    for _ in range(12):
        C=np.eye(3)*.015
        J=np.stack([(residual(fit+e)-residual(fit-e))/.03 for e in C],axis=-1)
        res=residual(fit);w=np.sqrt(np.clip(2.5/(abs(res)+1e-5),.1,1.))
        fit+=np.linalg.lstsq(J*w[:,None],-res*w,rcond=None)[0]
    shift=fit/scale
    return dict(center_delta_px=shift[:2],distance_px=np.linalg.norm(shift[:2]),radius_delta_px=shift[2],
                sample_count=int(keep.sum()),mae_code_0_255=np.abs(residual(fit)).mean())
def color_ring(a,c):
    scale=a.shape[1]/2560.
    y,x=np.mgrid[:a.shape[0],:a.shape[1]]+.5
    r=np.hypot(x/scale-c[0],y/scale-c[1])-c[2]
    z=(r>.5)&(r<6.5)
    ring=a[z].mean(axis=0)
    return dict(inner_annulus_rgb=ring,blue_minus_red=ring[2]-ring[0],mean_Y=lum(a).mean(),
                disc_rgb=a[r<-12.].mean(axis=0))

