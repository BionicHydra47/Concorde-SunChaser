"""A local slanted-edge check on an actual gold spar at F059. No sharpening or chart inserts."""
from pathlib import Path
import numpy as np,json,sys
from PIL import Image
R=Path(__file__).resolve().parent

def width(im):
 # The in-scene spar is visibly orange. Use red minus blue to track its
 # leading edge, and report the crossing distance perpendicular to that edge.
 ar=np.asarray(im,dtype=np.float32)
 assert ar.shape==(1608,3840,3)
 ch=ar[:,:,0]-ar[:,:,2]
 rows=[]
 for y in range(720,1390):
  predicted=3640-y*1.57
  x0=int(predicted-68);x1=int(predicted+101)
  mask=ch[y,x0:x1]>39
  a,b=np.flatnonzero(np.diff(np.r_[False,mask,False].astype(int))==1),np.flatnonzero(np.diff(np.r_[False,mask,False].astype(int))==-1)
  if not len(a):continue
  j=(b-a).argmax()
  if b[j]-a[j]<72: continue
  x=x0+a[j]
  if abs(x-predicted)>54:continue
  profile=ch[y,x-9:x+10]
  left=np.median(profile[:5]);right=np.median(profile[-5:])
  if (right-left)<55 or max(np.std(profile[:5]), np.std(profile[-5:]))>6:continue
  ratio=(profile-left)/(right-left)
  if np.any(np.diff(ratio[4:-4])<-.11):continue
  def crossing(t):
   v=np.flatnonzero((ratio[1:]>=t)&(ratio[:-1]<t))
   if len(v)!=1:return np.nan
   k=v[0]
   return x-9+k+(t-ratio[k])/(ratio[k+1]-ratio[k])
  start,center,end=crossing(.1),crossing(.50),crossing(.9)
  if np.isfinite([start,center,end]).all() and start<center<end:
   rows.append((y,center,end-start))
 rows=np.array(rows)
 assert len(rows)>160,len(rows)
 perp=[]
 for y,c,w in rows:
  sub=rows[abs(rows[:,0]-y)<11]
  if len(sub)<8:continue
  slope,bias=np.polyfit(sub[:,0]-y,sub[:,1],1)
  if abs(bias-c)>.9 or not -1.95<slope<-1.20:continue
  perp.append(w/np.sqrt(1+slope*slope))
 assert len(perp)>140,len(perp)
 return dict(rows=len(perp),median=float(np.median(perp)),p90=float(np.percentile(perp,90)),mean=float(np.mean(perp)))
def run(folder):
 f=R/folder
 report={}
 for tag,path in [('stationary',f/'native_static.png'),('shutter',f/'native_59.png'),('final',R/'final4k/0059.png')]:
  if path.exists():
   with Image.open(path) as im:report[tag]=width(im)
 print(json.dumps(report,indent=2))
 (f/'edge-report.json').write_text(json.dumps(report,indent=2))
 return report
if __name__=='__main__':run(sys.argv[1])
