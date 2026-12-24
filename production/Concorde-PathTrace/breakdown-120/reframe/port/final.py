"""Final 4K renderer. Invoke only inside python -B ../gpu.py from this folder."""
from angles import flight
from glazing import make_glass
from track import *
import argparse,sys,time,inspect,textwrap
from PIL import Image
FINAL=HOME/'final4k'
NATIVE=(3840,1608)
SPP=384
BOUNCES=6
EV=2.05
def lens(code,stock,hw):
 grade=hw.keyreplace(stock,'uniform float exposure,secs;','uniform float exposure,secs,stockGain;')
 grade=hw.keyreplace(grade,' vec2 q=(U',' z*=stockGain;\n vec2 q=(U')
 code,grade=make_glass(code,grade)
 # Negative fill on the ground in the physical primary miss, before sky
 # film response, so the silver aircraft is legible against the desert.
 code=hw.keyreplace(code,'   L+=beta*val;','''   if(depth==0) {
     float lum=dot(val,vec3(.2126,.7152,.0722));
     val=mix(vec3(lum),val,.86)*vec3(.425,.471,.52);
   }
   L+=beta*val;''')
 code=hw.keyreplace(code,'  int sh;float st;vec2 sb;','  int sh;float st;vec2 sb;\n'+(HOME/'pass.glsl').read_text('utf8')+'\n')
 return code,grade
