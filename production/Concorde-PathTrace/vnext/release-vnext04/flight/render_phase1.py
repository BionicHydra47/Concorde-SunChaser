"""Phase 1 / RTX 5080. No production mode, no player. Only 1280x536 frames."""
from flight04 import *
import argparse, shutil
PREVIEW=(1280,536)
FS=[638,657,666,670,671,672,675,689,710,711,724,740,752,756,757,758,765,770,771,774]
PS=[775,776,792,810,839,840,866,901,931,952,977,1002,1019,1020,1037,1056,1070,1084,1098,1106,1107]
def sky04():
    src=t.burnF.SKY
    src=hw.keyreplace(src,'void main(){','''
// Radiance BEFORE lens, tone curve, exhaust and grain; the line at the
// horizon is allowed to carry the last weak straw light into totality.
vec3 twilightReturn(vec3 c,float hor){
    float k=smoothstep(7.60,10.56,secs);
    float rim=exp(-abs(hor)*41.);
    float y=dot(c,vec3(.2126,.7152,.0722));
    vec3 gold=mix(c,vec3(y),.085);
    vec3 cool=vec3(.81,.952,1.215);
    return gold*mix(cool,vec3(1.025,1.005,.98),rim*.83)*
           mix(.342,.266,k)*(1.+.17*rim)+vec3(.0016,.0030,.0060);
}
void main(){''')
    src=hw.keyreplace(src,'color=vec4(skyC,1.);','color=vec4(twilightReturn(skyC,hor),1.);')
    return hw.keyreplace(src,'color=vec4(result,1.);','color=vec4(twilightReturn(result,hor),1.);')
def engine04():
    s=newtrace()
    return hw.keyreplace(s,'vec3(2.38,1.94,1.43),daylight)','vec3(1.32,1.21,1.01),daylight)')
def earth04():
    # One uniform world-space shader over all 333 frames. No per-frame patches.
    s=stock_cloud()
    s=hw.keyreplace(s,'vec3 col=mix(haze,lit,tau);','''
 vec3 col=mix(haze,lit,tau);
 // Penumbra attenuates lit ground and its airlight in linear radiance,
 // not display values. Keep the cool umbral material separate.
 float eclipseLit=ss(.01,.54,max(k,localK));
 float energy=dot(col,vec3(.2126,.7152,.0722));
 vec3 straw=mix(col,vec3(energy),.21)*vec3(.837,1.079,1.289);
 straw*=energy/max(1.e-7,dot(straw,vec3(.2126,.7152,.0722)));
 col=mix(col,straw*exp2(-1.36),eclipseLit);
''')
    s=hw.keyreplace(s,'L+=da*mix(farAir,litCloud,exp(-s*.0067));','''
   float pen=ss(.11,.9,lit);
   L+=da*mix(farAir,litCloud,exp(-s*.0067))*mix(vec3(1.),vec3(.427,.466,.524),pen);
''')
    s=hw.keyreplace(s,'vec3(1.77,1.54,1.21)*daylight0','vec3(.99,.945,.819)*daylight0')
    return bridge(s)
