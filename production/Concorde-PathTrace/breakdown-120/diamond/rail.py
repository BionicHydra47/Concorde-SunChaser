"""Camera 03 / Diamond. The lens is aimed at the luminous knot, not a crop of a render."""
import sys,math,json
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
HOME=Path(__file__).resolve().parent
ROOT=HOME.parents[1]
SRC=ROOT/'vnext/release-vnext04/vfx/src'
sys.path.insert(0,str(SRC))
import camera as cam
import trajectory as tr
from trajectory import E,D,S,HEADING,PASS_ANGLE,VPLANE,N0,BEAD
DEPTH=4850.
IMPACT=5.43
CROSS=E*math.sin(PASS_ANGLE)+D*math.cos(PASS_ANGLE)
AXIS=S+tr.MOON*(BEAD[0]*E+BEAD[1]*D)
REFERENCE=DEPTH*AXIS
native_path=tr.path
def ramp(a,b,v):return tr.ss(a,b,v)
def smooth(a,b,v):return tr.soft(a,b,v)
def stride(t):
    u=max(0.,(59.-t)/59.)
    v=tr.sat((t-119.)/77.)
    return 44.79+.266*(t-119.)-16.58*u*u+(.93*77.)*tr.i_ss(v)+.93*max(0.,t-196.)
def orientation(t):
    return native_path(23.+.78*t)[1:3]
def path(t):
    d=stride(t); B,bank=orientation(t)
    return REFERENCE+d*VPLANE+IMPACT*CROSS,B,bank,d
def lens(t):
    # Continuous, with two smooth changes of gear. Formulated in angular space.
    r=216.+478.*(1.-ramp(74.,213.,t))+1080.*(1.-ramp(-28.,161.,t))
    shoulder=math.exp(-.5*((t-53.)/25.)**2)
    r*=1.-.171*shoulder
    roll=.037+.154*(1.-ramp(33.,215.,t))+.091*(1.-ramp(-43.,77.,t))
    x=615.-98.*shoulder+1120.*(1.-ramp(-12.,128.,t))+255.*ramp(117.,226.,t)
    y=389.+121.*ramp(-32.,125.,t)+144.*ramp(108.,210.,t)
    return r,roll,x,y
def framing(t):
    r,roll,x,y=lens(t)
    x0=BEAD[0]*math.cos(roll)+BEAD[1]*math.sin(roll)
    y0=BEAD[1]*math.cos(roll)-BEAD[0]*math.sin(roll)
    return x-r*x0,y-r*y0,r,roll
tr.path=path
tr.framing=framing
def sample(t):
    A=cam.camera(t);B=cam.bead_xy(t)
    pts=np.vstack([N0,tr.T0,tr.STAR,tr.PORT,[-20.117954,-5.636708,-1.524348],[-20.117954,-4.219292,-1.524348]])
    px=cam.project(A,pts)
    return dict(t=t,dist=float(stride(t)),eye=A['moonXY'].tolist(),radius=float(A['radius']),fmm=float(A['fmm']),roll=float(A['roll']),
        bead=B.tolist(),bead_lock_error=float(np.linalg.norm(B-np.array(lens(t)[2:]))),
        bank=float(A['bank']),nose=px[0].tolist(),tail=px[1].tolist(),port_tip=px[3].tolist(),
        star_tip=px[2].tolist(),star_nozzle1=px[4].tolist(),star_nozzle2=px[5].tolist(),
        clear_stop=float(A['cocInfinityDiameterPx']))
if __name__=='__main__':
    out=[sample(k) for k in range(238)]
    for it in [0,10,30,50,59,72,84,96,105,119,132,144,160,175,190,203,220,237]:
        z=out[it];print(it, 'r', round(z['radius']), 'c',np.round(z['eye']), 'b',np.round(z['bead']), 'nose',np.round(z['nose']),'tail',np.round(z['tail']),'STAR',np.round(z['star_tip']),'P',np.round(z['port_tip']),'nozzle',np.round(z['star_nozzle1']),'offset',np.linalg.norm(np.subtract(z['star_nozzle1'],z['bead'])).round(2))
    (HOME/'camera-plan.json').write_text(json.dumps(out,indent=1),encoding='utf8')
