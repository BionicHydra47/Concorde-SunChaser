"""Rebuild 178 frames on the shared GPU. One lock acquisition per modest batch."""
from pathlib import Path
import argparse,sys,subprocess,shutil,json,time
from render import ROOT,digest,version,taps
from PIL import Image
import hashlib
def run(args):
 print(' '.join(map(str,args)),flush=True)
 subprocess.run([sys.executable,'-B',*map(str,args)],cwd=ROOT,check=True)
def render(first,last):
 run(['../gpu.py',sys.executable,'-B','render.py','--target','final4k','--width',3840,'--first',first,'--stop',last])
def check(folder,k):
 p=folder/f'{k:04}.png'
 q=folder/'receipts'/f'{k:04}.json'
 if not p.is_file() or not q.is_file():return False
 a=json.loads(q.read_text())
 assert a['k']==k and a['spp']==taps(k),a
 assert digest(p)==a['png'],p
 with Image.open(p) as im:
  assert im.size==(3840,1608) and im.mode=='RGB' and hashlib.sha256(im.tobytes()).hexdigest()==a['rgb'],p
 return True
def prime(source,d):
 assert source.parent==ROOT and source.name.startswith('sensor')
 manifest=json.loads((source/'version.json').read_text())
 assert manifest==dict(versions=version(),width=3840,trace=True,samples=None)
 if not (d/'version.json').exists():shutil.copyfile(source/'version.json',d/'version.json')
 assert json.loads((d/'version.json').read_text())==manifest
 done=[]
 for p in sorted(source.glob('*.png')):
  k=int(p.stem)
  assert 0<=k<178 and check(source,k),p
  if check(d,k):continue
  q=source/'receipts'/f'{k:04}.json'
  shutil.copyfile(p,d/p.name)
  shutil.copyfile(q,d/'receipts'/q.name)
  assert check(d,k)
  done.append(k)
 print('Approved native-resolution frames validated and retained',done,flush=True)
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('--approved',choices=['sensorB','sensorC','sensorD'])
 ap.add_argument('--batch',type=int,default=0)
 args=ap.parse_args()
 folder=ROOT/'final4k'
 folder.mkdir(exist_ok=True)
 (folder/'receipts').mkdir(exist_ok=True)
 if args.approved:prime(ROOT/args.approved,folder)
 # Native hero frames as one setup, followed by shorter, costlier interior passes.
 batches=[(0,119),(119,149),(149,178)]
 for i,(first,stop) in enumerate(batches):
  if args.batch and args.batch!=i+1:continue
  if (ROOT/'STOP').exists() or (ROOT.parent/'STOP').exists():sys.exit(37)
  rows=[f for f in range(first,stop) if not check(folder,f)]
  if rows:
   print('Batch',i+1,'missing',len(rows),flush=True)
   render(first,stop)
   assert all(check(folder,f) for f in rows)
  print('Completed',first,stop-1,flush=True)
 if not args.batch:run(['verify.py'])
if __name__=='__main__':main()
