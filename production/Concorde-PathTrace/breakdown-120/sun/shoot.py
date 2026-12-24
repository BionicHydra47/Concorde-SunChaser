"""Native high-resolution Camera03 study, generated only from GLSL, mesh and rig inputs.
Launch through ../gpu.py. Integer shot frame 177 corresponds to camera #1575.
"""
import sys, json, math, argparse, time, os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode=True
from clean import home,src,B2,sha,code,camera,bead_xy,np,uniform,dispatch,texarray
from shaders import rep,solar_shader,print_shader,combined_shader
from renderer import Renderer,tr,tracerCore
import occult
from PIL import Image,ImageDraw
CAM=tr.framing
DEFAULT='0,1,7,13,19,23,28,34,40,46,53,59,65,72,79,89,95,101,110,118,127,133,139,144,154,165,169,172,177,190,208,223,237,246,255,263'
def smooth(x):
    x=max(0.,min(1.,x));return x*x*(3.-2.*x)
def ease(a,b,x):return smooth((x-a)/(b-a))
def phase(t):
    if t>=104:return t-42
    return t-42.*ease(10,104,t)
def focus(k,t):
    cx,cy,r,roll=CAM(k)
    # Match the outgoing film image speed. Pan the live physical camera by
    # tracking the chosen local prominence rather than scaling an image.
    vis=tr.soft(1.4,28.,t)
    arc=vis*(1.-tr.soft(34.,106.,t))
    zoom=math.exp(math.log(8.65)*arc)
    forward=vis*(1.-ease(30.,101.,t))
    roll-=forward*(.27+.035*math.sin(.058*t))
    angle=math.atan2(tr.BEAD[1],tr.BEAD[0])-roll
    y=468.+137.*ease(12.,86.,t)
    x=944.+395.*ease(16.,87.,t)
    dx,dy=math.cos(angle),math.sin(angle)
    tx=cx+r*dx;ty=cy+r*dy
    return tx+(x-tx)*forward-r*zoom*dx,ty+(y-ty)*forward-r*zoom*dy,r*zoom,roll
def pose(t):
    k=phase(t)
    dk=phase(t+.5)-phase(t-.5)
    tr.framing=lambda p:focus(p,t+(p-k)/dk)
    return k
def aircraft():
    c=rep(code('aircraft.comp'),'// TRACE_LIBRARY',tracerCore())
    c=rep(c,'void main(){',(home.parent/'diamond/horizon.glsl').read_text('utf8')+'\nvoid main(){')
    c=rep(c,'vec3 ambient=beta*vault(d);','vec3 ambient=beta*vault(d)*fillTint;')
    c=rep(c,'L+=cv*cosineVault(n);','L+=cv*cosineVault(n)*fillTint;')
    c=rep(c,'L-=cv*vault(d)/(1.-pSpec);','L-=cv*vault(d)*fillTint/(1.-pSpec);')
    c=rep(c,'if(withoutLight==1)key=vec3(0.);','if(depth==0) key+=.72*horizonBelt(n,ng,v,from,diffuse,f0,nv,rough);')
    return c
def stamp():
    files=[Path(__file__),home/'clean.py',home/'shaders.py',home/'marks.glsl',home.parent/'diamond/limb.py',
           home.parent/'diamond/horizon.glsl',tr.PLANE,home.parents[1]/'flight/path.comp',B2]+[src/name for name in
           ['aircraft.comp','solar.glsl','sunpass.comp','combine.comp','pyramid.comp','camera.py','trajectory.py',
            'renderer.py','irradiance.py','occult.py','occult.comp','gpu.py']]
    hashes={x.name:sha(x) for x in files}
    return hashes,sha(json.dumps(hashes,sort_keys=True))
