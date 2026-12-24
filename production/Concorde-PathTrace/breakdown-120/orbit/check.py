"""Decode every PNG, compare receipts, inspect cuts and issue a per-frame manifest."""
from render4k import *
from sampler import velocity,shutter,pattern
from concurrent.futures import ThreadPoolExecutor
import json,csv
folder=ROOT/'final4k'
hashes=json.loads((folder/'version.json').read_text())
assert hashes==dict(versions=version(),width=3840,trace=True,samples=None)
assert sorted(int(p.stem) for p in folder.glob('*.png'))==list(range(297))
def frame(k):
 path=folder/f'{k:04}.png'
 rec=json.loads((folder/'receipts'/f'{k:04}.json').read_text())
 assert rec['k']==k and rec['spp']==taps(k) and rec['png']==digest(path)
 with Image.open(path) as img:
  assert img.mode=='RGB' and img.size==(3840,1608)
  img.load();assert hashlib.sha256(img.tobytes()).hexdigest()==rec['rgb']
  thumb=np.asarray(img.resize((320,134),Image.Resampling.BOX)).astype(np.float32)
  luma=thumb@np.array([.2126,.7152,.0722],dtype=np.float32)
  rec['mean']=round(float(luma.mean()),3)
  rec['sd']=round(float(luma.std()),3)
  rec['p99']=round(float(np.percentile(luma,99)),3)
  rec['lit']=round(float((luma>65.).mean()),4)
  rec['white']=round(float((luma>249.).mean()),4)
  return rec,thumb
with ThreadPoolExecutor(4) as pool:records,thumbs=zip(*pool.map(frame,range(297)))
assert len(set(x['rgb'] for x in records))==297
pilot_folder=ROOT/'sample4kC'
pilot_keys=[0,92,119,163,183,198,237,296]
assert json.loads((pilot_folder/'version.json').read_text())==hashes
for i in pilot_keys:
 p=pilot_folder/f'{i:04}.png'
 with Image.open(p) as im:
  rgb=hashlib.sha256(im.tobytes()).hexdigest()
  assert records[i]['rgb']==rgb,(i,rgb,records[i]['rgb'])
for n in sorted(set(x['spp'] for x in records)):
 vals=np.array(pattern(n))
 assert np.max(np.abs(vals.mean(axis=0)))<1.e-8
 assert np.max(np.abs(np.corrcoef(vals.T)-np.eye(5)))<.15
assert max(shutter(k)*velocity()[k] for k in range(297))<1.651
arr=np.stack(thumbs);steps=np.abs(np.diff(arr,axis=0)).mean((1,2,3))
mx={str(k+1):round(float(steps[k]),3) for k in np.argsort(-steps)[:8]}
for k,x in enumerate(records):
 if k:x['delta']=round(float(steps[k-1]),3)
stats={key:{'min':min((x[key],x['k']) for x in records),'max':max((x[key],x['k']) for x in records)} for key in ('mean','sd','p99','lit','white')}
dolly=json.loads((ROOT/'clearance.json').read_text())
assert len(dolly)==593
nearest=min(dolly,key=lambda q:q['clearance_capped_2m'])
summary=dict(frames=297,width=3840,height=1608,fps=24,duration=12.375,parts=805,triangles=1126392,source=hashes,matched_C_pilot=pilot_keys,
    max_estimated_shutter_path_px=round(float(max(shutter(k)*velocity()[k] for k in range(297))),4),
    total_samples=sum(r['spp'] for r in records),total_png_bytes=sum(p.stat().st_size for p in folder.glob('*.png')),
    decoded_rgb_chain=hashlib.sha256(b''.join(bytes.fromhex(r['rgb']) for r in records)).hexdigest(),nearest_sample=nearest,statistics=stats,largest_motion_steps=mx,seconds_render=round(sum(r['seconds'] for r in records),1))
print(json.dumps(summary,indent=1))
assert nearest['clearance_capped_2m']>.30
assert stats['p99']['min'][0]>75 and stats['lit']['min'][0]>.015 and stats['white']['max'][0]<.18
(ROOT/'qc.json').write_text(json.dumps({**summary,'receipts':records},indent=1),encoding='utf8')
contact(folder,TAKES,ROOT/'contact.jpg',cols=5,pw=480)
contact(folder,list(range(164,212,2)),ROOT/'undercarriage.jpg',cols=4,pw=448)
with (ROOT/'trajectory.csv').open('w',newline='',encoding='utf8') as f:
 output=csv.writer(f);output.writerow(['frame','seconds','X','Y','Z','azimuth','elevation','roll','horizontal_fov','focus','aperture_control','aperture_radius','speed_p95_estimate_px','shutter_frames','spp'])
 for k in range(297):output.writerow([k,round(k/24.,6),*curve(EYES,k).round(6),*curve(LENS,k).round(6),round(.045*curve(LENS,k)[-1],8),round(velocity()[k],5),round(shutter(k),8),taps(k)])
print('OK',digest(ROOT/'qc.json'))

