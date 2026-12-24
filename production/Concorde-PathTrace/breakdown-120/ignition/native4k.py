"""Concorde 001 / native 3840 x 1608 ignition reconstruction.
No rendered RGB frames are read. All camera poses, atmosphere, liner geometry,
shaders and BRDFs come from the actual model and the verified production branch.
"""
from pathlib import Path
import sys,math,time,hashlib,argparse,os,json,shutil
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
D=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
def reject_image_reads(event,args):
 if event=='open' and isinstance(args[0],(str,bytes)):
  p=Path(os.fsdecode(args[0]))
  if p.suffix.lower() in {'.jpg','.png','.exr','.mp4','.mkv','.mov','.bmp','.tga','.tif','.tiff','.jpeg','.webp'} and not p.resolve().is_relative_to(D):
   raise PermissionError('No external image or video inputs to this render')
sys.addaudithook(reject_image_reads)
from ignition import m,PT,S,pose,source_time,camera_check,digest,write,shaders,output
W,H=3840,1608
def sources():
 cs,fs,ref=shaders()
 cs=cs.replace('uniform sampler2D env,back;', '''uniform sampler2D env,back;
 layout(rgba32f,binding=2) uniform image2D quality;''')
 cs=cs.replace('vec4 audit=vec4(0.);','vec4 audit=vec4(0.);vec3 primaryNormal=vec3(0.);')
 cs=cs.replace('wire=study(tr,bary,d,ng,n,p,t);','primaryNormal=n;wire=study(tr,bary,d,ng,n,p,t);')
 cs=cs.replace('imageStore(counts,px,','''float rY=dot(L,vec3(.2126,.7152,.0722));
 imageStore(quality,px,(j==0?vec4(0.):imageLoad(quality,px))+vec4(primaryNormal,rY*rY)/float(spp));
 imageStore(counts,px,''').replace('vec4(wire,0.)','vec4(wire,audit.x)')
 # Keep native lens transfer, with denser gas quadrature and hit-conditioned depth.
 fs=fs.replace('uniform sampler2D design;','')
 fs=fs.replace('uniform sampler2D total;','uniform sampler2D total,design;')
 fs=fs.replace('float depth=textureLod(total,U,0.).a;', '''float cov=textureLod(design,U,0.).a;
 float depth=cov>.01?textureLod(total,U,0.).a/cov:0.;''')
 fs=fs.replace('float stepJit=.3+.4*grain(gl_FragCoord.xy);','float stepJit=.493+.014*grain(gl_FragCoord.xy);')
 fs=fs.replace('(tz-tx)/18.;','(tz-tx)/72.;').replace('i<18;i++','i<72;i++')
 fs=fs.replace('g*.014','g*.007')
 # In the liner-only demonstration, meter the camera on the tube as the
 # burner ignites. Return to matched exposure before the flow reveal begins.
 fs=fs.replace('vec3 lit=response(raw);','''float lightUp=smoothstep(52.,59.,float(tick))*(1.-smoothstep(59.,72.,float(tick)));
 vec3 lit=response(raw*(1.+.70*lightUp));''')
 assert fs.count('float cov=')==2 and 'i<72;i++' in fs and 'vec4(primaryNormal' in cs
 return cs,fs,'#version 430\n'+(D/'resolve.glsl').read_text('utf8'),ref
def revision():
 return m.sha(''.join(digest(D/f) for f in ['native4k.py','ignition.py','layers.glsl','surface.glsl','resolve.glsl']).encode())
def sample_pose(i,dt):
 # Do not average across two separate physical lenses at the ignition/strike cut.
 if i==134:return m.setup_pose(m.burnE.shot('ignition',40.+dt))
 if i>=135:return m.setup_pose(m.burnE.shot('strike',i-135.+dt))
 return pose(i+dt)
def shutter(i):
 # Keep technical linework distinct on the rapid orbit and the bird's-eye
 # access panels legible during the pull out. Open up on the slow flare.
 return .104+.206*m.burnE.ease((i-32.)/19.)-.155*m.burnE.ease((i-101.)/18.)
def init():
 cs,fs,filter,ref=sources()
 mesh,cache,proof=m.geometry(True)
 assert m.sha(np.ascontiguousarray(mesh[:,:,:13]))==ref['geometry_sha256']
 assert len(mesh)==486632 and proof['cache_sha256']==ref['cache']['cache_sha256']
 m.accelerator.cached=cache
 old=m.flight_pt.build_bvh
 m.flight_pt.build_bvh=m.accelerator.construct
 try:r=m.Render((W,H),True,4096,mesh=mesh,shader=cs)
 finally:m.flight_pt.build_bvh=old
 tbl=m.pathnets();assert m.sha(tbl)==ref['net_sha256']
 r.table=r.ctx.buffer(tbl);r.table.bind_to_storage_buffer(3)
 r.proof=False
 r.stat.use(7)
 r.quality=r.ctx.texture((W,H),4,dtype='f4')
 r.quality.bind_to_image(2,read=True,write=True)
 r.quality.use(8)
 r.clean=r.ctx.texture((W,H),4,dtype='f4')
 r.clean.repeat_x=r.clean.repeat_y=False
 r.clean.use(9)
 r.clean_buffer=r.ctx.framebuffer([r.clean])
 r.bgt.clear(0.,0.,0.,0.)
 r.envt.clear(0.,0.,0.,0.)
 r.env.build_mipmaps();r.env.use(6)
 r.grade=fs;r.denoise=filter
 return r
