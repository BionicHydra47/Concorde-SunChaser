"""ATELIER 001 | 2.39:1 moving miniature studio. Local 5080, no interprocess viewers."""
import sys,time,json,os,argparse,math,subprocess,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'Rebuild-GPU/engine/runtime'))
import numpy as np,moderngl as gl
from PIL import Image
from math import sin,cos,pi
V=lambda *x:np.array(x,'f')
def unit(a):return np.array(a,'f')/np.linalg.norm(a)
def ease(x):
 x=np.clip(x,0,1)
 return x*x*x*(10+x*(6*x-15))
def step(a,b,x):return ease((x-a)/(b-a))
def pose(f):
 # right-facing 3/4 opening, shallow roll to rise over the airframe.
 e=step(32,101,f)-step(148,212,f)
 return 24+6*step(12,138,f)-2*step(147,229,f),17+11*step(12,120,f)-16*step(142,234,f),10+5*e,62+27*e-2*step(164,234,f),V(-.8,0,.57),140
def basis(az,el,roll):
 a,b,c=np.deg2rad([az,el,roll])
 back=V(sin(a)*cos(b),-cos(a)*cos(b),sin(b))
 r=V(cos(a),sin(a),0);u=np.cross(back,r)
 return np.array([r*cos(c)-u*sin(c),u*cos(c)+r*sin(c),back],'f')
def view(az,el,roll,width,at,dist,aspect,ortho=False):
 m=basis(az,el,roll);eye=at+m[2]*dist
 v=np.eye(4,dtype='f');v[:3,:3]=m;v[:3,3]=-m@eye
 n=max(.08,dist-width*.86);fa=dist+width*1.7
 proj=np.array([[2/width,0,0,0],[0,2*aspect/width,0,0],[0,0,-2/(fa-n),-(fa+n)/(fa-n)],[0,0,0,1]],'f')
 if not ortho:
  proj[:2]*=dist
  proj[2]=V(0,0,-(fa+n)/(fa-n),-2*fa*n/(fa-n));proj[3]=V(0,0,-1,0)
 return (proj@v).astype('f'),eye
def rotation(axis):
 a=np.linalg.norm(axis,axis=1,keepdims=True)
 n=axis/np.maximum(a,1e-9)
 z=np.zeros(len(axis));x,y,w=n.T
 k=np.stack([z,-w,y,w,z,-x,-y,x,z],1).reshape(-1,3,3)
 a=np.deg2rad(a)[:,:,None]
 return np.eye(3)+np.sin(a)*k+(1-np.cos(a))*(k@k)
class Rig:
 def __init__(self,folder):
  if folder is None:
   self.mesh=np.fromfile(R.parent/'concorde/editor/locked/CloudA/airframe/plane.bin','<f').reshape(-1,25)
   self.parts=[dict(name='Aircraft',n=len(self.mesh),move=np.zeros((3,3)),spin=[0]*3,pivot=[0]*3,wave=0)]
  else:
   self.parts=json.loads((folder/'rig.json').read_text('utf8'))['parts'];self.mesh=np.load(folder/'mesh.npy')
  m=self.mesh
  self.vertex=np.empty((len(m),3,14),'f')
  self.vertex[:,:,:6]=m[:,:18].reshape(-1,3,6)
  self.vertex[:,:,6:13]=m[:,None,18:]
  self.vertex[:,:,13]=np.repeat(np.arange(len(self.parts)),[p['n'] for p in self.parts])[:,None]
  self.moves,self.spins,self.pivots,self.wave=[np.array([p[k] for p in self.parts],'f') for k in ['move','spin','pivot','wave']]
 def calc(self,f):
  w=self.wave
  a=step(32+w*3,75+w*4,f)-step(173-w*4,213-w*3,f)
  b=step(55+w*6,91+w*4,f)-step(157-w*4,192-w*6,f)
  c=step(73+w*7,107+w*4,f)-step(141-w*4,180-w*5,f)
  off=(self.moves*np.stack([a,b,c],1)[:,:,None]).sum(1)
  m=np.tile(np.eye(4,dtype='f'),(len(self.parts),1,1))
  m[:,:3,:3]=rotation(self.spins*b[:,None])
  m[:,:3,3]=off+self.pivots-(m[:,:3,:3]@self.pivots[:,:,None])[:,:,0]
  return m
