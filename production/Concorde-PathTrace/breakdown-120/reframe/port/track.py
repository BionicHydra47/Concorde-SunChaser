"""Fixed-gate, straight camera rail over V04 F1000. 103 frames, 24 fps.
Flight-time integration uses the original constant-speed segment after TURN_OUT.
All film coordinates at 3840x1608, top left origin, pixel centres i+0.5.
"""
from stations import *
from flank import flankcam
import csv
F0=313
N=103
FPS=24.
W,H=3840,1608
END=flankcam(76.)
C=np.array(load(PUPIL)['centre'])
RAIL=(np.array(END['cam'])-C)/76.
TARGET=np.array([-11.92,-5.1,-.328598])
D11=np.array([-11.92,-5.1,-.47])
BASE=np.asarray(END['worldPlane']); AZ=END['azimuth']
JET=END['speed']*np.array([math.cos(AZ),math.sin(AZ)])
SHADOW=np.array(END['umbraCenter'])
SHAFT_N=unit(np.array(END['fw']))
def sramp(t,l,r):
 # Integral in frame units of the C2 smootherstep.
 if t<=l:return 0.
 if t>=r:return t-.5*(l+r)
 x=(t-l)/(r-l)
 return (r-l)*x**4*(2.5+x*(-3.+x))
v0=.0013
vm=.014
ve=.00009
dmid=9.55
v1=(math.log(dmid)-7.5*v0-7.*vm)/(44.-7.5-7.)
v2=(math.log(76./dmid)-(15.+6.5)*vm-8.5*ve)/(43.-6.5-8.5)
def radius(t):
 u=v0*t+(v1-v0)*sramp(t,0.,15.)+(vm-v1)*sramp(t,30.,44.)
 u+=(v2-vm)*sramp(t,59.,72.)+(ve-v2)*sramp(t,85.,102.)
 return math.exp(u)
def shutter(t):
 rate=math.log(radius(t+.5)/radius(t-.5))
 return .19/math.sqrt(1.+(.19*rate/.00245)**2)
def moving(f):
 dt=(f-(N-1))/FPS
 return {'cam':(C+RAIL*radius(f)).tolist(),
         'worldPlane':(BASE+dt*JET).tolist(),
         'umbraCenter':(SHADOW+[.665*dt,0.]).tolist(),
         'shootTime':END['shootTime']+dt}
def cam(f):
 return {**END,**moving(f)}
def track():
 g=load(HOME/'stations.json')
 stations=np.array([x['primary']['center_m'] for x in g['stations']])
 stations[1]=C
 keys=['station1','station2','station3','station4','upper_wing','D11']
 points=np.vstack([stations,TARGET,D11])
 frames=[]; cols=[]
 for f in range(N):
  a=cam(f);d=radius(f)
  pr=project(a,points)
  row=dict(frame=f,master=F0+f,sec=f/FPS,depth_m=d,shutter_deg=360*shutter(f))
  fields={}
  for k,p,q in zip(keys,points,pr):
   x,y,z=q
   distance=np.linalg.norm(p-a['cam'])
   in_frame=bool(0<=x<W and 0<=y<H and z>0)
   fields[k]=dict(x=float(x),y=float(y),axial_m=float(z),distance_m=float(distance),in_frame=in_frame)
   for name,v in fields[k].items():row[k+'_'+name]=v
  assert np.allclose(pr[1],(W*.445,H*.365,d))
  assert np.allclose(END['fw'],a['fw']) and np.allclose(END['up'],a['up']) and a['scale']==END['scale']
  frames.append(dict(frame=f,master=F0+f,sec=f/FPS,depth_m=d,shutter_deg=row['shutter_deg'],
                     camera=a,points=fields))
  cols.append(row)
 assert abs(radius(N-1)-76.)<1.e-8
 assert min(np.diff([r['depth_m'] for r in frames]))>0
 assert np.allclose(np.linalg.norm(np.diff([r['camera']['worldPlane'] for r in frames],axis=0),axis=1),.603/FPS)
 out=dict(resolution=[W,H],fps=FPS,master_frames=[F0,F0+N-1],
  reference='VNext04 F1000. Pinhole at the same elevation and fixed 50.980443 degree horizontal gate, opposite flank at 15 degrees projected fuselage pitch.',
  projection='Top-left image edge at (0,0); pixel centres (i+.5,j+.5). in_frame checks gate and positive depth, not occlusion. Axial depth and Euclidean range are in metres. Station numbering from tail to nose.',
  motion='WorldPlane and shadow follow merge-f.py jet/shadow after turn at 0.603 km/s and 0.665 km/s. The camera mounting, view axes, white balance, exposure and aperture remain constant.',
  points_m=dict(zip(keys,points)),frames=frames)
 save('camera-track.json',out)
 with (HOME/'camera-track.csv').open('w',encoding='utf8',newline='') as h:
  writer=csv.DictWriter(h,list(cols[0]));writer.writeheader();writer.writerows(cols)
 return frames
if __name__=='__main__':
 a=track()
 print('speeds',v1,v2)
 for f in (0,10,17,30,41,44,49,56,59,68,75,85,92,95,100,102):
  z=a[f]
  print(f+F0,round(z['depth_m'],3),round(z['shutter_deg'],2),[np.round([v['x'],v['y']]).astype(int).tolist() for n,v in z['points'].items() if v['in_frame']])
