"""59-frame shot. Render inside the shared queue."""
from rail import *
from render import Render,gl,VERT,Q,positions
from foils import Airframe
from functools import lru_cache
import argparse,time
def bodycount():
 count=0
 for i,key,n in read(WING/'detail.json')['sourced']:
  if not key.startswith('Body/'):break
  p=coords(part(i))
  count+=int((np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=-1)>1e-11).sum())
 return count
def angle(k):
 # At the action beat the cut line can run faster than the model's projection.
 # The helix of the cut must read as one clean edge.
 return .0675-.032*smooth((k-4.)/8.)*(1.-smooth((k-30.)/11.))
class Link(Render):
 def __init__(self,w,h,quality):
  super().__init__(w,h,quality)
  c=self.c
  self.bodyN=bodycount()
  ns=[8,12,16,24,32][quality]
  ms=[8,12,16,24,32][quality]
  self.ext=Airframe(c,ms,[1280,1536,2048,2816,3072][quality])
  surf=(WING/'surface.glsl').read_text('utf8').replace('@NS@',str(ns))
  surf=surf.replace('void main(){','''uniform float strip;
 void main(){
  if(p.x>strip)discard;
 ''')
  surf=surf.replace('color=vec4(light,1.);','''float diff=p.x-strip;
  float shade=smoothstep(0.,1.25,-p.y-1.31);
  light*=mix(.395,1.,shade);
  light+=vec3(.252,.086,.017)*exp(-diff*diff*13.)*(.255+max(0.,N.z));
  color=vec4(light,1.);''')
  self.gate=gate=c.program(vertex_shader=VERT,fragment_shader=surf)
  for name in ['shadowView','palette']:gate[name].write(self.g[name].read())
  gate['coverage']=5;gate['maps']=4
  self.front=c.vertex_array(gate,[(self.mesh,'3f 3f 1f','P','N','tag')])
  self.ac=ac=c.program(vertex_shader=Q,fragment_shader="""#version 430
 in vec2 uv;out vec4 color;uniform sampler2D tex;uniform float gain;
 void main(){color=texture(tex,uv)*gain;}
 """)
  self.add=c.vertex_array(ac,[])
 def link(self,k,n):
  c=self.c;w=self.w;h=self.h
  self.acc.use();self.acc.clear(0,0,0,0)
  def set_camera(g):
   g['vp'].write(np.ascontiguousarray(m.T).tobytes());g['eye']=tuple(eye)
  def clear():
   self.rgb.use();self.rgb.clear(0,0,0,0,depth=1);c.enable_only(gl.DEPTH_TEST)
  def register(factor):
   self.acc.use();self.buf.use(0);c.enable_only(gl.BLEND);c.blend_func=gl.ONE,gl.ONE
   if factor>=1:
    self.paste.render(vertices=3)
   else:
    self.ac['gain']=factor;self.add.render(vertices=3)
  for j,(dx,dy,dt) in enumerate(positions(n)):
   t=k+dt*angle(k)
   m,eye=matrix(t,w,h,dx,dy)
   # Only blend the two lighting passes when the cut has gone out of frame.
   fade=smooth((t-37.)/13.)
   if fade<1.:
    clear()
    g=self.ext.g;set_camera(g)
    for name,x in dict(strip=strip(t),slide=0.,drop=0.,terminal=smooth((t-25.)/24.)).items():
     if name in g:g[name]=x
    self.ext.vao.render()
    if strip(t)>-17.42:
     g=self.gate;set_camera(g)
     g['strip']=strip(t)
     self.front.render(first=3*self.bodyN,vertices=self.front.vertices-3*self.bodyN)
    register(1.-fade)
   if fade>0.:
    clear()
    set_camera(self.g)
    self.vao.render()
    register(fade)
  self.out.use();c.enable_only(0);self.sum.use(0);self.fx['gain']=1./n;self.quad.render(vertices=3)
  im=Image.frombytes('RGB',(w,h),self.out.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
  assert c.error=='GL_NO_ERROR'
  return im
@lru_cache(None)
def fingerprint():
 p=[HERE/x for x in ['closeup.py','rail.py','scout.py','sources.py','cut.glsl','foils.py']]
 p+=[WING/x for x in ['render.py','wing_mesh.py','surface.glsl','sampling.py','lights.py','camera.py','detail.npy','volume.npy']]
 p+=[R/'mesh.npy',R/'rig.json',CLOUD/'plane.bin',CLOUD/'plane.json']
 return {str(x):pathsha(x) for x in p}
def main():
 parser=argparse.ArgumentParser()
 parser.add_argument('--dest',default='look')
 parser.add_argument('--width',type=int,default=1280)
 parser.add_argument('--taps',type=int,default=6)
 parser.add_argument('--quality',type=int,default=1)
 parser.add_argument('--frames',type=int,nargs='+')
 parser.add_argument('--start',type=int,default=0);parser.add_argument('--stop',type=int,default=59)
 parser.add_argument('--production',action='store_true')
 a=parser.parse_args()
 if a.production:
  a.width=3840;a.quality=3;a.dest='final4k'
 dest=(HERE/a.dest).resolve()
 assert dest.parent==HERE and ('final4k'!=a.dest or a.production)
 dest.mkdir(exist_ok=True)
 frames=a.frames or range(a.start,a.stop)
 size=(a.width,round(a.width*1608/3840))
 st=Link(*size,a.quality)
 print(st.bodyN,'hull triangles',flush=True)
 started=time.perf_counter()
 for k in frames:
  if (HERE/'STOP').exists():break
  if a.production:assert 0<=k<=58
  n=(80 if k<39 else 64) if a.production else a.taps
  path=dest/f'{k:04d}.png';report=path.with_suffix('.json')
  if report.exists():
   info=read(report)
   if info['cfg']==fingerprint() and info['spp']==n and info['sha256']==pathsha(path) and info['quality']==a.quality and info['size']==list(size):continue
   if a.production:raise ValueError(f'Conflicting source at {report}')
  clock=time.perf_counter();im=st.link(k,n);s=time.perf_counter()-clock
  im.save(path,compress_level=2)
  m,eye=matrix(k,*size)
  info=dict(k=k,timeline=416+k,size=list(size),spp=n,quality=a.quality,exposure=angle(k),shot=round(s,4),sha256=pathsha(path),cfg=fingerprint(),eye=eye.tolist(),vp=m.tolist())
  report.write_text(json.dumps(info,indent=1),'utf8')
  print(k,n,round(s,3),'elapsed',round(time.perf_counter()-started,2),flush=True)
if __name__=='__main__':main()
