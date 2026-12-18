"""VNext04 | flight unit, 24 fps, global zero-based integer frames.
Read-only VNext03 light rig + original mesh. All RGB produced by real rays.
No earlier proof or grading file is modified. No GPU context at import.
"""
from pathlib import Path
import os, sys, ast, math, json, hashlib, importlib.util, csv, time, subprocess as sp
sys.dont_write_bytecode = True
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent
PT=(Path(__file__).resolve().parents[4] / 'Concorde-PathTrace')
V=PT/'vnext'; PROD=(Path(__file__).resolve().parents[4] / 'Concorde-Production')
assert H==V/'release-vnext04/flight'
OLD=V/'release-vnext03/story-splices'
AUDIT=H/'audit'; OUT=H/'frames'; SHOW=H/'screening'
W,Y=2560,1072
FPS=24
VIDEO=V/'edit/screening-vnext02/Concorde-VNext02.mp4'
FFV=V/'edit/screening-vnext01/Concorde-VNext01-Lossless-Technical-Candidate.mkv'
def remap_paths(data):
    # Transform path prefixes, not arbitrary substrings. In-memory only.
    if isinstance(data,str):
        p=data.casefold()
        for a,b in [(r'LEGACY_PROJECT/Concorde-PathTrace',PT),
                    (r'LEGACY_PROJECT/Concorde-Production',PROD)]:
            if p.replace('/','\\').startswith(a.casefold()+'\\') or p==a.casefold():
                return str(b)+data[len(a):]
    if isinstance(data,dict):return {k:remap_paths(v) for k,v in data.items()}
    if isinstance(data,list):return list(map(remap_paths,data))
    return data
def oldread(p):return remap_paths(json.loads(Path(p).read_text('utf-8-sig')))
def sha(p):
    with Path(p).open('rb') as file:return hashlib.file_digest(file,'sha256').hexdigest()
def write(p,data):
    p=Path(p);assert p.resolve().is_relative_to(H)
    tmp=p.with_suffix(p.suffix+'.part')
    tmp.write_text(data if isinstance(data,str) else json.dumps(data,indent=1,ensure_ascii=False,allow_nan=False),encoding='utf8')
    tmp.replace(p)
def module(n,path):
    s=importlib.util.spec_from_file_location(n,path)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
    return m
def numfn(p,name,scope):
    src=p.read_text('utf-8-sig')
    n=next(n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name==name)
    exec(compile(ast.get_source_segment(src,n),str(p)+':'+name,'exec'),scope);return scope[name]
base=module('flank04',V/'edit/shallow-merge-experiment/merge-f.py')
rt=base.rt; hw=base.hw; unit=base.unit; norm=np.linalg.norm
tail=module('shoulder',V/'pursuit/tail/camera.py')
remap=numfn(OLD/'lens.py','remap',dict(math=math))
assert remap(1108)==oldread(OLD/'timing.json')['original_frames']['1108']==1116.
roof=lambda f:tail.ROOF('roof',remap(f)-1108)
sys.path.insert(0,str(V/'finish/ignition'))
import match as t
from types import SimpleNamespace
selected_pose=numfn(V/'finish/flyby_cpu.py','selected_pose',dict(t=t))
look=numfn(V/'finish/flyby_bounce_proof.py','look',dict(t=t))
newtrace=numfn(V/'finish/flyby_bounce_proof.py','newtrace',dict(t=t))
cloudgrade=numfn(OLD/'cloud.py','configure',dict(load_f=lambda:base,D=H))
# Apply the proven western direct-return loss and distantSky correction in memory.
cloudgrade()
stock_cloud=hw.program
assert 'distantSky' in stock_cloud() and 'litCloud=direct*fill' in stock_cloud()
P0=rt.FUSE[0]; P1=rt.FUSE[1]; A=tail.ANCHOR
def ss(a,b,x):
    u=max(0.,min(1.,(x-a)/(b-a)))
    return u*u*(3.-2.*u)
def cubic(t,a,va,b,vb,start,end):
    return tail.cubic(t-start,a,va,b,vb,end-start)
def orig(f):return base.pose(f)
def param(v):
    c=v['cam'];r=norm(c)
    a,_=rt.project(v,np.array([P0,P1,A]))
    dx,dy=a[0]-a[1]
    return np.array([r,math.asin(-c[0]/r),math.atan2(c[1],c[2]),math.atan2(dy,dx),math.hypot(dx,dy),a[2,0],a[2,1]])
def deriv(fun,x,h=.001):return (fun(x+h)-fun(x-h))/(2*h)
def reframe(cam,angle,length,ax,ay):
    # Inverse rectilinear camera. Solve *one physical* focal length & orthonormal
    # basis for the requested projected nose-tail line and an airframe datum.
    # No screen-space transformation of the rendered aircraft or background.
    axis=A-cam
    aim=unit(axis); fw=aim.copy()
    vec=np.array([P0-cam,P1-cam]);sa=math.sin(angle);ca=math.cos(angle)
    for _ in range(10):
        delta=vec[0]/(vec[0]@fw)-vec[1]/(vec[1]@fw)
        r0=unit(delta); u0=np.array([r0[1]*fw[2]-r0[2]*fw[1],r0[2]*fw[0]-r0[0]*fw[2],r0[0]*fw[1]-r0[1]*fw[0]])
        r=r0*ca+u0*sa;u=u0*ca-r0*sa
        scale=norm(delta)*W*.5/length
        x=(ax-W*.5)*(2./W)*scale;y=(Y*.5-ay)*(2./W)*scale
        fw=unit(aim*(1.+x*x+y*y)**.5-r*x-u*y)
    return dict(cam=cam,right=r,up=u,fw=fw,scale=float(scale))
