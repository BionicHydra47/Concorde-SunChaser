"""Revised first act. Aircraft direction, framing, projection and audio share one clock.
Coordinate references are pre-matte 3840x1608. Labels use measured mesh projections.
"""
from studio import *
import plates as v
from plates import (W,H,PW,PH,X,Y,SW,SH,BX,INK,DARK,LINE,ACC,GOLD,BLUE,LIGHT,WHITE,CREAM,MUTE,txt,font,ss,sat,eo,col,stroke,dot,DetailDraw,MAG,jet)
from functools import lru_cache
from bisect import bisect_right
from dataclasses import dataclass
from math import sin,cos,pi
@dataclass(frozen=True)
class Shot:
 ident:str
 start:int
 stop:int
 folder:str
 offset:int
 def image(self,k):
  assert self.start<=k<self.stop
  root=R if self.folder!='wing' else P
  return root/self.folder/'final4k'/f'{k-self.offset:04d}.png'
SHOTS=[
 Shot('EXPLODE',0,90,'assembly',0),
 Shot('STATIONS',90,149,'assembly',0),
 Shot('CUTAWAY',149,238,'science',149),
 Shot('RETURN',238,313,'assembly',0),
 Shot('ROOF',313,416,'port',313),
 Shot('WINGLINK',416,475,'winglink',416),
 Shot('WING',475,594,'wing',475)]
TEXT=[
 Note(0,'协和 001','追着月影飞了 74 分钟，拍日食的相机藏在哪儿？','EXPLODED VIEW','inventory'),
 Note(90,'四个观测站','从机尾数，第二组装着摄影机。','OBSERVATION STATIONS','modules'),
 Note(149,'天窗下的相机','切开蒙皮，镜筒对准圆窗，两只片盒分列左右。','CAMERA CUTAWAY','modules'),
 Note(238,'整机归位','机翼悬停 14 帧，随吉他的重音扣合。','REASSEMBLY','return'),
 Note(313,'机背观测窗','主画面从圆窗拉远，右下角沿原片机位推向日冕。','OPTICAL PORT','reference'),
 Note(416,'揭开右翼','从双喷口向前切开蒙皮，露出金色的翼梁。','WING SECTION','locate'),
 Note(475,'三角翼内部','沿原有轴线重建斜撑，给梁帽加上捕捉高光的倒角。','DELTA WING','wing')]
assert all(m.start==a.start and a.stop==b.start for m,a,b in zip(TEXT,SHOTS,SHOTS[1:]))
assert SHOTS[-1].stop==CUT
def scene(k):
 i=bisect_right([s.start for s in SHOTS],k)-1
 return i,SHOTS[i]
def path(k):
 if k>=CUT:
  import timeline
  return timeline.source(k)
 return scene(k)[1].image(k)
def inset(k):
 assert 313<=k<416
 # Three incoming/outgoing frames carry the new caption fade.
 n=min(96,max(0,k-316))
 return R/'inset/final'/f'{n:04}.png',1108+n
def scope(k,a,b,enter=6,exit=5):
 if k<a or k>=b:return 0.
 return min(ss((k-a+1)/enter),ss((b-k)/exit))
@lru_cache(10)
def csv_data(name,id_field='frame'):
 with (R/name).open(encoding='utf-8-sig') as f:
  return {int(x[id_field]):x for x in csv.DictReader(f)}
@lru_cache(1)
def science_points():
 data={}
 with (R/'science/detail-anchors.csv').open(encoding='utf-8-sig') as f:
  for row in csv.DictReader(f):
   if row['anchor_x'] and float(row['visible_px'])>0:
    data[int(row['frame']),row['part']]=(float(row['project_x']),float(row['project_y']))
 return data
def local_draw(im,rect,z=3):
 x,y,x1,y1=[round(n) for n in rect]
 assert 0<=x<x1<=PW and 0<=y<y1<=PH,rect
 lay=Image.new('RGBA',((x1-x)*z,(y1-y)*z))
 def put(alpha):
  layer=lay.resize((x1-x,y1-y),Image.Resampling.LANCZOS)
  im.paste(layer,(x,y),layer.getchannel('A').point(lambda p:p*alpha))
 return ImageDraw.Draw(lay),lambda a,b:((a-x)*z,(b-y)*z),put
def pos(x,y):
 return ((x+.5)*PW/SW-.5,(y+.5)*PH/SH-.5)
