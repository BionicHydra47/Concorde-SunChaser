"""ATELIER 001 | high-contrast studio, motion, lens, traced transport.
Run with -B so no bytecode is written outside this project's workspace.
"""
from motion6 import *
from bvh import perframe
G="""#version 430
in vec3 p,n,c,local;in vec4 mat;
flat in int oid;
layout(location=0) out vec4 positionId;
layout(location=1) out vec4 refNormal;
layout(location=2) out vec4 paintMat;
layout(location=3) out vec4 features;
void main(){
 positionId=vec4(p,float(oid+1));
 refNormal=vec4(normalize(n),mat.y);
 paintMat=vec4(c,mat.x);
 features=vec4(mat.zw,0.,0.);
}
"""
VRT=VS.replace('out vec3 p,n,c,local;', 'flat out int oid;out vec3 p,n,c,local;').replace('mat4 m=', 'oid=int(obj+.5);mat4 m=')
FIN="""#version 430
in vec2 uv;
uniform sampler2D filmTex;
uniform vec2 res;
uniform float clock_;
uniform int transparent;
uniform float weight;
out vec4 outPixel;
float sq(float x){return x*x;}
vec3 film(vec3 x){
 float a=2.51,b=.03,c=2.43,d=.59,e=.14;
 return clamp(x*(a*x+b)/(x*(c*x+d)+e),0.,1.);
}
float hash(vec2 p){
 vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
 q+=dot(q,q.yzx+33.33);
 return fract((q.x+q.y)*q.z);
}
vec3 photo(vec2 p){
 vec2 q=(p-.5)*vec2(1.53,1.);
 float t=smoothstep(63.,191.,clock_);
 vec2 cen=vec2(.07-.19*t,.25-.15*t);
 float light=exp(-5.25*dot(q-cen,q-cen));
 vec3 bg=vec3(.00176,.00326,.00592)+vec3(.0136,.024,.037)*light;
 bg+=vec3(.017,.012,.007)*exp(-4.7*dot(q-vec2(-.47,.43),q-vec2(-.47,.43)));
 bg+=vec3(.002,.004,.007)*exp(-18.*sq(q.y+.34));
 vec4 s=texture(filmTex,p)*weight;
 return s.rgb+bg*(1.-s.a);
}
void main(){
 vec3 b=photo(uv);
 vec3 halation=vec3(0.);
 float haloK=.24;
 vec2 pitch=1./res;
 for(int i=0;i<20;i++){
  float a=2.399963*float(i);
  float radius=.95+sq((float(i)+.5)/20.)*.011*res.x;
  vec3 q=photo(uv+radius*pitch*vec2(cos(a),sin(a)));
  halation+=max(vec3(0.),q-.795);
 }
 b+=halation*(.093/20.)*vec3(1.12,.99,.88);
 vec2 q=(uv-.5)*vec2(1.15,1.);
 b*=1.101-.63*dot(q,q);
 vec3 col=pow(film(.93*b),vec3(.45454545));
 float grain=hash(gl_FragCoord.xy+clock_*vec2(.492,.736))-.5;
 col+=grain*(.0045+.0045*sqrt(col.g));
 float alpha=texture(filmTex,uv).w*weight;
 outPixel=vec4(col,transparent==1?clamp(alpha,0.,1.):1.);
}
"""
def alloc(ctx,key,arr):
 t=ctx.buffer(np.ascontiguousarray(arr,'f'));t.bind_to_storage_buffer(key);return t
