"""Title artwork for the long cut. The photographic layers are this cut's newly
rendered D10 key-light pass and 8K sun. Geometry blocking only for layout tests.
"""
from plates import *
from conform import stamp,QA,CLEAN
from PIL import ImageFilter as IF,ImageEnhance
from pathlib import Path
import argparse
K=B/'blueprint/keyart'
HERO=K/'final/straight.png'
BOARD=QA/'keyart'
BOARD.mkdir(exist_ok=True)
@lru_cache(1)
def eclipse():return openim(CLEAN)
@lru_cache(1)
def asset(pre):
 if pre:
  # Matte from intermediate shaded geometry only used on the internal grid.
  p=openim(K/'block-G.png')
  val=np.asarray(p,dtype='i')
  alpha=Image.fromarray((np.max(abs(val-[10,17,29]),axis=2)>8).astype('uint8')*255)
  p.putalpha(alpha)
  return p
 p=Image.open(HERO)
 assert p.mode=='RGBA' and p.size==(6144,3456)
 return p
def background(w,h,sun,brightness=.82,scheme=0):
 u=w/W
 sx,sy,r=sun;fac=894/r/u
 src=eclipse()
 rect=(5094-sx*u*fac,1165.14-sy*u*fac,5094+(w-sx*u)*fac,1165.14+(h-sy*u)*fac)
 tx,ty,bx,by=rect
 left,top,right,bottom=max(0,round(-tx/fac)),max(0,round(-ty/fac)),min(w,round((src.width-tx)/fac)),min(h,round((src.height-ty)/fac))
 dst=Image.new('RGB',(w,h),(4,8,15))
 vec=(max(0,tx),max(0,ty),min(src.width,bx),min(src.height,by))
 p=src.resize((right-left,bottom-top),Image.Resampling.LANCZOS,box=vec)
 if (left or top or right<w or bottom<h):
  yy,xx=np.ogrid[:bottom-top,:right-left]
  a=np.ones((bottom-top,right-left),'f')
  for cond,z,l in [(left>0,xx,210),(top>0,yy,210),(right<w,right-left-xx,210),(bottom<h,bottom-top-yy,210)]:
   if cond:a*=np.clip(z/float(l*u),0,1)
  dst.paste(p,(left,top),Image.fromarray(np.uint8(255*(a*a*(3-2*a)))))
 else:dst.paste(p,(0,0))
 # Very broad change of exposure, keeping the black disc neutral and the type legible.
 yy,xx=np.mgrid[0:218,0:386].astype('f')
 x=xx/385.;y=yy/217.
 a=(x*1.16-.07).clip(0,1)
 glow=np.exp(-((x-.39)**2/.27+(y-.77)**2/.17))
 rgb=np.stack([3.2+glow*11,7.9+glow*18,14.0+glow*29],axis=2)
 if scheme==1:
  rgb=np.stack([8.+glow*33,7.+glow*14,10.+glow*6],axis=2)
 under=Image.fromarray(np.uint8(rgb)).resize((w,h),Image.Resampling.BICUBIC)
 grade=Image.fromarray(np.uint8(255*brightness*(.17+.83*(1.-(1.-a)**2)))).resize((w,h),Image.Resampling.BICUBIC)
 dst=Image.composite(dst,under,grade)
 return dst
def composite(dst,obj,x,y,w):
 # Straight alpha delivered by the renderer. Filter premultiplied channels only once.
 h=round(w*obj.height/obj.width);layer=obj.resize((w,h),Image.Resampling.LANCZOS)
 edge=layer.getchannel('A')
 gap=edge.filter(IF.GaussianBlur(max(2,w/175)))
 dark=(2,4,7)
 shadow=gap.point(lambda v:round(v*.45))
 dst.paste(dark,(x,y,x+w,y+h),shadow)
 dst.paste(layer,(x,y),edge)
 return (x,y,w,h)