def leader(im,xy,tag,dx,dy,alpha,hue=GOLD,r=16):
 if alpha<=0:return
 x,y=pos(*xy);z=3
 far=x+dx;uy=y+dy
 w=font(46*z,600).getlength(tag)/z+36
 ex=far+w*(1 if dx>0 else -1)
 left,right=min(x,ex)-r-14,max(x,ex)+r+14
 top,bottom=min(y-r-12,uy-84),max(y+r+12,uy+24)
 d,uv,put=local_draw(im,(left,top,right,bottom))
 d.rectangle([uv(min(far,ex),uy-74),uv(max(far,ex),uy)],fill=(6,13,20,184))
 pts=[uv(x,y),uv(far,uy),uv(ex,uy)]
 stroke(d,pts,(3,9,16,188),8*z)
 stroke(d,pts,(*hue,244),4*z)
 dot(d,*uv(x,y),z*(r+4),(4,7,12,173))
 dot(d,*uv(x,y),z*r,hue,False,z*3)
 dot(d,*uv(x,y),z*(r-4),(0,0,0,0))
 tx,ty=uv(min(far,ex)+18,uy-16)
 d.text((tx,ty),tag,font=font(46*z,610),fill=WHITE,anchor='ls')
 put(alpha)
def pin(im,xy,idx,alpha,selected=False,up=True,span=132):
 if alpha<=0:return
 x,y=pos(*xy);z=3
 sign=-1 if up else 1
 center=y+sign*span
 d,uv,put=local_draw(im,(x-56,min(y-30,center-54),x+56,max(y+30,center+54)))
 hue=ACC if selected else LIGHT
 stroke(d,[uv(x,y+sign*19),uv(x,center-sign*41)],(2,6,12,163),z*6)
 stroke(d,[uv(x,y+sign*19),uv(x,center-sign*41)],hue,z*3)
 dot(d,*uv(x,y),z*21,(3,8,14,174),False,z*7)
 dot(d,*uv(x,y),z*19,hue,False,z*3)
 dot(d,*uv(x,center),z*40,(*INK,217))
 dot(d,*uv(x,center),z*39,hue,False,z*3)
 txt(d,*uv(x,center+13),f'{idx:02}',39*z,hue,640,'en',0,'C')
 put(alpha)
def focus(im,xy,w,h,a,hue=GOLD):
 if a<=0:return
 x,y=pos(*xy);z=3
 d,uv,put=local_draw(im,(x-w-9,y-h-9,x+w+9,y+h+9))
 for l in (-1,1):
  for s in (-1,1):
   ex=x+w*l;ey=y+h*s
   poly=[uv(ex-l*min(39,w*.42),ey),uv(ex,ey),uv(ex,ey-s*min(39,h*.42))]
   stroke(d,poly,(0,6,10,210),10*z)
   stroke(d,poly,(*hue,241),5*z)
 put(a)
@lru_cache(1)
def nozzle_marks():
 # Use the D11 nozzle anchors on the CloudA exterior. The projected exit pair,
 # not the future spar location hidden under the skin, carries the cut.
 geom=read(R/'winglink/camera-tracks.json')
 rail=read(R/'port/camera-track.json')
 out={}
 for fr in rail['frames']:
  k=fr['master']
  if k<398:continue
  cam=fr['camera']
  pts=[]
  for part in ('inner','inner_exit','outer','outer_exit'):
   u=np.array(geom['reference_world_m'][part])-cam['cam']
   z=u@cam['fw']
   assert z>0
   q=SW*.5/cam['scale']/z
   p=np.array([SW*.5-.5+q*(u@cam['right']),SH*.5-.5-q*(u@cam['up'])])
   if k==415:assert np.linalg.norm(p-geom['F415_flank_D'][part])<.001
   pts.append(p)
  center=np.mean(pts,axis=0)
  rad=1.0+(.95*76/fr['depth_m']-.95)
  out[k]=(center,113*rad,102*rad)
 return out
def stations(im,k):
 # Position file filled from the visible projected solids of the two fixed cameras.
 if not 67<=k<149:return
 data=station_marks('B' if k<90 else 'T')
 if k<90:
  xs,ys=zip(*data)
  a=scope(k,67,90,7,3)
  focus(im,((max(xs)+min(xs))/2,(max(ys)+min(ys))/2),(max(xs)-min(xs))*.49+70,(max(ys)-min(ys))*.49+77,a)
 else:
  for j,xy in enumerate(data):
   a=scope(k,91+3*j,146 if j==1 else 128,6,9)
   pin(im,xy,j+1,a,j==1,True,217)
