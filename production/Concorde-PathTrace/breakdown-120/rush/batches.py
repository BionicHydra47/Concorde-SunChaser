"""Short, resumable 4K batches through the project-wide GPU lock."""
from pathlib import Path
import subprocess as sp,sys,time,json,datetime
B=Path(__file__).resolve().parent
def stop():
 if (B/'STOP').exists() or (B.parent/'STOP').exists():raise SystemExit(37)
def render_group(keys):
 run=[str(sys.executable),'-B','../gpu.py',sys.executable,'-B','render.py','--frames',keys]
 with (B/'progress.log').open('a',encoding='utf8') as fp:
  print(datetime.datetime.now().astimezone().isoformat(),keys,'queued',file=fp,flush=True)
  p=sp.run(run,cwd=B,stdout=fp,stderr=sp.STDOUT)
  print(datetime.datetime.now().astimezone().isoformat(),keys,'exit',p.returncode,file=fp,flush=True)
  if p.returncode:raise SystemExit(p.returncode)
def work():
 groups=[
 ('bank',527,581,28),('flyby',638,704,67),('crescent',715,774,60)
 ]
 chunks=[]
 for name,start,end,count in groups:
  for a in range(start,end+1,count):
   b=min(a+count-1,end)
   items=[]
   for f in range(a,b+1):
    p=B/(name+'4k')/f'{f-start:04}.png'
    if not (p.exists() and p.with_suffix('.json').exists()):items.append(str(f))
   if items:
    k=f'{a}-{b}' if len(items)==b-a+1 else ','.join(items)
    chunks.append((name,k))
 if 'head' in sys.argv:
  chunks=[('keys','527,554,578,638,660,670-672,681,715,757,764,774')]
 for g,keys in chunks:
  stop()
  print('render',g,keys,flush=True)
  render_group(keys)
 if 'head' not in sys.argv:
  stop()
  sp.run([sys.executable,'-B','verify.py'],cwd=B,check=True)
if __name__=='__main__':work()
