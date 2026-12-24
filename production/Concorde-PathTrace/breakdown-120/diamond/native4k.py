import sys
sys.dont_write_bytecode=True
from rail import *
from limb import filter_limb
from pathlib import Path
import math, json, hashlib, argparse, time, datetime
from PIL import Image, ImageDraw
from concurrent.futures import ThreadPoolExecutor
from renderer import Renderer, uniform, dispatch, code, texarray, sha, tracerCore
import occult
occult.SHUTTER=.38
B2=SRC.parent/'phase1'/'optics-hemisphere'/'optics-bead-nearside.comp'
assert sha(B2)==json.loads((B2.parent/'QC.json').read_text('utf8'))['shader_sha256']
def replace(text,a,b):
    assert text.count(a)==1,a
    return text.replace(a,b)
def jet_source():
    c=replace(code('aircraft.comp'),'// TRACE_LIBRARY',tracerCore())
    c=replace(c,'void main(){',(HOME/'horizon.glsl').read_text('utf8')+'\nvoid main(){')
    c=replace(c,'vec3 ambient=beta*vault(d);','vec3 ambient=beta*vault(d)*fillTint;')
    c=replace(c,'L+=cv*cosineVault(n);','L+=cv*cosineVault(n)*fillTint;')
    c=replace(c,'L-=cv*vault(d)/(1.-pSpec);','L-=cv*vault(d)*fillTint/(1.-pSpec);')
    c=replace(c,'if(withoutLight==1)key=vec3(0.);','if(depth==0) key+=horizonBelt(n,ng,v,from,diffuse,f0,nv,rough);')
    return c
def print_source():
    c=B2.read_text('utf8')
    c=replace(c,'float zoom=(fmm-825.)/230.;','float zoom=clamp((fmm-795.)/1470.,-.25,1.);')
    c=replace(c,'vec3 film=stock(exposure*(scene+point));',(HOME/'glint.glsl').read_text('utf8').split('\n',1)[1])
    return c
def atomic(path,data):
    p=path.with_suffix('.writing')
    p.write_text(json.dumps(data,indent=1,allow_nan=False),encoding='utf8')
    p.replace(path)
