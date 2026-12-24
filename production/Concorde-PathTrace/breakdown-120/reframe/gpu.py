"""Run a single local Concorde V2 renderer with a Windows byte-range lock.
Usage from your shot subdirectory: python -B ../gpu.py python -B render.py ...
No changes to OS or user env. Child inherits the working directory.
"""
import sys,os,time,subprocess,msvcrt,ctypes
from pathlib import Path
home=Path(__file__).resolve().parent
lock=home/'gpu.guard'
class Mem(ctypes.Structure):
 _fields_=[('size',ctypes.c_uint32),('load',ctypes.c_uint32)]+[(name,ctypes.c_uint64) for name in ['total','free','vm','vmfree','user','userfree','reserve']]
def available():
 v=Mem();v.size=ctypes.sizeof(v);ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(v))
 return round(v.vmfree/2**20), round(v.free/2**20)
def log(msg):
 with (home/'gpu.log').open('a',encoding='utf8') as fp:
  fp.write(time.strftime('%Y-%m-%d %H:%M:%S ')+Path.cwd().name+' '+str(os.getpid())+' '+msg+'\n')
 print(msg,flush=True)
def waiting_now(pid,recorded):
 # A Windows process number can be re-used while this long queue is being
 # rendered. Count only a live process created no later than the log entry.
 kernel=ctypes.windll.kernel32
 h=kernel.OpenProcess(0x101000,False,int(pid))
 if not h:return False
 try:
  if kernel.WaitForSingleObject(h,0)!=258:return False
  stamps=[ctypes.c_uint64() for i in range(4)]
  if kernel.GetProcessTimes(h,*[ctypes.byref(t) for t in stamps]):
   creation=stamps[0].value/1.e7-11644473600
   queued=time.mktime(time.strptime(recorded,'%Y-%m-%d %H:%M:%S'))
   if creation>queued+2:return False
  return True
 finally:kernel.CloseHandle(h)
def first():
 # Include already-running copies of the original lock script too.
 waiting={}
 for line in (home/'gpu.log').read_text('utf8',errors='replace').splitlines():
  z=line.split(' ',5)
  if len(z)<5 or not z[3].isdigit():continue
  p=int(z[3])
  if z[4]=='queued':waiting[p]=' '.join(z[:2])
  elif z[4] in ('started','finished'):waiting.pop(p,None)
 for p in waiting:
  if p==os.getpid():return True
  if waiting_now(p,waiting[p]):return False
 return True
if __name__=='__main__':
 args=sys.argv[1:]
 diagnostic=(args[:1]==['--diagnostic'] and Path.cwd().name in ['renderer-test','orbit'])
 if diagnostic:args=args[1:]
 if args and args[0]=='--':args=args[1:]
 assert args and Path.cwd().is_relative_to(home)
 with lock.open('a+b') as f:
  if not f.tell():f.write(b'.');f.flush()
  log('queued '+' '.join(args))
  while True:
   if (home/'STOP').exists():sys.exit(37)
   if not diagnostic and not first():time.sleep(1);continue
   f.seek(0)
   try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
   except OSError:time.sleep(.11 if diagnostic else 2);continue
   vm,physical=available()
   if vm>=2900 and physical>=1800: break
   f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
   time.sleep(7)
  log('started available MiB commit %d physical %d'%(vm,physical))
  child=subprocess.Popen(args)
  while child.poll() is None:
   if (home/'STOP').exists():
    child.terminate();child.wait();break
   try:child.wait(timeout=1)
   except subprocess.TimeoutExpired:pass
  log('finished '+str(child.returncode));sys.exit(child.returncode)
