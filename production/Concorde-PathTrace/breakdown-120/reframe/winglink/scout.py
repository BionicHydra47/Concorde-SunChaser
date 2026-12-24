from sources import *
from render import Render,gl,positions
import argparse
ENTRY=read(HERE.parent/'port/scout/E_airframe.json')
ENTRY=read(HERE.parent/'port/cameras.json')['options']['E_airframe']['camera']
def unitq(t):return min(1.,max(0.,float(t)))
def smooth(t):
 q=unitq(t)
 return q*q*(3.-2.*q)
def unitv(v):return v/np.linalg.norm(v)
def basis(cam):
 if cam=='E':return np.stack([ENTRY['right'],ENTRY['up'],-np.array(ENTRY['fw'])])
 a,b,c=np.deg2rad(cam)
 back=V(np.sin(a)*np.cos(b),-np.cos(a)*np.cos(b),np.sin(b))
 right=V(np.cos(a),np.sin(a),0);up=np.cross(back,right)
 return np.array([right*np.cos(c)-up*np.sin(c),up*np.cos(c)+right*np.sin(c),back])
B_END=basis(HERO_POSE[:3])
def interpolate(B,A,t):
 m=A@B.T
 theta=np.arccos(np.clip((np.trace(m)-1.)*.5,-1.,1.))
 if theta<.0001:return B
 K=(m-m.T)*(.5/np.sin(theta))
 return (np.eye(3)+np.sin(theta*t)*K+(1.-np.cos(theta*t))*(K@K))@B
def pose(k,option):
 if option in 'EFGH':
  return steady(k,option)
 t=k/59.
 u=smooth(t)
 v=1.-u
 if option=='A':
  c=basis('E')
  start=74.*2*ENTRY['scale']
  point=(np.array(ENTRY['cam'])+74.*np.array(ENTRY['fw']))
  length=74.
  d=.54*t+.46*u
  M=interpolate(c,B_END,smooth((k-9.)/50.))
  q=(1.-t)**3
 elif option=='B':
  c=basis([-11.,44.,8.]);start=27.
  point=V(-11.975,-4.7,-.015);length=36.
  d=.52*t+.48*u
  M=interpolate(c,B_END,u);q=v**1.8
 elif option=='C':
  c=basis([20.,23.,6.]);start=31.
  point=V(-10.5,-4.7,-.55);length=35.
  d=.45*t+.55*u
  M=interpolate(c,B_END,u);q=v
 elif option=='D':
  c=basis([37.,30.,-3.]);start=29.
  point=V(-10.35,-4.7,-.5);length=36.
  d=.50*t+.50*u
  M=interpolate(c,B_END,u);q=v
 else:raise ValueError(option)
 # Ease the last two beats as the macro camera takes over.
 d=1.-(1.-d)*(1.-.8*smooth((k-40.)/24.))
 h=HERO+q*(point-HERO)
 dist=length*(6.54/length)**d
 width=start*(5.38/start)**d
 eye=h+M[2]*dist
 return M,h,eye,dist,width
def steady(k,opt):
 # Full camera matching at +59 (the first macro frame), including nonzero velocity.
 t=unitq(k/59.)
 if opt=='E':
  lens=basis('E')
  start=74.*2*ENTRY['scale'];length=74.
  point=np.array(ENTRY['cam'])+74.*np.array(ENTRY['fw'])
  ease=.24
 elif opt=='F':
  lens=basis([-9.,29.,9.])
  point=V(-13.5,-5.8,-.45)
  start=28.;length=34.;ease=.58
 elif opt=='G':
  lens=basis([12.,33.,13.])
  point=V(-12.7,-5.45,-.42)
  start=28.;length=35.;ease=.58
 elif opt=='H':
  lens=basis([27.,34.,11.])
  point=V(-11.9,-5.3,-.35)
  start=30.;length=38.;ease=.62
 q=(k-59.)*(1.-.18*math.pi)/118.
 target=basis([44.-25.*q,30.-17.*q,-8.+6.*q])
 d=ease*t+(3.-2.*ease)*t**2+(ease-2.)*t**3
 m=smooth((k-4.)/55.) if opt=='E' else smooth(t)
 M=interpolate(lens,target,m)
 e=HERO+V(1.06,1.10,-.012)*q
 h=e+(point-e)*(1.-d)**(2.1 if opt=='E' else 1.5)
 dist=length*((6.54-3.18*q)/length)**d
 width=start*((5.38-2.58*q)/start)**d
 eye=h+M[2]*dist
 return M,h,eye,dist,width
def vp(k,option,w,h,x=0.,y=0.):
 B,focus,eye,d,width=pose(k,option)
 V=np.eye(4);V[:3,:3]=B;V[:3,3]=-B@eye
 n=.08;f=60. if k>46. else 180.
 P=np.array([[2*d/width,0,-2*x/w,0],[0,2*d*w/h/width,-2*y/h,0],[0,0,-(f+n)/(f-n),-2*f*n/(f-n)],[0,0,-1,0]])
 return (P@V).astype('f'),eye
def exterior():
 M,groups=cloud();layers=[]
 def push(g,tag):
  a=np.empty((len(g),3,14),'f')
  a[:,:,:6]=g[:,:18].reshape(-1,3,6)
  a[:,:,6:13]=g[:,None,18:25]
  a[:,:,13]=tag
  layers.append(a)
 for key,rec in groups.items():
  if key.startswith(('04','05')) and 'Starboard' in key:continue
  push(M[rec['first']:rec['first']+rec['n']],0)
 for i in range(715,741,2):
  tag=1 if i in [729,731,733] else (2 if i in [735,737,739] else 3)
  push(part(i),tag)
 for k in [0,81]:
  for i in [796,797,798,799,801]:
   tag=4 if i==798 else 5 if i<798 else 6
   push(part(k+i),tag)
 return np.concatenate(layers)
