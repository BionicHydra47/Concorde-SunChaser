"""Inputs for the 75-frame reassembly conform. Python -B, read-only original sources."""
from pathlib import Path
import hashlib,sys,time,shutil,subprocess as sp,json,csv,os,ctypes,io
from PIL import Image,ImageDraw
import numpy as np
V=Path(__file__).resolve().parent
R=V.parents[1];P=R.parent;AIR=V.parent/'airframe';OLD=R/'out'
WORK=R/'work';SOURCE=WORK/'final'
assert V.relative_to(R).as_posix()=='remix/visual'
FF=['ffmpeg.exe','-hide_banner','-loglevel','error','-xerror','-nostdin','-n','-threads','3','-filter_threads','2','-filter_complex_threads','2']
PROBE=str(Path.home()/'.codex/garden-runtime/bin/ffprobe.exe')
TS=['-video_track_timescale','24000','-movie_timescale','48000']
NOP=['-map','0:v:0','-an','-map_metadata','-1','-map_chapters','-1']
LEFT=238;RIGHT=313;LEN=75;N=2920;FPS=24
EXT=dict(UHD='.mp4',HD='.mp4',RGB='.mov')
SRC={k:OLD/('Concorde-001-Observation-'+('4K' if k=='UHD' else k)+e) for k,e in EXT.items()}
for folder in ['parts','qa','review']:
 (V/folder).mkdir(exist_ok=True)
BIN=V/'parts';Q=V/'qa';LOOK=V/'review'
def read(p):return Path(p).read_text('utf-8-sig')
def meta(p):return json.loads(read(p))
def sig(b):return hashlib.sha256(b).hexdigest()
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def pathok(p):
 p=p.resolve()
 assert p.is_relative_to(V),p
 return p
def write(p,data):
 p=pathok(p)
 p.write_text(json.dumps(data,indent=1,ensure_ascii=False,allow_nan=False)+'\n','utf8')
def alive():
 if any((p/'STOP').exists() for p in (V,V.parent,R,P)):raise SystemExit(37)
def log(*a):print(time.strftime('%H:%M:%S'),*a,flush=True)
def resources():
 class Mem(ctypes.Structure):
  _fields_=[('size',ctypes.c_uint32),('load',ctypes.c_uint32)]+[(n,ctypes.c_uint64) for n in ('total','free','vmtotal','vmfree','virtual','vfree','ext')]
 z=Mem();z.size=ctypes.sizeof(z)
 assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(z))
 return round(shutil.disk_usage(V).free/2**30,2),int(z.vmfree/2**20),int(z.free/2**20)
def guard(vm=2100,ram=1400):
 alive()
 while True:
  disk,commit,free=resources()
  if disk<=50:raise RuntimeError(f'D: {disk} GiB free')
  if commit>=vm and free>=ram:return
  log('waiting for free commit / physical',commit,free)
  time.sleep(8);alive()
def run(cmd):
 alive()
 sp.run([str(q) for q in cmd],cwd=V,check=True)
def call(cmd):
 alive()
 return sp.check_output([str(q) for q in cmd],cwd=V)
def baseline():
 return {line.split(None,1)[1]:line.split(None,1)[0] for line in read(OLD/'SHA256.txt').splitlines() if line.strip()}
def manifests():
 return {line.split(None,1)[1]:line.split(None,1)[0] for line in read(AIR/'frames.sha256').splitlines() if line.strip()}
if __name__=='__main__':
 print(resources())
 guard()
