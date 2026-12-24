"""Reframe conform and export. Run from reframe, with no writes to previous deliveries.
  python -B finish_cut.py lock master uhd join4
  python -B gpu.py python -B finish_cut.py hd joinhd teaser
The edition is locked to the 594 new RGB composites plus the 2326 sealed continuations.
"""
from studio import *
import atelier
from finish import chaps,integrity
from fractions import Fraction
import re
ACT=WORK/'opening'
SHOW=WORK/'final'
EXCERPT='Concorde-001-Opening.mp4'
CUTS=[s.start for s in atelier.SHOTS]
assert CUTS==[0,90,149,238,313,416,475]
KEYS=','.join(f'{x/FPS:.9f}' for x in CUTS)
AAC=['-c:a','aac','-b:a','320k','-ar','48000','-ac','2','-metadata:s:a:0','handler_name=星坠之日 / 音效混音']
TS=['-video_track_timescale','24000','-movie_timescale','48000']
FAST=['-movflags','+faststart+write_colr']
def paths(p):
 return ['-f','concat','-safe','0','-i',str(p)]
def verify_lock():
 snap=read(SHOW/'lock.json')
 assert all(stamp(P/p)==s for p,s in snap.items()),'Source change after lock'
 return snap
def lock():
 if (SHOW/'lock.json').exists():
  verify_lock()
  rows=read(ACT/'exposures.json')
  for z in rows:
   assert stamp(P/z['file'])==z['asset']
   if 'inset' in z:assert stamp(P/z['inset'])==z['inset_sha']
  return
 check_run();guard(2200,1400,25)
 atelier.legend()
 i1=atelier.manifest(ACT,True)
 i2=atelier.manifest(SHOW,False)
 rows=read(SHOW/'exposures.json')
 assert rows[:CUT]==read(ACT/'exposures.json') and len(rows)==N
 chap=chaps(SHOW,rows)
 m=read(Q/'mix.json')
 assert stamp(A/'Mix.wav')==m['mix'] and stamp(A/'FX.wav')==m['fx']
 files=[A/'Mix.wav',A/'FX.wav',i1,i2,ACT/'exposures.json',SHOW/'exposures.json',chap,R/'opening.py',R/'atelier.py',R/'score.py',WORK/'tail-4k.mp4',WORK/'tail-hd.mp4']
 write_json(SHOW/'lock.json',{z.relative_to(P).as_posix():stamp(z) for z in files})
 line(f'Show lock OK {CUT} new composites + {len(rows)-CUT} continuation.')
def execute(p,cmd):
 assert cmd[-1]==str(p) and p.is_relative_to(WORK)
 check_run()
 cmdfile=p.with_suffix('.command.json')
 if p.exists():
  assert read(cmdfile)==cmd,'Use separate output path after command changes'
  return
 write_json(cmdfile,cmd)
 t=time.monotonic();line('Starting '+p.name)
 ff(cmd)
 line(f'Wrote {p.name} ({p.stat().st_size/2**20:.2f} MiB) {time.monotonic()-t:.1f}s.')
def mux(p,streamlist,master=False,hd=False):
 ac=['-c:a','pcm_s24le','-metadata:s:a:0','title=星坠之日 / 音效混音'] if master else AAC
 cmd=FF+paths(streamlist)+['-i',str(A/'Mix.wav'),'-f','ffmetadata','-i',str(SHOW/'titles.ffmeta'),
    '-map','0:v:0','-map','1:a:0','-map_metadata','2','-map_chapters','2','-c:v','copy',*TS,*ac,
    '-metadata','title=协和逐日 · 观测窗 | Concorde 001   VFX Breakdown',
    *(['-movflags','+write_colr'] if master else FAST),str(p)]
 execute(p,cmd)
 meta=inspect(p,N,'pcm_s24le' if master else 'aac',hd)
 assert all(k in meta['frames_with_key'] for k in CUTS+[a for a,_,_ in CHAPTERS])
 line(f'{p.name} structure, chapters, sound and all {N} PTS verified.')
def master():
 guard(2200,1400,18)
 mux(SHOW/MOV,SHOW/'input.ffconcat',True)
