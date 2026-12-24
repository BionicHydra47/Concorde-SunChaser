"""D11 cutaway relink. All component and CloudA files are read-only."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
WING=HERE.parents[1]/'wing'
sys.path.insert(0,str(WING))
from camera import *
from PIL import Image,ImageDraw
CLOUD=ASSET.parent/'concorde/editor/locked/CloudA/airframe'
def read(f):return json.loads(f.read_text('utf8'))
source=read(R/'rig.json')['parts']
data=np.load(R/'mesh.npy',mmap_mode='r')
def part(i):
 a=source[i]
 return data[a['start']:a['start']+a['n']]
def coords(m):return m[:,:18].reshape(-1,3,6)[:,:,:3]
HERO=V(-11.92,-5.1,-.47)
HERO_POSE=[44.,30.,-8.,5.38,HERO,6.54]
def traces(at,ids):
 # Intersections with a Z line through the lens aim point (not the chief ray).
 result={}
 for i in ids:
  g=coords(part(i)).astype('d')
  a,b,c=g.transpose((1,0,2));u=b-a;v=c-a;w=at-a
  det=u[:,0]*v[:,1]-u[:,1]*v[:,0];det[np.abs(det)<1e-15]=np.nan
  k1=(w[:,0]*v[:,1]-w[:,1]*v[:,0])/det
  k2=(u[:,0]*w[:,1]-u[:,1]*w[:,0])/det
  ok=(k1>=0)&(k2>=0)&(k1+k2<=1)
  hz=a[ok,2]+u[ok,2]*k1[ok]+v[ok,2]*k2[ok]
  if len(hz):result[source[i]['name']]=np.unique(hz.round(6)).tolist()
 return result
def cloud():
 return np.fromfile(CLOUD/'plane.bin','<f4').reshape(-1,25),read(CLOUD/'plane.json')
def register():
 Vp,eye=view(0,3840,1608)
 hero=read(WING/'final4k/0000.json')
 assert np.array_equal(Vp,hero['transform']) and np.array_equal(eye,hero['eye'])
 m,g=cloud();evidence={}
 for name,ids in [('04',range(715,741,2)),('05',[796,797,798,799,801,877,878,879,880,882])]:
  key=next(v for k,v in g.items() if 'Starboard' in k and k.startswith(name))
  a=coords(m[key['first']:key['first']+key['n']]).reshape(-1,3)
  b=np.concatenate([coords(part(i)) for i in ids]).reshape(-1,3)
  error=np.max(np.abs(np.array([a.min(0),a.max(0)])-np.array([b.min(0),b.max(0)])))
  assert error<1e-5
  evidence[name]=dict(max_bounds_error_m=float(error),D11_parts=list(ids),min_xyz=a.min(0).tolist(),max_xyz=a.max(0).tolist())
 cam=read(HERE.parent/'port/flank/D_airframe.json')['camera']
 r=HERO-cam['cam'];d=np.dot(r,cam['fw'])
 center=np.array([1920,804])+1920./cam['scale']/d*np.array([r@cam['right'],-r@np.array(cam['up'])])
 z=traces(HERO,list(range(715,741,2))+list(range(796,884)))
 assert 'Wing/Starboard/dorsal1' in z and 'Olympus/Starboard/1/fairing1' in z
 report=dict(reference=[str(R/'rig.json'),str(CLOUD/'plane.bin'),str(WING/'final4k/0000.json')],aim_m=HERO.tolist(),camera_m=eye.tolist(),wing0_transform=Vp.tolist(),
  projected_F415_flank_D=center.tolist(),D11_to_CloudA=evidence,vertical_crossings_m=z,
  parts=[{t:source[q][t] for t in ('i','name','bounds')} for q in [731,737,747,749,750,780,1085,796,798,877,879,880,882]])
 (HERE/'registration.json').write_text(json.dumps(report,indent=2),'utf8')
 print(center,z)
if __name__=='__main__':register()
