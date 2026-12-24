"""Read the diagnostic frames and compare the same camera with and without shutter integration."""
from camera import *
from sampling import taps
from PIL import Image,ImageDraw
def image6(p):
 with Image.open(p) as im:
  assert im.size==(3840,1608) and im.mode=='RGB'
  return im.copy()
def gray(im):
 a=np.asarray(im,dtype='f');return a[:,:,0]*.2126+a[:,:,1]*.7152+a[:,:,2]*.0722
def hist(im):
 a=gray(im)
 g=np.hypot(a[1:,1:]-a[:-1,1:],a[1:,1:]-a[1:,:-1])
 q=float(np.percentile(g,98.5))
 return dict(energy=float(np.sqrt(np.mean(g**2))),sharp98=q,maximum=int(a.max()),mean=float(a.mean()))
def flow():
 # Same material points across a shutter, not image-derived optical flow.
 xyz=np.load(ROOT/'detail.npy',mmap_mode='r')[::145,0,:3]
 p=np.c_[xyz,np.ones(len(xyz),'f')]
 records={}
 for k in range(119):
  def xy(t):
   vp,eye=view(t,3840,1608)
   z=p@vp.T
   return np.divide(z[:,:2],z[:,3:],out=np.full((len(z),2),np.nan),where=z[:,3:]>.08)*np.array([1920,804])
  x=xy(k);d=xy(k+.03375)-xy(k-.03375)
  mask=(np.abs(x)<[960,402]).all(1)&np.isfinite(d).all(1)
  records[k]=np.percentile(np.linalg.norm(d[mask],axis=1),[50,90,100]).round(3).tolist()
 return records
def inspect(folder):
 f=ROOT/folder; desk=Image.new('RGB',(1536,3*672+2*8),(4,7,12))
 ims={k:image6(f/f'native_{k}.png') for k in [0,59,118,'static']}
 for j,k in enumerate([0,59,118]):
  desk.paste(ims[k].resize((1536,643),Image.Resampling.LANCZOS),(0,j*680))
  ImageDraw.Draw(desk).text((10,j*680+650),f'F{k:03d}',fill='white')
 desk.save(f/'overview.jpg',quality=97,subsampling=0)
 crops=Image.new('RGB',(1604,3*384+2*8),(6,12,18)); d=ImageDraw.Draw(crops)
 reports={}
 for i,(x,y) in enumerate([(1750,610),(2040,1104),(895,880)]):
  box=(x-400,y-176,x+400,y+176)
  cmp={}
  for j,key in enumerate(['static',59]):
   im=ims[key].crop(box)
   crops.paste(im,(j*804,i*392))
   d.text((j*804+10,i*392+355),str(key)+'   /   100 %',fill='white')
   cmp[str(key)]=hist(im)
  reports[str(box)]=cmp
 crops.save(f/'detail.png',compress_level=2)
 stats={}
 for n in [16,32,48,64]:
  r=taps(n)
  c=np.corrcoef(r.T)
  stats[n]={'x_time':float(c[0,2]),'y_time':float(c[1,2])}
  assert abs(c[0,2])<.10 and abs(c[1,2])<.10
 v=dict(samples=stats,flow=flow(),crops=reports)
 (f/'diagnostics.json').write_text(json.dumps(v,indent=1))
 print('max median / 90% / max',np.max(np.array(list(v['flow'].values())),axis=0))
 print(reports)
if __name__=='__main__':inspect(sys.argv[1])
