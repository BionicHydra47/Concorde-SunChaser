"""CPU-only viewing copy. No audio, callouts or inserts."""
from track import *
import subprocess
def view():
 assert load(HOME/'QC.json')['unique_rgb_images']==N
 tag=dig(HOME/'SHA256.txt')
 movie=HOME/'rail-1920.mp4'
 state=HOME/'review.json'
 if not movie.exists():
  cmd=['ffmpeg','-v','error','-n','-hwaccel','none','-threads','3','-framerate','24',
       '-start_number','0','-i','final4k/%04d.png','-frames:v',str(N),'-an',
       '-vf','scale=1920:804:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p',
       '-c:v','libx264','-threads','4','-preset','fast','-crf','15','-color_primaries','bt709',
       '-color_trc','bt709','-colorspace','bt709','-color_range','tv','-movflags','+faststart',movie.name]
  subprocess.run(cmd,cwd=HOME,check=True)
 elif state.exists():
  old=load(state)
  assert old['manifest']==tag and old['sha256']==dig(movie)
 seq=subprocess.run(['ffmpeg','-v','error','-hwaccel','none','-threads','3','-i',movie.name,'-map','0:v','-f','framemd5','-'],
        cwd=HOME,check=True,stdout=subprocess.PIPE,text=True).stdout
 lines=[r for r in seq.splitlines() if r and not r.startswith('#')]
 assert len(lines)==N and len({r.rsplit(',',1)[-1] for r in lines})==N
 assert '1920x804' in seq and '1/24' in seq
 info=dict(manifest=tag,file=movie.name,sha256=dig(movie),frames=len(lines),fps=FPS,width=1920,height=804,bytes=movie.stat().st_size)
 save(state,info)
 print(info)
if __name__=='__main__':view()
