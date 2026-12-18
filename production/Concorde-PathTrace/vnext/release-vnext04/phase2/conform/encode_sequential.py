"""Conservative sequential fallback after the parallel image encoder's early exit."""
from common import *
from source_lock import locked
from conform import input_frames
import ctypes
def loglevel():
 flags=FF.copy();flags[flags.index('-loglevel')+1]='info';return flags+['-nostats']
def memory():
 class M(ctypes.Structure):
  _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong),('phys',ctypes.c_uint64),('phys_free',ctypes.c_uint64),
   ('commit_limit',ctypes.c_uint64),('commit_free',ctypes.c_uint64),('virtual',ctypes.c_uint64),('virtual_free',ctypes.c_uint64),
   ('extended',ctypes.c_uint64)]
 x=M();x.length=ctypes.sizeof(x)
 if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(x)):
  return dict(physical_free_GiB=round(x.phys_free/2**30,2),commit_free_GiB=round(x.commit_free/2**30,2),physical_used_pct=x.load)
 return {}
KEYS=','.join(f'{f/FPS:.9f}' for f in (638,671,711,775,1108,1205,1440,1662,1771))
def target(kind):
 return ['-map','0:v:0','-map','1:a:0','-map_metadata','-1','-map_chapters','-1','-fps_mode','passthrough',
  '-force_key_frames',KEYS,'-video_track_timescale','12288','-c:a','copy','-movflags','+faststart',
  '-metadata','title=Concorde - VNext04'+(' | RGB24 canonical lossless' if kind=='canon' else ''),
  '-metadata','comment=Private local CGI reconstruction; VNext02 original AAC; see CREDITS.txt.']
def record_error(drv,child,exc,d):
 try:child.stdin.close()
 except (OSError,AttributeError):pass
 code=child.poll()
 if code is None:
  try:code=child.wait(timeout=3.)
  except sp.TimeoutExpired:child.kill();code=child.wait()
 toolprint(f'Encoder stopped: ffmpeg exit={code}, exception={exc}, mem={memory()}')
 if drv.exists():
  toolprint(drv.read_text('utf8',errors='replace')[-2800:])
 dump(d/'HALTED.json',dict(return_code=code,exception=repr(exc),memory=memory(),log=str(drv)))
def canonical(s):
 o=locked(s)
 must(gb()>24.0 and not DELIVERY.exists(),'Not ready to reserve disk or delivery exists')
 r=scope(C/('attempt-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-sequential'))
 r.mkdir();d=r/'ready';d.mkdir()
 opts=canonical_args()
 opts[opts.index('-preset')+1]='veryfast'  # pixel-exact QP0, chooses more compact pipeline latency, not visual quality
 opts[opts.index('-threads:v')+1]='3'      # lower commit pressure; zero quantizer unchanged
 cmd=[*loglevel(),'-n',*RAW,'-threads','1','-i',str(A),*target('canon'),'-vf','setsar=1',*opts,'-x264-params','lookahead-threads=1:sync-lookahead=0',
      str(d/CANON)]
 dump(r/'STARTED.json',dict(mode='sequential',input_lock_sha256=s,canonical_command=cmd,free_GiB=gb(),memory=memory()))
 t=time.perf_counter();ends={r['start']:r for r in o['segments']};ph={}
 log=r/'canonical.log'
 with log.open('xb') as fp,sp.Popen(cmd,stdin=sp.PIPE,stderr=fp) as child:
  try:
   for i,data in enumerate(input_frames(o)):
    if i in ends:r0=ends[i];g=hashlib.sha256()
    must(child.stdin.write(data)==RGB_BYTES,'Canonical pipe short write')
    g.update(data)
    if i+1==r0['stop_exclusive']:ph[r0['name']]=g.hexdigest()
    if i==0 or i%100==0 or i+1==r0['stop_exclusive']:
     toolprint(f'RGB {i+1}/{N} F{i:04d} {time.perf_counter()-t:.0f}s {gb():.2f}GiB free {memory()}')
     must(gb()>8,'Low disk')
   child.stdin.close();must(child.wait()==0,'Canonical encoding returned failure')
  except BaseException as e:
   record_error(log,child,e,r);raise
 audio=audio_check(d/CANON)
 diffwhere(audio,o['source_audio'],'Canonical V02 original')
 dump(r/'CANONICAL.json',dict(mode='sequential',source_lock_sha256=s,raw_rgb24_stream_sha256_by_segment=ph,
      media=file(d/CANON),minutes=(time.perf_counter()-t)/60.,frames=N))
 toolprint('RGB ENCODED '+str(r))
def compatibility(r,s,profile):
 r=scope(r)
 must(r.parent==C and r.name.endswith('-sequential') and not DELIVERY.exists(),'Wrong attempt')
 d=r/'ready';k=read(r/'CANONICAL.json')
 must(k['source_lock_sha256']==s and k['frames']==N,s)
 must(file(d/CANON)==k['media'] and sha(C/'input-lock.json')==s,'Canonical file/lock changed')
 must(gb()>8. and not (d/COMPAT).exists(),'Disk or existing media')
 o=read(C/'input-lock.json');t=time.perf_counter()
 c=[*loglevel(),'-n','-threads','3','-i',str(d/CANON),'-threads','1','-i',str(A),*target('compat'),
    '-vf',TO709,*compat_args(profile),'-progress','pipe:1',str(d/COMPAT)]
 dump(r/'COMPAT-STARTED.json',dict(input_lock_sha256=s,profile=profile,canonical_verified_file=k['media'],compat_command=c,
    memory=memory(),free_GiB=gb()))
 log=r/'compat.log'
 with log.open('xb') as f,sp.Popen(c,stdout=sp.PIPE,stderr=f) as child:
  last=-999
  try:
   while line:=child.stdout.readline():
    stop()
    text=line.decode(errors='replace').strip().split('=',1)
    if len(text)==2 and text[0]=='frame' and text[1].strip().isdigit():
     j=int(text[1])
     if j>=last+99:
      last=j;toolprint(f'709 {j}/{N} {time.perf_counter()-t:.0f}s {memory()}')
   must(child.wait()==0,'Compatibility encoding failed')
  except BaseException as e:
   record_error(log,child,e,r);raise
 diffwhere(audio_check(d/COMPAT),o['source_audio'],'Compatibility V02 original')
 must(file(d/CANON)==k['media'],'Canonical source changed')
 dump(r/'ENCODED.json',dict(source_lock_sha256=s,profile=profile,frames=N,minutes=k['minutes']+(time.perf_counter()-t)/60.,
       raw_rgb24_stream_sha256_by_segment=k['raw_rgb24_stream_sha256_by_segment'],mp4s={z:file(d/z) for z in (COMPAT,CANON)},audio_exact_in_both=True,
       method='Sequential: RGB24 unquantized H.264 canonical, then once-only Rec.709 4:2:0 conversion for viewer MP4. Both original V02 AAC packet-for-packet.'))
 toolprint('ENCODED '+str(r))
if __name__=='__main__':
 must(not sys.flags.optimize,'Checks must be on')
 if len(sys.argv)==3 and sys.argv[1]=='--canon-with-go':canonical(sys.argv[2])
 elif len(sys.argv)==5 and sys.argv[1]=='--compat':compatibility(Path(sys.argv[2]),sys.argv[3],sys.argv[4])
 else:print('Approved freeze required. --canon-with-go <lock-sha>; then --compat <attempt-direct-path> <lock-sha> v03')
