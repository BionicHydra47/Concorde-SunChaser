"""Resume in small locked batches. The renderer itself never takes a second lock."""
from pathlib import Path
import argparse, subprocess as sp, sys, time
D=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser()
 p.add_argument('--spp',type=int,default=256)
 p.add_argument('--batch',type=int,default=22)
 p.add_argument('--start',type=int,default=0)
 p.add_argument('--stop',type=int,default=178)
 a=p.parse_args()
 assert 0<=a.start<a.stop<=178
 assert 1<=a.batch<=45
 begin=a.start
 while begin<a.stop:
  if (D/'STOP-4K').exists() or (D.parent/'STOP').exists():sys.exit(37)
  # The 21 geometric frames need no diffuse/glossy continuations.
  n=a.batch+(21-begin if begin<21 else 0)
  end=min(a.stop,begin+n)
  print(f'Queued [{begin},{end})',flush=True)
  cmd=[sys.executable,'-B','../gpu.py',sys.executable,'-B','native4k.py','--dest','final4k','--start',str(begin),'--stop',str(end),'--spp',str(a.spp)]
  r=sp.run(cmd,cwd=D)
  if r.returncode:sys.exit(r.returncode)
  for i in range(begin,end):
   assert (D/'final4k'/f'{i:04}.json').is_file()
   assert (D/'final4k'/f'{i:04}.png').is_file()
  print(f'Completed [{begin},{end})',flush=True)
  begin=end
if __name__=='__main__':main()
