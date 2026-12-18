import sys,math,time,os
sys.dont_write_bytecode=True
from focalC import gl,read,uniform,tex,noise,letter
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from math import sin,cos,pi
font='NotoSerifSC-VF.ttf'
def result():
 im=Image.new('RGB',(2140,1610),(248,245,234));d=ImageDraw.Draw(im)
 ink=(32,29,26); pen=(31,39,49); mark=(149,53,36);lead=(67,59,54)
 letter(im,'1973 年 6 月 30 日',(84,36,1015,142),'simsun.ttc',lead,5)
 letter(im,'协和 001',(1509,36,2031,145),'simsun.ttc',lead,4)
 d.line((77,210,2048,210),fill=ink,width=7)
 d.line((80,231,2048,231),fill=ink,width=3)
 for j,c in enumerate('协和逐日'):
  x=90+j*499;letter(im,c,(x,283,x+432,685),font,ink,2)
 d.line((78,753,2045,753),fill=ink,width=4)
 letter(im,'地面全食最长',(95,843,1113,997),'simsun.ttc',ink,7)
 letter(im,'7',(1267,809,1384,1000),'timesbd.ttf',ink,1)
 letter(im,'分',(1414,849,1566,997),'simsun.ttc',ink,6)
 letter(im,'04',(1602,809,1866,1000),'timesbd.ttf',ink,1)
 letter(im,'秒',(1896,849,2046,997),'simsun.ttc',ink,6)
 letter(im,'机上全食',(86,1233,815,1406),'simsun.ttc',ink,7)
 letter(im,'74',(938,1081,1549,1502),'timesbd.ttf',pen,0)
 letter(im,'分钟',(1616,1226,2041,1413),'simsun.ttc',pen,6)
 # uneven china-marker line on a dry archive slip
 rr=np.random.default_rng(73)
 for n in range(11):
  a=[]
  for j in range(121):
   u=j/120.;x=895+1111*u+rr.normal(0,1.8);y=1551-52*u+48*u*u*.69+sin(u*4)*12+rr.normal(0,1.6)
   a.append((x,y+n*1.32))
  d.line(a,fill=mark,width=2)
 return im
def foot():
 im=Image.new('L',(1780,140))
 letter(im,'F–WTSS    /    CONCORDE 001',(22,32,906,103),'courbd.ttf',228,0)
 letter(im,'航 迹 复 原',(1251,22,1747,116),'simsun.ttc',238,6)
 return im