START=970.; TURN=999.; JOIN=1020.; FINAL=1107.
g=lambda f:param(orig(f))
h=lambda f:param(roof(f))
P=g(START); Q=h(1108.); M=g(TURN); d0=deriv(g,START);d1=deriv(h,1108.); dm=deriv(g,TURN)
def target(f):
    p=g(f);x=float(f)
    if x<START:return p
    k=ss(START,JOIN,x)
    # The old radial rail already receded after F0972. Begin braking BEFORE
    # F1020 so the signed derivative never jumps through the splice.
    if x<=JOIN:
        p[0]=cubic(x,P[0],d0[0],96.2,-.123,START,JOIN)
        p[4]=cubic(x,P[4],d0[4],1508.,.35,START,JOIN)
    else:
        p[0]=cubic(x,96.2,-.123,Q[0],d1[0],JOIN,FINAL)
        p[4]=cubic(x,1508.,.35,Q[4],3.55,JOIN,FINAL)
    if x>=TURN:
        # Position on the camera sphere around the aircraft. Cross the dorsal
        # line before settling onto the left shoulder. No azimuth singularity.
        p[1:4]=cubic(x,M[1:4],dm[1:4],Q[1:4],np.array([d1[1],0.,0.]),TURN,FINAL)
        p[3]=cubic(x,M[3],dm[3],math.radians(-21.0),-.00077,TURN,1022.) if x<1022. else cubic(x,math.radians(-21.0),-.00077,Q[3],d1[3],1022.,FINAL)
    # Preserve inertial chatter until the pan settles; leave edge room to the
    # near wing as the shoulder passes the longitudinal plane.
    p[5:]=p[5:]*(1.-k)+k*cubic(x,np.array([1311.,569.]),np.array([.18,-.32]),Q[5:],np.array([-.26,.0]),START,FINAL)
    p[6]-=170.*ss(983.,1057.,x)*(1.-ss(1057.,1107.,x))
    return p
def pose(frame,offset=0.,detail=False):
    f=frame+offset;v=base.pose(frame,offset,detail)
    if f>START:
        r,a,b,theta,L,ax,ay=target(f)
        cam=r*np.array([-math.sin(a),math.cos(a)*math.sin(b),math.cos(a)*math.cos(b)])
        v.update(reframe(cam,theta,L,ax,ay))
    return v
hw.pose=pose
# The moon-sun separation and finite disk are exactly those in orbitE;
# only the aircraft/observer geometry differs from the old filament.
SUN04=unit([.126,.168,.978])
BEAM=unit([.932,-.370])
def filament(k):
    a=k/63.;ease=ss(0.,1.,a)
    # High-left approach, descending toward lower-right. A left-weighted sun
    # drifts gently up-frame, distinctly different from the final hero shot.
    sun=SUN04
    roll=-.290-.117*ease
    r0=unit(np.array([1.,0.,0.])-sun*sun[0]);u0=unit(np.cross(r0,sun))
    ri=r0*math.cos(roll)-u0*math.sin(roll);ui=r0*math.sin(roll)+u0*math.cos(roll)
    size=.0267-.0019*ease
    cx=.451-.078*a;cy=.562-.090*a
    fw=unit(sun+(1.-2.*cx)*size*ri+(2.*cy-1.)*size*(Y/W)*ui)
    right=unit(np.cross(fw,ui));up=unit(np.cross(right,fw))
    dist=6390.-240.*a
    d=k-46.
    sep0=.458-.300*ss(0.,1.,46./63.)
    radius=(1.+1.079-sep0)*.5+.148*d+.00027*d*d
    nv=unit(sun+.004582*radius*(BEAM[0]*right+BEAM[1]*up))
    c=P0-dist*nv
    return t.setup_pose(dict(cam=c,right=right,up=up,fw=fw,scale=size,illumination=.57-.36*a,
                             secs=k/24.,time0=k/24.,beat=a,slot=0.,sun=sun))
def flight_pose(f,ofs=0.):
    if f>=1108:return roof(f+ofs)
    if f>=775:return pose(f,ofs)
    if f>=711:return filament(f-711+ofs)
    return selected_pose(f,ofs)
def contact(v,p=P0):
    ray=unit(p-v['cam'])-v['sun']
    pp=np.array([ray@v['right'],ray@v['up']])/.004582
    m=pp+(.458-.300*ss(0.,1.,v['beat']))*BEAM
    return np.array([*pp,norm(pp),norm(m)-1.079])
