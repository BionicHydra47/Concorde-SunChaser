"""All positions are in physical metres. Fixed 36 mm sensor width at native crop.
Lens focal length is solved from actual image distance and plane focus. Aperture
diameter is f/N. No confusion between radius and diameter, nor native and delivery pixels.
"""
import sys,math
sys.dont_write_bytecode=True
import numpy as np
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parent
phase1=root/'phase1'
import trajectory as tr
from trajectory import norm,E,D,S,ss,soft,W,H
from math import atan,tan,cos,sin,pi,exp
RMOON=tr.MOON
RSUN=.004590
SENSOR_MM=36.
FSTOP=18.
SHUTTER=.29
def camera(k,alt='main'):
    N,B,bank,ds=tr.path(k)
    cx,cy,r,roll=tr.framing(k)
    rt=E*cos(roll)+D*sin(roll)
    dn=D*cos(roll)-E*sin(roll)
    fpx=r/RMOON
    x,y=cx,cy
    for _ in range(3):
        f=norm(S+(rt*(1280.-x)+dn*(536.-y))/fpx)
        right=norm(np.cross(dn,f))
        skyup=np.cross(right,f)
        x+=cx-(1280.+fpx*S.dot(right)/S.dot(f))
        y+=cy-(536.-fpx*S.dot(skyup)/S.dot(f))
    physSec=ds*tr.V_NORM/595.
    sunOff=np.array([-.026,.051])+physSec*np.array([.00045,-.00012])
    solar=norm(S+RMOON*(sunOff[0]*E+sunOff[1]*D))
    e=norm(np.cross(np.array([0.,1.,0.]),solar)); d=np.cross(solar,e)
    fw=f@B; rt=right@B; up=skyup@B
    basis=np.array([e,d,solar])
    viewx,viewy,viewz=np.array([right,-skyup,f])@basis.T
    moonaxis=S@basis.T
    cam=tr.N0-N@B
    focus=float((-cam)@fw)
    near=focus-60.
    anchor=cam+near*fw
    # Thin-lens equation. b corresponds to fpx at finite focus.
    b=fpx*SENSOR_MM/W
    fmm=1./(1./b+1./(1000.*focus))
    aperture_m=fmm/(1000.*FSTOP)
    coc_px=aperture_m*fpx/focus
    assert abs(coc_px-fmm**2/(FSTOP*(1000.*focus-fmm))*W/SENSOR_MM)<1.e-9
    def proj(v):
        return np.array([1280.+(v@right)*fpx/(v@f),536.-(v@skyup)*fpx/(v@f)])
    moonxy=proj(S);sunny=proj(solar)
    assert np.linalg.norm(moonxy-[cx,cy])<1.e-4
    ratio=RSUN/RMOON+np.linalg.norm(sunOff)
    assert ratio<.994
    return dict(cam=cam,fw=fw,rt=rt,up=up,anchor=anchor,near=near,moon=S@B,sun=solar@B,
           east=e@B,south=d@B,zenith=B[2],viewx=viewx,viewy=viewy,viewz=viewz,moonaxis=moonaxis,
           moonXY=moonxy,sunXY=sunny,radius=r,fpx=fpx,roll=roll,phase=k,physSec=physSec,
           fmm=fmm,iris=FSTOP,solarGapPx=(1.-ratio)*r,scale=1280./fpx,ratio=ratio,
           centerRay=f,worldRight=right,worldUp=skyup,bank=bank,ds_m=ds,focusM=focus,
           sensorWidthMM=SENSOR_MM,imageDistanceMM=b,pupilRadiusM=aperture_m*.5,cocInfinityDiameterPx=coc_px)
def project(a,world):
    q=np.asarray(world)-a['cam']; z=a['fpx']/(q@a['fw'])
    return np.stack([1280.+(q@a['rt'])*z,536.-(q@a['up'])*z],axis=-1)
def serial(a):
    return {k:np.asarray(v).tolist() for k,v in a.items()}
def bead_xy(k):
    a=camera(k)
    vec=S+RMOON*(tr.BEAD[0]*E+tr.BEAD[1]*D)
    return np.array([1280.+(vec@a['worldRight'])*a['fpx']/(vec@a['centerRay']),536.-(vec@a['worldUp'])*a['fpx']/(vec@a['centerRay'])])