@lru_cache(2)
def station_marks(lens):
 data=read(R/'assembly/pin-check.json')[lens]
 return [data[n][:2] for n in ['aim_s0','aim_barrel','aim_s2','aim_s3']]
def mark(im,k):
 if k<149:stations(im,k)
 if 149<=k<238:
  g=science_points()
  leader(im,g[k,'roof1'],'观测窗',228,101,scope(k,149,192,5,8),GOLD,26)
  if 165<=k<234:leader(im,g[k,'photographic_barrel'],'摄影镜筒',-456,-210,scope(k,165,234,7,6),GOLD,18)
  if 177<=k<234:leader(im,g[k,'magazine1'],'片盒',426,208,scope(k,177,234,7,6),BLUE,19)
 if 300<=k<313:
  point=read(R/'assembly/pin-check.json')['closed']['window1'][:2]
  size=52+42*(1-eo((k-300)/10))
  focus(im,point,size,size,ss((k-299)/4))
 if 313<=k<416:
  row=csv_data('port/camera-track.csv','master')[k]
  for j in range(1,5):
   if 358<=k<391:
    xy=float(row[f'station{j}_x']),float(row[f'station{j}_y'])
    pin(im,xy,j,scope(k,358,391,5,6),j==2,True,88)
  # Allow the pupil and corona to register in the inset before the wing callout.
  if k>=408:
   xy,w,h=nozzle_marks()[k]
   focus(im,xy,w,h,scope(k,408,440,4,5),ACC)
 if 416<=k<475:
  row=csv_data('winglink/tracking.csv','timeline')[k]
  if k<440:
   x,y,r,b=[float(row[n]) for n in ('nozzle_left','nozzle_top','nozzle_right','nozzle_bottom')]
   focus(im,((x+r)*.5,(y+b)*.5),(r-x)*.49+20,(b-y)*.49+20,scope(k,398,440,6,5),ACC)
  if k>=439:
   leader(im,(float(row['rivet_x']),float(row['rivet_y'])),'梁帽',-274,-221,scope(k,439,474,5,6),GOLD,18)
 if 475<=k<594:v.markers(im,k)
@lru_cache(9)
def title(i):
 a=Image.new('RGB',(2576,305),INK);d=ImageDraw.Draw(a);s=TEXT[i]
 txt(d,4,126,'01',103,ACC,570,'en',wd=88)
 stroke(d,[(176,55),(176,242)],LINE,2)
 w=txt(d,238,126,s.title,80,WHITE,685,'cn',4)
 t=txt(d,238+w+56,123,s.code,32,MUTE,550,'en',5)
 l=txt(d,241,231,s.line,54,LIGHT,460,'cn',2)
 assert l<=2250 and t+w<2250
 return a
@lru_cache(1)
def axes():
 return np.array([q['primary']['center_m'][0] for q in read(R/'port/stations.json')['stations']])
def station_diagram(a,k):
 # Physical centre spacing along +X, from tail to nose. Port shapes are legibility symbols.
 d=DetailDraw(a);xs=axes();u=117.+(xs-xs.min())*99.5
 y=146
 stroke(d,[(65,y),(965,y)],LINE,2)
 stroke(d,[(950,y-10),(970,y),(950,y+10)],MUTE,3)
 for j,x in enumerate(u):
  colr=ACC if j==1 else MUTE
  if j!=1 and k>=119:colr=col(MUTE,LINE,ss((k-119)/12))
  dot(d,x,y,46,INK);dot(d,x,y,40,colr,False,3)
  dot(d,x,y,29,colr,False,3)
  if j==1:dot(d,x,y,15,GOLD)
  if j==2:
   for dx,dy in ((-17,0),(0,-17),(17,0),(0,17)):dot(d,x+dx,y+dy,5,colr)
  txt(d,x,y+100,f'{j+1:02}',36,colr,570,'en',3,'C')
 txt(d,80,69,'机尾',31,MUTE,500,'cn',3)
 txt(d,956,69,'机头',31,MUTE,500,'cn',3,'R')
