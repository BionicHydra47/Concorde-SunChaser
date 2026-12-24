from camera import *
from sampling import taps as positions
import lights
import argparse
sys.path.insert(0,str(ASSET.parent/'Rebuild-GPU/engine/runtime'))
import moderngl as gl
from PIL import Image,ImageDraw
VERT="""#version 430
uniform mat4 vp;
in vec3 P,N;
in float tag;
out vec3 p,n;
flat out int id;
void main(){
 p=P; n=N; id=int(tag+.5);gl_Position=vp*vec4(P,1.);
}
"""
Q="""#version 430
out vec2 uv;
void main(){uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(uv*2.-1.,0.,1.);}
"""
FX="""#version 430
in vec2 uv;
out vec4 color;
uniform sampler2D tex;
uniform float gain;
void main(){
 vec4 L=texture(tex,uv)*gain;
 vec3 bg=mix(vec3(.001,.002,.004),vec3(.008,.017,.027),uv.y+uv.x*.12);
 vec3 v=(L.xyz+bg*(1.-L.a))*(1.-.46*dot(uv-.5,uv-.5));
 v*=.96;
 v=(v*(2.51*v+.03))/(v*(2.43*v+.59)+.14);
 color=vec4(pow(max(v,vec3(0.)),vec3(1./2.2)),1.);
}
"""
class Render:
 def __init__(self,w,h,quality):
  c=self.c=gl.create_standalone_context(require=430)
  print(c.info['GL_RENDERER'],w,h,flush=True)
  self.w=w;self.h=h
  ns=[8,12,16,24,32][quality]
  res=[1536,2048,2048,2304,2560][quality]
  g=self.g=c.program(vertex_shader=VERT,fragment_shader=(ROOT/'surface.glsl').read_text('utf8').replace('@NS@',str(ns)))
  if 'quality' in g:g['quality']=quality
  g['palette'].write(BANDS.tobytes())
  v=np.load(ROOT/'detail.npy',mmap_mode='r')
  self.mesh=c.buffer(v)
  self.vao=c.vertex_array(g,[(self.mesh,'3f 3f 1f','P','N','tag')])
  if 'maps' in g:self.maps=lights.make(c,g,self.mesh,ns,res)
  if 'coverage' in g:
   raw=np.load(ROOT/'volume.npy',mmap_mode='r')
   self.volume=c.texture3d(tuple(raw.shape[::-1]),1,raw,dtype='f1')
   self.volume.repeat_x=self.volume.repeat_y=self.volume.repeat_z=False
   self.volume.build_mipmaps()
   self.volume.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
   g['coverage']=5
   self.volume.use(5)
  self.fx=fx=c.program(vertex_shader=Q,fragment_shader=FX)
  self.quad=c.vertex_array(fx,[])
  self.buf=c.texture((w,h),4,dtype='f2');self.buf.repeat_x=self.buf.repeat_y=False
  self.rgb=c.framebuffer([self.buf],c.depth_renderbuffer((w,h)))
  self.sum=c.texture((w,h),4,dtype='f4');self.sum.repeat_x=self.sum.repeat_y=False
  self.acc=c.framebuffer([self.sum])
  self.copy=c.program(vertex_shader=Q,fragment_shader="#version 430\nin vec2 uv;out vec4 color;uniform sampler2D tex;void main(){color=texture(tex,uv);}")
  self.paste=c.vertex_array(self.copy,[])
  self.out=c.framebuffer([c.texture((w,h),4)])
 def draw(self,i,taps,shutter,cam=None):
  c=self.c; w=self.w;h=self.h
  self.acc.use();self.acc.clear(0,0,0,0)
  for j,(dx,dy,time_offset) in enumerate(positions(taps)):
   q=i+time_offset*shutter
   m,e=view(q,w,h,dx,dy,cam)
   self.g['eye']=tuple(e);self.g['vp'].write(np.ascontiguousarray(m.T).tobytes())
   if 'seed' in self.g:self.g['seed']=j
   self.rgb.use();self.rgb.clear(0,0,0,0,depth=1);c.enable_only(gl.DEPTH_TEST)
   self.vao.render()
   self.acc.use();self.buf.use(0);c.enable_only(gl.BLEND);c.blend_func=gl.ONE,gl.ONE
   self.paste.render(vertices=3)
  self.out.use();c.enable_only(0);self.sum.use(0);self.fx['gain']=1./taps;self.quad.render(vertices=3)
  return Image.frombytes('RGB',(w,h),self.out.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
cams=[
 (-40,32,-6,6.6,V(-13.7,-4.3,-.545),8.),(-20,29,-8,5.3,V(-12.1,-4.75,-.63),6.7),(-14,30,4,4.7,V(-11.1,-3.3,-.56),5.6),
 (-30,19,4,6.6,V(-15.,-3.25,-.52),9.),(-57,35,3,7.,V(-14.,-4.45,-.65),7.5),(-27,16,-5,3.6,V(-11.4,-4.,-.49),3.8),
 (8,30,-6,6.15,V(-14.,-3.49,-.52),6.),(46,27,3,5.5,V(-13.3,-4.7,-.53),5.7),(32,24,-5,4.2,V(-15.2,-3.2,-.52),5.5),
 (48,21,-5,3.4,V(-11.,-3.4,-.55),4.),(37,15,-5,3.2,V(-10.9,-3.5,-.49),4.5),(-18,14,-7,3.9,V(-11.5,-3.7,-.56),5.)
]
def main():
 a=argparse.ArgumentParser()
 a.add_argument('--set',default='look')
 a.add_argument('--width',type=int,default=840);a.add_argument('--taps',type=int,default=2)
 a.add_argument('--quality',type=int,default=0);a.add_argument('--views',action='store_true')
 a.add_argument('--keys',type=int,nargs='+')
 a.add_argument('--start',type=int,default=0);a.add_argument('--stop',type=int,default=119)
 a.add_argument('--shutter',type=float,default=.0675)
 args=a.parse_args()
 dst=ROOT/args.set;assert dst.resolve().is_relative_to(ROOT)
 dst.mkdir(exist_ok=True)
 w=args.width;h=round(w*1072/2560)
 st=Render(w,h,args.quality)
 keys=args.keys or (range(len(cams)) if args.views else range(args.start,args.stop))
 for k in keys:
  begin=time.monotonic();im=st.draw(k,args.taps,args.shutter,cams[k] if args.views else None)
  path=dst/('%04d.png'%k)
  im.save(path,compress_level=2)
  print(k,round(time.monotonic()-begin,3),flush=True)
 sw=554;sh=round(sw*h/w)
 sheet=Image.new('RGB',(sw*3,(sh+16)*math.ceil(len(keys)/3)))
 pen=ImageDraw.Draw(sheet)
 for j,k in enumerate(keys):
  x=j%3*sw;y=j//3*(sh+16)
  sheet.paste(Image.open(dst/('%04d.png'%k)).resize((sw,sh),Image.Resampling.LANCZOS),(x,y))
  pen.text((x+4,y+sh),str(k),fill='white')
 sheet.save(ROOT/(args.set+'.jpg'),quality=95,subsampling=0)
 if args.views:
  del st
  import gc
  gc.collect()
  st=Render(3840,1608,2)
  for k in [59,0,118,'static']:
   begin=time.monotonic()
   shot=st.draw(k if k!='static' else 59,16,args.shutter if k!='static' else 0.)
   shot.save(dst/('native_'+str(k)+'.png'),compress_level=1)
   print(k,round(time.monotonic()-begin,3),flush=True)
if __name__=='__main__':main()
