"""Powerplant study / 238 frames. No writes to legacy production.
Run: python -B ../gpu.py python -B render.py --preview
"""
from pathlib import Path
import math,json,sys,hashlib,time,argparse
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
A=HERE.parents[2]/'Concorde-Production'/'Atelier-001'
sys.path.insert(0,str(A))
import stella, bvh, forge8
from portraits import Lens
from stella import V, unit
import numpy as np
from PIL import Image,ImageDraw
SOURCE=A/'D11-rig'
def sha(p):
    with open(p,'rb') as handle:return hashlib.file_digest(handle,'sha256').hexdigest()
def ramp(a,b,t):
    r=min(max((t-a)/(b-a),0.),1.)
    return r*r*r*(r*(r*6-15)+10)
def pos(a,b,t):return a+(b-a)*t
def roll(deg):
    c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg))
    return np.array([[1,0,0],[0,c,-s],[0,s,c]],'f')
def group(n):
    n=n.removesuffix('_aft')
    if n in ('compressor_shaft','turbine1'):return 1
    if n in ('hp_tube','turbine0'):return 2
    if n.startswith('compressor') and n[-1].isdigit():return 1+int(int(n[-2:])>=7)
    return 0
class Machine:
    def __init__(self):
        allparts=json.loads((SOURCE/'rig.json').read_text(encoding='utf8'))['parts']
        source=np.load(SOURCE/'mesh.npy',mmap_mode='r')
        self.names=[]; self.parts=[]; self.chunks=[]; self.num=0
        for h in allparts:
            if not h['name'].startswith('Olympus/Starboard/1/'):continue
            n=h['name'].rsplit('/',1)[1]
            a=source[h['start']:h['start']+h['n']].copy()
            a[:,:18].reshape(-1,3,6)[:,:,:3]+=V(0,5.643,1.54)
            k=group(n)
            if k:
                base=.5*np.array([.21,.53,.82] if k==1 else [.99,.31,.072])
                if n in ('compressor_shaft','hp_tube'):
                    a[:,18:21]=base*1.5
                else:
                    a[:,18:21]=a[:,18:21]*.74+base*.26
            if n in ('compressor_shaft','hp_tube'):
                # Split in the inner run, behind the high pressure tube. Overlap the telescopic
                # display-only sleeve at the beginning so both physical end bearings stay in place.
                central=-13.61
                span=.73 if n=='compressor_shaft' else .29
                aft,fore=forge8.split(a,a[:,:18].reshape(-1,3,6)[:,:,0]-central)
                for part,direction in [(aft,1),(fore,-1)]:
                    xyz=part[:,:18].reshape(-1,3,6)[:,:,:3]
                    edge=np.abs(xyz[:,:,0]-central)<1e-4
                    xyz[:,:,0][edge]+=span*direction
                    if direction==1: xyz[:,:,1:][edge]*=.996
                self.add(n,fore,h['i']);self.add(n+'_aft',aft,h['i'])
            elif n in ('inlet','carrier1'):
                height=-.185 if n=='inlet' else 0.
                lo,hi=forge8.split(a,a[:,:18].reshape(-1,3,6)[:,:,2]-height)
                self.add(n+'.0',lo,h['i']);self.add(n+'.1',hi,h['i'])
            else:self.add(n,a,h['i'])
        self.mesh=np.concatenate(self.chunks)
        self.ids=np.repeat(np.arange(len(self.names),dtype='f'),[p['n'] for p in self.parts])
        self.vertex=np.empty((len(self.mesh),3,14),'f')
        self.vertex[:,:,:6]=self.mesh[:,:18].reshape(-1,3,6)
        self.vertex[:,:,6:13]=self.mesh[:,None,18:]
        self.vertex[:,:,13]=self.ids[:,None]
        self.labels=np.array([group(n) for n in self.names])
    def add(self,name,a,sid):
        self.chunks.append(a);self.names.append(name)
        self.parts.append(dict(name=name,start=self.num,n=len(a),src_id=sid))
        self.num+=len(a)
    def calc(self,f):
        out=np.tile(np.eye(4,dtype='f'),(len(self.parts),1,1))
        out[self.labels==1,:3,:3]=roll(1.62*f)
        out[self.labels==2,:3,:3]=roll(2.68*f)
        inlet=ramp(4,33,f)
        lid=ramp(38,70,f)
        spread=ramp(80,115,f)
        core=ramp(86,114,f)
        reveal=ramp(131,174,f)*(1.-ramp(178,213,f))
        for j,n in enumerate(self.names):
            x=y=z=0.
            if n.endswith('_aft'): x=-.74*core
            elif n.startswith('inlet.'):
                z=(3.26+3.*ramp(132,190,f))*inlet*(-1 if n.endswith('0') else 1)
            elif n.startswith('fairing'):
                z=(3.03+3.*ramp(132,190,f))*lid*(-1 if n.startswith('fairing0') else 1)
            elif n.startswith(('spool_shell','stator','fastener_ring')):
                pack=n.split('.')[0][-1]
                index=int(pack)
                side=2*int(n.split('.')[1])-1
                delay=6*index
                y=side*1.04*ramp(52+delay,73+delay,f)
                z=side*(2.59*ramp(66+delay,97+delay,f)+3.95*ramp(138,190,f))
                x=(.80 if index==0 else -.79)*spread
                if n.startswith('fastener_ring'):x+=.22*ramp(58+delay,78+delay,f)
            elif n.startswith('carrier1.'):
                z=(2.27*ramp(73,100,f)+3.95*ramp(138,190,f))*(-1 if n.endswith('0') else 1)
            elif n=='carrier0':
                x=1.53*spread
            elif n.startswith('service_line'):
                z=-1.30*ramp(47,79,f)-4.4*ramp(130,183,f);y=-.45*ramp(47,79,f)
            elif n.startswith('combustion'):
                theta=int(n[-1])*math.pi/5
                y=.315*math.cos(theta)*core; z=.315*math.sin(theta)*core
                x=-.78*core
            elif n.startswith('compressor') or n=='bearing0':
                x=.72*spread if (self.labels[j]==1 or n=='bearing0') else -.72*core
            elif n=='hp_tube': x=-.16*core
            elif n=='bearing1':x=.53*spread
            elif n=='bearing2':x=-.58*core
            elif n in ('bearing3','bearing4','turbine0','turbine1','carrier2'):x=-.74*core
            elif n in ('primary','secondary','reheat','rear_frame','transition_liner'):
                x=-.74*core-1.41*reveal
            out[j,:3,3]=(x,y,z)
        return out