def raytrace(hw,dev,f,spp):
 w,h=dev.w,dev.h;ctx=dev.ctx;c=cam(f);sh=shutter(f)
 start=time.monotonic()
 hw.uniform(dev.cs,spp=spp,bounces=BOUNCES,frameSeed=F0+f,**c)
 for j in range(spp):
  # Different radical inverses for time and aperture pixel. Symmetric
  # stratification in time to keep the projected centre at the frame time.
  rev=(j*(137 if spp==384 else 61))%spp
  t=f+sh*((rev+.5)/spp-.5)
  hw.uniform(dev.cs,j=j,jitter=(hw.vdc(j+1,2)-.5,hw.vdc(j+1,3)-.5),**moving(t))
  dev.cs.run((w+7)//8,(h+7)//8,1)
  ctx.memory_barrier()
  if j%8==7:ctx.finish()
 ctx.finish();elapsed=time.monotonic()-start
 raw=lambda q:np.frombuffer(q.read(),np.float32).reshape(h,w,4)
 k=raw(dev.hdr);p=raw(dev.proof);b=raw(dev.dem)
 assert all(np.isfinite(a).all() for a in (k,p,b))
 hits=p.sum((0,1),dtype=np.float64); dirt=b.sum((0,1),dtype=np.float64)
 assert 0<hits[0]<=spp*w*h and 0<=dirt[0]<=spp*w*h-hits[0]
 assert dirt[3]==0 and np.all(k[:,:,:3]>=-1.e-6)
 dev.hdr.build_mipmaps();dev.hdr.use(0)
 dev.fbo.use();hw.uniform(dev.dev,**c,tick=F0+f,stockGain=2.**EV)
 dev.quad.render(vertices=3);ctx.finish()
 im=Image.frombytes('RGB',(w,h),dev.fbo.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
 a=np.asarray(im.convert('L'));coverage=p[::-1,:,0]
 on=coverage>=.9*spp;off=coverage<=.05*spp
 pct=lambda x:np.percentile(x,[2,10,50,90,98]).round(1).tolist() if len(x) else []
 x=np.where(np.any(on,axis=0))[0];y=np.where(np.any(on,axis=1))[0]
 meta=dict(frame=f,master=F0+f,resolution=[w,h],spp=spp,max_secondary=BOUNCES,triangles=486632,
   paths=spp*w*h,hits=hits,terrain=dirt,camera=c,raw_hashes=dev.hashes,aircraft_luma=pct(a[on]),bg_luma=pct(a[off]),
   aircraft_extent_px=[x[0],y[0],x[-1],y[-1]],clipped_channel_pixels=int(np.sum(np.max(np.asarray(im),axis=2)==255)),
   shutter_deg=sh*360.,axis_m=radius(f),gain_stops=EV,trace_seconds=round(elapsed,4),nonfinite=0)
 return im,meta
def render(out,frames,dims=NATIVE,spp=SPP):
 out.mkdir(exist_ok=True)
 for child in ('meta','shaders'):(out/child).mkdir(exist_ok=True)
 dst=out/'shaders'
 rp=flight();hw=rp.hw
 rp.PREVIEW=dims
 ref=load(FR/f'F{SOURCE:04}.json')
 trace=rp.earth04();stock=rp.develop04()
 assert hw.sha(trace.encode())==ref['shader_sha256'] and hw.sha(stock.encode())==ref['develop_sha256']
 code,grade=lens(trace,stock,hw)
 read=hw.read
 hw.program=lambda:code
 hw.read=lambda p:grade if p.name=='develop.glsl' else read(p)
 af=rp.Atmosphere.__init__
 src=textwrap.dedent(inspect.getsource(af)).replace('(envsrc,(2048,1024))','(envsrc,(4096,2048))')
 scope=dict(af.__globals__)
 exec(compile(src,'V04 4K roof sphere','exec'),scope)
 rp.Atmosphere.__init__=scope['__init__']
 fg=load(HOME/'camera-track.json')['frames']
 with hw.Device(*dims,dst,time.monotonic()+600) as dev:
  assert dev.hashes['geometry_sha256']==ref['geometry_sha256']
  bg=rp.Atmosphere(dev,dst)
  assert [q[-1] for q in bg.q]==[dims,(4096,2048)]
  for f in frames:
   assert 0<=f<N
   p=out/f'{f:04d}.png'
   mp=out/'meta'/f'{f:04d}.json'
   if mp.exists() and p.exists():
    a=load(mp)
    assert a['raw_hashes']==dev.hashes and dig(p)==a['png_sha256'] and a['spp']==spp
    assert a['camera']==fg[f]['camera'] and tuple(a['resolution'])==dims
    print('verified',p.name,flush=True);continue
   t0=time.monotonic()
   c=cam(f);assert c==fg[f]['camera']
   tau=c['shootTime']
   assert np.allclose(c['worldPlane'],rp.base.jet(tau)[0],atol=1e-9,rtol=0)
   assert np.allclose(c['umbraCenter'],rp.base.shadow(tau),atol=1e-9,rtol=0)
   # Integrate for every frame, even when a near-window view masks the
   # ground. The front lens reflects the high-altitude environment too.
   v={k:c[k] for k in ('cam','fw','right','up','scale')}
   v.update(sun=rp.t.SUN,daylight=.011,secs=(SOURCE-1100.)/24.+(f-(N-1))/FPS)
   for i,(prog,q,tex,fbo,d) in enumerate(bg.q):
    fbo.use();hw.uniform(prog,**bg.uniforms,**v,dim=d);q.render(vertices=3)
    if i:tex.build_mipmaps()
    tex.use(6+i)
   dev.ctx.memory_barrier()
   im,m=raytrace(hw,dev,f,spp)
   tmp=p.with_suffix('.part');im.save(tmp,'PNG',compress_level=2);tmp.replace(p)
   m.update(png_sha256=dig(p),source_frame=SOURCE,reference_develop_sha256=ref['develop_sha256'],
    reference_trace_sha256=ref['shader_sha256'],device=dev.gpu,seconds=round(time.monotonic()-t0,4),
    roof_radiance_grid=[dims,(4096,2048)])
   save(mp,m)
   print(f,m['seconds'],m['aircraft_luma'],m['bg_luma'],m['aircraft_extent_px'],m['clipped_channel_pixels'],flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('frames')
 p.add_argument('--proof',action='store_true')
 a=p.parse_args()
 fs=[]
 for s in a.frames.split(','):
  pair=s.split('-');fs.extend(range(int(pair[0]),int(pair[-1])+1))
 if a.proof:render(HOME/'proof',fs,(1920,804),160)
 else:render(FINAL,fs)
