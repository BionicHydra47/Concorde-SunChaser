"""Queue small batches of the locked 3840x1608 camera. Run from port directly.
This coordinator does no rendering. Every child enters ../gpu.py.
"""
import hashlib,sys,subprocess,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def complete(i):
 p=ROOT/'final4k'/f'{i:04}.png'
 q=p.parent/'meta'/p.with_suffix('.json').name
 if not (p.exists() and q.exists()):return False
 r=json.loads(q.read_bytes())
 assert r['sha256']==digest(p) and r['script']==digest(ROOT/'port.py') and r['optics']==digest(ROOT/'light.glsl'),(i,'different version of frame')
 return True
def starts(a,b,batch):
 f=[i for i in range(a,b) if not complete(i)]
 while f:
  m=f[0];n=m+1
  while n in f and n<m+batch:n+=1
  yield (m,n)
  f=f[n-m:]
def queue(a,b,samples):
 if (ROOT/'STOP').exists() or (ROOT.parent/'STOP').exists():raise SystemExit(37)
 args=[sys.executable,'-B','../gpu.py',sys.executable,'-B','port.py','--folder','final4k','--start',str(a),'--stop',str(b),'--width','3840','--spp',str(samples)]
 print(*args,flush=True)
 subprocess.run(args,cwd=ROOT,check=True)
 assert all(complete(f) for f in range(a,b))
if __name__=='__main__':
 batch,samples=map(int,sys.argv[1:3])
 assert batch<=90 and samples>=192
 for a,b in starts(0,238,batch):queue(a,b,samples)
 subprocess.run([sys.executable,'-B','audit.py'],cwd=ROOT,check=True)
