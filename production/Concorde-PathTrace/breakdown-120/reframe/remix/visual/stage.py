"""Regenerate just frames 238..312 at the master image format. CPU pipeline, no audio."""
from compose import *
MID=BIN/'RGB-middle.mov'
def stage():
 guard(2500,1500)
 assert not MID.exists()
 switch()
 originals=manifests()
 assert len(originals)==LEN
 cmd=FF+['-f','rawvideo','-s:v','3840x2160','-pix_fmt','rgb24','-framerate','24','-i','pipe:0',*NOP,
  '-c:v','libx264rgb','-pix_fmt','rgb24','-color_range','pc','-colorspace','rgb','-color_primaries','bt709','-color_trc','bt709',
  '-threads','3','-preset','veryfast','-qp','0','-g','24','-bf','0','-x264-params','rc-lookahead=0:scenecut=0:ref=2',
  *TS,'-movflags','+write_colr',str(MID)]
 inputs={p.relative_to(P).as_posix():sha(p) for p in [R/'opening.py',P/'plates.py',P/'timeline.py',R/'assembly/pin-check.json',AIR/'travel.csv',AIR/'frames.sha256',V/'stage.py',V/'compose.py']}
 log('lossless RGB picture interval',resources())
 rows=[]
 write(Q/'stage-command.json',cmd)
 with sp.Popen(cmd,stdin=sp.PIPE,bufsize=1024*1024,cwd=V) as job:
  try:
   for k in range(LEFT,RIGHT):
    alive()
    filename=f'final4k/{k:04d}.png'
    asset=sha(AIR/filename)
    assert originals[filename]==asset
    buf=draw(k).tobytes()
    assert len(buf)==3840*2160*3
    rows.append(dict(id=k,file=(AIR/filename).relative_to(P).as_posix(),asset=asset,rgb=sig(buf)))
    assert job.stdin.write(buf)==len(buf)
    del buf
    if k%10==0:log('composited',k,resources())
  finally:job.stdin.close()
  assert job.wait()==0
 assert all(sha(P/name)==v for name,v in inputs.items())
 write(Q/'stage.json',dict(note=LINE,first=LEFT,stop=RIGHT,inputs=inputs,images=rows,path=MID.name,sha256=sha(MID)))
 log('done',resources())
if __name__=='__main__':stage()
