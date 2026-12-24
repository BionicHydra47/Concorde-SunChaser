"""Static world-space visibility integrated from sampled rectangular lights."""
from wing_mesh import *
SHADOWVERT="""#version 430
in vec3 P;
uniform mat4 zvp;
void main(){gl_Position=zvp*vec4(P,1.);}
"""
COMP="""#version 430
layout(local_size_x=16,local_size_y=16) in;
uniform sampler2D fromDepth;
uniform int layer;
layout(r32f,binding=0) writeonly uniform image2DArray target;
void main(){
 ivec2 p=ivec2(gl_GlobalInvocationID.xy);
 imageStore(target,ivec3(p,layer),vec4(texelFetch(fromDepth,p,0).r));
}
"""
def inverse(n):
 x=0;w=.5
 while n:
  x+=w*(n&1);n>>=1;w*=.5
 return x
def emitters(n):
 # The area axes deliberately run along the wing. Distant fill samples
 # are included to darken the recesses below the rib crossings.
 k=[[-.44,.45,.77],[.23,-.68,.64],[.96,.04,.16],[-.4,-.72,.39]]
 for i,axis in enumerate(k):
  z=unit(np.array(axis));x=unit(np.cross(z,Z));y=np.cross(z,x)
  for j in range(n):
   u=2*((j+.5)/n)-1;v=2*((inverse(j)+.5/n)%1.)-1
   if i==3:
    a=j*2.399963+.45;l=(j+.5)/n
    yield np.array([np.cos(a)*np.sqrt(1-l*l),np.sin(a)*np.sqrt(1-l*l),l])
   else:
    yield unit(z+x*u*[.34,.45,.057][i]+y*v*[.12,.29,.16][i])
def make(c,g,mesh,n,res):
 import moderngl as gl
 dep=c.depth_texture((res,res));dep.compare_func=''
 fbo=c.framebuffer([],dep)
 sm=c.texture_array((res,res,4*n),1,dtype='f4')
 sm.repeat_x=sm.repeat_y=False
 prog=c.program(vertex_shader=SHADOWVERT,fragment_shader='#version 430\nvoid main(){}')
 vao=c.vertex_array(prog,[(mesh,'3f 16x','P')])
 comp=c.compute_shader(COMP)
 comp['fromDepth']=3
 allv=[]
 center=V(-12.65,-4.6,-.54)
 c.enable_only(gl.DEPTH_TEST)
 for i,back in enumerate(emitters(n)):
  x=unit(np.cross(back,Z));y=np.cross(back,x)
  m=np.eye(4);m[:3,:3]=np.array([x/6.8,y/5.8,-back/15.])
  m[:3,3]=-m[:3,:3]@center
  allv.append(m.T)
  fbo.use();fbo.clear(depth=1)
  prog['zvp'].write(np.ascontiguousarray(m.T,'f').tobytes());vao.render()
  dep.use(3);sm.bind_to_image(0,read=False,write=True);comp['layer']=i;comp.run(res//16,res//16,1)
  c.memory_barrier()
 g['shadowView'].write(np.ascontiguousarray(allv,'f').tobytes())
 g['maps']=4
 sm.use(4)
 return sm
