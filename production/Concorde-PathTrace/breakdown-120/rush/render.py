"""Three native 4K shots from the project's procedural environments and Concorde geometry."""
from pathlib import Path
import sys,os,time,hashlib,json,argparse,types,inspect,textwrap,gc
import numpy as np
from PIL import Image
B=Path(__file__).resolve().parent
R=B.parents[1]
V=R/'vnext/release-vnext04'
F=V/'phase1p5/filament'
I=R/'vnext/finish/ignition'
GEOM='d091e6537d2067a3d3be87c6562d177f4bb426f57d931c38b820afd3bc47f98c'
SIZES={'bank':(527,581),'flyby':(638,704),'crescent':(715,774)}
DIM=(3840,1608)
def digest(x):
 if type(x)==str:x=x.encode()
 return hashlib.sha256(x).hexdigest()
def fhash(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def audit(event,args):
 if event=='open' and isinstance(args[0],(bytes,str)):
  p=Path(os.fsdecode(args[0]))
  if p.suffix.lower() in ['.jpeg','.jpg','.png','.mp4','.mkv','.exr','.tiff','.avi'] and not p.resolve().is_relative_to(B):
   raise RuntimeError('Prior image sources disallowed: '+str(p))
  if args[2] & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC) and not p.resolve().is_relative_to(B):
   if str(p).lower() in ('nul','/dev/null'):return
   raise RuntimeError('Outside shot: '+str(p))
sys.addaudithook(audit)
sys.dont_write_bytecode=True
sys.path.insert(0,str(V/'flight'))
def mod(key,path):
 m=types.ModuleType(key);m.__file__=str(path);sys.modules[key]=m
 code=path.read_text('utf-8-sig').replace("os.environ['OPENBLAS_NUM_THREADS']='1'","")
 exec(compile(code,str(path),'exec'),m.__dict__)
 return m
fl=mod('flight04',V/'flight/flight04.py')
import render_phase1 as rp
import native
t=fl.t
moon=mod('occult',F/'render.py')
assert t.R==I and Path(native.__file__).resolve().parent==I
def plan(f):
 if 527<=f<=581:
  eng,shot,k,_=t.shot_for(f)
  assert eng==t.burnF and k==f-527
  return lambda z:t.setup_pose(eng.shot(shot,z)),k,.075,1024
 if 638<=f<=704:
  q=fl.look(f);k=q['local']
  # Limit close-passage blur while retaining streamwise motion in the 24 Hz move.
  u=fl.ss(658,667,f)*(1-fl.ss(673,685,f))
  return lambda z:fl.flight_pose(f,z-k),k,.137-.101*u,1024 if 665<=f<=676 else 512
 if 715<=f<=774:
  return lambda z:fl.filament(z),f-711,.066,512
 raise ValueError(f)
def unit(f):
 return next(n for n,(a,b) in SIZES.items() if a<=f<=b)
def check_pose(f):
 fn,k,sh,spp=plan(f);ref=(R/'vnext/finish/strike_test/wing'/f'F{f:04}.json' if f in [527,560,575] else R/'vnext/finish/strike_fill/wing'/f'F{f:04}.json') if f<638 else V/'phase2/flight/frames'/f'F{f:04}.json'
 a=fn(k)
 if ref.is_file():
  info=json.loads(ref.read_text('utf8'))
  assert info['geometry_sha256']==GEOM
  assert all(np.allclose(a[key],info['camera'][key],atol=1e-9,rtol=0) for key in ['cam','fw','right','up','scale']),(f,'camera mismatch')
 else:raise FileNotFoundError(ref)
 for z in (k-sh*.5,k,k+sh*.5):
  p=fn(z);v=np.array([p[key] for key in ['right','up','fw']])
  assert np.isfinite(v).all() and np.allclose(v@v.T,np.eye(3),atol=1e-6)
