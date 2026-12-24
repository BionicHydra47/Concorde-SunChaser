"""Inspectable counts, centre tracks and shot-to-shot continuity. CPU only."""
from check_path import rig, camera, transforms, SRC, ROOT, match, np
import csv, json
from collections import Counter
from render import digest
def metrics():
 groups={}
 for group in ('Body','Wing','Olympus','Science','Gear','Fin'):
  pieces=[p for p in rig.parts if p['name'].split('/')[0]==group]
  groups[group]=dict(parts=len(pieces),triangles=sum(p['n'] for p in pieces))
 assert sum(q['parts'] for q in groups.values())==805
 assert sum(q['triangles'] for q in groups.values())==1126392
 def count(prefix,suffix):return sum(n.startswith(prefix+'/') and n.split('/')[-1].startswith(suffix) for n in rig.names)
 details={g+'/'+s:count(g,s) for g,s in [('Body','frame'),('Body','stringer'),('Body','rack'),('Wing','spar'),('Wing','lattice')]}
 details['Science/stations']=len(set(n.split('/')[1] for n in rig.names if n.startswith('Science/')))
 details['Olympus/engines']=len(set(tuple(n.split('/')[1:3]) for n in rig.names if n.startswith('Olympus/')))
 shifted=abs(rig.calc(114.)-rig.calc(20.)).max(axis=(1,2))
 result=dict(parts=len(rig.parts),triangles=len(rig.mesh),group_by_rig_id=groups,details=details,
   held_indices=[i for i,s in enumerate(shifted) if s<.001],named_groups=len(set(rig.names)),source_sha256=digest(SRC/'D10-rig/rig.json'))
 path=ROOT/'part-counts.json'
 path.write_text(json.dumps(result,indent=2))
 return result
def annotations():
 events={331:'nose',183:'airframe',374:'rudder',437:'wing',341:'tracker',481:'engine_L_0',532:'engine_L_1',664:'engine_R_0',715:'engine_R_1',763:'gear'}
 with (ROOT/'projection.csv').open('w',encoding='utf8',newline='') as output:
  writer=csv.writer(output)
  writer.writerow(['frame']+[name+'_'+axis for name in events.values() for axis in ['x','y']])
  for k in range(119):
   vp=camera(k)[0]
   m=transforms(rig,k)
   row=[k]
   for i in events:
    ctr=np.array(rig.parts[i]['bounds']).mean(0)
    q=vp@m[i]@np.r_[ctr,1.]
    xy=q[:2]/q[3]*[1920,-804]+[1920,804]
    assert 0<xy[0]<3840 and 0<xy[1]<1608,(k,i)
    row.extend(np.round(xy,3))
   writer.writerow(row)
def bridge():
 centers=np.asarray([np.asarray(p['bounds']).mean(0) for p in rig.parts])
 t=rig.calc(114)
 c=np.einsum('nij,nj->ni',t[:,:3,:3],centers)+t[:,:3,3]
 last=None;velocity=None;rows=[]
 for k in range(82,125):
  m=camera(k)[0] if k<=118 else match.camera(k-119)[0]
  x=c@m[:,:3].T+m[:,3]
  x=x[:,:2]/x[:,3:]*[1920.,-804.]
  if last is not None:
   d=x-last
   if velocity is not None:
    r=d-velocity
    rows.append(dict(k=k,p95_speed=round(float(np.quantile(np.linalg.norm(d,axis=1),.95)),3),
                         p95_acceleration=round(float(np.quantile(np.linalg.norm(r,axis=1),.95)),3)))
   velocity=d
  last=x
 (ROOT/'bridge.json').write_text(json.dumps(rows,indent=2))
 return rows
if __name__=='__main__':
 print(metrics());annotations()
 print(bridge()[-16:])