VBASE="""#version 430
in vec3 P;in float obj;
layout(std430,binding=1) readonly buffer T {mat4 tr[];};
uniform mat4 VP;
"""
VS=VBASE+"""
in vec3 N;in vec3 color;in vec4 attr;
out vec3 p,n,c,local;out vec4 mat;
void main(){
 mat4 m=tr[int(obj+.5)];
 p=(m*vec4(P,1)).xyz;local=P;
 n=mat3(m)*N;
 c=color;mat=attr;
 gl_Position=VP*vec4(p,1);
}
"""
DEP=VBASE+"""
void main(){gl_Position=VP*tr[int(obj+.5)]*vec4(P,1);}
"""
FS="""#version 430
in vec3 p,n,c,local;in vec4 mat;
uniform vec3 eye,sun;
uniform mat4 light;
uniform sampler2DShadow shadowTex;
out vec4 frag;
float sat(float f){return clamp(f,0.,1.);}
float pow5(float x){return x*x*x*x*x;}
const float PI=3.14159265;
float shadow(vec3 p,vec3 n,vec3 sun){
 vec3 q=(light*vec4(p+n*.022+sun*.011,1)).xyz*.5+.5;
 float x=0.;
 for(int i=0;i<12;i++){
  float a=float(i)*2.399963;vec2 d=vec2(cos(a),sin(a))*sqrt((float(i)+.5)/12.)*.00061;
  x+=texture(shadowTex,vec3(q.xy+d,q.z-.000028));
 }
 return x/12.;
}
float gate(float x,float centre,float h,float blur){
 return 1.-smoothstep(h-blur,h+blur,abs(x-centre));
}
vec3 studio(vec3 r,float w){
 vec3 a=vec3(.024,.036,.055)+vec3(.135,.183,.258)*max(0.,r.z);
 float l=smoothstep(-.12,.13,r.z);
 a+=vec3(.13,.145,.17)*exp(-abs(r.z+.04)*12.)*(.5+.5*l);
 vec3 d=normalize(vec3(.25,.86,.44));
 float w2=w*w;
 a+=vec3(1.,.71,.44)*6.*gate(dot(r,d),1.,.026,.021+w2*.16)*(.95-w*.42);
 a+=vec3(.75,.87,1.)*3.2*gate(r.z,.66,.093,.047+w2*.32)*gate(r.y,-.62,.26,.081+w2*.31);
 a+=vec3(.57,.74,1.)*3.45*gate(r.x,-.79,.095,.044+w2*.28)*gate(r.z,.33,.62,.09+w2*.22);
 a+=vec3(1.,.85,.65)*1.22*gate(r.x,.78,.041,.024+w2*.18)*gate(r.y,-.12,.46,.083+w2*.15);
 a+=vec3(.25,.4,.65)*.85*gate(r.z,-.66,.18,.09+w2*.33);
 return a;
}
vec3 lamp(vec3 N,vec3 V,vec3 L,vec3 f0,vec3 diff,float rough,float size){
 float nl=sat(dot(N,L)),nv=max(.005,dot(N,V));
 vec3 h=normalize(V+L);float nh=sat(dot(N,h)),vh=sat(dot(V,h));
 float alpha=max(.03,rough*rough)+size;float a2=alpha*alpha;
 float q=nh*nh*(a2-1.)+1.;
 float d=a2/(PI*q*q);
 float ggx=.5/max(.0003,nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2));
 return nl*(diff/PI+d*ggx*mix(f0,vec3(1.),pow5(1.-vh)));
}
void main(){
 vec3 V=normalize(eye-p);
 vec3 N=normalize(n);
 if(dot(N,V)<0.) N=-N;
 float nv=max(dot(N,V),.0001);float met=mat.x,rough=mat.y;
 vec3 f0=mix(vec3(.034+.049*mat.w),c,met);vec3 diff=c*(1.-met);
 vec3 R=reflect(-V,N);
 vec3 ambient=mix(vec3(.014,.022,.032),vec3(.16,.212,.29),.5+.5*N.z);
 vec3 base=diff*ambient;
 vec3 fres=mix(f0,vec3(.85),pow5(1.-nv));
 base+=studio(R,rough)*fres*(.93-.35*rough);
 vec3 L=normalize(vec3(-.62,-.57,.66));
 base+=lamp(N,V,L,f0,diff,rough,.24)*vec3(.36,.59,.85);
 base+=lamp(N,V,normalize(vec3(.89,-.23,.27)),f0,diff,rough,.18)*vec3(.29,.26,.215);
 float visibility=shadow(p,N,sun);
 base+=lamp(N,V,sun,f0,diff,rough,.075)*vec3(2.77,1.85,1.06)*visibility;
 float linearEdge=pow(1.-nv,2.4);
 float crown=exp(-pow((local.z-.42)*3.25,2.));
 float sweep=exp(-pow((p.x+.35*p.y+4.)*.071,2.));
 float w=sat(dot(vec3(.33),c));
 base*=mix(1.,.52,w*w);
 base+=fres*(.42+1.6*sweep)*vec3(.96,.79,.62)*crown*gate(R.y,-.68,.26,.26)*(.4+.5*met);
 base+=vec3(.43,.63,.96)*linearEdge*(.09+met*.43);
 base+=mat.z*c;
 frag=vec4(base,1);
}
"""
QUAD="""#version 430
out vec2 uv;
void main(){
 vec2 z=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
 uv=z;gl_Position=vec4(z*2.-1.,0.,1.);
}
"""
POST="""#version 430
in vec2 uv;
uniform sampler2D beauty,depthTex;
uniform vec2 res;
uniform float width;
uniform int transparent;
out vec4 frag;
float sat(float x){return clamp(x,0.,1.);}
vec3 film(vec3 x){
 float a=2.51,b=.03,c=2.43,d=.59,e=.14;
 return clamp(x*(a*x+b)/(x*(c*x+d)+e),0.,1.);
}
float ao(float d){
 vec2 pitch=1./res;float sum=0.;
 for(int i=0;i<18;i++){
  float a=2.39996*float(i);
  float rad=.033+pow((float(i)+.5)/18.,1.56)*.88;
  float z=texture(depthTex,uv+vec2(cos(a),sin(a))*pitch*rad*res.x/width).r;
  float h=(d-z)*width*2.;
  sum+=smoothstep(.018,.123,h)*(1.-smoothstep(.65,2.35,h))*smoothstep(.07,.8,h/rad);
 }
 return 1.-.99*sum/18.;
}
void main(){
 vec4 s=texture(beauty,uv);
 vec2 q=(uv-.5)*vec2(1.28,1.);
 vec3 bg=vec3(.0021,.0047,.0092)+vec3(.014,.025,.039)*exp(-5.4*dot(q-vec2(.14,.25),q-vec2(.14,.25)));
 bg+=vec3(.005,.006,.008)*exp(-18.*pow(q.y+.38,2.));
 vec3 b=bg;
 if(s.a>.5)b=s.rgb*ao(texture(depthTex,uv).r);
 b*=1.04-.38*dot(q,q);
 vec3 outc=pow(film(b*.88),vec3(.45454545));
 frag=vec4(outc,transparent!=0?s.a:1.);
}
"""
def matrix(p,n,m):p[n].write(np.ascontiguousarray(m.T,'f').tobytes())
class Stage:
 def __init__(self,rig,size,shadow=4096):
  c=self.ctx=gl.create_standalone_context(require=430)
  self.rig=rig;self.size=size
  print('GPU',c.info['GL_RENDERER'],size,len(rig.mesh),'tris',flush=True)
  assert 'RTX 5080' in c.info['GL_RENDERER']
  self.vbo=c.buffer(rig.vertex)
  self.transforms=c.buffer(reserve=64*len(rig.parts));self.transforms.bind_to_storage_buffer(1)
  self.depthp=c.program(vertex_shader=DEP,fragment_shader='#version 430\nvoid main(){}')
  self.gpu=c.program(vertex_shader=VS,fragment_shader=FS)
  self.fx=c.program(vertex_shader=QUAD,fragment_shader=POST)
  self.depthv=c.vertex_array(self.depthp,[(self.vbo,'3f 40x 1f','P','obj')])
  self.vao=c.vertex_array(self.gpu,[(self.vbo,'3f 3f 3f 4f 1f','P','N','color','attr','obj')])
  self.quad=c.vertex_array(self.fx,[])
  self.shadow=c.depth_texture((shadow,shadow));self.shadow.repeat_x=self.shadow.repeat_y=False
  self.shadow.filter=gl.LINEAR,gl.LINEAR;self.shadow.compare_func='<='
  self.smap=c.framebuffer(depth_attachment=self.shadow)
  self.beauty=c.texture(size,4,dtype='f2');self.z=c.depth_texture(size)
  self.z.compare_func='';self.z.filter=gl.NEAREST,gl.NEAREST;self.z.repeat_x=self.z.repeat_y=False
  self.obj=c.framebuffer([self.beauty],self.z)
  self.out=c.simple_framebuffer(size,components=4)
  self.gpu['shadowTex']=0;self.fx['beauty']=1;self.fx['depthTex']=2;self.fx['res']=size
 def draw(self,f,alpha=False,config=None):
  c=self.ctx;vp=pose(f) if config is None else config
  w,h=self.size
  v,eye=view(*vp,w/h)
  L,leye=view(145,43,0,90,V(0,0,0),125,1,True)
  m=self.rig.calc(f)
  self.transforms.write(np.ascontiguousarray(m.transpose(0,2,1)).tobytes())
  self.smap.use();self.smap.clear(depth=1);c.enable_only(gl.DEPTH_TEST)
  matrix(self.depthp,'VP',L);self.depthv.render()
  self.obj.use();self.obj.clear(0,0,0,0,depth=1)
  self.shadow.use(0);matrix(self.gpu,'VP',v);matrix(self.gpu,'light',L)
  self.gpu['eye']=tuple(eye);self.gpu['sun']=tuple(unit(leye));self.vao.render()
  self.out.use();c.disable(gl.DEPTH_TEST);self.beauty.use(1);self.z.use(2)
  self.fx['width']=float(vp[3]);self.fx['transparent']=int(alpha);self.quad.render(vertices=3)
  raw=self.out.read(components=4,alignment=1)
  img=Image.frombytes('RGBA',self.size,raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
  return img if alpha else img.convert('RGB')
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('out');ap.add_argument('--rig');ap.add_argument('--frames',type=int,nargs='+',default=[12])
 ap.add_argument('--width',type=int,default=1280);ap.add_argument('--ss',type=int,default=2)
 ap.add_argument('--alpha',action='store_true');ap.add_argument('--video',type=int,nargs=2)
 ap.add_argument('--cam',type=float,nargs=8);ap.add_argument('--shadow',type=int,default=4096)
 a=ap.parse_args();dest=R/a.out;dest.mkdir(exist_ok=True,parents=True)
 size=a.width,round(a.width*1072/2560)
 rig=Rig(R/a.rig if a.rig else None)
 st=Stage(rig,tuple(q*a.ss for q in size),a.shadow)
 cfg=None if not a.cam else (*a.cam[:4],np.array(a.cam[4:7]),a.cam[7])
 video=None; t=time.perf_counter()
 if a.video:
  video=subprocess.Popen(['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s','%dx%d'%size,'-r','24','-i','-','-an','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-preset','fast','-threads','4','-crf','14','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(dest/'motion.mp4')],stdin=subprocess.PIPE)
 for frame in (range(*a.video) if a.video else a.frames):
  img=st.draw(frame,a.alpha,cfg)
  if a.ss!=1:img=img.resize(size,Image.Resampling.LANCZOS)
  if not video or frame in a.frames:img.save(dest/('%03d%s.png'%(frame,'-alpha' if a.alpha else '')))
  if video:video.stdin.write(img.tobytes())
  if frame%24==0 or not video:print(frame,round(time.perf_counter()-t,2),flush=True)
 if video:video.stdin.close();assert video.wait()==0
if __name__=='__main__':main()