def imagesheet(indices,dest,key):
    cols=3;w=608;h=255
    sheet=Image.new('RGB',(cols*w,math.ceil(len(indices)/cols)*(h+3)),'#11171f')
    d=ImageDraw.Draw(sheet)
    for i,t in enumerate(indices):
        x=i%cols*w;y=i//cols*(h+3)
        pic=Image.open(dest/f'{t:04d}.png')
        sheet.paste(pic.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        d.text((x+9,y+7),f'{t:03d}',fill='#fff3de',stroke_width=1,stroke_fill='#01040c')
    sheet.save(key,quality=96,subsampling=0)
class Diamond(Renderer):
    def __init__(self,pilot=False):
        super().__init__((3840,1608),320)
        self.skyCS=self.compute('sunpass-4k',replace(code('sunpass.comp'),'// SOLAR','#define Z_STEPS %d\n'%self.steps+filter_limb(code('solar.glsl'))))
        assert self.wh==1.5 and self.dims==(3840,1608)
        self.pilot=pilot
        self.pyr=self.compute('pyramid.comp',code('pyramid.comp'))
        self.opt=self.compute('print',print_source())
        self.jet=self.compute('aircraft',jet_source())
        self.layers=[self.openSky]+[self.tex(tuple(int(math.ceil(d/(2**i))) for d in self.dims)) for i in range(1,9)]
        self.out=self.tex();self.opticalStats=self.tex()
        self.heatScale=1.
        self.caches={}
    def exposure(self,t):
        # The highlight ramps only after the actual geometric wing crossing.
        gain=1.91+1.04*ramp(36,86,t)+3.34*math.exp(-((t-123.)/9.1)**2)-1.74*ramp(135.,211.,t)
        return .876+.316*ramp(35.,148.,t),gain
    def pulse(self,t,meter):
        tic=time.perf_counter()
        N,parts=512,32
        edge=ramp(110.,193.,t)
        uniform(self.jet,fillTint=(1.23+.56*edge,1.19+.54*edge,1.13+.47*edge))
        tex,rep=self.render(t,N=N,parts=parts,depth=4,measure=False,shutter=occult.SHUTTER)
        for i in range(1,9):
            self.layers[i-1].use(2)
            self.layers[i].bind_to_image(0,read=False,write=True)
            uniform(self.pyr,lower=2);dispatch(self.ctx,self.pyr,self.layers[i].size)
        self.out.bind_to_image(0,read=False,write=True)
        self.opticalStats.bind_to_image(1,read=False,write=True)
        tex.use(0)
        for i,q in enumerate(self.layers[1:],1):q.use(i)
        a=rep['camera']
        ev,gain=self.exposure(t)
        uniform(self.opt,**{f's{i}':i for i in range(9)},phase=float(t),exposure=ev,grain=.65,
            flareGate=meter['visible_flux'],peak=gain,wrapGain=1.14,iris=a['iris'],fmm=a['fmm'],beadXY=(meter['bead_x'],meter['bead_y']),
            moonXY=a['moonXY'],sunRadius=a['radius'],frameScale=self.wh,yOrigin=0.)
        dispatch(self.ctx,self.opt,self.dims);self.ctx.finish()
        raw=texarray(self.out);assert np.isfinite(raw).all()
        pix=(raw[:,:,:3]*255.+.5).astype('uint8')
        marks=sample(t)
        marks.update(coverage=meter,dimensions=self.dims,sample_ratio=self.wh,depth=4,limb_aa=True,aircraft_samples=N,sky_strata=parts,steps=self.steps,seconds=round(time.perf_counter()-tic,3),peak=gain,exposure=ev,
                    luma=float(pix[::4,::4,1].mean()),aircraft_time=rep['jet_s'],sky_time=rep['sky_s'],mix_time=rep['mix_s'],gpu_scene_time=rep['render_s'])
        return Image.fromarray(pix),marks
def meta(path):
    if path.parent.name=='final4k':return HOME/'receipt4k'/path.with_suffix('.json').name
    return path.with_suffix('.json')
def save(pic,m,path,stamp):
    q=path.with_suffix('.writing')
    pic.save(q,format='PNG',compress_level=2)
    checksum=sha(q)
    q.replace(path)
    m.update(sha256=checksum,stamp=stamp)
    atomic(meta(path),m)
    return m
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--sample',action='store_true')
    p.add_argument('--keys',default='0,10,22,38,50,58,63,74,90,105,116,119,121,126,142,160,177,195,214,227,237')
    p.add_argument('--folder',default='')
    p.add_argument('--start',type=int,default=0);p.add_argument('--stop',type=int,default=238)
    a=p.parse_args()
    keys=list(map(int,a.keys.split(',')))
    dest=HOME/(a.folder or 'final4k')
    assert dest.resolve().parent==HOME
    dest.mkdir(exist_ok=True)
    if dest.name=='final4k':(HOME/'receipt4k').mkdir(exist_ok=True)
    seq=keys if a.sample else list(range(a.start,a.stop))
    assert all(0<=i<238 for i in seq)
    sources={p.name:sha(p) for p in [Path(__file__),HOME/'rail.py',HOME/'glint.glsl',HOME/'horizon.glsl',HOME/'limb.py',ROOT/'flight'/'path.comp',B2,tr.PLANE]+[SRC/f for f in
       ('aircraft.comp','solar.glsl','sunpass.comp','combine.comp','pyramid.comp','camera.py','trajectory.py','renderer.py','irradiance.py','occult.py','occult.comp','gpu.py')]}
    stamp=sha(json.dumps(sources,sort_keys=True)+'native-3840x1608')
    todo=[]
    for t in seq:
        path=dest/f'{t:04d}.png'
        if path.is_file() and meta(path).is_file():
            m=json.loads(meta(path).read_text('utf8'))
            assert m['stamp']==stamp and m['sha256']==sha(path),'Use a separate --folder if source changed'
        else:todo.append(t)
    if todo:
        begin=time.perf_counter()
        r=Diamond(False)
        tInit=time.perf_counter()
        rows=occult.scan(r,seq=todo,strata=32,save=False)
        tPrep=time.perf_counter()
        pending=[]
        with ThreadPoolExecutor(2) as jobs:
            for t,row in zip(todo,rows,strict=True):
                if (HOME.parent/'STOP').exists():raise SystemExit(37)
                pic,m=r.pulse(t,row)
                pending.append(jobs.submit(save,pic,m,dest/f'{t:04d}.png',stamp))
                if len(pending)>3:pending.pop(0).result()
                print(t,round(row['visible_flux'],5),round(m['luma'],1),m['seconds'],flush=True)
            for q in pending:q.result()
        r.release()
        finish=time.perf_counter()
        (HOME/'batch4k').mkdir(exist_ok=True)
        atomic(HOME/'batch4k'/f'{dest.name}_{todo[0]:04d}_{todo[-1]:04d}.json',dict(frames=todo,n=len(todo),wall_seconds=finish-begin,init_seconds=tInit-begin,occultation_seconds=tPrep-tInit,render_and_save_s=finish-tPrep,stamp=stamp))
        print('timing for this batch',finish-begin,flush=True)
        atomic(HOME/(dest.name+'-sources.json'),dict(hashes=sources,stamp=stamp,compiled=r.sources,gl=r.gl,gpu=r.gpu,parts=r.geo_report))
    if all((dest/f'{k:04d}.png').is_file() for k in keys):
        imagesheet(keys,dest,HOME/(dest.name+'.jpg'))
if __name__=='__main__':main()
