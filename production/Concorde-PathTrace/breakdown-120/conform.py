"""Frame-accurate, resumable finishing. Stage *lossless RGB* in short reels.
Only the full 3840x1608 takes enumerated in timeline.source may feed the picture.
No dependency on previews, earlier edits or sequential GPU completion order.
"""
from timeline import *
from plates import W,H,SW,SH,frame,end,E
from PIL import Image
import subprocess as sp,sys,hashlib,time,io,shutil,argparse,os
from gpu import available
from itertools import chain
PROBE=Path.home()/'.codex/garden-runtime/bin/ffprobe.exe'
STAGE=B/'frames'/'rgb'
STAGE.mkdir(parents=True,exist_ok=True)
CLEAN=B/'sun'/'clean'/'F1440-wide.png'
EDIT=B/'edit'
QA=B/'qa'
IEND=bytes.fromhex('0000000049454e44ae426082')
def stamp(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def sig(x):return hashlib.sha256(x).hexdigest()
def line(x):
 print(time.strftime('%H:%M:%S'),x,flush=True)
def shell(cmd):
 return sp.run([str(x) for x in cmd],check=True,stdout=sp.PIPE).stdout
def probe(p,what='streams'):
 return json.loads(shell([PROBE,'-v','error','-show_'+what,'-of','json',p]))[what]
def guard(commit=2350,phys=1270,disk=12):
 """Let active renderers finish before staging a new segment on low commit."""
 tm=0
 while True:
  if (B/'STOP').is_file():raise KeyboardInterrupt('STOP')
  c,m=available()
  free=shutil.disk_usage(B).free/2**30
  if free<disk:raise RuntimeError(f'Free on work volume {free:.1f} GiB, need {disk}')
  if c>=commit and m>=phys:return
  if time.monotonic()>=tm:
   line(f'waiting for memory (commit/physical {c}/{m} MiB)');tm=time.monotonic()+90
  time.sleep(4)
def ranges():
 for r in REELS:
  m=r.stop-r.start
  n=(m+71)//72
  for i in range(n):
   yield (r.start+round(i*m/n),r.start+round((i+1)*m/n))
def usable(p):
 try:
  with p.open('rb') as f:
   h=f.read(24)
   if h[:8]!=b'\x89PNG\r\n\x1a\n':return False
   if (int.from_bytes(h[16:20]),int.from_bytes(h[20:24]))!=(SW,SH):return False
   f.seek(-12,2)
   return f.read(12)==IEND
 except (FileNotFoundError,OSError):return False
def ready(a,b):
 if a>=2789:return CLEAN.is_file()
 return all(usable(source(k)) for k in range(a,b))
def assets(a,b):
 if a>=2789:return [CLEAN]
 return [source(k) for k in range(a,b)]
@lru_cache(1)
def art():
 keys=[B/'plates.py',*sorted(E.glob('*.png')),E/'camera.json',B/'blueprint/part-counts.json',B/'blueprint/projection.csv',B/'wing/READY.json',B/'wing/labels/tracks.csv',B/'power/axis_xy_3840.csv',B/'layers/geometry-proof.json']
 return {p.relative_to(B).as_posix():stamp(p) for p in keys}
def digest(a,b):
 sub=[note(k) for k in range(a,b)]
 z={'inputs':[(p.relative_to(B).as_posix(),p.stat().st_mtime_ns,p.stat().st_size) for p in assets(a,b)],
  'stamp':art(),'start':a,'end':b,'attrs':str((FPS,N,CHAPTERS,shot(a),sorted(set(sub),key=lambda x:x[0]))),'format':'x264rgb_QP0_v1'}
 if a<1871 and b>1723:z['diagrams']=[stamp(B/'diamond/receipt4k'/f'{k-1723:04d}.json') for k in range(max(a,1723),min(b,1871))]
 return sig(json.dumps(z,sort_keys=True).encode())
def prior(a,b,key):
 for p in STAGE.glob(f'{a:04d}-{b:04d}-{key[:12]}*.json'):
  obj=json.loads(p.read_text('utf8'))
  target=p.with_suffix('.mp4')
  if obj.get('key')==key and target.is_file() and target.stat().st_size==obj.get('bytes') and len(obj['frames'])==b-a:return p
 return None
def distinct(p):
 if not p.exists():return p
 for j in range(2,10000):
  candidate=p.with_stem(p.stem+f'-{j:02d}')
  if not candidate.exists():return candidate
 raise FileExistsError(p)
def encode(a,b,key):
 assert 0<=a<b<=N and shot(a)==shot(b-1)
 guard(2500 if a>=2789 else 2050)
 p=distinct(STAGE/f'{a:04d}-{b:04d}-{key[:12]}.mp4')
 c=stamp(CLEAN) if a>=2789 else None
 cmd=['ffmpeg','-hide_banner','-loglevel','error','-xerror','-nostdin','-n','-filter_threads','1',
  '-f','rawvideo','-s:v',f'{W}x{H}','-pix_fmt','rgb24','-framerate',str(FPS),'-i','pipe:0',
  '-map','0:v','-an','-c:v','libx264rgb','-pix_fmt','rgb24','-color_range','pc','-colorspace','rgb',
  '-color_primaries','bt709','-color_trc','bt709','-threads','3','-preset','veryfast','-qp','0',
  '-g','24','-bf','0','-x264-params','rc-lookahead=0:scenecut=0:ref=2','-video_track_timescale','24000',
  '-movflags','+write_colr',str(p)]
 t=time.monotonic();rows=[]
 with sp.Popen(cmd,stdin=sp.PIPE,bufsize=512*1024) as ff:
  try:
   for k in range(a,b):
    if (B/'STOP').exists():raise KeyboardInterrupt('STOP')
    if available()[0]<590:guard(900,800)
    src=source(k)
    if src is not None:
     assert src.is_relative_to(B) and ('4k' in src.parent.name)
     with src.open('rb') as f:
      data=f.read()
     src_hash=sig(data)
     with Image.open(io.BytesIO(data)) as shotpic:
      assert shotpic.size==(SW,SH) and shotpic.mode=='RGB',(src,shotpic.mode)
      im=frame(k,shotpic)
     del data
    else:src=CLEAN;src_hash=c;im=end(k)
    assert im.size==(W,H) and im.mode=='RGB'
    raw=im.tobytes();del im
    rows.append(dict(id=k,file=src.relative_to(B).as_posix(),asset=src_hash,rgb=sig(raw)))
    assert ff.stdin.write(raw)==W*H*3
    del raw
  finally:ff.stdin.close()
  code=ff.wait()
  if code:raise sp.CalledProcessError(code,cmd)
 v=probe(p)
 assert len(v)==1
 v=v[0]
 assert (v['pix_fmt'],v['r_frame_rate'],int(v['nb_frames']),v['time_base'],v['duration_ts'],v['has_b_frames'])==('gbrp','24/1',b-a,'1/24000',(b-a)*1000,0),v
 assert digest(a,b)==key,(a,b,'inputs changed under render')
 obj=dict(start=a,stop=b,key=key,frames=rows,sha256=stamp(p),bytes=p.stat().st_size,took=time.monotonic()-t,stream=v,art=art())
 manifest=p.with_suffix('.json');manifest.write_text(json.dumps(obj,indent=1),'utf8')
 line(f'{shot(a).id:11} {a:04}--{b-1:04}   {b-a} frames   {obj["took"]:.1f}s   {obj["bytes"]/2**20:.1f} MiB')
 return manifest
def segment(a,b,existing=False):
 assert ready(a,b),(a,b)
 key=digest(a,b);old=prior(a,b,key)
 if old:return old
 if existing:raise FileNotFoundError(f'Missing lossless print {a}-{b}')
 return encode(a,b,key)
def scan(args,announce=True):
 finished=[];due=[];missing=0;pending=[]
 for a,b in ranges():
  if args.jobs and shot(a).id not in args.jobs:continue
  if not ready(a,b):missing+=b-a;pending.append(shot(a).id);continue
  key=digest(a,b)
  prev=prior(a,b,key)
  if prev:finished.append(prev)
  else:due.append((a,b,key))
 summary='ready %d parts, to conform %d frames, waiting on %d frames. %s'%(len(finished),sum(b-a for a,b,_ in due),missing,' '.join(dict.fromkeys(pending)))
 if announce or due:line(summary)
 if args.report:return missing
 for a,b,key in due:finished.append(encode(a,b,key))
 if due:line(f'{len(finished)} parts conformed in total')
 return missing
def read_reels(parts,deep=False):
 rows=[];paths=[];total=0
 for part in parts:
  p=part.with_suffix('.mp4');m=json.loads(part.read_text('utf8'))
  assert p.stat().st_size==m['bytes']
  if deep:assert stamp(p)==m['sha256'],p
  rows.extend(m['frames']);paths.append(p)
  total+=m['bytes']
 return rows,paths,total
def stitch(parts,dest,full=True):
 rows,paths,total=read_reels(parts,full)
 if full:
  assert [v['id'] for v in rows]==list(range(N))
  assert len(set(r['file'] for r in rows[:2789]))==2789
  assert len(set(r['rgb'] for r in rows[:2789]))==2789
  assert {r['file'] for r in rows[2789:]}=={CLEAN.relative_to(B).as_posix()}
 dest.mkdir(exist_ok=True,parents=True)
 inputs=dest/'input.ffconcat'
 # Set an explicit duration for each input. There is no frame reordering.
 # These durations are rounded to microseconds, far below a 1/24000 clock tick.
 lines=['ffconcat version 1.0']
 for f,part in zip(paths,parts):
  m=json.loads(part.read_text('utf8'))
  lines.extend(["file '"+f.as_posix()+"'",'duration %.9f'%((m['stop']-m['start'])/FPS)])
 inputs.write_text('\n'.join(lines)+'\n',encoding='utf8')
 (dest/'exposures.json').write_text(json.dumps(rows,indent=1),'utf8')
 return inputs,len(rows),total
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('jobs',nargs='*');ap.add_argument('--report',action='store_true')
 ap.add_argument('--stream',action='store_true',help='Assemble each range as the 3D render farm delivers it, then exit.')
 args=ap.parse_args();left=scan(args)
 if args.stream and not args.report:
  # One finite conform job. Exit on an interrupted render, missing source or
  # code revision so a new editorial build never mixes versions.
  files=[B/x for x in ['conform.py','plates.py','timeline.py']]
  def version():return [stamp(f) for f in files]
  started=version();last=time.monotonic();ping=last
  while left:
   for j in range(25):
    if (B/'STOP').exists():raise KeyboardInterrupt('STOP')
    time.sleep(1.)
   assert version()==started,'Editorial source changed, restart conform.'
   now=time.monotonic()
   if now-ping>400:ping=now;line(f'Waiting on {left} frames in incomplete reels')
   m=scan(args,False)
   if m!=left:last=now
   if now-last>1600:raise TimeoutError('No additional full range was delivered in the last 1600 seconds.')
   left=m
  line('All available parts conformed.')