def title(dst,scale,x,y,size,style):
 d=ImageDraw.Draw(dst);b=size/308
 def t(dx,dy,s,n,c=WHITE,wt=580,face='cn',tracking=0):
  return txt(d,(x+dx*b)*scale,(y+dy*b)*scale,s,round(n*b*scale),c,wt,face,round(tracking*b*scale))
 def rule(ax,ay,bx,by,col,width):
  stroke(d,[((x+a*b)*scale,(y+c*b)*scale) for a,c in [(ax,ay),(bx,by)]],col,max(1,round(width*b*scale)))
 if style==1:
  rule(6,-357,94,-357,ACC,10)
  t(112,-339,'CONCORDE  001',48,CREAM,600,'en',10)
  t(-4,0,'协和',308,CREAM,845,'serif',17)
  t(-4,346,'逐日',308,CREAM,845,'serif',17)
  t(8,536,'特效拆解',103,ACC,680,'cn',22)
  t(11,647,'VFX  BREAKDOWN',45,LIGHT,510,'en',9)
 elif style==3:
  rule(0,-392,114,-392,ACC,10)
  t(157,-368,'CONCORDE  001',63,CREAM,595,'en',10)
  t(-11,0,'协和逐日',308,CREAM,835,'serif',17)
  t(1,209,'特效拆解',131,ACC,720,'cn',14)
  t(8,324,'VFX  BREAKDOWN',48,MUTE,510,'en',9)
 elif style==2:
  rule(0,-392,114,-392,ACC,10)
  t(157,-368,'CONCORDE  001',63,CREAM,595,'en',10)
  t(-11,0,'协和逐日',308,CREAM,835,'serif',17)
  t(1,207,'特效拆解',123,ACC,730,'cn',14)
  t(633,197,'VFX  BREAKDOWN',60,MUTE,510,'en',9)
 else:
  t(6,-355,'CONCORDE  001',57,ACC,560,'en',9)
  rule(648,-379,778,-379,ACC,6)
  t(831,-355,'30 JUN 1973',48,MUTE,530,'en',7)
  t(-8,0,'协和逐日',308,CREAM,830,'serif',19)
  t(3,211,'特效拆解',118,WHITE,650,'cn',20)
  t(642,196,'VFX  BREAKDOWN',54,LIGHT,520,'en',10)
def plate(s,w,pre):
 u=w/W;h=round(w*9/16)
 sun,br,scheme,p,letter=s
 dst=background(w,h,sun,br,scheme)
 composite(dst,asset(pre),*(round(z*u) for z in p))
 title(dst,u,*letter)
 return dst
configs={
 'A':[(2720,764,680),.80,0,(767,282,3065),(203,637,288,3)],
 'B':[(2820,803,716),.86,0,(845,220,3030),(205,697,350,1)],
 'C':[(2915,719,696),.84,0,(885,214,2940),(219,840,341,1)],
 'D':[(2873,761,698),.82,0,(701,310,3170),(215,660,331,3)],
 'E':[(2620,689,722),.77,1,(702,237,3170),(222,640,292,3)],
 'F':[(2976,744,680),.88,0,(783,182,3120),(194,802,303,1)],
 'G':[(2868,798,706),.80,0,(627,318,3064),(208,619,324,3)],
 'H':[(2941,791,718),.83,0,(828,202,2982),(224,788,338,1)],
}
def grid(pre=True):
 w=972;h=round(w*9/16)
 rows=(len(configs)+1)//2
 pic=Image.new('RGB',(w*2+18,h*rows+14*(rows-1)),(43,47,53));d=ImageDraw.Draw(pic)
 for i,(key,params) in enumerate(configs.items()):
  a=plate(params,w,pre)
  x=(i%2)*(w+18);y=(i//2)*(h+14)
  pic.paste(a,(x,y))
  txt(d,x+13,y+h-13,key,26,WHITE,580,'en')
 pic.save(BOARD/('geometry-02.jpg' if pre else 'plate-grid.jpg'),quality=95,subsampling=0)
def final(tag):
 assert HERO.is_file() and K.joinpath('final/checks.json').is_file()
 dst=plate(configs[tag],W,False)
 dst.save(BOARD/f'Cover-{tag}.jpg',quality=97,subsampling=0,optimize=True)
 dst.save(BOARD/f'Cover-{tag}.png',compress_level=4)
 dst.resize((640,360),Image.Resampling.LANCZOS).save(BOARD/f'Preview-{tag}.png',compress_level=4)
 report={k:stamp(p) for k,p in [('hero',HERO),('corona',CLEAN),('artwork',BOARD/f'Cover-{tag}.png'),('poster',BOARD/f'Cover-{tag}.jpg')]}
 report['layout']=configs[tag]
 (BOARD/f'Cover-{tag}.json').write_text(json.dumps(report,indent=1))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--block',action='store_true');a.add_argument('--final')
 opts=a.parse_args()
 if opts.final:final(opts.final)
 else:grid(opts.block)
