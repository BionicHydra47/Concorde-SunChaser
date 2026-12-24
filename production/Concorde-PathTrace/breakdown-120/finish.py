"""Assemble the lossless RGB reels, sound and chapters. Produce H.264 review copies.
Validation is against the compositing output before the lossless coding step.
"""
from conform import *
from fractions import Fraction
FF=['ffmpeg','-hide_banner','-loglevel','error','-xerror','-nostdin','-n','-threads','3','-filter_threads','2','-filter_complex_threads','2']
MOV='Concorde-001-Long-RGB.mov'
MOVIE='Concorde-001-Breakdown-4K.mp4'
MOBILE='Concorde-001-Breakdown-HD.mp4'
NAME='协和逐日 · 协和 001 特效拆解'
def write_json(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=1),'utf8')
def tc(times,base):return [Fraction(t)*Fraction(base) for t in times]
def inspect(p,n,audio='pcm_s24le',hd=False,chapters=True):
 info=json.loads(shell([PROBE,'-v','error','-show_streams','-show_chapters','-show_format','-of','json',p]))
 vs=[v for v in info['streams'] if v['codec_type']=='video']
 aa=[a for a in info['streams'] if a['codec_type']=='audio']
 assert len(vs)==len(aa)==1
 v=vs[0];a=aa[0]
 assert int(v['nb_frames'])==n and v['avg_frame_rate']==v['r_frame_rate']=='24/1',v
 assert v['start_pts']==0 and int(v['duration_ts'])*Fraction(v['time_base'])==Fraction(n,FPS)
 assert (v['width'],v['height'])==((1920,1080) if hd else (W,H))
 assert v['codec_name']=='h264' and v['color_primaries']==v['color_transfer']=='bt709'
 assert a['codec_name']==audio and a['sample_rate']==str(SR) and a['channels']==2
 assert abs(int(a['duration_ts'])*Fraction(a['time_base'])-Fraction(n,FPS))<Fraction(1,1000),a
 assert abs(float(a['start_time']))<.001
 if audio=='pcm_s24le':
  assert v['pix_fmt']=='gbrp' and v['color_range']=='pc' and v['color_space']=='gbr',v
  assert int(a['duration_ts'])==n*SPF
 else:
  assert v['pix_fmt']=='yuv420p' and v['color_range']=='tv' and v['color_space']=='bt709'
 if chapters:
  assert len(info['chapters'])==len(CHAPTERS),info['chapters']
  for f,(start,cn,en) in zip(info['chapters'],CHAPTERS):
   assert abs(float(f['start_time'])-start/FPS)<.0011 and cn in f['tags']['title'],f
 packets=json.loads(shell([PROBE,'-v','error','-select_streams','v:0','-show_packets','-show_entries','packet=pts,dts,duration,flags','-of','json',p]))['packets']
 pts=tc(sorted(int(e['pts']) for e in packets),v['time_base'])
 assert len(pts)==n and all(t==Fraction(i,FPS) for i,t in enumerate(pts)),(len(pts),[(i,t) for i,t in enumerate(pts) if t!=Fraction(i,FPS)][:5])
 assert all(int(e['duration'])*Fraction(v['time_base'])==Fraction(1,FPS) for e in packets)
 assert all(int(z['dts'])<int(y['dts']) for z,y in zip(packets,packets[1:]))
 info.update(video_pts_checked=n,video_duration_exact=True,frames_with_key=[int(x['pts'])*FPS*Fraction(v['time_base']).numerator//Fraction(v['time_base']).denominator for x in packets if 'K' in x['flags']])
 write_json(p.with_suffix('.probe.json'),info);return info
def chaps(d,rows):
 p=d/'titles.ffmeta';data=[';FFMETADATA1','title='+NAME,'artist=Concorde 001','comment=CG · 1973 年 6 月 30 日 · VFX BREAKDOWN']
 if len(rows)==N:
  for j,(start,name,en) in enumerate(CHAPTERS):
   stop=CHAPTERS[j+1][0] if j+1<len(CHAPTERS) else N
   data.extend(['[CHAPTER]','TIMEBASE=1/24','START='+str(start),'END='+str(stop),f'title={j+1:02d}  {name}  /  {en}'])
 p.write_text('\n'.join(data)+'\n','utf8');return p
def assemble(dest,trial=False,interval=None):
 if interval is None:interval=(475,594) if trial else (0,N)
 assert (interval!=(0,N))==trial
 first,after=interval
 parts=[segment(a,b,True) for a,b in ranges() if a>=first and b<=after]
 inp,n,vol=stitch(parts,dest,not trial)
 rows=json.loads((dest/'exposures.json').read_text('utf8'))
 cp=chaps(dest,rows);p=dest/MOV
 if trial:assert n==after-first and all(v['id']==first+j for j,v in enumerate(rows))
 if not p.exists():
  guard(disk=vol/2**30+8)
  stop=rows[-1]['id']+1
  # All inputs have identical lossless RGB format with no B-frames and a 24k clock.
  cmd=FF+['-f','concat','-safe','0','-i',str(inp),'-i',str(EDIT/'Mix.wav'),'-f','ffmetadata','-i',str(cp),
    '-map','0:v','-map','1:a','-map_metadata','2','-map_chapters','2','-c:v','copy','-video_track_timescale','24000',
    '-af',f'atrim=start_sample={rows[0]["id"]*SPF}:end_sample={stop*SPF},asetpts=N/SR/TB','-c:a','pcm_s24le',
    '-metadata:s:a:0','title=星坠之日 / 音效混音','-movie_timescale',str(SR),'-movflags','+write_colr',str(p)]
  write_json(dest/'assemble.json',cmd);line('muxing lossless master')
  sp.run(cmd,check=True)
 inspect(p,n,chapters=not trial)
 line(f'master OK. {n} frames, {p.stat().st_size/2**30:.3f} GiB')
 return p
def check_hash(digest,dest):
 rows=json.loads((dest/'exposures.json').read_text('utf8'))
 lines=digest.read_text('ascii').splitlines()
 assert '#tb 0: 1/24' in lines,lines[:4]
 got=[[v.strip() for v in row.split(',')] for row in lines if not row.startswith('#')]
 assert len(got)==len(rows)
 for i,(pair,meta) in enumerate(zip(got,rows)):
  assert int(pair[1])==i and int(pair[2])==i and int(pair[3])==1 and int(pair[4])==W*H*3,pair
  assert pair[-1]==meta['rgb'],(meta['id'],meta['rgb'],pair[-1])
 line(f'{len(rows)} decoded RGB frames match uncompressed compositing output exactly')
def integrity(dest):
 d=dest/'master.sha256'
 if not d.is_file():
  cmd=FF+['-i',str(dest/MOV),'-map','0:v','-an','-pix_fmt','rgb24','-c:v','rawvideo','-threads','1','-vsync','0','-f','framehash','-hash','sha256',str(d)]
  sp.run(cmd,check=True)
 check_hash(d,dest)
def filt(hd=False,alg='zscale'):
 w,h=(1920,1080) if hd else (W,H)
 if alg=='sws':
  return f'scale={w}:{h}:in_range=full:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p'
 return f'zscale=w={w}:h={h}:matrixin=gbr:matrix=709:rangein=full:range=limited:primariesin=709:primaries=709:transferin=709:transfer=709:dither=ordered:filter=lanczos:chromal=left,format=yuv420p'
def review(dest,hd=False,alg='zscale',crf=9,trial=False,threads=6,verify=True,name=None):
 n=len(json.loads((dest/'exposures.json').read_text('utf8'))) if trial else N
 p=dest/((name or f'Wing-{alg}-{crf}.mp4') if trial else (MOBILE if hd else MOVIE))
 source=dest/MOV;hp=dest/'master.sha256'
 extra=[]
 if not p.exists():
  guard(3200 if not hd else 2000,1900,8)
  cmd=FF+['-i',str(source),'-f','ffmetadata','-i',str(dest/'titles.ffmeta')]
  if verify and not hp.exists():
   cmd+=['-filter_complex',f'[0:v:0]split=2[in][master];[master]format=rgb24[rgb];[in]{filt(hd,alg)}[movie]',
    '-map','[rgb]','-an','-c:v','rawvideo','-threads','1','-vsync','0','-f','framehash','-hash','sha256',str(hp),'-map','[movie]']
  else:cmd+=['-map','0:v:0','-vf',filt(hd,alg)]
  if not trial:
   extra=['-force_key_frames',','.join(f'{v[0]/FPS:.9f}' for v in CHAPTERS)]
  cmd+=['-map','0:a:0','-map_metadata','1','-map_chapters','1','-c:v','libx264','-pix_fmt','yuv420p','-threads',str(threads),
    '-profile:v','high','-level:v','4.1' if hd else '5.1','-preset','slow','-tune','film','-crf',str(crf),
    '-x264-params','rc-lookahead=18:ref=4:bframes=3:aq-mode=3:aq-strength=0.85:lookahead-threads=2',
    '-maxrate','40M' if hd else '180M','-bufsize','50M' if hd else '210M',
    '-g','48','-keyint_min','8','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',
    '-video_track_timescale','24000','-c:a','aac','-b:a','320k','-ar','48000','-ac','2',
    '-metadata:s:a:0','handler_name=星坠之日 / 音效混音','-movie_timescale',str(SR),'-movflags','+faststart+write_colr',*extra,str(p)]
  write_json(p.with_suffix('.command.json'),cmd)
  t=time.monotonic();line(f'compressing {p.name}')
  sp.run(cmd,check=True)
  line(f'encoded {n} frames in {time.monotonic()-t:.1f}s')
 if verify:check_hash(hp,dest)
 info=inspect(p,n,'aac',hd,not trial)
 if not trial:assert all(row[0] in info['frames_with_key'] for row in CHAPTERS)
 line(f'{p.name} OK, {p.stat().st_size/2**20:.1f} MiB')
 return p
if __name__=='__main__':
 ap=argparse.ArgumentParser()
 ap.add_argument('job',choices=['master','mp4','mobile','integrity','all','excerpt'])
 ap.add_argument('folder')
 ap.add_argument('--trial',action='store_true')
 ap.add_argument('--span',type=int,nargs=2)
 ap.add_argument('--threads',type=int,default=6)
 ap.add_argument('--method',choices=['sws','zscale'],default='zscale')
 ap.add_argument('--crf',type=int,default=9)
 args=ap.parse_args();dest=(B/args.folder).resolve()
 assert dest.is_relative_to(B/'frames') or dest.is_relative_to(B/'qa')
 if args.job=='excerpt':
  assert args.span and 0<=args.span[0]<args.span[1]<=N
  assemble(dest,True,tuple(args.span))
  review(dest,False,args.method,args.crf,True,args.threads,True,f'Concorde-{args.span[0]:04d}-{args.span[1]-1:04d}.mp4')
 if args.job in ('master','all'):assemble(dest,args.trial)
 if args.job=='integrity':integrity(dest)
 if args.job in ('mp4','all'):review(dest,False,args.method,args.crf,args.trial,args.threads)
 if args.job=='mobile':review(dest,True,args.method,15,args.trial,args.threads,False)