def view(shot, sample=0):
    # Camera offsets are physical, projection includes an off-axis aperture.
    a,e,r,w,at,d,ap,focus=shot
    vp,eye=stella.view(a,e,r,w,at,d,2560/1072)
    near=.012;far=74.
    vp[2]=vp[3]*((far+near)/(far-near));vp[2,3]-=2.*far*near/(far-near)
    return vp,eye
def shot(f):
    if f<58.5:
        t=f/58;u=.39*t+.61*ramp(0,1,t)
        return (67+23*u,-7.75+8*u,-8.5+14*u,6.45*(1.76/6.45)**u,V(-8.77-1.90*u,0,-.07+.07*u),9.3*(1.78/9.3)**u,.012,None)
    if f<118.5:
        t=(f-59)/59;u=.59*t+.41*ramp(0,1,t)
        return (52-37*u,5.7+9.5*u,9.6-14*u,3.66+2.49*u,V(-11.37-1.26*u,0,0),5.25+3.46*u,.028,None)
    if f<177.5:
        t=(f-119)/58;u=.71*t+.29*ramp(0,1,t)
        return (28-61*u,8.3-14*u,-9.+17*u,2.34+1.72*u,V(-11.66-.96*u,0,0),3.26+2.48*u,.014,None)
    t=(f-178)/59;u=.67*t+.33*ramp(0,1,t)
    return (-32.-58*u,6.5-7*u,8.-13*u,4.6-.22*u-2.55*ramp(204,237,f),V(-15.78-4.98*u,0,0),5.12-2.68*ramp(208,237,f),.014,None)
PROOF=[0,8,14,20,28,40,52,58,59,69,74,81,88,94,108,118,119,127,137,147,152,161,170,177,178,187,195,207,216,224,232,237]