def develop04():
    # Same film and energy response as #13 at the shoulder. This is a
    # continuously calibrated emulsion, not an image dissolve or a LUT.
    src=hw.source(hw.HERE/'develop.glsl') if hasattr(hw,'source') else (hw.HERE/'develop.glsl').read_text('utf-8-sig')
    src=hw.keyreplace(src,'z*=exposure*(1.-.24*dot(q,q));','''
 float t=smoothstep(8.95,13.7,secs);
 z*=mix(exposure*(1.-.24*dot(q,q)),1.07*(1.-.89*dot(U-.5,U-.5)),t);
''')
    src=hw.keyreplace(src,'z=pow(z,vec3(1./2.30));','''
 float Y=dot(z,vec3(.2126,.7152,.0722));
 z=pow(mix(z,vec3(Y),.12*t),vec3(1./mix(2.30,2.28,t)));
''')
    return hw.keyreplace(src,'z=mix(vec3(y),z,.92);','''
 z=mix(vec3(y),z,.92+.08*t);
 z=mix(z,mix(vec3(.022,.029,.041),vec3(1.0,.985,.967),z),t);
''')
def bridge(source):
    # The camera looks back across the sunlit side of the ellipse during the
    # shoulder orbit. Increase slant extinction and admit #13's angular sky
    # as the optical endpoint. Never sample a stored RGB/video frame.
    roof_src=(V/'corona/roof-match/roof-master-v1/concorde-roof.comp').read_text('utf8')
    rim=roof_src[roof_src.index('const vec3 rimE='):roof_src.index('// #13 photographic corona')]
    nee=roof_src[roof_src.index('   vec3 mdir=sampleRim'):roof_src.index('   vec3 E=beta*here;')]
    nee=nee.replace('here+=rnl*rimE','here+=hazeIn*rnl*rimE')
    s=hw.keyreplace(source,'float sunFlux(float d){','''
 // Depth of observation within totality, in km. Attenuation is identical
 // at every terrain hit of this observer; no screen coordinates or shot keys.
 float eyeDepth(){return -distUmbra(worldPlane,ALT);}
 float screenEnergy(){return 1.-ss(.28,.612,eyeDepth());}
 float exposureAir(){return ss(.442,.932,eyeDepth());}
 float sunFlux(float d){''')
    s=hw.keyreplace(s,'return .012+.61*sunFlux(z)+.298*ss(-5.30,8.2,z)+.080*ss(-18.,15.,z);',
                    'return .012+screenEnergy()*(.61*sunFlux(z)+.298*ss(-5.30,8.2,z)+.080*ss(-18.,15.,z));')
    s=hw.keyreplace(s,'float localK=ss(.0,.97,sunFlux(distUmbra(p,h)));',
                    'float localK=screenEnergy()*ss(.0,.97,sunFlux(distUmbra(p,h)));')
    s=hw.keyreplace(s,'void main(){',rim+'''
 // Fresh HDR angular fields, evaluated on this same pupil and on a complete
 // sphere. Both are re-integrated from terrain and the cloud volume.
 uniform sampler2D roofAir,roofSphere;
 vec3 ambientField(vec3 d,float cone){
   vec2 uv=vec2(atan(d.y,d.x)/TAU,asin(clamp(d.z,-1.,1.))/PI)+.5;
   vec3 b=max(vec3(0.),textureLod(roofSphere,uv,clamp(log2(max(1.,cone*130.)),0.,5.)).rgb);
   b*=mix(vec3(.85,.98,1.20),vec3(.93,1.09,1.35),ss(-.18,.27,d.z));
   vec3 clear=mix(vec3(.010,.021,.044),vec3(.024,.049,.106),ss(-.06,.65,d.z));
   clear+=vec3(.24,.179,.122)*exp(-abs(d.z+.10)*10.);
   return mix(b,clear*vec3(1.00,1.21,1.62),ss(.23,.60,d.z));
 }
void main(){''')
    s=hw.keyreplace(s,'vec4 dirt=vec4(0.);','vec4 dirt=vec4(0.);float hazeIn=exposureAir();float prevPdf=0.;')
    s=hw.keyreplace(s,'   if(haveDEM) {','''
   if(hazeIn>0.){
     if(depth==0) {
       // Extinction/in-scattering on the terrain miss, before the path sum.
       // The incoming field is a numerical ray integral, not an archive.
       vec3 scatter=texelFetch(roofAir,px,0).rgb;
       val=mix(val,scatter,.988*hazeIn);
     } else {
       float pdf=rimPdf(d);
       vec3 fill=ambientField(d,cone)+rimRadiance(d,pdf)*prevPdf/max(1.e-20,prevPdf+pdf);
       val=mix(val,fill,hazeIn);
     }
   }
   if(haveDEM) {''')
    a=s.index('  vec3 edge=F(f0,nv);');b=s.index('  vec2 u=pair2(0u+base);',a)
    spec=s[a:b];s=s[:a]+s[b:]
    s=hw.keyreplace(s,'  L+=beta*here;',spec+'  if(hazeIn>0.){\n'+nee+'  }\n  L+=beta*here;')
    s=hw.keyreplace(s,'  if(depth>=2) {','  prevPdf=opaquePdf(pSpec,nv,clamp(dot(n,d),0.,1.),clamp(dot(n,normalize(d+v)),0.,1.),a2);\n  if(depth>=2) {')
    return s
