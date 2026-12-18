"""Camera03 V04. Frame k=0 maps to F1440. Metres for all mesh, optical and flight coordinates.
The camera follows a single world track. No raster translation, re-timing the existing take,
or moving the film edit. Integer UV coordinates refer to the upper left pixel boundary.
"""
from pathlib import Path
import numpy as np
from math import sin,cos,exp,sqrt,radians,atan,pi
HERE=Path(__file__).resolve().parent
PROJECT=(Path(__file__).resolve().parents[5] / 'Concorde-Production/SunChaser')
PLANE=PROJECT.parent/'concorde/editor/locked/CloudA/airframe/plane.bin'
FPS=24
W,H=2560,1072
MOON=.004944
N0=np.array([28.12000084,.0058847116,-.64782947])
T0=np.array([-28.12,.079,.218])
PORT=np.array([-18.072702,-12.78,-1.2028755])
STAR=np.array([-18.072702,12.78,-1.2028755])
def norm(v): return v/np.linalg.norm(v)
def sat(x): return max(0.,min(1.,x))
def ss(a,b,k):
    t=sat((k-a)/(b-a))
    return t*t*(3.-2.*t)
def soft(a,b,k):
    t=sat((k-a)/(b-a))
    return t*t*t*(10.+t*(6.*t-15.))
def i_ss(t): # integral of smoothstep, so distance and speed are both continuous
    return t*t*t*(1.-.5*t)
S=norm(np.array([-.045,.108,.993]))
E=norm(np.cross(np.array([0.,1.,0.]),S))
D=np.cross(S,E)
ALT=np.array([0.,0.,1.])
PASS_ANGLE=radians(12.2)
HEADING=cos(PASS_ANGLE)*E-sin(PASS_ANGLE)*D
BEAD=np.array([-.461,.889])
REFDIST=3650.
VPLANE=HEADING-.48*S
V_NORM=np.linalg.norm(VPLANE)
V0,V1,V2=1.10,.799,.987
CONTACT=125.0
BRAKE=185.0
END=221.
def framing(k):
    u=sat(k/END)
    pull=.82*ss(0.,END,k)+.18*u*(2.-u)
    pull-=.82/665.*max(0.,k)*exp(-(k-1.)/6.)*(1.-ss(28.,48.,k))
    cx=1698.-665.*pull
    r=298.+19.*pull
    decay=(1.-soft(168.,218.,k))
    cy=388.+25.*pull+decay*(.44*sin(.087*k+.45)+.19*cos(.227*k)+.071*sin(.546*k))
    roll=.003+.022*pull+decay*(.00022*sin(.158*k)+.00008*sin(.36*k+.43))
    return cx,cy,r,roll
def integrated_stride(k):
    if k<0:return -CONTACT*(V0+V1)*.5+k*V0
    if k<CONTACT:
        t=k/CONTACT
        return CONTACT*(V0*(t-1.)+(V1-V0)*(i_ss(t)-.5))
    if k<BRAKE:
        t=(k-CONTACT)/(BRAKE-CONTACT)
        return (BRAKE-CONTACT)*(V1*t+(V2-V1)*i_ss(t))
    t=sat((k-BRAKE)/(END-BRAKE))
    return (BRAKE-CONTACT)*(V1+V2)*.5+(END-BRAKE)*V2*(t-t*t*t/3.)
def distance(k):
    # Distribute a 10 cm timing correction over the complete pass so the tapering
    # of the tail, not a frame gate, resolves in the shutter at 24 fps.
    return integrated_stride(k)-.104*soft(126.,178.,k)*(1.-soft(185.,221.,k))
CHORD=N0-T0
def align(a,b):
    v=np.cross(a,b)
    x,y,z=v
    K=np.array([[0.,-z,y],[z,0.,-x],[-y,x,0.]])
    return np.eye(3)+K+K@K/(1.+a@b)
# Use the actual sloping tip-to-tail chord of this mesh, not its model X axis.
MODEL_TO_CHORD=align(norm(CHORD),np.array([1.,0.,0.]))
RC=REFDIST*(S+MOON*(BEAD[0]*E+BEAD[1]*D))
def path(k):
    ds=distance(k)
    nose=RC+ds*VPLANE
    bank=radians(20.5-29.8*ss(23.,187.,k)-2.5*ss(187.,221.,k))
    x=norm(VPLANE)
    y=norm(np.cross(ALT,x));z=norm(np.cross(x,y))
    y,z=y*cos(bank)+z*sin(bank),z*cos(bank)-y*sin(bank)
    plane=np.stack([x,y,z],axis=1)@MODEL_TO_CHORD
    return nose,plane,bank,ds
