"""Finite-area 97x97 geometric ray integration at shutter/pupil strata.
The emitting structure is a limb-tangent elliptical knot, in lunar angular units.
Its unresolved pupil response is driven ONLY by this measured visible flux.
"""
from renderer import *
import csv,math
NGRID=97
# Tangential and radial sigma, expressed in lunar radii.
SIGMA_T=.018
SIGMA_R=.0039
def disk(i,n):
    if n==1:return (0.,0.)
    # Equal annuli, scrambled time order, golden-angle rotation.
    t=((i*5)%n+.5)/n
    a=math.tau*(i*.6180339887498948+.1768)
    return (math.sqrt(t)*math.cos(a),math.sqrt(t)*math.sin(a))
def scan(r,seq=range(222),strata=12,save=True):
    scope=r.compute('occult.comp',code('occult.comp').replace('// TRACE_LIBRARY',tracerCore()))
    n=NGRID;t=r.tex((n,n));t.bind_to_image(0,read=False,write=True)
    y,x=np.mgrid[:n,:n];u=2*(x+.5)/n-1.;v=2*(y+.5)/n-1.
    sq=u*u+v*v;area=sq<=1.
    flux=np.exp(-.5*9.*sq)*area;flux/=flux.sum()
    rows=[]
    for k in seq:
        a=camera(k);xy=bead_xy(k)
        def at(when,pupil):
            s=camera(when);b=bead_xy(when)
            uniform(scope,**s,nearPlane=s['near'],beadXY=b,pupil=pupil,extent=(3.*SIGMA_T*s['radius'],3.*SIGMA_R*s['radius']))
            dispatch(r.ctx,scope,t.size)
            return texarray(t)
        centre=at(k,(0.,0.));hit=centre[n//2,n//2]
        aperture=[];vf=[];va=[]
        for i in range(strata):
            sample=at(k+SHUTTER*((i+.5)/strata-.5),disk(i,strata))
            vis=1.-sample[:,:,0]
            va.append(float(np.mean(vis[area],dtype=np.float64)))
            vf.append(float(np.sum(vis*flux)))
        row=dict(frame=1440+k,shot=k,bead_x=xy[0],bead_y=xy[1],sigma_t_px=SIGMA_T*a['radius'],sigma_r_px=SIGMA_R*a['radius'],
            hit_centre=int(hit[0]),hit_body_x=float(hit[1]),hit_body_y=float(hit[2]),hit_body_z=float(hit[3]),
            visible_area=float(np.mean(va)),visible_flux=float(np.mean(vf)),instant_flux=float(np.sum((1.-centre[:,:,0])*flux)),
            grid=n,shutter_strata=strata,shutter_frames=SHUTTER)
        rows.append(row)
        if .000001<row['visible_flux']<.999999 or k in (0,221,140,158,124,125,126,180,181,182,183,184):
            print(k,'centre',row['hit_centre'],'vis %.5f'%row['visible_area'],'flux %.5f'%row['visible_flux'],'inst %.5f'%row['instant_flux'],flush=True)
    t.release()
    if save:
        assert len(rows)==222
        with (phase1/'bead-rays.csv').open('w',newline='',encoding='utf8') as fd:
            w=csv.DictWriter(fd,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    return rows
if __name__=='__main__':
    quick='--quick' in sys.argv
    r=Renderer((128,56),8)
    seq=[*range(121,134),*range(176,187)] if quick else range(222)
    rows=scan(r,seq,12 if quick else 24,not quick)
    r.release()