class Atmosphere:
    """Generate HDR radiance, once per exposure as in the protected roof shot."""
    def __init__(self,dev,folder):
        self.dev=dev;ctx=dev.ctx
        self.q=[];self.fields=[]
        src=t.integrateDetail.SKY
        envsrc=t.env_shader(src)
        rec=oldread(V/'corona/roof-match/roof-master-v1/F1116.json')
        assert t.sha(src.encode())==rec['sky_sha256'] and t.sha(envsrc.encode())==rec['indirect_env_sha256']
        hw.freeze(folder/'roof-air.frag',src);hw.freeze(folder/'roof-sphere.frag',envsrc)
        # The exact same Sahel density, shadow field & Adrar DEM are already
        # bound on units 4,5,2. No separate/old terrain maps are loaded.
        lo,inv,slope,top=[dev.cs[x].value for x in ('airLo','invTex','slope','topH')]
        self.uniforms=dict(air=4,cloudShadow=5,earth=2,airLo=lo,invTex=inv,slope=slope,top=top)
        for i,(shader,dims) in enumerate([(src,PREVIEW),(envsrc,(2048,1024))]):
            p=ctx.program(vertex_shader=t.QUAD,fragment_shader=shader)
            q=ctx.vertex_array(p,[])
            tex=ctx.texture(dims,4,dtype='f2');tex.repeat_x=bool(i);tex.repeat_y=False;tex.use(6+i)
            fbo=ctx.framebuffer([tex]);self.q.append((p,q,tex,fbo,dims));self.fields.append(tex)
        hw.uniform(dev.cs,roofAir=6,roofSphere=7)
    def integrate(self,f):
        v=pose(f);depth=-base.column(v['worldPlane'],base.ALT,v['umbraCenter'])
        if depth<.435:return
        ctx=self.dev.ctx
        view={k:v[k] for k in ('cam','fw','right','up','scale')}
        view.update(sun=t.SUN,daylight=.011,secs=(f-1100.)/24.)
        for i,(p,q,tex,fbo,dims) in enumerate(self.q):
            fbo.use();hw.uniform(p,**self.uniforms,**view,dim=dims);q.render(vertices=3)
            if i:tex.build_mipmaps()
            tex.use(6+i)
        ctx.memory_barrier()
def stop():
    if any(p.exists() for p in (H/'STOP',H.parent/'STOP',V/'pursuit/STOP',H/'REQUEST_CANCEL',V/'pursuit/native-ready/GPU_WINDOW_BUSY')):raise SystemExit('STOP requested')
    assert shutil.disk_usage(H).free>3_000_000_000
def makefile(p,im,meta):
    assert p.resolve().is_relative_to(H)
    tmp=p.with_suffix('.part')
    im.save(tmp,'PNG',compress_level=2);tmp.replace(p)
    meta.update(sha256=sha(p),phase=1,production=False,driver=sha(Path(__file__)),camera_source=sha(H/'flight04.py'))
    write(p.with_suffix('.json'),meta)
def measure(im,cov,spp):
    rgb=np.asarray(im); planes=rgb[cov>.91*spp].astype('f')
    f=rgb[::3,::3].astype('f'); luma=f@np.array([.2126,.7152,.0722],'f')
    hot=(f[:,:,0]>125)&(f[:,:,0]-f[:,:,1]>28)&(f[:,:,0]-f[:,:,2]>55)
    return dict(frame_luma_mean=float(luma.mean()),frame_luma_p10_p50_p90=np.percentile(luma,[10,50,90]).tolist(),hull_rgb_p50=np.median(planes,axis=0).tolist() if planes.size else [],
      hull_rgb_mean=planes.mean(0).tolist() if planes.size else [],
      hull_p99_R_minus_B=float(np.percentile(planes[:,0]-planes[:,2],99)) if planes.size else None,
      warm_frame_percent=float(100*hot.mean()),warm_hull_percent=float(100*np.mean((planes[:,0]-planes[:,2])>20.)) if planes.size else None)
def fly(folder,frames,control=False):
    stop();v,cache,g=t.geometry(True);orig=t.base.make_mesh;t.base.make_mesh=lambda:v
    t.accelerator.cached=cache
    r=None;w,h=PREVIEW
    orig_init=t.flight_pt.Render.__init__
    def preview_only(self,*a,**kw):
        assert 'dims' not in kw and 'envw' in kw
        kw['envw']=2048
        return orig_init(self,*a,dims=PREVIEW,**kw)
    t.flight_pt.Render.__init__=preview_only
    try:
        r=t.Fast(src=newtrace() if control else engine04())
        hw.freeze(folder/'flyby.comp',r.shader)
        sky=t.burnF.SKY if control else sky04()
        hw.freeze(folder/'twilight.glsl',sky)
        arc=t.orbitE.SKY if control else hw.keyreplace(t.orbitE.SKY,'sky*=.87-.23*veil*density;','sky*=(.87-.23*veil*density)*mix(.684,1.134,drift);')
        hw.freeze(folder/'filament.glsl',arc)
        for f in frames:
            stop();s=look(f);k=s['local'];orb=s['orb']
            n=128 if 664<=f<=674 else 64 if (660<=f<=681 or f>=711) else 32
            path=folder/f'F{f:04}.png'
            fn=lambda z: (selected_pose(f,z-k) if control else flight_pose(f,z-k))
            im,meta=r.render(fn,k,n,6,s['shutter'],arc if orb else sky,s['grade'],orb)
            assert meta['dims']==PREVIEW and meta['nonfinite']==0 and meta['primary_hits']>0
            coverage=np.frombuffer(r.stat.read(),np.float32).reshape(h,w,4)[::-1,:,0]
            stats=measure(im,coverage,n)
            meta.update(frame=f,shot=s['shot'],local_frame=k,statistics=stats,source_audio_f671_unchanged=True)
            makefile(path,im,meta)
            if len(frames)<=32 or f%12==0 or f in [670,671,672,757,774]:
                print('F%04d'%f,'s',meta['wall_s'],'Y',round(stats['frame_luma_mean'],1),'hull median',stats['hull_rgb_p50'],'warm %',round(stats['warm_frame_percent'],3),flush=True)
    finally:
        if r is not None:r.ctx.release()
        t.flight_pt.Render.__init__=orig_init;t.base.make_mesh=orig
