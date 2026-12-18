"""Encode the frozen Phase2 stream once to two marked private local MP4 copies."""
from source_lock import locked
from common import *
def media_info(p,which,profile):
 name=('Concorde - VNext04 | RGB24 canonical lossless' if which=='canon' else 'Concorde - VNext04')
 note='Private local CGI reconstruction, not historical footage. Original VNext02 AAC directly copied; see CREDITS.txt.'
 keys=','.join(f'{f/FPS:.9f}' for f in (638,671,711,775,1108,1205,1440,1662,1771))
 return ['-map','['+which+']','-map','1:a:0','-map_metadata','-1','-map_chapters','-1','-fps_mode','passthrough',
         *(canonical_args() if which=='canon' else compat_args(profile)),
         '-force_key_frames',keys,'-video_track_timescale','12288','-c:a','copy','-metadata','title='+name,
         '-metadata','comment='+note,'-movflags','+faststart',str(p)]
def pipe_args(dest,profile,mock=False):
 dims='128x64' if mock else f'{W}x{H}'
 ins=['-f','rawvideo','-pixel_format','rgb24','-video_size',dims,'-framerate',str(FPS),'-i','pipe:0']
 graph='[0:v]split=2[rgb][by];[rgb]setsar=1[canon];[by]'+TO709+'[compat]'
 return [*FF,'-n',*ins,'-i',str(A),'-filter_complex_threads','2','-filter_complex',graph,
         *media_info(dest/CANON,'canon',profile),*media_info(dest/COMPAT,'compat',profile)]
def available(run):
 must(all(run.resolve().is_relative_to(p) for p in [C]) and run.parent==C,'Run location not allowed')
 must(not run.exists() and not DELIVERY.exists(),'Run or delivery already exists')
 must(gb()>24,f'Not enough D space for two streams ({gb():.2f} GiB)')
 return run
def archive_rgb():
 cmd=[*FF,'-threads','3','-i',str(FFV),*still('-frames:v','638','-pix_fmt','rgb24','-threads:v','1','-f','rawvideo'),'pipe:1']
 with sp.Popen(cmd,stdout=sp.PIPE) as r:
  for i in range(638):
   rec=r.stdout.read(RGB_BYTES)
   must(len(rec)==RGB_BYTES,f'FFV1 early EOF at F{i:04d}, bytes={len(rec)}')
   yield rec
  must(not r.stdout.read(1) and r.wait()==0,'Archive decoded additional frames or returned error')
def input_frames(o):
 archive=archive_rgb()
 for i,e in enumerate(o['frames']):
  stop()
  must(i==e['frame'],'Input frame indexing')
  if i<638:
   must(Path(e['source'])==FFV and e['archive_frame']==i and e['png_sha256'] is None,'Wrong archive locator')
   b=next(archive)
  else:
   src=Path(e['source']);must(src.resolve().is_relative_to(P),src)
   ph,b=rgbpng(src)
   must(ph==e['png_sha256'],'PNG changed after lock '+str(src))
  must(h(b)==e['rgb24_sha256'],f'Bad RGB24 content F{i:04d}')
  yield b
 try: next(archive);must(False,'Archive longer than source')
 except StopIteration: pass
def go(sha_lock,profile):
 o=locked(sha_lock)
 must([r['frame'] for r in o['frames']]==list(range(N)),'Broken frame list')
 run=available(C/('attempt-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')))
 run.mkdir();ready=run/'ready';ready.mkdir()
 c=pipe_args(ready,profile)
 dump(run/'STARTED.json',dict(lock_sha256=sha_lock,profile=profile,command=c,free_GiB_before=gb()))
 t=time.perf_counter()
 sd={}; labels=[x['name'] for x in o['segments']]
 breaks={r['start']:r for r in o['segments']}
 with (run/'encoder.err').open('xb') as log, sp.Popen(c,stdin=sp.PIPE,stderr=log) as child:
  try:
   for i,b in enumerate(input_frames(o)):
    if i in breaks:cur=breaks[i];g=hashlib.sha256()
    must(len(b)==RGB_BYTES and child.stdin.write(b)==RGB_BYTES,'Encoder short write')
    g.update(b)
    if i+1==cur['stop_exclusive']:sd[cur['name']]=g.hexdigest()
    if i==0 or i%100==0 or i+1==cur['stop_exclusive']:
     toolprint(f'{i+1}/{N} F{i:04d} {cur["name"]} {time.perf_counter()-t:.1f}s free {gb():.2f} GiB')
     must(gb()>6.,'D disk below safety threshold')
   child.stdin.close()
   must(child.wait()==0,'Dual CPU encoding failed: '+str(run/'encoder.err'))
  except BaseException:
   child.kill();child.wait()
   raise
 must(list(sd)==labels,'Not all source spans encoded')
 for f in [COMPAT,CANON]:
  must((ready/f).is_file() and (ready/f).stat().st_size>500_000,'Missing output')
  diffwhere(audio_check(ready/f),o['source_audio'],f+': original V02 AAC')
 for q in (C/'input-lock.json',):diffwhere(sha(q),sha_lock,'Lock drift')
 run_stop=time.perf_counter()-t
 dump(run/'ENCODED.json',dict(source_lock_sha256=sha_lock,profile=profile,frames=N,minutes=run_stop/60.,
       raw_rgb24_stream_sha256_by_segment=sd,mp4s={k:file(ready/k) for k in (COMPAT,CANON)},audio_exact_in_both=True,
       note='Candidate under review. Not final or promoted.'))
 toolprint('ENCODED '+str(run))
def probe():
 # Deliberately tiny unrelated geometry. Tests one-pass dual encoders and audio timing only.
 p=C/('synthetic-codec-probe-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
 must(not p.exists(),'Existing synthetic test')
 p.mkdir()
 frames=[]
 y,x=np.mgrid[:64,:128]
 for i in range(8):
  b=np.stack([(x*19+y*5+31*i)%256,(x*29-y*21+60*i)%256,(x*x+y*y+23*i)%256],axis=2)
  b[(x+y+i)%3==0]=0;frames.append(b.astype('u1').tobytes())
 buf=b''.join(frames)
 cmd=pipe_args(p,'v03',mock=True)
 # The fixed production time markers and visual title are omitted on the synthetic probe.
 cmd=[('title=Codec QC only | synthetic 128x64' if arg.startswith('title=') else arg) for arg in cmd]
 sp.run(cmd,input=buf,check=True)
 b=ff('-i',p/CANON,*still('-pix_fmt','rgb24','-threads:v','1','-f','rawvideo'),'pipe:1')
 diffwhere(b,buf,'Synthetic RGB24 preservation')
 for f in [CANON,COMPAT]:diffwhere(audio_check(p/f),read(REVIEW/'audio.json'),'Synthetic AAC wrapper '+f)
 dump(p/'RESULT.json',dict(mode='CPU-only synthetic test; NOT production',native_RGB_frames=len(frames),each_AAC_packet_and_decode_equal=True,
     rgb_lossless=True,products={k:file(p/k) for k in (COMPAT,CANON)}))
 toolprint('Synthetic dual encode keeps exact original AAC in both; RGB24 master byte exact.')
if __name__=='__main__':
 must(not sys.flags.optimize,'Do not disable validation')
 if sys.argv[1:]==['--synthetic-probe']:probe()
 elif len(sys.argv)==4 and sys.argv[1]=='--encode-with-go':go(sys.argv[2],sys.argv[3])
 else:print('Use after explicit Step 4 go and verified freeze: --encode-with-go <input-lock SHA256> v03|v03-plus')
