from pathlib import Path
import sys,time,math,os,concurrent.futures as cf
sys.dont_write_bytecode=True
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import orbitD as orbit
from orbitD import gl,read,uniform
from math import sin,cos,pi
F=Path('C:/Windows/Fonts')
def letter(dst,s,box,font='STKAITI.TTF',col=224,w=2):
 f=ImageFont.truetype(str(F/font),260)
 if font=='NotoSerifSC-VF.ttf': f.set_variation_by_axes([805])
 tmp=Image.new('L',(int(f.getlength(s))+300,550))
 ImageDraw.Draw(tmp).text((90,369),s,font=f,fill=255,stroke_width=w,anchor='ls')
 g=tmp.crop(tmp.getbbox()).resize((box[2]-box[0],box[3]-box[1]),Image.Resampling.LANCZOS)
 dst.paste(col,box,g)
def place():
 im=Image.new('L',(1712,1200))
 letter(im,'地 面',(315,102,1344,421),w=6)
 letter(im,'机 上',(330,662,1351,964),w=6)
 letter(im,'协 和  001',(408,1010,1294,1151),'simsun.ttc',211,6)
 return im
def mark():
 im=Image.new('L',(4096,256));d=ImageDraw.Draw(im)
 for j in range(16):
  x=j*256+128;d.polygon([(x,47),(x-16,22),(x+16,22)],fill=177)
  d.text((x,143),f'{j+1:02}',font=ImageFont.truetype(str(F/'courbd.ttf'),118),fill=209,anchor='mm')
 return im
def noise():
 r=np.random.default_rng(327);n=2048;f=r.normal(127,24,(n,n)).astype('f')
 for x,y,k in [(520,1510,9.),(881,228,4.),(366,214,6.),(43,51,6.),(7,12,5.9)]:
  f+=np.asarray(Image.fromarray(r.standard_normal((y,x),dtype=np.float32)).resize((n,n),Image.Resampling.BICUBIC))*k
 p=Image.fromarray(np.uint8(np.clip(f,0,255)));d=ImageDraw.Draw(p)
 for k in range(350):
  x,y=r.uniform(0,n,2);ext=r.exponential(1.8);d.ellipse((x,y,x+ext,y+ext*.84),fill=int(r.uniform(67,201)))
 for k in range(41):
  x,y=r.uniform(0,n,2);a=r.normal(0,.052);h=r.uniform(7,272)
  d.line([(x+j*a,y+j*.023+sin(j/14.)*.28) if k%3==0 else (x+j,y+j*a+.39*cos(j/21.)) for j in range(round(h))],fill=int(r.uniform(102,213)),width=1)
 return p
def tex(ctx,p,index,repeat=False):
 t=ctx.texture(p.size,len(p.getbands()),p.tobytes());t.build_mipmaps();t.repeat_x=t.repeat_y=repeat;t.use(index);return t
def sunplates(ctx):
 sz=2048
 sky=orbit.SKY.replace('float a=atan(p.y,p.x);','float a=atan(p.y,p.x);').replace('vec2 m=p-vec2(.0114+t*.00059,.0117);','vec2 m=p-vec2(.013,.0117)+normalize(vec2(.786,-.611))*beat;')
 sky=sky.replace('color=vec4(sky,1.);','''float face=ss(-.0027,.0027,g)*(1.-ss(.998,1.003,r));
 float contact=ss(.064,.107,beat);
 float scatter=exp(-abs(length(p-vec2(.752,-.657)))*5.0);
 float spill=exp(-abs(p.y+.657)*61.-abs(p.x-.752)*1.93)*contact;
 sky=sky*(1.-contact*.846)+vec3(1.,.86,.72)*(face*9.+(.61*scatter+.26*spill)*contact+beat*.13);
 color=vec4(sky,1.);''')
 prog=ctx.program(vertex_shader=read(23,'quad'),fragment_shader=sky)
 quad=ctx.vertex_array(prog,[])
 outs=[]
 for j,b in enumerate((.0,.091,.235,.571)):
  t=ctx.texture((sz,sz),4,dtype='f2');fb=ctx.framebuffer([t]);fb.use()
  uniform(prog,dim=(sz,sz),slot=1.,secs=1.,beat=b,scale=.0189,fw=(0.,0.,1.),sun=(0.,0.,1.),right=(1.,0.,0.),up=(0.,1.,0.),cam=(0.,0.,-8000.))
  quad.render(vertices=3);t.build_mipmaps();t.repeat_x=t.repeat_y=False;t.use(j);outs.append(t)
 return outs
