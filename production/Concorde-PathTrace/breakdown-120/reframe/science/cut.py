"""Station 1. A stable side view; the hull in front of the lens recedes."""
from science import *
import csv
XR=(-8.46,-6.60)
CENTRE=(-7.530,-.074,1.62622)
POINTS={
 345: CENTRE,
 350: (-7.611,-.172,1.054),
 351: (-7.65,-.243,.389),
 352: (-7.802,-.227,.149),
 353: (-7.258,-.227,.149),
 347: (-7.96,-.360,-.521),
 348: (-7.53,-.327,1.10),
}
def ease(x):
 x=max(0.,min(1.,x))
 return x*x*x*(10+x*(6*x-15))
def settings(k):
 u=ease((k-149.)/62.)
 v=ease((k-159.)/53.)
 return ((0.,24.,0.,7.56-1.04*u,-7.530,.59-.045*u,16.-2.2*u),v,XR)
def project(pose,v,w,h):
 vp,*_=camera(pose,w/h)
 q=vp@np.array([*v,1.])
 return np.array([.5*w*(1.+q[0]/q[3]),.5*h*(1.-q[1]/q[3])])
def point_data(scene,k):
 pose,v,xr=settings(k)
 scene.idpass(pose,v,xr)
 w,h=scene.size
 row={}
 for i,p in POINTS.items():
  tgt=project(pose,p,w,h)
  ids=(scene.ids==i)
  y,x=np.nonzero(ids)
  name=scene.scene.names[i].split('/')[-1]
  entry=row[name]=dict(geometry_id=i,world_xyz_m=p,projected_xy=tgt.round(3).tolist(),visible_px=int(x.size),box_xyxy=None,anchor_xy=None)
  if x.size:
   close=np.argmin((x+.5-tgt[0])**2+(y+.5-tgt[1])**2)
   entry['box_xyxy']=[int(x.min()),int(y.min()),int(x.max()),int(y.max())]
   entry['anchor_xy']=[float(x[close]+.5),float(y[close]+.5)]
   assert scene.ids[y[close],x[close]]==i
 return dict(k=k,pose=pose,reveal=v,section_bottom_z=1.68-2.32*v,objects=row)
def points():
 scene=View(3840)
 assert np.max(np.abs(transforms(scene.scene)-np.eye(4)))==0
 rows=[point_data(scene,i) for i in range(149,238)]
 labels=rows[0]['objects'].keys()
 timing={}
 for name in labels:
  pix=[r['objects'][name]['visible_px'] for r in rows]
  first=lambda cut:next((149+i for i,x in enumerate(pix) if x>0 and x>=cut),None)
  timing[name]=dict(first=first(1),above_90pct_peak=first(.9*max(pix)),peak=max(pix))
 for r in rows:
  assert r['objects']['roof1']['visible_px']>0
  assert abs(r['objects']['roof1']['projected_xy'][0]-1920.)<.05
 (ROOT/'anchors.json').write_text(json.dumps(dict(width=3840,height=1608,coordinates='upper-left origin, pixel centres at (x+0.5,y+0.5), anchor_xy sampled on visible geometry',timing=timing,frames=rows),indent=1))
 with (ROOT/'anchors.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['frame','part','visible_px','anchor_x','anchor_y','project_x','project_y'])
  for r in rows:
   for n,o in r['objects'].items():w.writerow([r['k'],n,o['visible_px'],*(o['anchor_xy'] or ['','']),*o['projected_xy']])
 print('timing',timing,flush=True)
def keys():
 raw=[settings(k)for k in range(0,238)]
 draw(raw,'key',1920,48,[149,178,190,237])
if __name__=='__main__':
 keys()
 points()

