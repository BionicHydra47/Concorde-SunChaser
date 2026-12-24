"""Visible ID bounds and world-space annotation anchors. All coordinates are zero-based pixel centres."""
from rail import *
import csv
def cap():
 # The rivet apex has 14 incident shell faces, a ring sample has 6.
 m=np.load(WING/'detail.npy',mmap_mode='r')
 surface=(m[:,0,6]==3)&(np.abs(m[:,0,0]+10.84)<.009)&(np.abs(m[:,0,1]+5.36)<.098)
 a,n=np.unique(m[surface,:,:3].reshape(-1,3),return_counts=True,axis=0)
 assert n.max()==14 and (n==14).sum()==1
 return a[n.argmax()].astype(float)
def surface(x,y,idx):
 hits=list(traces(V(x,y,0),idx).values());assert len(hits)==1
 return V(x,y,max(hits[0]))
skin=surface(-11.92,-5.1,[731])
bay=np.array([surface(x,y,[731,733]) for x,y in [(-12.33,-4.),(-10.84,-4.),(-10.84,-5.7),(-12.33,-5.7)]])
nozzles=np.array([surface(-18.46,y,[n]) for y,n in [(-4.211,796),(-5.643,877)]])
hood=np.array([surface(-19.76,y,[n]) for y,n in [(-4.40,796),(-5.832,877)]])
rivet=cap()
def bounds(mask):
 x=np.flatnonzero(mask.any(axis=0));y=np.flatnonzero(mask.any(axis=1))
 return [int(x[0]),int(y[0]),int(x[-1]),int(y[-1])] if len(x) else ['']*4
def ident(mask,pt):
 x,y=np.rint(pt).astype(int)
 return int(mask[y,x]) if 0<=x<3840 and 0<=y<1608 else -1
def nozzle_band(pix):
 # Slivers glimpsed through remote elevon gaps are part of the asset.
 # Keep the main continuous visible row range for a callout box. Save both extents.
 mask=(pix==1)|(pix==2)
 rows=mask.sum(1);indices=np.flatnonzero(rows)
 if len(indices):
  group=max(np.split(indices,np.flatnonzero(np.diff(indices)>1)+1),key=lambda s:rows[s].sum())
  mask[:group[0]]=False;mask[group[-1]+1:]=False
 return bounds(mask)
def targets():
 return dict(inner=nozzles[0],outer=nozzles[1],inner_exit=hood[0],outer_exit=hood[1],skin=skin,rivet=rivet,aim=HERO)
def save():
 rows=[]
 focus=targets()
 placements=dict(reference_world_m={k:v.tolist() for k,v in focus.items()},bay_world_m=bay.tolist(),
  F415_flank_D={k:at_entry(v).tolist() for k,v in focus.items()},frames=[])
 with (HERE/'tracking.csv').open('w',encoding='utf8',newline='') as f:
  hdr=['frame','timeline','cut_x_m','nozzle_visible','skin_visible','rivet_visible']
  for k in ['nozzle','bay','cap']:hdr+=[f'{k}_{j}' for j in ['left','top','right','bottom']]
  for k in focus:hdr.extend([k+'_x',k+'_y'])
  w=csv.DictWriter(f,hdr);w.writeheader()
  for i in range(59):
   if not (HERE/'masks'/f'{i:04}.png').exists():raise FileNotFoundError('Run trackpass.py first')
   pix=np.asarray(Image.open(HERE/'masks'/f'{i:04}.png'))
   m,e=matrix(i)
   pts={k:project(m,v) for k,v in focus.items()}
   fig=project(m,bay)
   codes={k:ident(pix,v) for k,v in pts.items()}
   b1=nozzle_band(pix);b2=np.r_[fig.min(0),fig.max(0)].round(3).tolist();b3=bounds((pix==4)|(pix==5))
   good=int(codes['inner']==1 and codes['outer']==2 and codes['inner_exit']==1 and codes['outer_exit']==2 and b1[0]>0 and b1[1]>0)
   p=[i,i+416,round(strip(i),5),good,int(codes['skin']==3),int(codes['rivet']==5),*b1,*b2,*b3]
   row=dict(zip(hdr,p+[round(float(x),3) for pair in pts.values() for x in pair],strict=True))
   w.writerow(row);rows.append(row)
   placements['frames'].append(dict(frame=i,timeline=i+416,eye=e.tolist(),projection=m.tolist(),bay_corners=fig.tolist(),id_checks=codes,nozzle_full_extent=bounds((pix==1)|(pix==2)),nozzle_callout=b1))
   if i%5==0 or 16<=i<=24:print(i,b1,b3,codes)
  (HERE/'camera-tracks.json').write_text(json.dumps(placements,indent=1),'utf8')
 for key in ['nozzle_visible','skin_visible','rivet_visible']:
  print(key,[r['frame'] for r in rows if r[key]])
 return rows
if __name__=='__main__':save()