FS=r'''#version 430
uniform sampler2D dark,diamond,edgeSun,exitSun,stick,grain,stamp;
uniform float tick;
uniform vec2 dim;
in vec2 U;out vec4 color;
float ss(float a,float b,float t){return smoothstep(a,b,t);}
float h(vec2 p){return fract(52.982*(fract(.06711056*p.x+.00583715*p.y)));}
mat2 turn(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
float box(vec2 p,vec2 b,float r){vec2 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}
float gray(vec3 v){return dot(v,vec3(.239,.667,.094));}
float ink(float x){return max(.0,min(1.,x));}
vec3 screen(vec2 p,float t){
 float open=ss(11.,61.,t);
 float take=ss(121.,184.,t);
 float fade=ss(172.,236.,t);
 float width=.722+3.894*open-2.05*take-1.566*fade;
 float x=.5+.501*ss(10.,71.,t)+.297*ss(69.,101.,t)+1.40*ss(77.,134.,t)+8.53*ss(101.,197.,t)+1.089*ss(157.,236.,t);
 float y=.444-.466*ss(11.,61.,t)+.457*ss(117.,174.,t)+.0647*fade;
 float ang=-.048*open+.097*ss(69.,167.,t)-.049*fade;
 float tilt=.29*open-.29*fade;
 float d=1.+p.y*tilt*.79-p.x*tilt*.1;
 vec2 q=vec2(x,y)+turn(ang)*p*width*vec2(1.,1.+tilt*.087)/d;
 vec2 ref=q;
 float rib=textureLod(grain,q*vec2(.039,.35),2.7).r;
 float spec=exp(-pow(abs(q.x+q.y*1.46-2.4)*.69,2.0));
 float soft=textureLod(grain,q*vec2(.22,.26),2.4).r;
 float fibre=textureLod(grain,q*vec2(.29,.31),0.).r;
 vec3 lamp=vec3(.97,.881,.721)*(.66+.20*soft+.061*spec+.143*rib+.086*fibre);
 float ledge=exp(-abs(abs(q.y)-.997)*57.);
 lamp*=vec3(.991,.979,.958)*(1.-.241*ledge);
 lamp*=.91+.073*sin(q.x*.83+q.y*.3)+.054*cos(q.x*.76);
 float wobble=.013*sin(q.x*1.5);
 float top=step(q.y,.0);
 float rawY=mix(.444,-.444,top);
 float tight=ss(175.,229.,t);
 q.y+=mix(.0043*(q.x-.5)+wobble,-.012*(q.x-.5)-.002,top)*(1.-tight);
 q.y-=rawY;
 float curl=top*ss(4.37,5.15,q.x);q.x+=curl*curl*.041;
 q.y+=curl*curl*.115;
 float left=-.89;
 float right=mix(13.89,5.015,top)-q.y*.047*top;
 float bound=max(max(left-q.x,q.x-right),abs(q.y)-.396);
 float px=max(.00015,width/dim.x);
 float surface=1.-ss(-px,px,bound);
 float stripShadow=exp(-max(.0,bound)*(36.-23.*curl))*(.33+.154*curl);
 vec3 bg=lamp*(1.-stripShadow);
 float reg=ref.x-2.51-.021*ref.y-.0022*cos(27.*ref.y)-.0027*(fibre-.5);
 float pencil=(1.-ss(.0045,.008,abs(reg)))*(1.-ss(.213,.222,abs(ref.y)));
 float needle=1.-ss(.002,.006,abs(abs(ref.y)+.003*sin(120.*reg)+abs(reg)*.108-.203));
 needle*=1.-ss(.034,.043,abs(reg));
 float red=min(1.,max(needle,pencil))*(.58+.34*fibre);
 vec3 oxide=vec3(.646,.196,.087);
 if(surface<.0001)return mix(bg,oxide,red);
 float dist=abs(q.y);
 float n=floor(q.x);vec2 fp=vec2(fract(q.x)-.5,q.y);
 float nd=h(vec2(n+3.52,top+3.));
 float dy=(nd-.5)*.025*(1.-tight);
 vec2 uv=turn(.205*(nd-.5)*(1.-tight))*vec2(fp.x-dy*.64,fp.y+dy);
 uv=(uv*(1.+.125*(nd-.5)*(1.-tight)))*vec2(1.,-1.)+.5;
 float dev=mod(q.x,.125)-.0625;
 float hbox=box(vec2(dev,dist-.350),vec2(.0286,.0202),.0046);
 float holes=1.-ss(-px,px,hbox);
 vec3 base=vec3(.061,.037,.029)+vec3(.026,.013,.007)*soft;
 float number=textureLod(stamp,vec2((n+ink((fp.x+.455)*5.7))/16.,ink((fp.y+.325)*34.)),.55).r;
 base+=vec3(.89,.47,.17)*number*.81;
 float gate=1.-ss(-px,px,box(fp,vec2(.4835,.292),.011));
 float zblur=abs(p.y-.018+.19*p.x)*ss(2.,57.,t)*(1.-tight);
 float lod=max(.01,log2(width*2048./dim.x))+.14+zblur*2.4;
 float aperture=gray(textureLod(dark,uv,lod).rgb);
 if(top>.5&&n>1.5){
  if(n<2.5)aperture=gray(textureLod(diamond,uv,lod).rgb);
  else if(n<3.5)aperture=gray(textureLod(edgeSun,uv,lod).rgb);
  else aperture=gray(textureLod(exitSun,uv,lod).rgb);
 }
 float var=.56+.83*nd;
 float emul=pow(aperture*var/(aperture*var+.18),.625);
 emul*=1.-.62*dot(fp,fp);
 float scratch=.072*(fibre-.5)+.016*(soft-.5);
 vec3 frame=vec3(.031,.030,.032)+vec3(.97,.935,.84)*(emul+scratch);
 frame*=vec3(1.,1.,1.)*mix(.99, .90,top);
 if(top>.5&&n>1.5){
  float burst=exp(-length((uv-vec2(.594,.426))*vec2(.90,1.04))*12.2);
  float line=exp(-abs(uv.y-.426)*141.-abs(uv.x-.594)*3.);
  float wash=exp(-length(uv-vec2(.61,.43))*2.94);
  if(n<2.5){frame+=vec3(.55,.41,.286)*(1.24*burst+.26*line);}
  else if(n<3.5){frame+=vec3(1.,.872,.63)*(.12+wash*.38+burst*.39+.25*line);}
  else{frame+=vec3(1.,.936,.816)*(.395+wash*.31+line*.15);frame*=.887;}
 }
 float edgeBurn=exp(-abs(fp.x-.472)*79.)*(.88+.116*fibre);
 frame+=vec3(.033,.015,.005)*edgeBurn;
 frame+=vec3(1.,.51,.23)*.046*pow(max(.0,abs(fp.y)*3.52),12.);
 frame+=vec3(.037,.034,.033)*smoothstep(.406,.51,abs(fp.x));
 
 base=mix(base,frame,gate*step(.0,n));
 base+=vec3(.034,.034,.036)*(spec+.15*rib+.18*soft);
 base+=vec3(.064,.031,.029)*curl*curl;
 base+=vec3(.104,.104,.097)*exp(-abs(bound)*391.);
 base*=.985+.026*fibre;
 base=mix(base,lamp*(.90+.075*rib),holes);
 vec2 lp=turn(mix(.014,-.023,top))*(q-vec2(-.39,.0));
 float tape=box(lp,vec2(.504,.215),.006);
 tape+=.008*(fibre-.5);
 if(tape<.035){
  float tint=textureLod(stick,vec2(lp.x+.5,(lp.y/.425+.5)*.5+(1.-top)*.5),max(0.,lod-.7)).r;
  vec3 slip=vec3(.938,.82,.654)*(.871+.152*soft+.089*(fibre-.5));
  slip=mix(slip,vec3(.082,.061,.068),ink(tint*1.22));
  base*=1.-.37*exp(-max(.0,tape)*100.);
  base=mix(base,slip,1.-ss(-px,px,tape));
 }
 vec3 col=mix(mix(bg,base,surface),oxide,red);
 if(t>205.){
  float s=ss(205.,235.,t);
  
  vec2 uvSky=vec2(q.x-12.,.5-q.y);
  vec3 A=textureLod(dark,uvSky,.13).rgb;
  A*=1.05*(1.-.73*dot(p*vec2(1.,2.388),p*vec2(1.,2.388)));
  A=(A*(2.51*A+.03))/(A*(2.43*A+.59)+.14);
  float lum=gray(A);A=mix(vec3(lum),A,.87);
  A=pow(max(A,vec3(.0)),vec3(1./2.32));
  col=mix(col,mix(vec3(.021,.031,.051),vec3(1.,.989,.972),A),s);
 }

 return col;
}
void main(){
 vec2 p=(vec2(U.x,1.-U.y)-.5)*vec2(1.,dim.y/dim.x);
 vec3 col=vec3(.0);
 for(int i=0;i<5;i++)col+=.2*screen(p,tick+.089*(float(i)-2.));
 float vig=max(0.,1.-2.22*dot(p,p));
 col*=mix(.66+.34*vig,1.,ss(209.,236.,tick));
 float fringe=length(p-vec2(.0,.003));
 float first=ss(.0,5.,tick);
 float aperture=.028+.59*first;
 float outLight=exp(-pow((fringe-aperture)*31.,2.));
 col=mix(vec3(.021,.026,.04),col,1.-ss(aperture-.066,aperture+.06,fringe));
 col+=vec3(.24,.192,.139)*outLight*(1.-first);
 float grainy=h(gl_FragCoord.xy+tick*vec2(35.,63.))+h(gl_FragCoord.yx+tick*vec2(84.,9.))-1.;
 col+=vec3(.019)*grainy;
 color=vec4(col,1.);
}'''
def run(width,dirname,draft=False):
 W=width;H=int(W*67/160)
 ctx=gl.create_standalone_context(require=430);assert '5080' in ctx.info['GL_RENDERER']
 print(ctx.info['GL_RENDERER'],W,H,flush=True)
 dst=Path(dirname);dst.mkdir(exist_ok=True)
 t0=time.perf_counter()
 prog=ctx.program(vertex_shader=read(23,'quad'),fragment_shader=FS)
 v=ctx.vertex_array(prog,[])
 tx=sunplates(ctx)
 for j,p in enumerate((place(),noise(),mark())):tx.append(tex(ctx,p,4+j,j==1))
 uniform(prog,dark=0,diamond=1,edgeSun=2,exitSun=3,stick=4,grain=5,stamp=6,dim=(W,H))
 fb=ctx.simple_framebuffer((W,H));fb.use()
 markers=[0,6,20,43,61,82,96,112,125,135,148,161,183,198,219,236]
 thumb=Image.new('RGB',(4*428,4*197));d=ImageDraw.Draw(thumb)
 jobs=[]
 with cf.ThreadPoolExecutor(max_workers=3) as pool:
  for f in markers if draft else range(237):
   uniform(prog,tick=float(f));v.render(vertices=3)
   im=Image.frombytes('RGB',(W,H),fb.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
   if f in markers:
    n=markers.index(f);x=n%4*428;y=n//4*197
    thumb.paste(im.resize((426,178),Image.Resampling.LANCZOS),(x,y));d.text((x,y+178),str(f))
   jobs.append(pool.submit(im.save,dst/f'f{f:04}.png',compress_level=1))
   if len(jobs)>8:jobs.pop(0).result()
   if f%24==0:print(f,round(time.perf_counter()-t0,2),flush=True)
  for j in jobs:j.result()
 thumb.save(dst/'proof.jpg',quality=94)
 ctx.release()
if __name__=='__main__':run(int(sys.argv[1]),sys.argv[2],'proof' in sys.argv)