def optics():
 moon.dim=DIM;moon.w,moon.h=DIM
 get=moon.get
 grade=get('develop.glsl').replace('g*.012','g*.0055')
 grade=grade.replace('j=-1;j<=1;j++','j=-3;j<=3;j++').replace('i=-1;i<=1;i++','i=-3;i<=3;i++').replace('float(i*i+j*j)*1.1','float(i*i+j*j)*.122222222')
 moon.get=lambda fn:grade if fn=='develop.glsl' else get(fn)
 # Preserve angular width while evaluating a native 3840 x 1608 optical field.
 # Resolve the original seven-scale glare using contiguous taps at three times
 # the base PSF width instead of sparse taps that would create banding.
 glow=get('pyramid.glsl').replace('i=-5;i<=5;i++','i=-15;i<=15;i++').replace('1.30*1.30','3.90*3.90')
 moon.get=lambda fn:grade if fn=='develop.glsl' else glow if fn=='pyramid.glsl' else get(fn)
 # Keep the original numerical flux computation and optical solve. Avoid diagnostic
 # image rerenders and 32-bit full-resolution temporary images for this sequence.
 s=textwrap.dedent(inspect.getsource(moon.Lens.render))
 s=s[:s.index('    rgb=np.asarray(im)')]
 s+='''    c=center-axis*sep*rad
    x0,x1=max(0,int(c[0]-rad*1.10)),min(w,int(c[0]+rad*1.10+1))
    y0,y1=max(0,int(c[1]-rad*1.10)),min(h,int(c[1]+rad*1.10+1))
    lunar=(x[:,x0:x1]-c[0])**2+(y[y0:y1]-c[1])**2 < (rad*1.079-2.)**2
    mx=float(direct[y0:y1,x0:x1][lunar].max())
    assert mx==0.
    return im,dict(occulted_photosphere_max=mx,flux_all=float(whole),flux_veil=float(glare),flux_streak=float(line),spec_peak=float(spec.max()),beam_x=float(hot[0]),beam_y=float(h-hot[1]))
'''
 exec(compile(s,'lens4k','exec'),moon.__dict__)
 moon.Lens.render=moon.render
def create(mode,mesh,cache):
 if mode=='bank': src=native.warm_shader();sky=t.burnF.SKY;grade=t.burnF.lens
 elif mode=='flyby':src=rp.engine04();sky=rp.sky04();grade=t.burnE.lens
 else:
  src=moon.engine()
  sky=moon.get('filament.glsl').replace('j<4','j<8').replace('i<4','i<8').replace('.5)/4.-.5','.5)/8.-.5').replace('10.9/16.','10.9/64.')
  grade='#version 430\nout vec4 color;void main(){color=vec4(0.);}'
 if mode!='crescent':
  grade=grade.replace('g*.014','g*.0055').replace('tz-tx)/18.','tz-tx)/48.').replace('i<18;i++','i<48;i++')
  # Minimise isolated path-tracing sparkles on ivory panels. Luminance
  # stays exactly as rendered unless the sample exceeds every one of
  # eight neighbours. High-energy emissive surfaces retain their peak.
  assert grade.count('vec3 x=base.rgb;')==1
  grade=grade.replace('vec3 x=base.rgb;','''vec3 x=base.rgb;
  if(base.a>.05){
    const vec3 LUMA=vec3(.2126,.7152,.0722);
    float L=dot(LUMA,x), supported=0.;
    ivec2 pt=ivec2(uv*dim);
    if(L>0. && L<1.38){
      for(int b=-1;b<=1;b++)for(int a=-1;a<=1;a++){
        if(a==0 && b==0)continue;
        ivec2 q=clamp(pt+ivec2(a,b),ivec2(0),ivec2(dim)-1);
        supported=max(supported,dot(texelFetch(total,q,0).rgb,LUMA));
      }
      float excess=max(0.,L-supported*1.024-.00135);
      x*=1.-.90*excess/L;
    }
  }
  ''')
 # The matched 486632-triangle layout uses the authenticated SAH mesh index,
 # including the engine cowls and rebuilt observation ports.
 t.accelerator.cached=cache
 prev=t.flight_pt.Render.__init__
 def ctor(self,*a,**kw):
  kw.update(dims=DIM,envw=4096,mesh=mesh)
  return prev(self,*a,**kw)
 t.flight_pt.Render.__init__=ctor
 try:ren=t.Fast(src=src)
 finally:t.flight_pt.Render.__init__=prev
 assert ren.dims==DIM and ren.geometry==GEOM and ren.ntri==486632
 lens=moon.Lens(ren) if mode=='crescent' else None
 return ren,sky,grade,lens
def output(mode,f,folder):
 root=(B/folder/mode if folder else B/(mode+'4k')).resolve()
 assert root.is_relative_to(B)
 root.mkdir(parents=True,exist_ok=True)
 return root/f'{f-SIZES[mode][0]:04}.png'
def integrate_world(r,sky,fn,k,sh):
 # Re-evaluate Adrar relief, Sahel optical depth and sky on eight temporal
 # subframes of the actual camera, not a velocity blur of the final image.
 # Only the new linear-radiance background uses this additive pass.
 code=sky.replace('void main(){','void skySample(){')+'\nvoid main(){skySample();color*=.125;}\n'
 ctx=r.ctx
 ctx.enable(t.gl.BLEND)
 ctx.blend_func=t.gl.ONE,t.gl.ONE
 ctx.blend_equation=t.gl.FUNC_ADD
 try:
  r.bgt.clear(0,0,0,0)
  for j in range(8):
   a=fn(k+sh*((j+.5)/8-.5))
   dx=((j*3)%8+.5)/8-.5
   dy=((j*5+1)%8+.5)/8-.5
   a['fw']=a['fw']+(2*a['scale']/DIM[0])*(dx*a['right']+dy*a['up'])
   r.program(code,**{**r.world,**a}).render(vertices=3)
 finally:ctx.disable(t.gl.BLEND)
 return digest(code)