class Scene(Renderer):
    def __init__(self,pilot):
        self.pilot=pilot
        super().__init__((1280,536) if pilot else (3840,1608),80 if pilot else 384)
        self.skyCS=self.compute('sky-layers',solar_shader(self.steps))
        self.jet=self.compute('limb-jet',aircraft())
        self.mixCS=self.compute('airframe-matte',combined_shader())
        self.opt=self.compute('print',print_shader())
        self.pyr=self.compute('pyramid.comp',code('pyramid.comp'))
        self.layers=[self.openSky]+[self.tex(tuple(int(math.ceil(d/(2**i))) for d in self.dims)) for i in range(1,9)]
        self.out=self.tex(); self.opticalStats=self.tex()
    def shot(self,t):
        begin=time.perf_counter()
        k=pose(t)
        a=camera(k)
        front=ease(1.,26.,t)
        layerTime=120.*(1.-front)+max(0.,(t-22.)*1.26)*front
        markTime=max(-7.,(t-9.)*1.14)
        solarFlux=1.-ease(2.,14.,t)+ease(79.,95.,t)+2.12*math.exp(-((t-90.)/4.8)**2)
        self.heatScale=ease(108.,125.,t)
        uniform(self.skyCS,shotTime=layerTime)
        uniform(self.mixCS,shotTime=float(t),frameScale=self.wh)
        uniform(self.jet,fillTint=(1.485,1.426,1.364))
        if self.pilot: N,parts=24,4
        else:
            parts=32 if (t<30 or t>=100) else 24
            N=parts if t<100 else 512
        self.ctx.finish()
        shutter=.29-.11*ease(0.,12.,t)+.11*ease(49.,91.,t)
        tex,rep0=self.render(k,N=N,parts=parts,depth=4,measure=False,shutter=shutter,variant='no-plane' if t<100 else 'main')
        # Actual occultation over a finite emitting surface on a 97x97 grid, from current rig geometry.
        if t>=100:
            b=occult.scan(self,seq=[k],strata=4 if self.pilot else 32,save=False)[0]
            # occult.scan uses shader storage buffers only for reads.
        else:
            bx,by=bead_xy(k)
            b={'bead_x':float(bx),'bead_y':float(by),'visible_flux':1.}
        for i in range(1,9):
            self.layers[i-1].use(2);self.layers[i].bind_to_image(0,read=False,write=True)
            uniform(self.pyr,lower=2);dispatch(self.ctx,self.pyr,self.layers[i].size)
        tex.use(0)
        for i,q in enumerate(self.layers[1:],1):q.use(i)
        self.out.bind_to_image(0,read=False,write=True);self.opticalStats.bind_to_image(1,read=False,write=True)
        grain=.43*ease(1.,27.,t)
        uniform(self.opt,filmTick=float(t),shotTime=markTime,**{f's{i}':i for i in range(9)},phase=float(k),exposure=1.17,grain=grain,
            flareGate=solarFlux*b['visible_flux'],peak=.87,wrapGain=ease(107.,120.,t),iris=a['iris'],fmm=a['fmm'],
            beadXY=(b['bead_x'],b['bead_y']),moonXY=a['moonXY'],sunRadius=a['radius'],frameScale=self.wh,yOrigin=0.)
        dispatch(self.ctx,self.opt,self.dims);self.ctx.finish()
        x=texarray(self.out)
        assert np.isfinite(x).all() and x.min()>=0. and x.max()<=1.
        pix=(x[:,:,:3]*255.+.5).astype('u1')
        m=dict(index=t,phase=k,frame=1440+k,moonXY_2560=a['moonXY'].tolist(),radius_2560=float(a['radius']),focal_mm=float(a['fmm']),
               camera_roll=float(a['roll']),iris=a['iris'],shutter=shutter,solar_layers=layerTime,sky_steps=self.steps,
               temporal_strata=parts,aircraft_spp=N if t>=100 else 0,depth=4,bead=b,exposure=1.17,grain=grain,
               dimensions=self.dims,dark_mean=float(pix[::4,::4,1].mean()),sky_seconds=rep0['sky_s'],jet_seconds=rep0['jet_s'],
               seconds=round(time.perf_counter()-begin,3))
        return Image.fromarray(pix),m
def atomic(p,data):
    q=p.with_suffix('.stage')
    q.write_text(json.dumps(data,indent=2,allow_nan=False),encoding='utf8')
    q.replace(p)
def receipt(p):
    return home/'receipts'/p.with_suffix('.json').name if p.parent.name=='final4k' else p.with_suffix('.json')
def save(p,im,meta,signature):
    stage=p.with_suffix('.stage')
    im.save(stage,format='PNG',compress_level=2)
    meta.update(png_sha256=sha(stage),stamp=signature)
    stage.replace(p);atomic(receipt(p),meta)
def sheet(folder,ids,cols=4,ww=480):
    hh=round(ww*1072/2560);row=hh+19
    p=Image.new('RGB',(ww*cols,row*math.ceil(len(ids)/cols)),(9,15,24));d=ImageDraw.Draw(p)
    for j,t in enumerate(ids):
        fn=folder/f'{t:04d}.png'
        if not fn.is_file():continue
        x=j%cols*ww;y=j//cols*row
        with Image.open(fn) as im:
            p.paste(im.resize((ww,hh),Image.Resampling.LANCZOS),(x,y))
        d.text((x+8,y+hh+2),f'{t:03d}',fill=(253,188,122))
    p.save(home/(folder.name+'-sheet.jpg'),quality=94,subsampling=0)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--pilot',action='store_true')
    ap.add_argument('--keys',default='')
    ap.add_argument('--folder',default='')
    ap.add_argument('--start',type=int,default=0)
    ap.add_argument('--stop',type=int,default=264)
    arg=ap.parse_args()
    folder=home/(arg.folder or ('pilot' if arg.pilot else 'final4k'))
    assert folder.parent==home and not (arg.pilot and folder.name=='final4k')
    folder.mkdir(exist_ok=True);(home/'receipts').mkdir(exist_ok=True)
    ids=list(map(int,(arg.keys or DEFAULT).split(','))) if arg.pilot or arg.keys else list(range(arg.start,arg.stop))
    hashes,signature=stamp()
    todo=[]
    for t in ids:
        assert 0<=t<264
        f=folder/f'{t:04d}.png'
        if f.exists() and receipt(f).exists():
            m=json.loads(receipt(f).read_text('utf8'))
            assert m['stamp']==signature and m['png_sha256']==sha(f) and m['index']==t
        else:todo.append(t)
    if todo:
        r=Scene(arg.pilot)
        atomic(home/(folder.name+'-sources.json'),dict(hashes=hashes,compiled=r.sources,stamp=signature,gpu=r.gpu,gl=r.gl,geo=r.geo_report))
        with ThreadPoolExecutor(max_workers=2) as jobs:
            queue=[]
            for t in todo:
                if (home.parent/'STOP').exists():raise SystemExit(37)
                im,m=r.shot(t)
                queue.append(jobs.submit(save,folder/f'{t:04d}.png',im,m,signature))
                if len(queue)>2:queue.pop(0).result()
                print('frame',t,'duration',m['seconds'],'mean',round(m['dark_mean'],3),'bead',round(m['bead']['visible_flux'],3),flush=True)
            for task in queue:task.result()
        r.release()
    if arg.pilot or arg.keys:sheet(folder,ids)
if __name__=='__main__':main()

