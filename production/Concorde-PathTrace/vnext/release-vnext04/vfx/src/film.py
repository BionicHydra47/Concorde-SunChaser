"""Camera03 physical reconstruction: Phase 1 only. No production renderer or movie overwrite.
All regular images are 1280x536 (or 960x402). The --wide plate is a square,
ungrained F1440 using the identical exposure and the identical 36 mm horizontal FOV.
Native pixel space in metadata is the 2560x1072 delivery measurement convention.
"""
from occult import *
import time,datetime
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
EXPOSURE=1.17
def store_frame(dest,pix,rep):
    temp=dest.with_suffix('.partial.png')
    Image.fromarray(pix).save(temp,compress_level=2)
    with Image.open(temp) as p:
        assert p.mode=='RGB' and p.size==(pix.shape[1],pix.shape[0]) and p.tobytes()==pix.tobytes()
    temp.replace(dest)
    rep.update(png_sha256=sha(dest),raw_sha256=sha(pix),filesize=dest.stat().st_size)
    temp=dest.with_suffix('.partial.json')
    temp.write_text(json.dumps(rep,indent=2,allow_nan=False),encoding='utf8')
    temp.replace(dest.with_suffix('.json'))
class Film(Renderer):
    def __init__(self,width=1280,steps=16,wide=False):
        assert width in (960,1280)
        super().__init__((width,width if wide else round(width*H/W)),steps)
        self.wide=wide;self.offset_y=(H-W)/2 if wide else 0.
        self.pyr=self.compute('pyramid.comp',code('pyramid.comp'))
        self.opt=self.compute('optics.comp',code('optics.comp'))
        self.layers=[self.openSky]+[self.tex(tuple(int(ceil(d/(2**i))) for d in self.dims)) for i in range(1,9)]
        self.out=self.tex();self.opticalStats=self.tex()
        self.rays=[{k:float(v) for k,v in row.items()} for row in csv.DictReader((phase1/'bead-rays.csv').open('r',encoding='utf8'))]
        assert len(self.rays)==222
        self.focus_data=json.loads((phase1/'audit.json').read_text('utf8'))
        self.sources.update({s:sha(here/s) for s in ('camera.py','trajectory.py','gpu.py','renderer.py','film.py','occult.py','occult.comp','solar.glsl','irradiance.py')})
        self.heatScale=1.
    def optics(self,tex,rep,grain=.65,flare=1.,wrap=1.,capture_passes=False):
        ctx=self.ctx
        a=rep['camera'];k=int(a['phase']);b=self.rays[k]
        for i in range(1,9):
            self.layers[i-1].use(2)
            self.layers[i].bind_to_image(0,read=False,write=True)
            uniform(self.pyr,lower=2)
            dispatch(ctx,self.pyr,self.layers[i].size)
        self.out.bind_to_image(0,read=False,write=True)
        self.opticalStats.bind_to_image(1,read=False,write=True)
        uniforms={f's{i}':i for i in range(9)}
        tex.use(0)
        for i,q in enumerate(self.layers[1:],1):q.use(i)
        assert np.linalg.norm(bead_xy(k)-[b['bead_x'],b['bead_y']])<1.e-5
        # Exposure is locked over every take. The only varying gate is the directly measured flux.
        uniform(self.opt,**uniforms,phase=float(k),exposure=EXPOSURE,grain=grain,flareGate=flare*b['visible_flux'],
                peak=.87,wrapGain=wrap,iris=a['iris'],fmm=a['fmm'],beadXY=(b['bead_x'],b['bead_y']),
                moonXY=a['moonXY'],sunRadius=a['radius'],frameScale=self.wh,yOrigin=self.offset_y)
        dispatch(ctx,self.opt,self.dims)
        ctx.finish()
        signal=texarray(self.opticalStats)
        raw=texarray(self.out)
        assert np.isfinite(signal).all() and np.isfinite(raw).all()
        rep.update(exposure_EV=math.log2(EXPOSURE),exposure_locked=True,bead=b,flare_gate=b['visible_flux']*flare,
            lamp_gain=.87,heat_haze_strength=self.heatScale,print_grain=grain,wide_y_origin_2560=self.offset_y,
            angle_basis='2560x1072 sensor space, origin upper left; y=0 maps to y=372 for 1280 wide.',
            lens_pass_max=signal.reshape(-1,4).max(axis=0).tolist(),
            lens_pass_sum=signal.reshape(-1,4).sum(axis=0,dtype=np.float64).tolist(),
            lens_pass_columns=['exposed_corona_wrap','streak','bead_response','scene'],wrap_gain=wrap,
            infinity_coc_diameter_preview_px=a['cocInfinityDiameterPx']*self.wh,
            lens='Stratified aperture rays and focal plane in metres. Physical distant CoC before composition. No gather.',
            sources=self.sources,phase1=True,nonfinite=0)
        pix=(np.clip(raw[:,:,:3],0.,1.)*255.+.5).astype('u1')
        cov=texarray(self.visibility)[:,:,0]
        y,x=np.where(cov>0.)
        rep['sampled_bbox']=[float(z/self.wh) for z in (x.min(),y.min(),x.max()+1,y.max()+1)] if len(x) else None
        rep['plane_bbox']=self.focus_data['final_screen_px'] if k==221 else rep['sampled_bbox']
        dense=cov>.995
        if dense.any():
            rep['dense_rgb_p10_50_90']=np.percentile(pix[dense],[10,50,90],axis=0).round(2).tolist()
        if capture_passes:self.passes=(cov,signal)
        return pix,rep
    def frame(self,f,N=16,parts=4,depth=3,grain=.65,flare=1.,wrap=1.,shutter=SHUTTER,capture_passes=False):
        t0=tic();k=f-1440
        assert 0<=k<=221 and (not self.wide or k==0)
        tex,rep=self.render(k,N=N,parts=parts,depth=depth,variant='no-plane' if self.wide else 'main',measure=True,shutter=shutter)
        pix,rep=self.optics(tex,rep,grain=0. if self.wide else grain,flare=flare,wrap=wrap,capture_passes=capture_passes)
        rep['wall_s']=tic()-t0
        return pix,rep
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--frames',default='1440,1441,1661');p.add_argument('--wide',action='store_true')
    p.add_argument('--width',type=int,choices=(1280,960),default=1280)
    p.add_argument('--spp',type=int,default=16,choices=(4,8,12,16,24,32));p.add_argument('--parts',type=int,default=4)
    p.add_argument('--steps',type=int,default=16,choices=(8,12,16,24));p.add_argument('--tag',default='frames')
    p.add_argument('--resume',action='store_true')
    args=p.parse_args();assert args.tag.isidentifier()
    seq=[1440] if args.wide else list(range(1440,1662)) if args.frames=='all' else list(map(int,args.frames.split(',')))
    assert all(1440<=f<=1661 for f in seq)
    dest=phase1/('reference' if args.wide else args.tag);dest.mkdir(exist_ok=True)
    r=Film(args.width,args.steps,args.wide)
    (dest/'geometry.json').write_text(json.dumps(r.geo_report,indent=2),encoding='utf8')
    start=tic();count=0
    with ThreadPoolExecutor(1) as pool:
        task=None
        for f in seq:
            out=dest/('F1440-clean-wide.png' if args.wide else f'F{f}.png')
            if args.resume and out.exists() and out.with_suffix('.json').exists():
                state=json.loads(out.with_suffix('.json').read_text('utf8'))
                assert state['sources']==r.sources and sha(out)==state['png_sha256'] and state['aircraft_spp']==args.spp and state['solar_shutter_strata']==args.parts and state['solar_integral_samples']==args.steps
                continue
            pix,rep=r.frame(f,args.spp,args.parts)
            assert f>1441 or rep['primary_hits']==0
            if task is not None:task.result()
            task=pool.submit(store_frame,out,pix,rep)
            count+=1
            print(f'F{f}',round(rep['wall_s'],3),'s; rays',rep['primary_hits'],'jet',round(rep['jet_s'],3),
                  'sky',round(rep['sky_s'],3),'rgb',rep.get('dense_rgb_p10_50_90',[0,None])[1],
                  'wrap',round(rep['lens_pass_max'][0],4),'flux',round(rep['flare_gate'],4),flush=True)
        if task is not None:task.result()
    r.release()
    print('COMPLETE',count,'frames in',round(tic()-start,2),'seconds; no audio, no final master.',flush=True)
if __name__=='__main__':main()
