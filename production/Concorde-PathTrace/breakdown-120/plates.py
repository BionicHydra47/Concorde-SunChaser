"""Deterministic 4K review matte, true projection miniatures and vector finishing.
Coordinate system is UHD. Source pictures must be fresh full-resolution renders.
"""
from timeline import *
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
from math import pi,sin,cos,atan2,radians,sqrt
from functools import lru_cache
import numpy as np
import os,sys
W,H=3840,2160
SW,SH=3840,1608
X,Y=80,192
PW,PH=3680,1541
assert PW*SH==PH*SW
BX=Y+PH
WHITE=(239,240,233); CREAM=(249,243,225);MUTE=(173,185,191);LIGHT=(206,215,220)
ACC=(255,139,64); GOLD=(255,174,101);BLUE=(126,193,225);INK=(11,15,19)
LINE=(68,81,90);DARK=(36,46,54);FAINT=(26,34,40)
E=B/'edit'/'drawings'
MAG=2
class DetailDraw:
 """Double resolution for the changing technical drawings."""
 def __init__(self,im):
  self.pen=ImageDraw.Draw(im)
 def coords(self,p):
  if isinstance(p[0],(list,tuple,np.ndarray)):return [self.coords(q) for q in p]
  return tuple(round(x*MAG) for x in p)
 def line(self,p,fill=None,width=1,**kw):self.pen.line(self.coords(p),fill=fill,width=width*MAG,**kw)
 def ellipse(self,p,fill=None,outline=None,width=1):self.pen.ellipse(self.coords(p),fill=fill,outline=outline,width=width*MAG)
 def rectangle(self,p,fill=None,outline=None,width=1):self.pen.rectangle(self.coords(p),fill=fill,outline=outline,width=width*MAG)
 def arc(self,p,start,end,fill=None,width=1):self.pen.arc(self.coords(p),start,end,fill=fill,width=width*MAG)
def sat(t):return min(1.,max(0.,t))
def ss(t):t=sat(t);return t*t*(3-2*t)
def eo(t):return 1-(1-sat(t))**3
def col(a,b,x):return tuple(round(v*(1-x)+w*x) for v,w in zip(a,b))
@lru_cache(140)
def font(sz,wt=550,f='cn',wd=100):
 obj=ImageFont.truetype('C:/Windows/Fonts/'+dict(cn='NotoSansSC-VF.ttf',serif='NotoSerifSC-VF.ttf',en='bahnschrift.ttf',mono='consola.ttf',monoB='consolab.ttf')[f],sz)
 if f not in ['mono','monoB']:obj.set_variation_by_axes([wt,wd] if f=='en' else [wt])
 return obj
def txt(d,x,y,s,n,c=WHITE,wt=550,f='cn',track=0,align='L',wd=100):
 if isinstance(d,DetailDraw):return txt(d.pen,x*MAG,y*MAG,s,n*MAG,c,wt,f,track*MAG,align,wd)/MAG
 obj=font(n,wt,f,wd)
 width=obj.getlength(s) if track==0 else sum(obj.getlength(t) for t in s)+track*(len(s)-1)
 if align=='R':x-=width
 if align=='C':x-=width/2
 if track:
  for t in s:
   d.text((round(x),round(y)),t,font=obj,anchor='ls',fill=c);x+=obj.getlength(t)+track
 else:d.text((round(x),round(y)),s,font=obj,anchor='ls',fill=c)
 return width
def stroke(d,pts,c,n=2):
 if isinstance(d,DetailDraw):return d.line(pts,fill=c,width=n,joint='curve')
 d.line([(round(a),round(b)) for a,b in pts],fill=c,width=n,joint='curve')
def dot(d,x,y,r,c,fill=True,n=2):
 d.ellipse((x-r,y-r,x+r,y+r),fill=c if fill else None,outline=c,width=n)
def cross(d,x,y,r,c,width=2):
 stroke(d,[(x-r,y),(x+r,y)],c,width);stroke(d,[(x,y-r),(x,y+r)],c,width)
def openim(path):
 with Image.open(path) as im:return im.convert('RGB')
def loadjson(p):return json.loads(Path(p).read_text('utf8'))
@lru_cache(8)
def table(key):
 with (B/key).open(encoding='utf-8-sig') as f:return {int(row['frame']):{k:float(v) for k,v in row.items()} for row in csv.DictReader(f)}