VERTEXT="""#version 430
uniform mat4 vp;
uniform float drop;
in vec3 P,N,color;
in vec4 attr;
in float group;
out vec3 p,n,albedo;
out vec4 props;
flat out int id;
void main(){
 id=int(group+.5);p=P;n=N;albedo=color;
 if(id>=4)p.z-=drop;
 props=attr;
 gl_Position=vp*vec4(p,1.);
}
"""
def travel(k,opt):
 if opt in ('A','E'):h=smooth((k-9)/31.)
 elif opt in 'FGH':h=smooth((k-1.)/39.)
 else:h=smooth((k-3)/35.)
 slide=smooth((k-4.)/18.)
 drop=slide*({'C':2.6,'D':4.75}.get(opt,0.))
 terminal=smooth((k-25.)/25.)
 return dict(strip=-18.5+16.8*h,slide=slide,drop=drop,terminal=terminal)
class Stage(Render):
 def __init__(self,w,h,quality):
  super().__init__(w,h,quality)
  c=self.c
  self.shell=s=c.program(vertex_shader=VERTEXT,fragment_shader=(HERE/'cut.glsl').read_text('utf8'))
  self.body=c.vertex_array(s,[(c.buffer(exterior()),'3f 3f 3f 4f 1f','P','N','color','attr','group')])
  self.gate=gate=c.program(vertex_shader=__import__('render').VERT,fragment_shader=(WING/'surface.glsl').read_text('utf8').replace('@NS@',str([8,12,16,24,32][quality])).replace('void main(){','''uniform float strip,terminal;
void main(){
 if(p.x>strip && terminal<.98)discard;
 if(p.y>-1.50 && terminal<.98)discard;''').replace('color=vec4(light,1.);','''float diff=p.x-strip;
 light+=vec3(.37,.115,.013)*exp(-diff*diff*8.)*(.25+max(0.,N.z));
 color=vec4(light,1.);'''))
  for name in ['shadowView','palette']:gate[name].write(self.g[name].read())
  gate['coverage']=5;gate['maps']=4
  self.front=c.vertex_array(gate,[(self.mesh,'3f 3f 1f','P','N','tag')])
 def drawlink(self,k,opt,taps=4,shutter=.10):
  c=self.c;w=self.w;h=self.h
  self.acc.use();self.acc.clear(0,0,0,0)
  for j,(dx,dy,dt) in enumerate(positions(taps)):
   t=k+dt*shutter
   projection,eye=vp(t,opt,w,h,dx,dy)
   settings=travel(t,opt)
   self.rgb.use();self.rgb.clear(0,0,0,0,depth=1);c.enable_only(gl.DEPTH_TEST)
   for g,shape in [(self.shell,self.body),(self.gate,self.front)]:
    if g is self.shell and t>=51.:continue
    if g is self.gate and settings['strip']<=-17.4:continue
    g['vp'].write(np.ascontiguousarray(projection.T).tobytes());g['eye']=tuple(eye)
    for name,x in settings.items():
     if name in g:g[name]=x
    shape.render()
   self.acc.use();self.buf.use(0);c.enable_only(gl.BLEND);c.blend_func=gl.ONE,gl.ONE
   self.paste.render(vertices=3)
  self.out.use();c.enable_only(0);self.sum.use(0);self.fx['gain']=1./taps;self.quad.render(vertices=3)
  return Image.frombytes('RGB',(w,h),self.out.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
def main():
 p=argparse.ArgumentParser()
 p.add_argument('--out',default='scout1')
 p.add_argument('--options',default='ABCD')
 p.add_argument('--keys',nargs='+',type=int,default=[0,11,20,31,43,53,58])
 p.add_argument('--width',type=int,default=960);p.add_argument('--taps',type=int,default=4)
 p.add_argument('--quality',type=int,default=0)
 a=p.parse_args()
 folder=(HERE/a.out).resolve();assert folder.parent==HERE
 folder.mkdir(exist_ok=True)
 w=a.width;h=round(w*1608/3840)
 st=Stage(w,h,a.quality)
 for opt in a.options:
  for k in a.keys:
   im=st.drawlink(k,opt,a.taps)
   im.save(folder/f'{opt}{k:02d}.png',compress_level=1)
   assert st.c.error=='GL_NO_ERROR'
   print(opt,k,flush=True)
 if len(a.keys)>1:boards(folder,a.options,a.keys)
def boards(folder,opts,keys):
 W=696;H=round(W*1608/3840)
 out=Image.new('RGB',(W*len(opts),len(keys)*(H+16)),'#081324')
 pen=ImageDraw.Draw(out)
 for i,opt in enumerate(opts):
  for j,k in enumerate(keys):
   im=Image.open(folder/f'{opt}{k:02d}.png')
   x=i*W;y=j*(H+16)
   out.paste(im.resize((W,H),Image.Resampling.LANCZOS),(x,y))
   pen.text((x+10,y+H+1),f'{opt}  F{416+k}',fill='#99b7d7')
 out.save(folder/'boards.jpg',quality=97,subsampling=0)
if __name__=='__main__':main()