class Stella:
 def __init__(self,rig,directory,size,rt='trace.glsl'):
  c=self.ctx=gl.create_standalone_context(require=430)
  assert "RTX 5080" in c.info['GL_RENDERER']
  print(c.info['GL_RENDERER'],size,flush=True)
  self.rig=rig;self.size=size
  self.geom=c.program(vertex_shader=VRT,fragment_shader=G)
  self.rt=c.program(vertex_shader=QUAD,fragment_shader=(R/rt).read_text('utf-8-sig'))
  self.fx=c.program(vertex_shader=QUAD,fragment_shader=FIN)
  self.vbo=c.buffer(rig.vertex)
  self.vao=c.vertex_array(self.geom,[(self.vbo,'3f 3f 3f 4f 1f','P','N','color','attr','obj')])
  self.raster=c.vertex_array(self.rt,[]);self.quad=c.vertex_array(self.fx,[])
  self.bounds=np.load(directory/'bounds.npy')
  assert len(self.bounds)==len(rig.parts)
  mat=rig.calc(0)
  tl=perframe(self.bounds,mat)
  self.transforms=alloc(c,1,mat.transpose(0,2,1))
  self.blas=alloc(c,2,np.load(directory/'trees.npy',mmap_mode='r'))
  self.geo=alloc(c,3,np.load(directory/'points.npy',mmap_mode='r'))
  self.tlas=alloc(c,4,tl)
  self.addr=alloc(c,5,self.bounds)
  self.rt['count']=len(tl)
  self.gbufs=[c.texture(size,4,dtype=t) for t in ['f4','f2','f2','f2']]
  self.z=c.depth_renderbuffer(size)
  self.gbuffer=c.framebuffer(self.gbufs,self.z)
  for i,name in enumerate(['positionId','refNormal','paintMat','features']):self.rt[name]=i
  self.hdr=c.texture(size,4,dtype='f2');self.hdr.repeat_x=self.hdr.repeat_y=False
  self.buffer=c.framebuffer([self.hdr])
  self.out=c.simple_framebuffer(size,components=4)
  self.rt['viewport']=size;self.fx['res']=size;self.fx['filmTex']=6
 def draw(self,frame,spp=1,ts=1,shutter=.40,transport=1,tile=0,alpha=False,camera=timeline6,debug=False):
  c=self.ctx;w,h=self.size
  self.buffer.use();self.buffer.clear(0,0,0,0)
  for j in range(ts):
   s=(j+.5)/ts;f=frame+(s-.5)*shutter
   config=camera(f)
   vp,eye=view(*config,w/h)
   if ts>1:
    dx=(.5-(j*.754877666+.25)%1)*2/w;dy=(.5-(j*.56984029+.375)%1)*2/h
    vp[0]+=vp[3]*dx;vp[1]+=vp[3]*dy
   m=self.rig.calc(f)
   self.transforms.write(np.ascontiguousarray(m.transpose(0,2,1),'f').tobytes())
   self.tlas.write(perframe(self.bounds,m).tobytes())
   self.gbuffer.use();self.gbuffer.clear(0,0,0,0,depth=1)
   c.enable_only(gl.DEPTH_TEST);matrix(self.geom,'VP',vp);self.vao.render()
   self.buffer.use()
   for i,g in enumerate(self.gbufs):g.use(i)
   self.rt['eye']=tuple(eye)
   self.rt['sun']=tuple(unit(V(.47,.74,.637)))
   self.rt['clock_']=float(f);self.rt['samples']=spp;self.rt['seed']=j;self.rt['transport']=transport
   c.enable_only(gl.BLEND);c.blend_func=gl.ONE,gl.ONE
   if tile>0:
    for y in range(0,h,tile):
     c.scissor=(0,y,w,min(tile,h-y));self.raster.render(vertices=3)
     if debug:c.finish()
    c.scissor=None
   else:self.raster.render(vertices=3)
  self.out.use();c.enable_only(0);self.hdr.use(6)
  self.fx['clock_']=float(frame);self.fx['transparent']=int(alpha);self.fx['weight']=1./ts
  self.quad.render(vertices=3)
  data=self.out.read(components=4,alignment=1)
  img=Image.frombytes('RGBA',self.size,data).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
  if debug:print(np.percentile(np.asarray(img)[:,:,:3],[10,50,90,99,99.9]),flush=True)
  return img if alpha else img.convert('RGB')
def render():
 ap=argparse.ArgumentParser()
 ap.add_argument('dest');ap.add_argument('--rig',default='D04');ap.add_argument('--bvh',default='D07-acceleration')
 ap.add_argument('--frames',nargs='+',type=int,default=[12,95,141,194,206,222,233])
 ap.add_argument('--width',type=int,default=1280);ap.add_argument('--ss',type=float,default=1.5)
 ap.add_argument('--spp',type=int,default=2);ap.add_argument('--ts',type=int,default=1);ap.add_argument('--shutter',type=float,default=.36)
 ap.add_argument('--tile',type=int,default=192);ap.add_argument('--alpha',action='store_true')
 ap.add_argument('--transport',type=int,default=1);ap.add_argument('--debug',action='store_true')
 ap.add_argument('--rt',default='trace.glsl')
 a=ap.parse_args();dest=R/a.dest;dest.mkdir(exist_ok=True,parents=True)
 size=(a.width,round(a.width*1072/2560));hsize=tuple(round(q*a.ss) for q in size)
 st=Stella(Animated6(R/a.rig),R/a.bvh,hsize,a.rt)
 for k in a.frames:
  t=time.monotonic()
  img=st.draw(k,a.spp,a.ts,a.shutter,a.transport,a.tile,a.alpha,debug=a.debug)
  if size!=hsize:img=img.resize(size,Image.Resampling.LANCZOS)
  img.save(dest/('%03d.png'%k)); print(k,'%.3fs'%(time.monotonic()-t),flush=True)
if __name__=='__main__':render()

