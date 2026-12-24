"""Decode and check real frames and receipts. Metadata need only be computed once per complete run."""
from production import ROOT,TARGET,RECEIPTS,VARIANT,sources,fingerprint,digest,SPP,settings
from proof_read import checks
from audit import same
from PIL import Image
import numpy as np
import json,subprocess,csv,argparse
labels=['roof1','photographic_barrel','magazine-1','magazine1']
def tracks():
 d=json.loads((ROOT/'detail-anchors.json').read_bytes())
 with (ROOT/'detail-anchors.csv').open(newline='') as f:
  records={(int(row['frame']),row['part']):row for row in csv.DictReader(f)}
 assert len(records)==89*7 and len(d['frames'])==89
 assert (d['width'],d['height'])==(3840,1608)
 info={}
 for name in labels:
  t=d['timing'][name];visible=t['target_clear_17_until_end']
  assert visible is not None and visible<=182,(name,t)
  entries=[frame['objects'][name] for frame in d['frames'] if frame['k']>=visible]
  for k,obj in enumerate(entries,visible):
   row=records[k,name]
   assert obj['target_clear_17'] and int(row['visible_px'])==obj['visible_px'] and obj['visible_px']>0
   assert np.linalg.norm(np.array(obj['anchor_xy'])-obj['projected_xy'])<.709
   for xy,field in (('anchor_xy','anchor'),('projected_xy','project')):
    assert all(float(row[f'{field}_{q}'])==obj[xy][j] for j,q in enumerate('xy'))
  info[name]=dict(first=t['first'],usable_from=visible,high_visibility_from=t['above_90pct_peak'],end=237,
                  min_px=min(e['visible_px'] for e in entries),
                  min_px_after182=min(e['visible_px'] for e in entries[182-visible:]),
                  start_xy=entries[0]['anchor_xy'],end_xy=entries[-1]['anchor_xy'])
 for k,r in enumerate(d['frames']):
  assert r['local']==k and r['k']==149+k
  pose,v,span=settings(k+149)
  assert tuple(r['pose'])==pose and v==r['reveal'] and pose[0]==pose[2]==0
  assert abs(r['objects']['roof1']['projected_xy'][0]-1920)<.05
  if k>=33:
   a,b,c,e=[r['objects'][n] for n in labels]
   assert min(u['visible_px']/d['timing'][n]['peak'] for u,n in zip((a,b,c,e),labels))>.89
   x0,y0=a['anchor_xy'];x1,y1=b['anchor_xy'];x2,y2=c['anchor_xy'];x3,y3=e['anchor_xy']
   assert x2<x1<x0<x3 and y0<y1<y2 and abs(y3-y2)<1.
 print(json.dumps(info,ensure_ascii=True,indent=1))
 (ROOT/'visibility.json').write_text(json.dumps(info,indent=2))
 return info
def verify():
 from edge_verify import verify_installed,analyze,stats
 checks(VARIANT);same()
 impact=verify_installed()
 edge=analyze()
 info=tracks()
 assert [p.stem for p in sorted(TARGET.glob('*.png'))]==[f'{i:04d}' for i in range(89)]
 sig=fingerprint(sources())
 assert sig==json.loads((ROOT/'render-inputs.json').read_bytes())['digest']
 keep=[];prev=None;sheetframes=[0,8,10,12,15,17,19,21,24,27,31,35,38,42,59,88]
 w,h=640,268
 board=Image.new('RGB',(w*4,h*4),'#050d1b')
 for k in range(89):
  m=json.loads((RECEIPTS/f'{k:04d}.json').read_bytes())
  pose,v,span=settings(k+149)
  p=TARGET/f'{k:04d}.png'
  if k in impact['frames']:
   assert m['effective_source']==impact['effective_source']
  else:assert 'effective_source' not in m
  assert m['source']==sig and m['samples']==SPP and m['frame']==k and m['global_frame']==k+149
  assert list(pose)==m['pose'] and v==m['reveal'] and list(span)==m['section']
  assert m['bytes']==p.stat().st_size and m['sha256']==digest(p)
  with Image.open(p) as im:
   assert im.mode=='RGB' and im.size==(3840,1608) and im.format=='PNG'
   im.load();lum=np.asarray(im.convert('L'))
   floor=stats(im);orange=floor['orange']
   assert orange<18000 and floor['patches']==0,(k,floor)
   hit=int((lum>=253).sum());black=int((lum<=1).sum())
   assert lum.std()>15 and hit<.005*lum.size and black<.02*lum.size,(k,lum.std(),hit,black)
   if k in sheetframes:
    i=sheetframes.index(k)
    board.paste(im.resize((w,h),Image.Resampling.LANCZOS),((i%4)*w,(i//4)*h))
   small=np.asarray(im.resize((960,402),Image.Resampling.BOX).convert('L')).astype('i2')
   delta=round(float(abs(prev-small).mean()),4) if prev is not None else None
   if delta is not None:assert 0<delta<15.,(k,delta)
   prev=small
   keep.append(dict(frame=k,sha256=m['sha256'],time_s=m['took'],bytes=m['bytes'],delta=delta,orange_floor=orange,
                    luma_mean=round(float(lum.mean()),3),luma_std=round(float(lum.std()),3),hot=hit,black=black))
 assert len({m['sha256'] for m in keep})==89
 board.save(ROOT/'final-sheet.jpg',quality=96,subsampling=0)
 report=dict(frames=89,geometry=VARIANT,signature=sig,samples=SPP,tracks=info,corrected=impact['frames'],effective_source=impact['effective_source'],
  total_seconds=round(sum(q['time_s'] for q in keep),2),size_bytes=sum(q['bytes'] for q in keep),
  max_luma_delta=max(q['delta'] for q in keep[1:]),max_floor_orange=max(q['orange_floor'] for q in keep),records=keep)
 (ROOT/'final-verified.json').write_text(json.dumps(report,indent=1))
 print({k:v for k,v in report.items() if k not in ['records','tracks']})
def encode():
 name=ROOT/'science-review-1920.mp4'
 cmd=['ffmpeg','-v','error','-n','-framerate','24','-i',str(TARGET/'%04d.png'),'-an','-vf','scale=1920:804:flags=lanczos:out_color_matrix=bt709:out_range=tv:in_range=full,format=yuv420p','-c:v','libx264','-threads','6','-preset','medium','-crf','12','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-movflags','+faststart',str(name)]
 if not name.exists():subprocess.run(cmd,check=True)
 cmd=['ffmpeg','-v','error','-xerror','-i',str(name),'-map','0:v:0','-f','framehash','-hash','sha256','-']
 raw=subprocess.check_output(cmd).decode('ascii')
 rows=[v.split(',') for v in raw.splitlines() if v and not v.startswith('#')]
 assert '#dimensions 0: 1920x804' in raw and '#tb 0: 1/24' in raw
 assert len(rows)==89 and len({row[-1].strip() for row in rows})==89
 for k,row in enumerate(rows):
  assert [int(q) for q in row[:5]]==[0,k,k,1,1920*804*3//2]
 (ROOT/'science-review-1920.framehash').write_text(raw,encoding='ascii')
 print('Decoded 89 unique frames at 1920 x 804, 24 fps',digest(name))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--tracks',action='store_true')
 if p.parse_args().tracks:tracks()
 else:verify();encode()