def integrated_renderer():
 src=textwrap.dedent(inspect.getsource(t.flight_pt.Render.render))
 target='self.bgt.use();self.program(sky,**{**self.world,**at}).render(vertices=3)'
 assert src.count(target)==1
 src=src.replace(target,'self.bgt.use();self.sky4k=integrate_world(self,sky,pose,f,sh)')
 scope=dict(t.flight_pt.Render.render.__globals__,integrate_world=integrate_world)
 exec(compile(src,'sky-exposure4k','exec'),scope)
 return scope['render']
def render(args,frames):
 sdk=source_hashes()
 mesh,cache,info=t.geometry(True)
 optics()
 for group in SIZES:
  todo=[f for f in frames if group==unit(f)]
  if not todo:continue
  r,sky,grade,lens=create(group,mesh,cache)
  if lens is None:r.render=types.MethodType(integrated_renderer(),r)
  try:
   for f in todo:
    if (B/'STOP').exists() or (B.parent/'STOP').exists():raise SystemExit(37)
    path=output(group,f,args.folder)
    fn,k,sh,n=plan(f)
    if args.spp: n=args.spp
    meta=path.with_suffix('.json')
    if path.exists() and meta.exists():
     rec=json.loads(meta.read_text('utf8'))
     assert rec['sources']==sdk and rec['frame']==f and rec['spp']==n and rec['sha256']==fhash(path)
     print('verified skip',path,flush=True);continue
    tic=time.monotonic()
    im,rep=r.render(fn,k,n,6,sh,sky,grade,lens is not None)
    if lens is None:rep.update(air_shutter_samples=8,air_exposure_sha256=r.sky4k)
    if lens:
     im,opt=lens.render(n,k,fn(k))
     rep.update(optical=opt,grade_sha256=digest(lens.grade),pyramid_sha256=digest(lens.glow))
    assert rep['camera_paths']==DIM[0]*DIM[1]*n and rep['nonfinite']==0 and im.size==DIM
    rep.update(frame=f,index=f-SIZES[group][0],kind=group,local=k,sources=sdk,source_rgb_used=False,net_sha256=r.nethash,rgb_sha256=digest(im.tobytes()),atlas='Sahel 1 Adrar 1',method4k='3840x1608 display samples, 4096x2048 incident field, 6 path bounces, fixed film gate')
    tmp=path.with_suffix('.part')
    im.save(tmp,'PNG',compress_level=2);tmp.replace(path)
    rep.update(sha256=fhash(path),elapsed=round(time.monotonic()-tic,3))
    tmp=meta.with_suffix('.json.tmp')
    tmp.write_text(json.dumps(rep,indent=2,allow_nan=False),encoding='utf8');tmp.replace(meta)
    print(f,group,n,rep['elapsed'],rep['primary_hits'],rep.get('optical',{}).get('flux_all'),flush=True)
  finally:
   r.ctx.release();del r,lens;gc.collect()
def source_hashes():
 files=[Path(__file__),V/'flight/flight04.py',V/'flight/render_phase1.py',F/'render.py',F/'develop.glsl',F/'filament.glsl',F/'pyramid.glsl',F/'grazing.glsl',I/'match.py',I/'accelerator.py',I/'burnF.py',I/'burnE.py',I/'flight_pt.py',I/'path.comp',I/'native.py',I/'cinema.py',I/'ember.py',I/'look.py',R/'vnext/finish/flyby_bounce_proof.py']
 return {x.resolve().relative_to(R).as_posix():fhash(x) for x in files}
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--check',action='store_true');p.add_argument('--folder',default='')
 p.add_argument('--spp',type=int,default=0);p.add_argument('--frames',type=str,default='')
 args=p.parse_args()
 frames=t.select(args.frames) if args.frames else [i for a,b in SIZES.values() for i in range(a,b+1)]
 for f in frames:check_pose(f)
 if args.check:
  print('poses',len(frames),'f671 local',fl.look(671)['local'])
  integrated_renderer()
  optics()
  print('optics',len(moon.get('develop.glsl')),len(moon.engine()),len(rp.engine04()),len(native.warm_shader()))
 else:
  assert args.frames and (not args.spp or args.folder)
  render(args,frames)
