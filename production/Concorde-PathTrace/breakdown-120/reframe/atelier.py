"""Stage only the changed first act. All sealed media from frame 594 onwards
is read from the earlier 4K production, never re-sampled or re-encoded.
"""
from opening import *
import argparse
from conform import usable,distinct
PART=WORK/'gates';PART.mkdir(exist_ok=True)
def pieces():
 for c in SHOTS:
  n=(c.stop-c.start+53)//54
  for j in range(n):
   yield (c.start+round((c.stop-c.start)*j/n),c.start+round((c.stop-c.start)*(j+1)/n))
def full(a,b):return all(usable(path(k)) for k in range(a,b))
def deps(a,b):
 p=[R/'opening.py',P/'plates.py',P/'timeline.py',P/'edit/drawings/top.png']
 if a<313:p.append(R/'assembly/pin-check.json')
 if a==149 or 149<a<238:p.append(R/'science/detail-anchors.csv')
 if 238<=a<313:p.append(R/'assembly/travel.csv')
 if 313<=a<416:p.extend([R/'port/camera-track.csv',R/'port/camera-track.json',R/'winglink/camera-tracks.json',R/'inset/QC.json'])
 if 416<=a<475:p+=[R/'winglink/tracking.csv']
 if a>=475:p.extend([P/'wing/labels/tracks.csv',P/'wing/READY.json'])
 return {x.relative_to(P).as_posix():stamp(x) for x in p}
def key(a,b):
 f=[]
 for k in range(a,b):
  p=path(k)
  if 313<=k<416:
   small=inset(k)[0]
   f+=[(small.stat().st_size,small.stat().st_mtime_ns)]
  f.append((str(p.relative_to(P)),p.stat().st_size,p.stat().st_mtime_ns))
 return sig(json.dumps([a,b,f,deps(a,b)]).encode('utf8'))
def cached(a,b,token):
 for p in PART.glob(f'{a:04d}-{b:04d}-{token[:12]}*.json'):
  h=read(p);clip=p.with_suffix('.mp4')
  if h['key']==token and clip.is_file() and clip.stat().st_size==h['bytes'] and len(h['frames'])==b-a:return p
 return None
def segment(a,b,token):
 guard(2300,1600,8);check_run()
 assert 0<=a<b<=CUT and scene(a)==scene(b-1)
 p=distinct(PART/f'{a:04d}-{b:04d}-{token[:12]}.mp4')
 cmd=['ffmpeg','-hide_banner','-loglevel','error','-xerror','-nostdin','-n','-filter_threads','1','-f','rawvideo','-s:v','3840x2160','-pix_fmt','rgb24','-framerate','24','-i','pipe:0','-map','0:v','-an','-c:v','libx264rgb','-pix_fmt','rgb24','-color_range','pc','-colorspace','rgb','-color_primaries','bt709','-color_trc','bt709','-threads','3','-preset','veryfast','-qp','0','-g','24','-bf','0','-x264-params','rc-lookahead=0:scenecut=0:ref=2','-video_track_timescale','24000','-movflags','+write_colr',str(p)]
 rows=[];t=time.monotonic()
 with sp.Popen(cmd,stdin=sp.PIPE,bufsize=1<<20) as job:
  try:
   for k in range(a,b):
    check_run();src=path(k)
    assert src.parent.name=='final4k' and (src.is_relative_to(R) if k<475 else src.is_relative_to(P/'wing/final4k'))
    raw=src.read_bytes()
    with Image.open(io.BytesIO(raw)) as im:
     assert im.mode=='RGB' and im.size==(3840,1608)
     video=frame(k,im).tobytes()
    row=dict(id=k,file=src.relative_to(P).as_posix(),asset=sig(raw),rgb=sig(video))
    if 313<=k<416:
     ip,n=inset(k)
     row.update(inset=ip.relative_to(P).as_posix(),reference=n,inset_sha=stamp(ip))
    rows.append(row)
    assert job.stdin.write(video)==W*H*3
    del video,raw
  finally:job.stdin.close()
  code=job.wait()
  if code:raise sp.CalledProcessError(code,cmd)
 v=probe(p)[0]
 assert v['pix_fmt']=='gbrp' and v['duration_ts']==1000*(b-a) and int(v['nb_frames'])==b-a and v['has_b_frames']==0
 assert key(a,b)==token
 md=p.with_suffix('.json')
 write_json(md,dict(start=a,stop=b,key=token,frames=rows,bytes=p.stat().st_size,sha256=stamp(p),deps=deps(a,b)))
 line(f'Conformed {scene(a)[1].ident} {a}..{b-1}: {time.monotonic()-t:.1f}s')
 return md
