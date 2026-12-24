"""Silent review only. Frames 406 to 505 include both neighboring shots."""
from sources import *
import subprocess
def frame(k):
 if k<416:return HERE.parent/'port/final4k'/f'{k-313:04d}.png'
 if k<475:return HERE/'final4k'/f'{k-416:04d}.png'
 return WING/'final4k'/f'{k-475:04d}.png'
def join():
 assert all(frame(k).is_file() for k in range(406,506))
 out=Image.new('RGB',(1920,418*3),'#0b1319')
 for j,k in enumerate([415,416,473,474,475,476]):
  im=Image.open(frame(k));x=(j%2)*960;y=(j//2)*418
  out.paste(im.resize((960,402),Image.Resampling.LANCZOS),(x,y))
  ImageDraw.Draw(out).text((x+6,y+403),f'F{k}',fill='#bde5e2')
 out.save(HERE/'joins.jpg',quality=97,subsampling=0)
 preview=HERE/'seams-1920.mp4'
 if not preview.exists():
  args=['ffmpeg.exe','-nostdin','-n','-v','error','-threads','2','-filter_threads','2','-f','image2pipe','-framerate','24','-c:v','png','-i','pipe:0',
    '-an','-vf','scale=1920:804:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-threads','4',
    '-preset','medium','-crf','14','-movflags','+faststart','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',str(preview)]
  with subprocess.Popen(args,cwd=HERE,stdin=subprocess.PIPE) as p:
   for k in range(406,506):p.stdin.write(frame(k).read_bytes())
   p.stdin.close()
   assert p.wait()==0
 probe=[str(Path.home()/'.codex/garden-runtime/bin/ffprobe.exe'),'-v','error','-count_frames','-show_entries','stream=codec_name,avg_frame_rate,width,height,nb_read_frames,pix_fmt','-of','json',str(preview)]
 s=json.loads(subprocess.check_output(probe))['streams']
 assert len(s)==1 and s[0]['nb_read_frames']=='100' and s[0]['avg_frame_rate']=='24/1'
 assert s[0]['width']==1920 and s[0]['height']==804
 cert=dict(**s[0],source='F406–F505 ungraded silent splice reference',sha256=pathsha(preview))
 (HERE/'joins.json').write_text(json.dumps(cert,indent=1),'utf8')
 print(ascii(cert))
if __name__=='__main__':join()
