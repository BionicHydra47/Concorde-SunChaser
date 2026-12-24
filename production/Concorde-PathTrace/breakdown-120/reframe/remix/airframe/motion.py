"""Continuous reassembly: time remap the existing joint paths per mechanical group."""
import sys,math,json,csv,hashlib,itertools
from pathlib import Path
sys.dont_write_bytecode=True
BASE=Path(__file__).resolve().parent
OLD=BASE.parents[1]/'assembly'
sys.path.insert(0,str(OLD))
from blocking import Lens,Track,cine,PROD,command,smooth,sha
from travel import NAMES
import numpy as np
FRAMES=list(range(238,313))
CHANGED=list(range(271,301))
BREAK=271.
L=296.-BREAK
START=float(command(BREAK))
SPEED=.272*1.875/22.
# q at frame 296, steady approach speed, additional slow braking speed,
# duration in frames of the final smooth latch. Science stays on its body section.
A=[(.134,.00270,.00230,3.78),(.146,.00320,.00280,3.91),(.139,.00265,.00270,3.79),
   (.154,.00300,.00310,3.97),(.166,.00325,.00275,4.0)]
B=[(.148,.0034,.0026,3.82),(.162,.0037,.0021,3.94),(.150,.0037,.0022,3.86),
   (.166,.00364,.00225,3.97),(.170,.00384,.002,4.)]
OPTIONS={key:np.asarray([*v,v[0]],'f8') for key,v in [('A',A),('B',B)]}
def antiderivative(u):
    # Integral of 1-smootherstep over the clamped unit interval.
    t=np.clip(u,0.,1.)
    return t-t*t*t*t*(2.5+t*(t-3.))
def controls(f,preset):
    if f<=BREAK:return np.full(len(NAMES),float(command(f)))
    if f>=300:return np.zeros(len(NAMES))
    q,v,b,duration=OPTIONS[preset].T
    if f<296.:
        t=f-BREAK
        # Both braking stages start with the old position, speed and acceleration.
        # Integrate positive velocity directly; no reversed travel or cubic overshoot.
        excess=SPEED-v-b
        length=2.*(START-q-(v+.5*b)*L)/excess
        return START-v*t-b*L*antiderivative(t/L)-excess*length*antiderivative(t/length)
    u=np.minimum(1.,(f-296.)/duration)
    return q*(1.-smooth(u))-v*duration*u*(1.-u)**3*(1.+3.*u)
class Retimed:
    def __init__(self,r):
        self.t=Track(r);self.r=r
        self.group=np.array([NAMES.index(n) for n in r.cls])
        self.eye=Lens('B')
    def transforms(self,f,key):
        if f<=BREAK or f>=300:return self.t.full(command(f))
        q=controls(f,key)
        progress=smooth((q[self.group,None]-self.t.lo)/self.t.span)
        slide=smooth((q[NAMES.index('Olympus')]-.17)/.59)
        r=self.r
        off=(r.moves*progress[:,:,None]).sum(1)+r.share*slide
        m=np.tile(np.eye(4,dtype='f'),(len(r.parts),1,1))
        m[:,:3,:3]=cine.rotation(r.spins*progress[:,1:2])
        m[:,:3,3]=off+r.pivots-(m[:,:3,:3]@r.pivots[:,:,None])[:,:,0]
        return m
    def check(self,key):
        q,v,b,d=OPTIONS[key].T
        lengths=2.*(START-q-(v+.5*b)*L)/(SPEED-v-b)
        assert np.all(lengths>0.) and np.all(lengths<L)
        samples=np.array([controls(x,key) for x in np.linspace(267,301,3401)])
        assert samples.min()>-1.e-11 and np.max(np.diff(samples,axis=0))<1.e-11
        assert np.max(np.abs(samples[:,-1]-samples[:,0]))==0.
        for f in FRAMES:
            t=self.transforms(f,key)
            if f<=BREAK or f>=300:assert np.array_equal(t,self.t.full(command(f)))
            assert np.max(np.abs(np.linalg.det(t[:,:3,:3])-1.))<3.e-6
        return lengths.tolist()
def json_out(path,item):
    dst=(BASE/path).resolve()
    assert dst.is_relative_to(BASE)
    encoded=json.dumps(item,indent=2,ensure_ascii=False)
    if dst.exists():assert dst.read_text(encoding='utf8')==encoded
    else:
        with dst.open('x',encoding='utf8') as fp:fp.write(encoded)
def csv_out(path,rows):
    p=(BASE/path).resolve()
    assert p.is_relative_to(BASE)
    with p.open('x',encoding='utf8',newline='') as fp:
        writer=csv.DictWriter(fp,fieldnames=rows[0].keys())
        writer.writeheader();writer.writerows(rows)
def projected(motions,key):
    centers=np.asarray([np.mean(p['bounds'],axis=0) for p in motions.r.parts])
    vp=motions.eye.project()[0]
    prev=None;rows=[]
    for f in FRAMES:
        tr=motions.transforms(f,key)
        p=np.einsum('nij,nj->ni',tr[:,:3,:3],centers)+tr[:,:3,3]
        q=p@vp[:,:3].T+vp[:,3]
        xy=q[:,:2]/q[:,3:]*[1920,-804]+[1920,804]
        s=np.zeros(len(xy)) if prev is None else np.linalg.norm(xy-prev,axis=1)
        prev=xy
        row=dict(frame=f,median=round(float(np.median(s)),4),p95=round(float(np.quantile(s,.95)),4),peak=round(float(s.max()),4))
        Q=controls(f,key)
        for j,g in enumerate(NAMES):
            a=s[motions.group==j]
            row[g+'_median']=round(float(np.median(a)),4)
            row[g+'_p95']=round(float(np.quantile(a,.95)),4)
            row[g+'_q']=round(float(Q[j]),8)
        rows.append(row)
    return rows
if __name__=='__main__':
    r=cine.Animated10(PROD/'D10-rig')
    m=Retimed(r)
    print(NAMES,START, SPEED)
    for key in OPTIONS:
        print(key,m.check(key))
        rows=projected(m,key)
        for a in rows:
            if a['frame'] in (268,271,277,281,283,286,290,293,295,296,297,298,299,300):
                print(a['frame'],a['median'],a['peak'],*(a[g+'_p95'] for g in NAMES))
        csv_out('forecast-'+key+'.csv',rows)
