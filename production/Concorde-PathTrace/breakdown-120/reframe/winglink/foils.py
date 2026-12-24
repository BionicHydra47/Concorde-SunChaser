"""Read-only source mesh. The intact nose, registration and mission windows are from CloudA."""
from rail import *
from scout import VERTEXT,exterior
import lights
import moderngl as gl
ATLAS="""uniform sampler2DArray outerMaps;
uniform mat4 lightMatrices[NS];
float shade(vec3 P,vec3 N){
 float sum=.0001,total=.0001;
 float dx=40./float(textureSize(outerMaps,0).x);
 for(int i=0;i<NS;i++){
  vec3 p=(lightMatrices[i]*vec4(P+N*.88*dx,1.)).xyz*.5+.5;
  float z=textureLod(outerMaps,vec3(p.xy,float(i)),0.).r;
  float a=smoothstep(-dx*1.43,dx*.31,(z-p.z)*100.);
  float incidence=-50.*(lightMatrices[i]*vec4(N,0.)).z;
  float factor=smoothstep(.12,.70,incidence);
  sum+=factor*(any(greaterThan(abs(p.xy-.5),vec2(.499)))?1.:a);
  total+=factor;
 }
 return (.46+.54*smoothstep(0.,.64,total/float(NS)))*(sum/total);
}
float grain(vec2 p) {
 vec3 t=fract(p.xyx*vec3(.1191,.1258,.1071));
 t+=dot(t,t.yzx+22.8);
 return fract((t.x+t.z)*t.y)-.5;
}
float flecks(vec2 uv){
 vec2 b=floor(uv),t=fract(uv);
 t=t*t*(3.-2.*t);
 return mix(mix(grain(b),grain(b+vec2(1.,.0)),t.x),mix(grain(b+vec2(.0,1.)),grain(b+vec2(1.,1.)),t.x),t.y);
}
"""
class Airframe:
 def __init__(self,c,n=20,res=2560):
  f=(HERE/'cut.glsl').read_text('utf8')
  f=f.replace('void main(){',ATLAS.replace('NS',str(n))+'\nvoid main(){')
  f=f.replace('if(id==0 && terminal>0.99)discard;','')
  f=f.replace('v*=1.-.59*terminal;','v*=1.-.42*terminal;')
  f=f.replace('v+=vec3(.44,.151,.033)*q*.23;','v+=vec3(.29,.126,.049)*q*.068;')
  f=f.replace('v+=gold*.055','v+=gold*.023')
  f=f.replace('1.65*bell(t*25.0)','1.08*bell(t*31.0)')
  f=f.replace('*.9*bell(t*73.)','*.63*bell(t*77.)')
  f=f.replace('if(id==1){','''float ao=shade(p,N);
  v*=.326+.674*ao;
  vec2 mech=vec2(p.x+.18*p.z,p.y+p.z*1.11);
  float textureGrain=flecks(mech*vec2(82.,113.))*sat(1.58-length(fwidth(mech))*85.);
  v*=1.+.017*flecks(mech*vec2(7.,9.))+.051*textureGrain;
  if(id==0)v*=1.07;
  if(id==5)v*=1.13;
  v*=.83;
  v*=vec3(.986,1.,1.022);
  if(id==1){''')
  self.g=g=c.program(vertex_shader=VERTEXT,fragment_shader=f)
  geo=exterior();self.mesh=c.buffer(geo)
  self.vao=c.vertex_array(g,[(self.mesh,'3f 3f 3f 4f 1f','P','N','color','attr','group')])
  dep=c.depth_texture((res,res));dep.compare_func=''
  fb=c.framebuffer([],dep)
  sm=self.maps=c.texture_array((res,res,n),1,dtype='f4')
  sm.repeat_x=sm.repeat_y=False
  prog=c.program(vertex_shader=lights.SHADOWVERT,fragment_shader='#version 430\nvoid main(){}')
  vao=c.vertex_array(prog,[(self.mesh,'3f 44x','P')])
  copy=c.compute_shader(lights.COMP)
  copy['fromDepth']=3
  allv=[]
  centre=V(-12.2,-5.4,-.37)
  c.enable_only(gl.DEPTH_TEST)
  for i in range(n):
   u=(i+.5)/n
   a=math.tau*(i*.61803398875+.02)
   z=.30+.69*u
   r=np.sqrt(1.-z*z)
   back=unit(V(r*np.cos(a)-.22,r*np.sin(a)+.16,z))
   x=unit(np.cross(back,Z));y=np.cross(back,x)
   m=np.eye(4)
   m[:3,:3]=[x/21.,y/19.,-back/50.]
   m[:3,3]=-m[:3,:3]@centre
   allv.append(m.T)
   fb.use();fb.clear(depth=1)
   prog['zvp'].write(np.ascontiguousarray(m.T,'f').tobytes());vao.render()
   dep.use(3);sm.bind_to_image(0,read=False,write=True)
   copy['layer']=i;copy.run(res//16,res//16,1);c.memory_barrier()
  g['lightMatrices'].write(np.ascontiguousarray(allv,'f').tobytes())
  g['outerMaps']=6
  sm.use(6)