@lru_cache(32)
def mask(key,w):
 with Image.open(E/(key+'.png')) as im:return im.resize((w,round(im.height*w/im.width)),Image.Resampling.LANCZOS)
def jet(im,mid,w,hue=MUTE,sel=None,view='top',outline=False):
 key=mask(view,w);x,y=round(mid[0]-w/2),round(mid[1]-key.height/2)
 def paste(s,c):im.paste(c,(x,y,x+w,y+key.height),s)
 paste(key,hue)
 if sel:paste(mask(view+'-'+sel,w),ACC)
 if outline:paste(key.filter(ImageFilter.MaxFilter(3)).point(lambda v:v),DARK);paste(ImageChops.subtract(key.filter(ImageFilter.MaxFilter(3)),key.filter(ImageFilter.MinFilter(3))),MUTE)
@lru_cache(1)
def bg():
 yy,xx=np.mgrid[0:135,0:240]
 a=np.clip(1-((xx-27)/222)**2-((yy-5)/161)**2,0,1)
 s=np.stack([9+a*4,12+a*6,15+a*10],2).astype('uint8')
 im=Image.fromarray(s).resize((W,H),Image.Resampling.BICUBIC)
 d=ImageDraw.Draw(im)
 d.rectangle((0,BX+14,W,H),fill=INK)
 # custom delta silhouette from the 1.126-million triangle source
 jet(im,(157,98),148,ACC)
 txt(d,271,126,'协和逐日',70,WHITE,780,'serif',8)
 d.line((642,63,642,135),LINE,2)
 txt(d,698,91,'CONCORDE  001',37,WHITE,600,'en',6)
 txt(d,699,135,'VFX  BREAKDOWN',29,MUTE,500,'en',5)
 txt(d,3022,116,'特效拆解',44,LIGHT,540,'cn',7)
 stroke(d,[(3323,72),(3323,132)],LINE,2)
 # Hairline outer corners echo the gate of a 35 mm optical printer.
 for x,sign in [(X,1),(W-X-1,-1)]:
  for y,v in [(Y,1),(BX-1,-1)]:
   stroke(d,[(x-12*sign,y+v*37),(x-12*sign,y-v*12),(x+sign*37,y-v*12)],(112,124,128),2)
 # Narrow, fixed frame graduations
 for x in range(1290,2620,44):
  big=((x-1290)//44)%5==0
  d.line((x,101-(11 if big else 5),x,101+(11 if big else 5)),fill=(91,105,114) if big else (47,59,67),width=2)
 d.line((X,2095,W-X,2095),LINE,2)
 for k,_,_ in CHAPTERS[1:-1]:
  x=round(X+PW*k/N)
  d.line((x,2084,x,2106),MUTE,2)
 return im
@lru_cache(2)
def trace_path(panel):
 data=np.array(loadjson(E/'camera.json')[panel]['coordinates'])
 # Top view. Preserve scale in x/y; origin is the aircraft reference point.
 if panel=='chase':L,cx,cy=3.2,490,103
 else:L,cx,cy=1.55,526,166
 xy=data[:,:2]*[L,-L]+[cx,cy]
 if panel=='orbit':xy=np.stack((cx+xy[:,1]-cy,cy-(xy[:,0]-cx)),1)
 assert xy[:,1].min()>=16 and xy[:,1].max()<=290
 return xy,(cx,cy),L
@lru_cache(3)
def diagram_data(s):
 if s=='layers':return loadjson(B/'layers/geometry-proof.json')
 if s=='wing':return loadjson(B/'wing/READY.json')
 return loadjson(B/'blueprint/part-counts.json')
def scale(d,x,y,w,t,major=4,sub=5):
 stroke(d,[(x,y),(x+w,y)],LINE)
 for i in range(major*sub+1):
  a=x+w*i/(major*sub)
  stroke(d,[(a,y),(a,y+(12 if i%sub==0 else 5))],MUTE if i%sub==0 else LINE,2)
 dot(d,x+w*sat(t),y,6,ACC)
def lens_rings(d,x,y,r,phase=0):
 for rad in [.48,.54,.72,.925,1.]:
  dot(d,x,y,r*rad,MUTE if rad==.54 else LINE,False,2)
 for i in range(16):
  a=2*pi*i/16.+phase;dot(d,x+r*.825*cos(a),y+r*.825*sin(a),4,ACC if i==0 else MUTE)
 for i in range(7):
  a=2*pi*i/7+phase
  line=[(x+r*.29*cos(a),y+r*.29*sin(a)),(x+r*.67*cos(a+.76),y+r*.67*sin(a+.76))]
  stroke(d,line,MUTE,2)
def engine(d,x,y,spread,t):
 x2=x+230*spread
 for i in range(7):
  for start,sgn,hue,rad in [(x,-1,GOLD,32+i*4),(x2,1,BLUE,36+i*6)]:
   xx=start+sgn*i*22
   d.ellipse((xx-8,y-rad,xx+8,y+rad),outline=hue,width=3)
   a=2*pi*(t*1.2+sgn*i*.033)
   stroke(d,[(xx,y),(xx+8*sin(a),y+rad*cos(a))],hue,2)
 stroke(d,[(x-150,y),(x2+148,y)],BLUE,4)
 stroke(d,[(x-125,y-8),(x+22,y-8)],ACC,4)
 stroke(d,[(x-125,y+8),(x+22,y+8)],ACC,4)
def profile(d,x,y,sr,ex):
 # comparative timing graphic drawn to scale
 for j,(row,lab,n,c) in enumerate([('地面最长','7 分 04 秒',424,WHITE),('协和 001','74 分钟',4440,ACC)]):
  yy=y+j*101
  txt(d,x,yy,row,37,LIGHT,525,'cn',2)
  txt(d,x+806,yy,lab,43,c,630,'cn',2,'R')
  stroke(d,[(x,yy+27),(x+806,yy+27)],DARK,4)
  length=806*eo((sr-10*j)/23)*n/4440
  if length>0:
   stroke(d,[(x,yy+27),(x+length,yy+27)],c,5)
   dot(d,x+length,yy+27,6,c)
def smallpanel(k,s,dt,total):
 a=Image.new('RGB',(1030*MAG,306*MAG),INK)
 d=DetailDraw(a);p=s.panel
 def icon(x,y,w,hue,sel=None,view='top'):
  jet(a,(x*MAG,y*MAG),round(w*MAG),hue,sel,view)
 age=k-shot(k).start
 t=sat(age/max(1,shot(k).stop-shot(k).start-1))
 def key(x,y,text,colour=MUTE):txt(d,x,y,text,31,colour,500,'cn',3)
 def number(x,y,text,colour=WHITE,n=64):txt(d,x,y,text,n,colour,560,'en',2)
 if p=='inventory':
  v=diagram_data('assembly')
  number(156,151,f"{v['parts']}",ACC,97);key(160,217,'模型部件')
  stroke(d,[(438,84),(438,224)],LINE)
  number(518,150,f"{v['triangles']:,}",WHITE,88);key(526,217,'三角面')
 elif p in ('orbit','chase'):
  q,(cx,cy),z=trace_path(p)
  # In orbit, use a rotated miniature: X is up, Y is left.
  if p=='orbit':
   plane=mask('top',round(4500/78*z*MAG)).transpose(Image.Transpose.ROTATE_90)
   xx,yy=cx*MAG-plane.width//2,cy*MAG-plane.height//2
   a.paste(LIGHT,(xx,yy,xx+plane.width,yy+plane.height),plane)
  else:icon(cx,cy,4500/78*z,LIGHT)
  key(78,131,'相机轨迹');txt(d,78,181,'TOP VIEW',28,ACC,540,'en',4)
  pts=[tuple(y) for y in q]
  stroke(d,pts,LINE,3);stroke(d,pts[:age+1],ACC,4)
  x,y=pts[age]
  dot(d,x,y,14,ACC,False);dot(d,x,y,6,CREAM)
  for j in [0,74,148,222,296]:dot(d,*pts[j],4,WHITE if age>=j else MUTE)
  txt(d,998,153,'1 TAKE',37,LIGHT,520,'en',4,'R')
  txt(d,998,205,'297 帧',32,MUTE,450,'cn',3,'R')
 elif p in ('wing','body'):
  icon(373,153,495,LINE,'Wing' if p=='wing' else 'Body')
  key(701,206,'模型紧固件' if p=='wing' else '机框分组')
  value=diagram_data('assembly')['details']['Body/frame'] if p=='body' else diagram_data('wing')['fastener_count']
  number(700,142,f'{value:,}',ACC,78)
 elif p in ('motor','shaft'):
  engine(d,393,149,.5+.5*ss((k-653)/56),age/119)
  if p=='shaft':
   key(808,128,'高压轴',GOLD);key(808,200,'低压轴',BLUE)
  else:
   number(794,145,'04',ACC,65);key(796,206,'发动机')
 elif p in ('ignite','heat'):
  for j,(val,sub) in enumerate([('机匣',0),('发光',53),('折射',74),('合成',116)]):
   x=158+j*230
   if j<3:stroke(d,[(x,134),(x+226,134)],LINE,2)
   dot(d,x,134,9,ACC if age>=sub else LINE)
   key(x-34,207,val,WHITE if age>=sub else MUTE)
  q=float(np.interp(age,[0,53,74,116],[0,1,2,3]))
  stroke(d,[(158,134),(158+q*230,134)],ACC,4)
  dot(d,158+q*230,134,19,ACC,False,3)
 elif p=='duration':
  profile(d,151,114,dt,total)
 elif p=='terrain':
  for j,(val,sub) in enumerate([('等高线',0),('地表',27),('云层',53)]):
   x=135+j*295
   for b in range(3):
    y=132-b*15
    stroke(d,[(x,y),(x+83,y-33),(x+166,y),(x+83,y+33),(x,y)],ACC if age>=sub and b==2 else MUTE,3)
   txt(d,x+83,222,val,34,WHITE if age>=sub else MUTE,510,'cn',3,'C')
 elif p=='shadow':
  km=diagram_data('layers')['aircraft_umbra_signed_km'][age]
  key(143,106,'机身中心距本影边缘')
  txt(d,967,121,('%+.2f km'%km).replace('-','−'),62,ACC,530,'monoB',1,'R')
  scale(d,148,183,810,.5-km/4)
  stroke(d,[(553,159),(553,207)],WHITE,3)
  key(144,249,'本影外',WHITE if km>0 else MUTE)
  txt(d,962,249,'本影内',31,WHITE if km<=0 else MUTE,500,'cn',3,'R')
 elif p=='pass':
  icon(508,159,684,LIGHT,None,'side')
  q=151+t*714;stroke(d,[(q,65),(q,246)],ACC,3)
 elif p in ['glint','phase']:
  if p=='glint':
   r=B/'diamond/receipt4k'/f'{age:04d}.json'
   v=loadjson(r)['coverage']['visible_flux']
   number(198,141,f'{v*100:.1f}%',WHITE,72)
   key(203,206,'月缘亮点可见光通量')
   dot(d,772,151,100,LINE,False)
   if v>.0001:d.arc((672,51,872,251),-90,-90+360*v,fill=ACC,width=6)
   dot(d,772-71,151+71,10,col(LINE,CREAM,v))
  else:
   for j in range(5):
    x=183+174*j
    dot(d,x,155,53,WHITE if j!=2 else ACC)
    dot(d,x+(j-2)*24,155,51,INK)
    dot(d,x,155,53,LINE if j!=2 else ACC,False,2)
   stroke(d,[(112,250),(967,250)],DARK)
   q=141+789*sat(dt/total);stroke(d,[(q,238),(q,261)],ACC,3)
 elif p=='port':
  lens_rings(d,770,154,113)
  number(184,139,'3.13 mm',WHITE,70);key(193,211,'模型玻璃中心厚度')
 elif p=='rays':
  number(166,149,'1.48',ACC,68);key(171,216,'模型折射率')
  d.ellipse((668,51,730,246),outline=LIGHT,width=3)
  for i in (-1,0,1):
   stroke(d,[(474,150+65*i),(694,150+65*i),(922,150)],GOLD if i else MUTE,3)
  dot(d,922,150,6,WHITE)
 elif p=='film':
  for row in [0,1]:
   y=65+row*102
   for j in range(6):
    x=118+j*148; d.rectangle((x,y,x+143,y+87),outline=LINE,width=2)
    dot(d,x+71,y+44,25,WHITE)
    dot(d,x+71+(max(0,j-1)*5 if row==0 else 0),y+44,23,INK)
   q=125+870*t;stroke(d,[(q,y-5),(q,y+91)],ACC,3)
 elif p=='corona':
  number(147,146,'384',WHITE,75);key(152,212,'日冕积分层数')
  for i in range(28):
   x=566+i*13;y=154;dy=50+abs(i-14)*3
   stroke(d,[(x,y-dy),(x,y+dy)],ACC if i<=int(t*40) else LINE,3)
 elif p=='mask':
  icon(526,147,432,LIGHT)
  q=304+447*ss((age-102)/46)
  stroke(d,[(q,45),(q,252)],ACC,4)
 return a.resize((1030,306),Image.Resampling.LANCZOS)
def markers(im,k):
 # Optional projected labels, only where the model supports an unambiguous landmark.
 if not (24<=k<113 or 520<=k<580 or 714<=k<771):return
 if k<119:
  xy=table('blueprint/projection.csv')[k]
  data=[('engine_L_0','发动机',1,-1,33,220,200),('gear','起落架',1,1,46,206,115)]
  end=111
 elif k<594:
  xy=table('wing/labels/tracks.csv')[k-475]
  data=[('joint','斜撑螺栓',-1,-1,520,258,239),('clip','三联管夹',1,-1,524,246,220)]
  end=580
 else:
  xy=table('power/axis_xy_3840.csv')[k-594];end=771
  data=[('hp','高压轴',-1,-1,714,198,233),('lp','低压轴',1,1,719,219,220)]
 for k0,text,sd,vy,start,span,elev in data:
  t=k-start
  if t<0:continue
  a=min(eo((t+1)/10),ss((end-k)/6))
  if a<=0:continue
  x=(float(xy[k0+'_x'])+.5)*PW/SW-.5;y=(float(xy[k0+'_y'])+.5)*PH/SH-.5
  elbow=(x+sd*span,y+vy*elev)
  size=45;z=3
  f=font(size*z,610)
  w=int(f.getlength(text)/z)+34
  ex=elbow[0]+sd*w
  if min(elbow[0],ex)<38 or max(elbow[0],ex)>PW-38:continue
  eh=elbow[1]
  if eh<78 or eh>PH-55:continue
  left=round(max(0,min(x,ex)-32));right=round(min(PW,max(x,ex)+32))
  top=round(max(0,min(y-36,eh-88)));bottom=round(min(PH,max(y+36,eh+30)))
  work=Image.new('RGBA',((right-left)*z,(bottom-top)*z))
  dr=ImageDraw.Draw(work);xx=(x-left)*z; yy=(y-top)*z; xe=(elbow[0]-left)*z; ye=(eh-top)*z
  pts=[(xx,yy),(xe,ye),((ex-left)*z,ye)]
  hue=(255,161,80) if k0 not in ('lp','joint') else (117,212,251)
  stroke(dr,pts,(2,6,10,178),7*z)
  stroke(dr,pts,hue,3*z)
  dot(dr,xx,yy,20*z,(14,16,19,113))
  dot(dr,xx,yy,16*z,hue,False,3*z)
  if k0 in ('joint','clip'):dot(dr,xx,yy,10*z,(0,0,0,0))
  else:dot(dr,xx,yy,5*z,CREAM)
  dr.text((min(xe,(ex-left)*z)+14*z,ye-16*z),text,font=f,anchor='ls',fill=WHITE,stroke_width=3*z,stroke_fill=(5,8,12,220))
  finish=work.resize((right-left,bottom-top),Image.Resampling.LANCZOS)
  im.paste(finish,(left,top),finish.getchannel('A').point(lambda x:x*a))
@lru_cache(4)
def caption(i):
 t=NOTES[i]
 a=Image.new('RGB',(2576,305),INK)
 d=ImageDraw.Draw(a)
 chapter_k,at,cn,en=chapter(t.start)
 txt(d,4,126,'%02d'%chapter_k,103,ACC,570,'en',0,wd=88)
 stroke(d,[(176,55),(176,242)],LINE,2)
 tw=txt(d,238,126,t.title,80,WHITE,685,'cn',4)
 txt(d,238+tw+56,123,t.code,32,MUTE,550,'en',5)
 w=txt(d,241,231,t.line,54,LIGHT,460,'cn',2)
 assert w<=2250,(w,t.title)
 return a
def low(im,k):
 i,s,limit=note(k)
 dt=k-s.start; total=limit-s.start
 tgt=(BX+21)
 p=caption(i)
 a_in=eo((dt+2)/7) if i else 1.
 a_out=ss((total-dt+1)/5)
 alpha=min(a_in,a_out)
 # Direction of reveal is constant between slates. No sliding window over the image.
 if alpha<1:p=Image.blend(Image.new('RGB',p.size,INK),p,alpha)
 im.paste(p,(96,tgt+round((1-alpha)*14)))
 info=smallpanel(k,s,dt,total)
 info_alpha=min(a_in if i==0 or NOTES[i-1].panel!=s.panel else 1.,a_out if i+1>=len(NOTES) or NOTES[i+1].panel!=s.panel else 1.)
 if info_alpha<1:info=Image.blend(Image.new('RGB',info.size,INK),info,info_alpha)
 im.paste(info,(W-X-1030,tgt+5))
 d=ImageDraw.Draw(im)
 stroke(d,[(2680,tgt+50),(2680,tgt+252)],LINE)
 x=X+round(PW*(k+.5)/N)
 stroke(d,[(X,2095),(x,2095)],ACC,4);d.polygon([(x-9,2080),(x+9,2080),(x,2094)],fill=ACC)
def frame(k,im):
 assert im.size==(SW,SH) and im.mode=='RGB',(k,im.size,im.mode)
 base=bg().copy()
 pic=im.resize((PW,PH),Image.Resampling.LANCZOS)
 markers(pic,k)
 base.paste(pic,(X,Y))
 d=ImageDraw.Draw(base)
 stamp=smpte(k)
 txt(d,3757,118,stamp,49,LIGHT,400,'mono',2,'R')
 low(base,k)
 return base
@lru_cache(1)
def lastplate():
 # A large, clean new solar render from this edition's sun scene.
 p=openim(B/'sun'/'clean'/'F1440-wide.png')
 assert p.size==(7680,3216)
 # Reposition the actual light cone to the right, independent of the type.
 c=Image.new('RGB',(W,H),(5,9,16))
 t=p.resize((4320,1809),Image.Resampling.LANCZOS)
 offx,offy=174,205
 yi,xi=np.ogrid[:t.height,:t.width]
 edge=np.minimum(yi,(t.height-1)-yi)
 fac=np.clip(edge/400,0,1)*np.clip((xi-345)/2070,0,1)
 alpha=Image.fromarray(np.uint8((fac**2*(3-2*fac))*255))
 c.paste(t,(offx,offy),alpha)
 return c
def end(k):
 j=k-2789
 im=lastplate().copy()
 d=ImageDraw.Draw(im)
 delay=round((1-eo(j/20))*33)
 title=Image.new('RGB',(1820,1270),(5,9,16))
 td=ImageDraw.Draw(title)
 txt(td,20,168,'CONCORDE   001    /    30  JUN  1973',48,ACC,560,'en',8)
 txt(td,0,535,'协和逐日',290,WHITE,820,'serif',28)
 txt(td,16,700,'特效拆解',82,WHITE,650,'cn',14)
 txt(td,538,696,'VFX  BREAKDOWN',49,MUTE,510,'en',9)
 stroke(td,[(20,817),(20+round(1540*eo((j+7)/28)),817)],LINE,3)
 # A final exposure traverses the rule before the music decays.
 rl=1540*ss((j+8)/113)
 for u in range(28):
  x=20+rl-u*11
  if x>=31:stroke(td,[(x-11,817),(x,817)],col(LINE,ACC,(1-u/28)**2),3)
 txt(td,20,967,'配乐',53,MUTE,500,'cn',8)
 txt(td,268,967,'《星坠之日》',59,WHITE,650,'cn',4)
 txt(td,745,967,'鸣潮先约电台  /  jkinss',52,LIGHT,550,'cn',2)
 txt(td,20,1088,'吉他独奏',52,MUTE,500,'cn',3)
 txt(td,290,1088,'愤怒的糖',57,WHITE,640,'cn',5)
 txt(td,20,1222,'三维动画  /  艺术复原',40,MUTE,480,'cn',4)
 tx,ty=291,450+delay
 # Text is composited additively over the existing dark stock.
 bgarea=im.crop((tx,ty,tx+title.width,ty+title.height))
 ink=ImageChops.subtract(title,Image.new('RGB',title.size,(5,9,16)))
 im.paste(ImageChops.add(bgarea,ink),(tx,ty))
 d=ImageDraw.Draw(im)
 fade=1-ss((j-94)/36)
 if fade<1: im=Image.blend(Image.new('RGB',im.size,(3,6,9)),im,fade)
 return im
def render(k):
 assert 0<=k<N
 p=source(k)
 if p is None:return end(k)
 if not p.is_file():raise FileNotFoundError(p)
 return frame(k,openim(p))

