"""Review encodes as pixels. For the gold spar, report apparent width in the
luma channel separately from chroma subsampling. All widths in *output* pixels.
"""
from finish import *
from plates import PW,PH,X,Y,render,openim,WHITE,MUTE,ACC,INK,font,txt
from PIL import Image,ImageDraw
import numpy as np
def sample(p,index,hd=False):
 w,h=(1920,1080) if hd else (W,H)
 a=['-ss',f'{index/FPS:.9f}','-i',str(p),'-map','0:v:0','-an','-frames:v','1']
 if p.suffix=='.mp4':
  a+=['-vf','zscale=matrixin=709:matrix=gbr:rangein=limited:range=full:chromalin=left:dither=none:filter=spline36,format=gbrp']
 raw=shell(FF+a+['-pix_fmt','rgb24','-c:v','rawvideo','-threads','1','-f','rawvideo','pipe:1'])
 assert len(raw)==w*h*3
 return Image.frombytes('RGB',(w,h),raw)
def metric(a,b):
 r={'Y':0.,'RGB':0.,'mae':0.}
 w,h=a.size
 assert a.size==b.size
 n=w*h
 for y in range(0,h,192):
  crop=(0,y,w,min(h,y+192))
  delta=np.asarray(a.crop(crop),dtype='f')-np.asarray(b.crop(crop),dtype='f')
  d=delta[:,:,0]*.2126+delta[:,:,1]*.7152+delta[:,:,2]*.0722
  r['mae']+=float(abs(delta).sum(dtype='d'))/(n*3)
  r['RGB']+=float((delta**2).sum(dtype='d'))/(n*3)
  r['Y']+=float((d**2).sum(dtype='d'))/n
 for k in ('RGB','Y'):r[k]=round(-10*np.log10(max(r[k],1e-12)/255**2),3)
 return r
def edge_data(im,x0,y0,ratio):
 # Leading long edge of the diagonal gold cap, measured in native pixel space.
 # Find crossings in each row with a clean colour step around the cap.
 n=round(720*ratio);m=round(1390*ratio)
 out=[]
 for y in range(n,m):
  pred=3640*ratio-y*1.57
  xx=round(pred-73)
  rg=np.asarray(im.crop((x0+xx,y0+y,x0+xx+193,y0+y+1)),dtype='d')[0]
  c=rg[:,0]-rg[:,2]
  mask=c>39
  a,b=[np.flatnonzero(np.diff(np.r_[False,mask,False].astype(int))==t) for t in (1,-1)]
  if len(a)==0:continue
  j=(b-a).argmax()
  if b[j]-a[j]<68*ratio:continue
  x=a[j]
  if abs(x+xx-pred)>51*ratio or x<11 or x>len(c)-12:continue
  red=c[x-10:x+11]
  lum=rg[x-10:x+11]@np.array([.2126,.7152,.0722])
  def edge(v,low):
   l=np.median(v[:5]);r=np.median(v[-5:])
   if abs(r-l)<low or max(np.std(v[:5]),np.std(v[-5:]))>7:return None
   q=(v-l)/(r-l)
   if np.any(np.diff(q[4:-4])<-.14):return None
   def cross(t):
    j=np.flatnonzero((q[1:]>=t)&(q[:-1]<t))
    if len(j)!=1:return np.nan
    i=j[0];return i+(t-q[i])/(q[i+1]-q[i])
   aa,bb,cc=map(cross,(.1,.5,.9))
   if not np.isfinite([aa,bb,cc]).all() or not aa<bb<cc:return None
   return bb+xx+x-10,cc-aa
  for chan,val,low in [('C',red,55),('Y',lum,33)]:
   q=edge(val,low)
   if q:out.append((chan,y,*q))
 stats={}
 for chan in ['C','Y']:
  z=np.array([item[1:] for item in out if item[0]==chan]);ws={}
  if len(z)>10:
   for y,x,width in z:
    sub=z[abs(z[:,0]-y)<11]
    if len(sub)<8:continue
    slope,v=np.polyfit(sub[:,0]-y,sub[:,1],1)
    if abs(v-x)>.92 or not -1.95<slope<-1.2:continue
    ws[int(y)]=float(width/(1+slope**2)**.5)
  stats[chan]=ws
 return stats
def common_edges(pictures):
 series={k:edge_data(im,X,Y,PW/SW) for k,im in pictures.items()}
 report={}
 for channel in ('C','Y'):
  shared=sorted(set.intersection(*(set(v[channel]) for v in series.values())))
  report[channel]={'common_rows':len(shared)}
  if len(shared)<28:continue
  for k,v in series.items():
   a=[v[channel][y] for y in shared]
   report[channel][k]={name:round(float(np.percentile(a,p)),3) for name,p in [('median',50),('p90',90)]}
 return report
def wings(dest,trial=False):
 master=dest/MOV
 sourceFrame=534
 offset=475 if trial else 0
 others=sorted(dest.glob('Wing-*.mp4')) if trial else [dest/MOVIE]
 ims={'master':sample(master,sourceFrame-offset)}
 expected=render(sourceFrame)
 assert sig(ims['master'].tobytes())==sig(expected.tobytes())
 metrics={}
 for f in others:
  im=sample(f,sourceFrame-offset);ims[f.stem]=im
  box=(X,Y,X+PW,Y+PH)
  metrics[f.stem]=metric(ims['master'].crop(box),im.crop(box))
 metrics['edge']=common_edges(ims)
 print(json.dumps(metrics,indent=1))
 write_json(dest/'wing-pixels.json',metrics)
 if not trial:assert metrics[MOVIE[:-4]]['Y']>39
 # Compare high frequency detail in the actual encoded scene, not fitted source thumbnails.
 j=550-offset
 patches=[(1460,790,1904,1032),(2236,742,2680,984),(1407,1296,1851,1538),(1047,476,1491,718)]
 art=Image.new('RGB',(4*448+32,len(ims)*310+24),INK);d=ImageDraw.Draw(art)
 for i,(name,p) in enumerate([('RGB 母版',master)]+[(f.stem,f) for f in others]):
  im=sample(p,j)
  if i==0:assert sig(im.tobytes())==sig(render(550).tobytes())
  yy=20+310*i
  txt(d,21,yy+31,name,30,ACC if i==0 else WHITE,630)
  txt(d,1801,yy+31,'00:00:22:22     /     100%',26,MUTE,510,'en',2,'R')
  for j2,crop in enumerate(patches):
   art.paste(im.crop(crop),(18+448*j2,yy+50))
 art.save(dest/'wing-crops.png',compress_level=2)
def contact(dest,path,keys,perrow=3,w=720):
 h=w*9//16;pad=10
 im=Image.new('RGB',(perrow*(w+pad)+pad,((len(keys)+perrow-1)//perrow)*(h+pad)+pad),(32,38,45))
 for i,k in enumerate(keys):
  shot=sample(path,k)
  im.paste(shot.resize((w,h),Image.Resampling.LANCZOS),(pad+i%perrow*(w+pad),pad+i//perrow*(h+pad)))
 im.save(dest,quality=95,subsampling=0)
if __name__=='__main__':
 ap=argparse.ArgumentParser()
 ap.add_argument('folder');ap.add_argument('--trial',action='store_true')
 args=ap.parse_args();dest=(B/args.folder).resolve()
 wings(dest,args.trial)
