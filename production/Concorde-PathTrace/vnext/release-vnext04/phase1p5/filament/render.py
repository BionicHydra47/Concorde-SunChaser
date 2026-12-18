"""VNext04 P1.5, dedicated RTX 5080 optical render. No full-resolution mode.
CLI: python -B render.py pilot F0745 F0757 F0763 F0769
     python -B render.py frames
Only phase1p5/filament is writable. Approved camera poses are never recomputed
by this script: it calls the locked flight unit and compares each pose to JSON.
"""
import sys,os
from pathlib import Path
sys.dont_write_bytecode=True
D=Path(__file__).resolve().parent
R=D.parents[1]
assert D==(Path(__file__).resolve().parents[5] / 'Concorde-PathTrace/vnext/release-vnext04/phase1p5/filament')
sys.path.insert(0,str(R/'flight'))
from flight04 import *
import render_phase1 as rp
dim=(1280,536)
w,h=dim
def get(name):
    return (D/name).read_text(encoding='utf-8-sig')
def put(file,value):
    file=Path(file).resolve()
    assert file.is_relative_to(D)
    tmp=file.with_suffix(file.suffix+'.part')
    tmp.write_text(value if isinstance(value,str) else json.dumps(value,indent=1,ensure_ascii=False,allow_nan=False),encoding='utf8')
    tmp.replace(file)
def engine():
    src=rp.engine04()
    def sub(old,new):
        nonlocal src
        assert src.count(old)==1,old
        src=src.replace(old,new)
    sub('layout(rgba32f,binding=0) uniform image2D accum;','layout(rgba32f,binding=0) uniform image2D accum;\nlayout(r32f,binding=2) uniform image2D specAudit;')
    sub('vec4 audit=vec4(0.);','vec4 audit=vec4(0.);float glintEnergy=0.;')
    sub('vec3(.53,.49,.46)*(.78+.40*illumination)','vec3(.118,.150,.182)*(.71+.39*illumination)')
    sub('key=vec3(1.65,1.35,.94)*step(1.079,length(m));','key=vec3(3.25,3.17,3.09)*step(1.079,length(m))*(.41+.59*sqrt(1.-rSun.y));')
    sub('L+=beta*here;',get('grazing.glsl')+'\n  L+=beta*here;')
    sub('vec4 add=vec4(L,z)/float(spp);','imageStore(specAudit,px,(j==0?vec4(0.):imageLoad(specAudit,px))+vec4(glintEnergy/float(spp)));\n vec4 add=vec4(L,z)/float(spp);')
    return src
def init():
    v,cache,g=t.geometry(True)
    t.base.make_mesh=lambda:v
    t.accelerator.cached=cache
    orig_init=t.flight_pt.Render.__init__
    def only_preview(self,*a,**kw):
        assert 'dims' not in kw and 'envw' in kw
        kw['envw']=2048
        return orig_init(self,*a,dims=dim,**kw)
    t.flight_pt.Render.__init__=only_preview
    renderer=t.Fast(src=engine())
    t.flight_pt.Render.__init__=orig_init
    return renderer