def return_diagram(a,k):
 d=DetailDraw(a)
 row=csv_data('assembly/travel.csv')[k]
 for j,(name,lab) in enumerate([('Body','机身'),('Wing','机翼'),('Olympus','发动机')]):
  yy=78+j*77; amount=float(row[name+'_join'])
  txt(d,100,yy+12,lab,36,LIGHT,555,'cn',3)
  stroke(d,[(260,yy),(924,yy)],DARK,6)
  stroke(d,[(260,yy),(260+amount*664,yy)],GOLD if amount<.99999 else WHITE,5)
  dot(d,260+amount*664,yy,8,ACC)
  stroke(d,[(925,yy-12),(925,yy+12)],WHITE,2)
def panel(k,i,entry):
 s=TEXT[i]
 if s.panel in ('inventory','wing'):
  return v.smallpanel(k,s,k-entry.start,entry.stop-entry.start)
 a=Image.new('RGB',(1030*MAG,306*MAG),INK)
 if s.panel=='modules':station_diagram(a,k)
 elif s.panel=='return':return_diagram(a,k)
 elif s.panel=='reference':
  p,ref=inset(k)
  thumb=Image.open(p)
  assert thumb.size==(1280,536)
  d=DetailDraw(a)
  txt(d,60,122,'原片机位',39,WHITE,585,'cn',4)
  txt(d,60,189,smpte(ref)[3:],39,ACC,540,'mono',1)
  a.paste(thumb,(356*MAG,19*MAG))
 elif s.panel=='locate':
  d=DetailDraw(a)
  jet(a,(344*MAG,148*MAG),546*MAG,MUTE)
  x=344-11.92*(78*546/4500);y=148+5.1*(78*546/4500)
  d.rectangle((x-34,y-19,x+34,y+19),outline=ACC,width=6)
  stroke(d,[(x+34,y),(x+109,226),(620,226)],ACC,3)
  txt(d,699,157,'右机翼',51,WHITE,610,'cn',4)
  txt(d,699,223,'STARBOARD',31,ACC,560,'en',4)
 return a.resize((1030,306),Image.Resampling.LANCZOS)
def frame(k,shotpic,rough=False):
 assert 0<=k<CUT
 if not rough:assert shotpic.size==(SW,SH) and shotpic.mode=='RGB'
 i,entry=scene(k)
 out=v.bg().copy();pic=shotpic.resize((PW,PH),Image.Resampling.LANCZOS)
 mark(pic,k);out.paste(pic,(X,Y));del pic
 draw=ImageDraw.Draw(out)
 txt(draw,3757,118,smpte(k),49,LIGHT,400,'mono',2,'R')
 t=BX+21
 t_in=eo((k-entry.start+2)/7) if i else 1.
 t_out=ss((entry.stop-k+1)/5)
 head=title(i);amount=min(t_in,t_out)
 sub=panel(k,i,entry)
 fade=min(t_in if i!=2 else 1.,t_out if i!=1 else 1.)
 def expose(block,u):
  return Image.blend(Image.new('RGB',block.size,INK),block,u) if u<1 else block
 out.paste(expose(head,amount),(96,t+round((1-amount)*14)))
 out.paste(expose(sub,fade),(W-X-1030,t+5))
 stroke(draw,[(2680,t+50),(2680,t+252)],LINE)
 x=X+round(PW*(k+.5)/N)
 stroke(draw,[(X,2095),(x,2095)],ACC,4)
 draw.polygon([(x-9,2080),(x+9,2080),(x,2094)],fill=ACC)
 return out
def render(k):
 if k>=CUT:return v.render(k)
 with Image.open(path(k)) as im:return frame(k,im)
def legend():
 with (A/'EDL.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['镜头','首帧','尾帧（含）','时码','图像来源'])
  for s in SHOTS:w.writerow([s.ident,s.start,s.stop-1,smpte(s.start),s.image(s.start).relative_to(P).as_posix()])
  for r in REELS:
   if r.start>=CUT:w.writerow([r.id,r.start,r.stop-1,smpte(r.start),r.root])
 with (A/'captions.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['入点','标题','小字','英文','图解'])
  for s in TEXT+[z for z in v.NOTES if z.start>=CUT and z.start<2789]:
   w.writerow([smpte(s.start),s.title,s.line,s.code,s.panel])
if __name__=='__main__':
 legend()
 for j,e in enumerate(TEXT):title(j)
 print('Caption and EDL checks OK')
