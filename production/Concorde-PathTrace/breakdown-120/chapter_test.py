"""Small timing-only fixture for the exact 48 kHz movie clock and Chinese chapters.
No test pixels feed into the deliverables. Only uses the audio already mixed here.
"""
from finish import *
from sound_check import audio_plate
def test():
 d=QA/'mux-clock'
 d.mkdir(exist_ok=True)
 meta=chaps(d,range(N))
 for audio,p in [('pcm_s24le',d/MOV),('aac',d/MOVIE)]:
  cmd=FF+['-f','lavfi','-i','color=c=0x0a0d11:s=160x90:r=24:d=121.66666667','-i',str(EDIT/'Mix.wav'),'-f','ffmetadata','-i',str(meta),
    '-map','0:v','-map','1:a','-map_metadata','2','-map_chapters','2','-c:v','libx264','-threads','2','-pix_fmt','yuv420p','-g','48',
    '-force_key_frames',','.join(f'{v[0]/FPS:.9f}' for v in CHAPTERS),'-c:a',audio,*(['-b:a','320k'] if audio=='aac' else []),
    '-video_track_timescale','24000','-movie_timescale','48000','-movflags','+faststart+write_colr',str(p)]
  if not p.exists():sp.run(cmd,check=True)
  st=probe(p);v,a=st[:2]
  assert int(v['nb_frames'])==N and v['duration_ts']==N*1000
  assert a['duration_ts']==SAMPLES and a['start_pts']==0
  chapters=probe(p,'chapters');assert len(chapters)==len(CHAPTERS)
  for (start,tag,en),r in zip(CHAPTERS,chapters):
   assert abs(float(r['start_time'])-start/FPS)<.0011 and tag in r['tags']['title'],r
  print(p.suffix,v['duration_ts'],a['duration_ts'],len(chapters),'chapters')
 audio_plate(d)
if __name__=='__main__':test()