def name(hd):return 'hd' if hd else '4k'
def head(hd):return ACT/f'head-{name(hd)}.mp4'
def tail(hd):return WORK/f'tail-{name(hd)}.mp4'
def profile(p,n,hd):
 s=probe(p)[0]
 assert s['time_base']=='1/24000' and s['start_pts']==0 and int(s['duration_ts'])==n*1000 and int(s['nb_frames'])==n
 assert s['pix_fmt']=='yuv420p' and s['color_space']==s['color_primaries']==s['color_transfer']=='bt709'
 assert (s['width'],s['height'])==((1920,1080) if hd else (3840,2160))
 ps=json.loads(shell([PROBE,'-v','error','-select_streams','v:0','-show_packets','-show_entries','packet=pts,dts,duration,flags','-of','json',p]))['packets']
 assert sorted(row['pts'] for row in ps)==list(range(0,1000*n,1000))
 assert all(e['duration']==1000 for e in ps)
 assert 'K' in ps[0]['flags'] and ps[0]['pts']==0
 d0=ps[0]['dts']
 assert all(e['dts']==d0+k*1000 for k,e in enumerate(ps))
 if n==CUT:assert all(q in {e['pts']//1000 for e in ps if 'K' in e['flags']} for q in CUTS)
 return dict(dts0=d0,**{k:s.get(k) for k in ('profile','level','width','height','r_frame_rate','color_space','color_range','pix_fmt','has_b_frames','sample_aspect_ratio','field_order')})
def prefix(hd):
 guard(2400 if hd else 3300,1900,6)
 p=head(hd)
 sample=read((OLD/(MOBILE if hd else MOVIE)).with_suffix('.command.json'))
 params=sample[sample.index('-c:v'):sample.index('-c:a')]
 fx=filt(hd,'sws' if hd else 'zscale')
 assert fx==sample[sample.index('-vf')+1]
 if '-force_key_frames' in params:params[params.index('-force_key_frames')+1]=KEYS
 else:params.extend(['-force_key_frames',KEYS])
 if '-movie_timescale' not in params:params+=['-movie_timescale',str(SR)]
 cmd=FF+['-progress',str(p.with_suffix('.log')),'-stats_period','5']+paths(ACT/'input.ffconcat')+['-map','0:v:0','-an','-map_metadata','-1','-map_chapters','-1','-vf',fx,*params,'-movflags','+write_colr',str(p)]
 execute(p,cmd)
 a=profile(p,CUT,hd);b=profile(tail(hd),N-CUT,hd)
 write_json(p.with_suffix('.profile.json'),dict(first=a,continuation=b))
 assert a==b,(a,b)
 line(f'{p.name} timing and profile match verified.')
def join(hd):
 p=SHOW/(MOBILE if hd else MOVIE)
 inp=SHOW/('mix-'+name(hd)+'.ffconcat')
 a=profile(head(hd),CUT,hd);b=profile(tail(hd),N-CUT,hd)
 assert a==b,(a,b)
 words=['ffconcat version 1.0']
 for q,n in [(head(hd),CUT),(tail(hd),N-CUT)]:
  words+=["file '"+q.as_posix()+"'",'duration %.9f'%(n/FPS)]
 doc='\n'.join(words)+'\n'
 if not inp.exists():inp.write_text(doc,'utf8')
 assert inp.read_text('utf8')==doc
 mux(p,inp,False,hd)
def teaser():
 p=ACT/EXCERPT
 cmd=FF+['-i',str(head(True)),'-i',str(A/'Mix.wav'),'-map','0:v:0','-map','1:a:0','-map_metadata','-1','-map_chapters','-1',
      '-c:v','copy',*TS,'-af',f'atrim=end_sample={CUT*SPF},afade=t=out:st=24.47:d=0.28',*AAC,
      '-metadata','title=协和逐日 · 观测窗 | 开场选段',*FAST,str(p)]
 execute(p,cmd)
 meta=inspect(p,CUT,'aac',True,False)
 assert set(CUTS)<=set(meta['frames_with_key'])
 line('Opening with sound verified.')
if __name__=='__main__':
 jobs={'lock':lock,'master':master,'uhd':lambda:prefix(False),'join4':lambda:join(False),'hd':lambda:prefix(True),'joinhd':lambda:join(True),'teaser':teaser,'integrity':lambda:integrity(SHOW)}
 assert len(sys.argv)>1 and all(t in jobs for t in sys.argv[1:])
 for job in sys.argv[1:]:
  if job!='lock':verify_lock()
  jobs[job]()