def pursue(folder,frames,control=False):
    stop();w,h=PREVIEW
    hw.program=stock_cloud if control else earth04
    hw.pose=base.pose if control else pose
    original_read=hw.read
    if not control: hw.read=lambda p:develop04() if p.name=='develop.glsl' else original_read(p)
    with hw.Device(w,h,folder,time.monotonic()+720.) as dev:
        scatter=None if control else Atmosphere(dev,folder)
        for f in frames:
            stop();n=32
            if scatter:scatter.integrate(f)
            im,meta=dev.frame(f,n,6,False)
            cov=np.frombuffer(dev.proof.read(),np.float32).reshape(h,w,4)[::-1,:,0]
            stats=measure(im,cov,n)
            meta.update(shot='pursuit',statistics=stats,desert_stops_in_full_penumbra=0. if control else -1.36)
            makefile(folder/f'F{f:04}.png',im,meta)
            if len(frames)<=32 or f%12==0 or f in [775,839,840,1019,1020,1107]:
                print('F%04d'%f,'s',meta['wall_s'],'Y',round(stats['frame_luma_mean'],1),'hull median',stats['hull_rgb_p50'],'warm %',round(stats['warm_hull_percent'],3),flush=True)
    hw.read=original_read
def board(folder,frames):
    w,h=448,188
    cols=3;step=h+23
    dst=Image.new('RGB',(cols*w,step*math.ceil(len(frames)/cols)),(12,15,23))
    draw=ImageDraw.Draw(dst)
    for i,f in enumerate(frames):
        p=folder/f'F{f:04}.png'; x=w*(i%cols); y=step*(i//cols)
        if not p.exists():p=OLD/'frames'/p.name
        im=Image.open(p)
        dst.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        draw.text((x+5,y+h+4),f'F{f:04d}     00:00:{f//24:02d}:{f%24:02d}',fill=(208,222,230))
    dst.save(folder/'keyframes.jpg',quality=94,subsampling=0)
def run():
    p=argparse.ArgumentParser()
    p.add_argument('name',choices=['pilot1','pilot2','pilot3','pilot4','pilot5','pilot6','control','frames'])
    p.add_argument('--frames',type=str,default=None)
    a=p.parse_args()
    assert oldread(AUDIT/'summary.json')['driver_sha256']==sha(H/'flight04.py')
    dst=H/a.name
    frames=hw.select(a.frames) if a.frames else FS+PS
    assert 638<=min(frames)<=max(frames)<=1107
    dst.mkdir(exist_ok=True)
    control=a.name=='control'
    hw.freeze(dst/'plan.json',json.dumps(dict(phase=1,driver=sha(Path(__file__)),camera=sha(H/'flight04.py'),size=PREVIEW,control=control),indent=1))
    todo=[]
    for f in frames:
        fn=dst/f'F{f:04}.png'
        if fn.exists() and fn.with_suffix('.json').exists():
            assert sha(fn)==oldread(fn.with_suffix('.json'))['sha256']
        else:todo.append(f)
    print('Requested',len(frames),'remaining',len(todo),'pid',os.getpid(),flush=True)
    flyset=[f for f in todo if f<775];chase=[f for f in todo if f>=775]
    if flyset:fly(dst,flyset,control)
    if chase:pursue(dst,chase,control)
    if len(frames)<=48:board(dst,frames+([1108] if 1107 in frames else []))
    print('All requested low-sample pairs checked; contexts closed',flush=True)
if __name__=='__main__':run()