def scan(produce=True):
 done=0;pending=[];stage=[];left=[]
 for a,b in pieces():
  if not full(a,b):left.append([a,b]);continue
  token=key(a,b)
  old=cached(a,b,token)
  if old:done+=b-a;stage.append(old)
  else:pending.append([a,b,token])
 if pending and produce:
  for a,b,t in pending:
   stage.append(segment(a,b,t));done+=b-a
 if not produce or pending:line(f'Gates {len(stage)}: {done}/{CUT} frames staged; unsealed {sum(b-a for a,b in left)}')
 return sorted(stage),left
def manifest(dest,opening_only=False):
 parts,missing=scan(False)
 assert not missing and len(parts)==len(list(pieces()))
 items=[];rows=[]
 for p in parts:
  h=read(p);rgb=p.with_suffix('.mp4')
  assert stamp(rgb)==h['sha256']
  items.append((rgb,len(h['frames'])))
  rows.extend(h['frames'])
  for m in h['frames']:
   assert stamp(P/m['file'])==m['asset']
   if 'inset' in m:assert stamp(P/m['inset'])==m['inset_sha']
 assert [x['id'] for x in rows]==list(range(CUT))
 if not opening_only:
  old=read(OLD/'exposures.json')
  assert [z['id'] for z in old]==list(range(N))
  paths=[Path(row[6:-1]) for row in (OLD/'input.ffconcat').read_text('utf8').splitlines() if row.startswith("file '")]
  for p in paths:
   meta=read(p.with_suffix('.json'))
   if meta['stop']<=CUT:continue
   assert meta['start']==len(rows)
   assert p.is_relative_to(P/'frames/rgb') and stamp(p)==meta['sha256']
   assert meta['frames']==old[meta['start']:meta['stop']]
   items.append((p,len(meta['frames'])))
   rows.extend(meta['frames'])
  assert rows[CUT:]==old[CUT:] and len(rows)==N
 assert len(set(x['file'] for x in rows[:2789]))==min(2789,len(rows))
 assert all(x['file'].startswith('reframe/') for x in rows[:475])
 assert len(set(x['rgb'] for x in rows[:CUT]))==CUT
 dest.mkdir(exist_ok=True,parents=True)
 content=['ffconcat version 1.0']
 for p,n in items:
  content+=["file '"+p.as_posix()+"'",'duration %.9f'%(n/FPS)]
 inp=dest/'input.ffconcat';inp.write_text('\n'.join(content)+'\n','utf8')
 write_json(dest/'exposures.json',rows)
 return inp
def monitor():
 code={p:stamp(p) for p in (R/'opening.py',R/'atelier.py')}
 started=time.monotonic();last=0;pause=0
 while True:
  check_run()
  assert all(stamp(p)==h for p,h in code.items()),'Editorial change. Restart the conform.'
  items,missing=scan()
  if len(items)==len(list(pieces())):
   line('All new composites are staged.');break
  if len(items)>last:last=len(items);started=time.monotonic()
  if time.monotonic()-started>1800:raise RuntimeError('No new rendered batch after half an hour. Check GPU log.')
  if time.monotonic()>pause:
   line(f'{len(items)}/{len(list(pieces()))} batches finished. Waiting for source pictures.')
   pause=time.monotonic()+300
  time.sleep(24)
if __name__=='__main__':
 if '--stream' in sys.argv:monitor()
 else:
  for s in SHOTS:
   n=sum(path(k).is_file() for k in range(s.start,s.stop))
   print(f'{s.ident} {n}/{s.stop-s.start}')
  scan('--report' not in sys.argv)