def frame(r,i,rate,save_raw):
 t0=time.perf_counter()
 at=pose(i)
 fps=rate if i>=21 else 64
 depth=6 if i>=21 else 0
 W,H=r.dims
 ctx,cs=r.ctx,r.cs
 ctx.disable(m.gl.DEPTH_TEST|m.gl.BLEND)
 if i>=21:
  r.bgt.use()
  r.program(m.burnE.SKY,**{**r.world,**at}).render(vertices=3)
  r.envt.use()
  r.program(m.env_shader(m.burnE.SKY),**{**r.world,**at,'dim':r.envsize}).render(vertices=3)
  r.env.build_mipmaps();r.env.use(6)
  ctx.memory_barrier();ctx.finish()
 m.uniform(cs,orbit=0,spp=fps,bounces=depth)
 for j in range(fps):
  q=(j+.5)/fps-.5
  jitter=(m.vdc(j+1,2)-.5,m.vdc(j+1,3)-.5)
  m.uniform(cs,**sample_pose(i,shutter(i)*q),jitter=jitter,j=j)
  cs.run(W//8,H//8,1)
  ctx.memory_barrier()
  if j%8==7:
   ctx.finish()
   if (D/'STOP-4K').exists() or (D.parent/'STOP').exists():raise SystemExit('stopped')
 ctx.finish()
 trace=time.perf_counter()-t0
 r.clean_buffer.use()
 r.program(r.denoise,beauty=3,quality=8,dim=(W,H),paths=fps).render(vertices=3)
 ctx.memory_barrier();ctx.finish()
 def show(total):
  r.fmt.use()
  r.program(r.grade,dim=r.dims,total=total,tick=i,design=7,**at).render(vertices=3);ctx.finish()
  return Image.frombytes('RGB',r.dims,r.fmt.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
 im=show(9)
 raw=show(3) if save_raw else None
 # Validate finite linear samples in both scene and the resolved image.
 for texture in [r.clean,r.hdr]:
  data=np.frombuffer(texture.read(),np.float32).reshape(-1,4)
  assert np.isfinite(data).all(),i
  del data
 report=dict(triangles=r.ntri,geometry_sha256=r.geometry,compute_sha256=m.sha(r.shader.encode()),lens_sha256=m.sha(r.grade.encode()),
    resolve_sha256=m.sha(r.denoise.encode()),sky_sha256=m.sha(m.burnE.SKY.encode()),sample_table_sha256=m.sha(m.pathnets().tobytes()),
    environment=r.envsize if i>=21 else None,device=r.device,dims=r.dims,spp=fps,shutter=shutter(i),max_secondary=depth,native_paths=fps*W*H,
    frame_time=round(time.perf_counter()-t0,5),trace_time=round(trace,5),nonfinite=0,reference_time=443+source_time(i) if i>=53 else None,
    camera={k:np.asarray(v).tolist() for k,v in at.items()})
 return im,report,raw
def main():
 arg=argparse.ArgumentParser()
 arg.add_argument('--dest',default='final4k')
 arg.add_argument('--start',type=int,default=0)
 arg.add_argument('--stop',type=int,default=178)
 arg.add_argument('--spp',type=int,default=256)
 arg.add_argument('--keys')
 arg.add_argument('--raw',action='store_true')
 arg.add_argument('--preflight',action='store_true')
 a=arg.parse_args()
 camera_check();sources()
 if a.preflight:return
 dst=(D/a.dest).resolve()
 assert dst.parent==D and 64<=a.spp<=2048
 dst.mkdir(exist_ok=True)
 if a.raw:(dst/'raw').mkdir(exist_ok=True)
 rev=revision()
 ids=list(map(int,a.keys.split(','))) if a.keys else list(range(a.start,a.stop))
 def ready(i):
  assert 0<=i<178
  f=dst/f'{i:04}.json'
  if not f.exists():return False
  j=json.loads(f.read_text('utf8'));p=f.with_suffix('.png')
  return p.exists() and j['file_sha256']==digest(p) and j['revision']==rev and j['spp']==(64 if i<21 else a.spp)
 jobs=[i for i in ids if not ready(i)]
 if not jobs:print('Already verified',flush=True);return
 r=init()
 try:
  with ThreadPoolExecutor(1) as ex:
   prev=None
   for i in jobs:
    im,rep,raw=frame(r,i,a.spp,a.raw)
    if prev:prev.result()
    prev=ex.submit(output,dst,i,im,rep,rev)
    if raw:raw.save(dst/'raw'/f'{i:04}.png',compress_level=2)
    print('Native',i,rep['spp'],rep['frame_time'],flush=True)
   if prev:prev.result()
 finally:r.ctx.release()
if __name__=='__main__':main()
