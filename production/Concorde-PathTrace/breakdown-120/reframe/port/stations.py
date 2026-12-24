"""CloudA surface registration and fixed F1000-axis dolly proposal. No GPU use."""
import hashlib, json, math
from pathlib import Path
import numpy as np
HOME=Path(__file__).resolve().parent
PT=HOME.parents[2]
V04=PT/'vnext/release-vnext04'
FR=V04/'phase2/flight/frames'
PROD=PT.parent/'Concorde-Production'
MODEL=PROD/'concorde/editor/locked/CloudA/airframe'
PUPIL=PROD/'SunChaser/Pupil06/object-full.json'
SOURCE=1000
def dig(path):
 with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(path):return json.loads(Path(path).read_bytes())
def save(path,d):
 p=HOME/path
 assert p.resolve().is_relative_to(HOME)
 p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False,default=lambda x:np.asarray(x).tolist()),'utf8')
def unit(v):return v/np.linalg.norm(v)
def geom():
 group,desc=next((k,d) for k,d in load(MODEL/'plane.json').items() if k.startswith('01b'))
 assert (desc['first'],desc['n'])==(92412,65040)
 m=np.fromfile(MODEL/'plane.bin','<f4').reshape(-1,25)
 m=m[desc['first']:desc['first']+desc['n']]
 rows=m[:,:18].reshape(-1,3,6).astype(float)
 def mat(v):
  return rows[np.isclose(m[:,-1],v,atol=1e-6)]
 def byx(v):
  a=mat(v)
  x=a[:,:,0].mean(1)
  return np.split(a[x.argsort()], np.where(np.diff(np.sort(x))>.3)[0]+1)
 def centroid(a):
  pts=a[:,:,:3].reshape(-1,3)
  lo,hi=pts.min(0),pts.max(0)
  avg=(lo+hi)*.5
  avg[2]=pts[:,2].mean()
  return dict(center_m=avg,mean_normal=unit(a[:,:,3:].mean((0,1))),extent_m=hi-lo,
              min_m=lo,max_m=hi,faces=len(a))
 stations=[]
 for i,(main,edge) in enumerate(zip(byx(.917),byx(.916)),1):
  assert len(main)==458 and len(edge)==184
  stations.append(dict(station_aft_to_fore=i,primary=centroid(main),edge=centroid(edge),satellites=[]))
 assert len(stations)==4
 sat=mat(.915)
 radial=sat[:,:,:2].mean(1)-stations[2]['primary']['center_m'][:2]
 quad=np.rint(np.angle(radial[:,0]+radial[:,1]*1j)/(math.pi/2)).astype(int)%4
 for j,label in enumerate(['+x','+y','-x','-y']):
  a=sat[quad==j]
  assert len(a)==390
  stations[2]['satellites'].append(dict(offset=label,**centroid(a)))
 hero=load(PUPIL)
 assert np.linalg.norm(stations[1]['primary']['center_m']-hero['centre'])<5e-6
 return dict(source_mesh=str(MODEL/'plane.bin'),source_mesh_sha256=dig(MODEL/'plane.bin'),
        mission_group=group,mission_start_triangle=desc['first'],mission_triangles=desc['n'],
        pane_tags={k:round(v[-1],3) for k,v in desc['materials'].items() if k.startswith('Optical')},
        units='metre, CloudA airframe model, +x nose, +z dorsal',stations=stations,
        position_estimator='x,y from extents; z from mean of all face corners; actual aperture center for station 2 provided separately by Pupil06',
        hero_station_aft_to_fore=2,hero_reference=str(PUPIL),
        hero_exact={key:hero[key] for key in ('centre','normal','U','V')})
def project(camera,p,w=3840,h=1608):
 a=np.asarray(p)-camera['cam']
 z=a@camera['fw'];k=.5*w/camera['scale']/z
 return np.stack([w*.5+k*(a@camera['right']),h*.5-k*(a@camera['up']),z],-1)
def cam_for_d(d,source=SOURCE):
 a=load(FR/f'F{source:04}.json')['camera']
 c=np.array(load(PUPIL)['centre'])
 a['cam']=(c+d*(-np.array(a['fw'])+.11*a['scale']*np.array(a['right']))).tolist()
 return a
def positions():
 g=geom()
 save('stations.json',g)
 src=load(FR/f'F{SOURCE:04}.json')
 c=np.array(g['hero_exact']['centre'])
 p=np.array([s['primary']['center_m'] for s in g['stations']]);p[1]=c
 opts={}
 for label,d in [('A_glass',.52),('B_station',1.68),('C_four',10.5),('D_spine',25.),('E_airframe',74.)]:
  a=cam_for_d(d)
  proj=project(a,p)
  assert np.linalg.norm(proj[1]-[.445*3840,804,d])<1e-6
  opts[label]=dict(depth_m=d,camera=a,centres_4k_px_z_m=proj,
      estimated_primary_glass_diameter_px=3840*.1184/(2*a['scale']*d))
 v=src['camera']
 out=dict(source_frame=SOURCE,source_path=str(FR/f'F{SOURCE:04}.json'),source_camera=v,
      source_station_projection=project(v,p),projection='x,y from top left edge at 3840x1608; z metres forward; no roll/axis change; positions only, no pixel remap',
      hfov_deg=math.degrees(2*math.atan(v['scale'])),vfov_deg=math.degrees(2*math.atan(v['scale']*1608/3840)),
      centre_m=c,options=opts)
 save('cameras.json',out)
 return out
if __name__=='__main__':
 o=positions()
 for label,k in o['options'].items():print(label,k['camera']['cam'],np.round(k['centres_4k_px_z_m'][:,:2]).astype(int).tolist())