FS=r'''#version 430
uniform sampler2D wood,paper,slip,shot,grain,tag,old;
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
 float pull=ss(-8.,29.,t);
 float slow=ss(7.,141.,t);
 float z=.838+.155*pull+.056*slow;
 float pan=mix(-.157,-.003,pull)+.0093*slow;
 float dip=mix(.002,.001,pull)+.003*slow;
 float bank=mix(.046,.029,pull)-slow*.039;
 vec2 q=vec2(pan,dip)+turn(bank)*p*vec2(1.,1.+.014*pull)*z/(1.+p.y*.187*pull-.036*pull*p.x);
 float px=z/dim.x;
 float fibre=textureLod(grain,q*vec2(1.6,1.02),.44).r;
 float broad=textureLod(grain,q*.8,3.4).r;
 float softness=.14+max(0.,log2(z*3560./dim.x));
 vec2 bg=q*vec2(.82,1.953)+vec2(.5,.5);
 vec3 c=textureLod(wood,bg,1.0+softness).rgb;
 vec2 b=turn(-.119)*(q-vec2(-.186,.126));
 vec2 p0=b*vec2(1.33,1.889)+vec2(.5,.5);
 float deck=box(p0-.5,vec2(.5),.001);
 float oldInk=textureLod(paper,p0,softness+1.).r;
 c*=1.-.63*exp(-abs(deck)*98.);
 c=mix(c,vec3(.72,.645,.535)*(.63+.34*broad+.118*fibre)*(.21+.79*oldInk),1.-ss(-px*1.6,px*1.6,deck));
 vec2 tile=turn(.021)*(q-vec2(.126,.004));
 tile.y+=.00084*sin(39.*tile.x+tile.y)+.00021*sin(204.*tile.x);
 float curl=ss(.19,.31,abs(tile.x));
 float border=box(tile,vec2(.319,.177),.0008);
 border+=.00061*(fibre-.5);
 float co=exp(-abs(border-.002)*151.)*(.16+.41*ss(-.12,.13,tile.y));
 c*=1.-co;
 vec2 uv=(tile-vec2(.095,.0))*vec2(1./.394,1./.29645)+.5;
 vec3 note=textureLod(slip,clamp(uv,.001,.999),softness+.17).rgb;
 float buckle=sin(91.*tile.x+7.4*tile.y)+.47*cos(63.*tile.y+1.9*sin(19.*tile.x));
 note*=vec3(.94,.887,.779)*(.905+.11*fibre+.075*broad-.045*curl+.016*buckle);
 note+=vec3(.027,.023,.015)*exp(-abs(border)*839.);
 c=mix(c,note,1.-ss(-px,px,border));
 vec2 m=turn(.082)*(q-vec2(-.213,-.001));
 float corners=ss(.148,.231,abs(m.x))*ss(.048,.177,abs(m.y));
 m.y+=.0013*cos(26.*m.x+.8*m.y)-.0048*corners;
 float bd=box(m,vec2(.231,.161),.0008);
 float shade=exp(-abs(bd-.0018)*(229.-127.*corners));
 c*=1.-(.52+.25*corners)*shade;
 c*=1.-.116*exp(-abs(bd)*57.);
 float printBox=box(m+vec2(.0,.012),vec2(.215,.130),.00008);
 vec2 fit=vec2(1./.62,1./.260);
 vec2 pos=m*fit+vec2(.54,.547);
 vec3 raw=textureLod(shot,pos,max(.0,log2(z*textureSize(shot,0).x/.62/dim.x)+.011)).rgb;
 vec3 tint=vec3(1.,.98,.943)*(.927+.079*fibre+.051*broad);
 vec3 photo=mix(vec3(gray(raw))*vec3(1.06,1.,.927),raw,.68);
 photo*=.971+.074*(fibre-.5);
 photo+=vec3(.021,.017,.013);
 vec2 mark=m*vec2(1./.424,1./.033)+vec2(.5,.5-.134/.033);
 float id=textureLod(tag,clamp(mark,.0,.999),softness).r;
 tint=mix(tint,vec3(.19,.16,.129),id);
 vec3 print=mix(tint,photo,1.-ss(-px,px,printBox));
 float gloss=pow(max(.0,1.-abs(.418*m.x-.9*m.y+.17-.034*pull)),12.);
 print+=vec3(.085,.079,.067)*gloss;
 print*=1.+.09*corners;
 c=mix(c,print,1.-ss(-px,px,bd));
 vec2 a=turn(.136)*(q-vec2(-.427,-.111));
 float tape=box(a,vec2(.028,.058),.0007)+.00187*(fibre-.5);
 c=mix(c,vec3(.85,.779,.561)*(.76+.28*fibre),.69*(1.-ss(-px,px,tape)));
 float bokeh=ss(.24,.74,abs(q.x+.24*q.y));
 c*=1.-.21*bokeh;
 vec2 li=q-vec2(-.011,.013);
 float window=exp(-pow((li.y+q.x*.31-.053)*4.6,2.));
 c*=vec3(1.,.987,.959)*(.917+.127*window);
 return c;
}
void main(){
 vec2 p=(vec2(U.x,1.-U.y)-.5)*vec2(1.,dim.y/dim.x);
 vec3 c=vec3(0.);
 for(int i=0;i<5;i++)c+=.2*screen(p,tick+.082*(float(i)-2.));
 float vig=max(.0,1.-1.09*dot(p,p));
 c*=.49+.51*vig;
 c+=(h(gl_FragCoord.xy+tick*vec2(29.,61.))+h(gl_FragCoord.yx+tick*vec2(68.,43.))-1.)*.013;
 c*=1.-ss(91.,109.,tick);
 color=vec4(c,1.);
}'''
def run(W,dirname,draft):
 H=int(W*67/160)
 ctx=gl.create_standalone_context(require=430);assert '5080' in ctx.info['GL_RENDERER']
 print(ctx.info['GL_RENDERER'],W,H,flush=True)
 dst=Path(dirname);dst.mkdir(exist_ok=True)
 t0=time.perf_counter()
 prog=ctx.program(vertex_shader=read(23,'quad'),fragment_shader=FS);quad=ctx.vertex_array(prog,[])
 desk=Image.open('../concorde/editor/locked/EntryB/insert/00001.png').convert('RGB')
 front=Image.open('01-Matinee-B/paper.png').convert('L')
 im=result();im.save(dst/'slip.png',compress_level=1)
 hero=Image.open('OrbitHero/apex/f0086.png' if Path('OrbitHero/apex/f0086.png').exists() else 'Orbit01/apex/f0086.png').convert('RGB')
 tx=[tex(ctx,p,j,j==4) for j,p in enumerate([desk,front,im,hero,noise(),foot()])]
 uniform(prog,wood=0,paper=1,slip=2,shot=3,grain=4,tag=5,dim=(W,H))
 fb=ctx.simple_framebuffer((W,H));fb.use()
 marks=(0,8,15,20,28,36,48,68,94)
 thumb=Image.new('RGB',(3*514,3*232));d=ImageDraw.Draw(thumb)
 jobs=[]
 with ThreadPoolExecutor(max_workers=3) as pool:
  for f in marks if draft else range(110):
   uniform(prog,tick=float(f));quad.render(vertices=3)
   im=Image.frombytes('RGB',(W,H),fb.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
   if f in marks:
    n=marks.index(f);x=n%3*514;y=n//3*232
    thumb.paste(im.resize((512,214),Image.Resampling.LANCZOS),(x,y));d.text((x,y+214),str(f))
   jobs.append(pool.submit(im.save,dst/f'f{f:04}.png',compress_level=1))
   if len(jobs)>8:jobs.pop(0).result()
   if f%24==0:print(f,round(time.perf_counter()-t0,2),flush=True)
  for j in jobs:j.result()
 thumb.save(dst/'proof.jpg',quality=95)
 ctx.release()
if __name__=='__main__':run(int(sys.argv[1]),sys.argv[2],'proof' in sys.argv)

