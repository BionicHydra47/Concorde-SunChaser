"""Integer render IDs for the exact pixel bounds of the two engine outlets and cap."""
from rail import *
from scout import exterior,gl
from closeup import bodycount
W,H=3840,1608
VERT="""#version 430
uniform mat4 vp;
in vec3 P;
in float obj;
flat out int tag;
out vec3 p;
void main(){p=P;tag=int(obj+.5);gl_Position=vp*vec4(p,1.);}
"""
MASK="""#version 430
flat in int tag;
in vec3 p;
uniform float strip;
out uint ident;
void main(){
 if((tag==1||tag==2||tag==6||tag==4)&&p.x<strip)discard;
 if(tag>=100&&p.x>strip)discard;
 uint code=0u;
 if(tag==5&&p.x<-18.102)code=p.y>-4.927?1u:2u;
 if(tag==1)code=3u;
 if(tag==109 && abs(p.x+10.84)<.0301 && p.y< -5.135 && p.y> -5.598 && p.z>-.422)code=4u;
 if(tag==103&&abs(p.x+10.84)<.009 && abs(p.y+5.36749)<.009&&abs(p.z+.36472)<.006)code=5u;
 ident=code;
}
"""
def draw():
 c=gl.create_standalone_context(require=430)
 print(c.info['GL_RENDERER'])
 p=c.program(vertex_shader=VERT,fragment_shader=MASK)
 outer=exterior()
 enc=lambda g:np.ascontiguousarray(g[:,:,[0,1,2,-1]])
 a=enc(outer)
 d=np.load(WING/'detail.npy',mmap_mode='r')
 b=enc(d);b[:,:,3]+=100.
 va=c.vertex_array(p,[(c.buffer(a),'3f 1f','P','obj')])
 vb=c.vertex_array(p,[(c.buffer(b),'3f 1f','P','obj')])
 f=c.framebuffer([c.texture((W,H),1,dtype='u1')],c.depth_renderbuffer((W,H)))
 c.enable_only(gl.DEPTH_TEST)
 first=3*bodycount()
 for i in range(59):
  f.use();f.clear(0.,0.,0.,0.,depth=1.)
  m,_=matrix(i)
  p['vp'].write(np.ascontiguousarray(m.T,'f').tobytes())
  p['strip']=strip(i)
  if i<50:va.render()
  vb.render(first=first if i<50 else 0,vertices=vb.vertices-first if i<50 else vb.vertices)
  pix=np.frombuffer(f.read(components=1,dtype='u1',alignment=1),'u1').reshape(H,W)[::-1]
  assert c.error=='GL_NO_ERROR'
  yield i,pix
def main():
 dest=HERE/'masks';dest.mkdir(exist_ok=True)
 for i,pix in draw():
  Image.fromarray(pix).save(dest/f'{i:04}.png',compress_level=1)
  if i%8==0:print(i,np.bincount(pix.ravel(),minlength=6),flush=True)
if __name__=='__main__':main()
