"""Second camera segment. Stop the layer wipe before testing the native seam."""
import ignition as src
from ignition import *
old_clock=src.source_time
def clock(t):
 if t<=95:return old_clock(t)
 if t>=119:return t-94.
 a=old_clock(95.)
 b=(old_clock(95.001)-old_clock(94.999))/.002
 x=(t-95.)/24.
 return a+(25.-a)*x*x*(3.-2.*x)+24.*(b*x*(1.-x)**2+x*x*(x-1.))
def final_grade():
 base=shaders()[1]
 assert 'lead(95.,126.)' in base
 return base.replace('lead(95.,126.)','lead(95.,121.)')
def revision():
 return m.sha(''.join(digest(D/q) for q in ('ignition.py','surface.glsl','layers.glsl','handoff.py')).encode())
def render_gate():
 src.source_time=clock
 src.camera_check()
 fs=final_grade()
 assert abs(clock(119)-25)<1e-6
 dest=D/'frames';rev=revision()
 jobs=[]
 for i in range(95,124):
  p=dest/f'{i:04}.png'
  if p.exists() and p.with_suffix('.json').exists():
   rep=json.loads(p.with_suffix('.json').read_text())
   if rep.get('final_camera_revision')==rev and digest(p)==rep['file_sha256'] and rep['grade_sha256']==m.sha(fs.encode()):continue
  jobs.append(i)
 if not jobs:return
 r,_=init(2560)
 engine_rev=m.sha((''.join(digest(D/q) for q in ('ignition.py','surface.glsl','layers.glsl'))+'2560-256').encode())
 try:
  for i in jobs:
   if (D/'STOP').exists() or (D.parent/'STOP').exists():break
   im,info=render(r,fs,i,256)
   info['final_camera_revision']=rev
   if i>=119:
    print(i,'seam MAE',info['handoff_mean_abs'],flush=True)
    assert info['handoff_mean_abs']<5
   output(dest,i,im,info,engine_rev)
   if i%5==0:print(i,info['wall_s'],flush=True)
 finally:r.ctx.release()
if __name__=='__main__':render_gate()
