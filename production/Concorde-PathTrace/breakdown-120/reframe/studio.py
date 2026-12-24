"""Project-local cut. Nothing outside this directory is opened in write mode."""
from pathlib import Path
import sys,os,io,json,hashlib,csv,shutil,subprocess as sp,time
R=Path(__file__).resolve().parent
P=R.parent
sys.path.append(str(P))
from timeline import FPS,SPF,SR,N,SAMPLES,TRIM,smpte,Note,REELS,CHAPTERS
from finish import MOV,MOVIE,MOBILE,PROBE,FF,inspect,probe,guard,shell,stamp,sig,write_json,line,check_hash,filt
from PIL import Image,ImageDraw,ImageFilter,ImageChops
import numpy as np
Q=R/'qa';A=R/'edit';WORK=R/'work';D=R/'out';OLD=P/'frames/cut-B'
CUT=594
for d in Q,A,WORK:d.mkdir(exist_ok=True)
def read(p):return json.loads(p.read_text('utf-8-sig'))
def protected():
  out={}
  for di in (P.parent/'breakdown/out',P/'out'):
   for ln in (di/'SHA256.txt').read_text('utf-8-sig').splitlines():
    if not ln.strip():continue
    code,n=ln.split(None,1)
    x=stamp(di/n)
    assert x==code.lower(),n
    out[(di/n).relative_to(P.parent).as_posix()]=x
  assert len(out)==11
  return out
def check_run():
 if (R/'STOP').exists():raise KeyboardInterrupt('STOP')
def ff(c):
 check_run()
 sp.run([str(i) for i in c],check=True)
if __name__=='__main__':
 v=protected();write_json(Q/'before.json',v);print('previous releases intact',len(v))