def digest(src):return hashlib.sha256(src.encode()).hexdigest()
class Lens:
    def __init__(self,r):
        self.r=r
        self.passes=[]
        self.glow=get('pyramid.glsl')
        self.grade=get('develop.glsl')
        def channel(size):
            tex=r.ctx.texture(size,1,dtype='f4')
            tex.repeat_x=tex.repeat_y=False
            return tex
        self.spec=channel(dim)
        self.spec.bind_to_image(2,read=True,write=True)
        self.light=channel(dim)
        self.cov=channel(dim)
        self.buffers=[]
        for i in range(7):
            size=(round(w/(2**i)),round(h/(2**i)))
            a,b=channel(size),channel(size)
            self.buffers.append((a,b,r.ctx.framebuffer([a]),r.ctx.framebuffer([b])))
    def render(self,n,k,at):
        r=self.r;ctx=r.ctx
        B=np.frombuffer(r.bkg.read(),np.float16).reshape(h,w,4).astype('f')
        direct=B[:,:,3]
        spec=np.frombuffer(self.spec.read(),np.float32).reshape(h,w)
        hits=np.ascontiguousarray(np.frombuffer(r.stat.read(),np.float32).reshape(h,w,4)[:,:,0])
        coverage=hits/float(n)
        assert np.isfinite(spec).all() and coverage.min()>=0 and coverage.max()<=1 and direct.min()>=0
        visible=direct*(1.-coverage)
        # Measure unobstructed and geometrically visible radiant flux. The
        # cylindrical streak comes from the brightest tangent strip, not a
        # manually placed light, and uses the same path-traced visibility.
        sun=at['sun'];scale=at['scale'];fw=at['fw']
        center=np.array([w*.5,h*.5])+np.array([sun@at['right'],sun@at['up']])*w/(2.*scale*(sun@fw))
        rad=.004582*w/(2.*scale)
        sep=.458-.30*ss(0.,1.,at['beat'])
        axis=np.array([.932,-.37]);axis/=norm(axis)
        hot=center+axis*(1.+1.079-sep)*.5*rad
        y=np.arange(h)[:,None]+.5
        x=np.arange(w)[None,:]+.5
        slit=np.exp(-.5*np.square((y-hot[1])/(rad*.047)))
        cone=np.exp(-.5*np.square((y-hot[1])/(rad*.20)))
        total=direct.sum(dtype='d')
        left=visible.sum(dtype='d')
        whole=left/total
        glare=(visible*cone).sum()/(direct*cone).sum()
        line=(visible*slit).sum()/(direct*slit).sum()
        self.light.write(visible.tobytes());self.cov.write(hits.tobytes())
        entry=self.light
        for i,(a,b,xa,xb) in enumerate(self.buffers):
            for tex,target,step1 in ((entry,xa,(1./a.width,0.)),(a,xb,(0.,1./a.height))):
                tex.use(7);target.use()
                r.program(self.glow,line=7,step1=step1).render(vertices=3)
                ctx.memory_barrier()
            b.use(8+i)
            entry=b
        self.cov.use(15);self.spec.use(2);r.hdr.use(3)
        r.fmt.use()
        r.program(self.grade,dim=dim,total=3,specTex=2,covTex=15,invN=1./n,beam=hot,tick=k,diagnostic=0,visibleFlux=glare,visibleSlit=line,**{'b'+str(i):8+i for i in range(7)}).render(vertices=3)
        ctx.finish()
        im=Image.frombytes('RGB',dim,r.fmt.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        rgb=np.asarray(im)[::-1,:,:].astype('f');Y=rgb@np.array([.2126,.7152,.0722],'f')
        mask=coverage>.94
        row=max(1,min(h-2,int(hot[1])))
        band=Y[:,int(hot[0])+200:int(hot[0])+390].mean(axis=1)
        delta=float(band[row-1:row+2].mean()-.5*(band[row-11:row-8].mean()+band[row+9:row+12].mean()))
        ghost=((x-center[0])**2+(y-center[1])**2<(.34*rad)**2)&(coverage<.05)
        def scalar(z):return np.round(np.asarray(z,float),7).tolist()
        # Whole lunar interior beyond one edge sample must be completely
        # free of direct solar radiance. Outermost scatter after PSF is allowed.
        lunar_c=center-axis*sep*rad
        umbra=((x-lunar_c[0])**2+(y-lunar_c[1])**2 < (rad*1.079-2.)**2)
        assert not np.any(direct[umbra]>0.), 'Direct light in the lunar foreground'
        def response(flag):
            r.program(self.grade,diagnostic=flag).render(vertices=3)
            ctx.finish()
            full=np.frombuffer(r.fmt.read(components=3,alignment=1),np.uint8).reshape(h,w,3)
            return Y-full.astype('f')@np.array([.2126,.7152,.0722],'f')
        wrap_y=response(1)
        line_y=response(2)
        crossing=(coverage>.90)&(wrap_y>=4)
        peak_wrap=float(wrap_y[coverage>.90].max()) if mask.any() else 0.
        # Backlit black-to-white boundary thickness. Record number of hull samples
        # brightened by wrap alone, separately from broad camera veiling.
        wrap_samples=int(crossing.sum())
        check=float(line_y[row-1:row+2,int(hot[0])+200:int(hot[0])+390].mean())
        stat=dict(occulted_photosphere_max=float(direct[umbra].max()),wrap_pixels=wrap_samples,wrap_peak_y=round(peak_wrap,3),line_alone_8bit=round(check,3),unblocked_source=float(total),visible_source=float(left),flux_all=scalar(whole),flux_veil=scalar(glare),flux_streak=scalar(line),
                  beam_x=scalar(hot[0]),beam_y=scalar(h-hot[1]),streak_contrast_8bit=round(delta,3),spec_peak=scalar(spec.max()),
                  spec_pixels_above_0p02=int((spec>.02).sum()),spec_sum=scalar(spec.sum()),sky_center_RGB=scalar(np.mean(rgb[ghost],axis=0)) if ghost.any() else None,
                  sky_center_linear_max=float(B[ghost,0].max()) if ghost.any() else None,
                  hull_median_RGB=scalar(np.median(rgb[mask],axis=0)) if mask.any() else None,frame_mean_y=scalar(Y.mean()))
        if k in (34,46,52,54,58):
            proof=np.clip(np.stack((wrap_y*3.,line_y*4.,spec*360),axis=-1),0,255).astype("uint8")[::-1]
            Image.fromarray(proof).save(folder/("response_%04d.png"%(711+k)))
            diag=np.clip(np.stack((direct*.08,coverage,spec*2),axis=-1)*255,0,255).astype('uint8')[::-1]
            Image.fromarray(diag).save(folder/('occlusion_%04d.png'%(711+k)))
        return im,stat
def run(frames,folder):
    folder.mkdir(exist_ok=True)
    assert not (D/'READY.json').exists(), 'Already submitted. Coordinate a new take before writing.'
    r=init()
    try:
        put(folder/'flyby.comp',r.shader)
        arc=get('filament.glsl')
        lens=Lens(r)
        for f in frames:
            s=look(f);k=s['local']
            n=64
            fn=lambda z:flight_pose(f,z-k)
            # The display stage is performed after the sky and BVH integration.
            # A no-op fragment stage keeps the upstream API immutable.
            _,meta=r.render(fn,k,n,6,s['shutter'],arc,'#version 430\nout vec4 color;void main(){color=vec4(0.);}',True)
            ref=oldread(OUT/f'F{f:04}.json')
            for key in ('camera','primary_hits','geometry_sha256','shutter_frames','spp'):
                assert meta[key]==ref[key],(key,meta[key],ref[key])
            im,stat=lens.render(n,k,fn(k))
            path=folder/f'F{f:04}.png'
            im.save(path,compress_level=2)
            meta.update(frame=f,shot=s['shot'],phase='1.5',local_frame=k,
                        grade_sha256=digest(lens.grade),pyramid_sha256=digest(lens.glow),
                        optical=stat,sha256=sha(path),P1_camera_and_first_hits_match=True,
                        method='RTX 5080 GL BVH paths, Schlick micro-bevel visibility, clipped HDR partial Sun, measured angular irradiance, seven-level PSF')
            put(path.with_suffix('.json'),meta)
            print('F%04d'%f,meta['wall_s'],stat['flux_all'],stat['flux_veil'],stat['flux_streak'],stat['streak_contrast_8bit'],stat['spec_pixels_above_0p02'],stat['hull_median_RGB'],flush=True)
    finally:
        r.ctx.release()
if __name__=='__main__':
    name=sys.argv[1]
    assert name.isalnum()
    folder=D/name
    frames=[int(f.lstrip('F')) for f in sys.argv[2:]] or list(range(711,775))
    assert all(711<=f<=774 for f in frames)
    run(frames,folder)
