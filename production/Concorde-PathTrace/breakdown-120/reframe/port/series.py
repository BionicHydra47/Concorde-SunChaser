"""Local one-shot render driver; all GPU work is serialized by ../gpu.py."""
from track import *
from final import FINAL,NATIVE,SPP
import subprocess,sys
def verified(f):
 p=FINAL/f'{f:04}.png'
 q=FINAL/'meta'/f'{f:04}.json'
 if not p.exists() or not q.exists():return False
 old=load(q)
 assert old['camera']==cam(f) and old['spp']==SPP and tuple(old['resolution'])==NATIVE
 assert old['nonfinite']==0 and old['png_sha256']==dig(p)
 return True
def batches(omit_head=False):
 assert Path.cwd().resolve()==HOME
 for block in [list(range(1,24)),list(range(24,40)),list(range(40,52))+[53,54,55,56],
               list(range(57,73)),list(range(73,93)),[102,0,52,*range(93,102)]]:
  if (HOME.parent/'STOP').exists():raise SystemExit(37)
  need=[f for f in block if not verified(f)]
  if not need:continue
  cmd=['python','-B','../gpu.py','python','-B','final.py',','.join(map(str,need))]
  done=subprocess.run(cmd,cwd=HOME)
  if done.returncode:raise SystemExit(done.returncode)
  assert all(verified(f) for f in block)
 print('All 103 frame hashes and poses verified.',flush=True)
if __name__=='__main__':
 batches()
