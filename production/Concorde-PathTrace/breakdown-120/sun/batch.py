"""Run one slice per turn in the project's shared renderer queue. Existing frame hashes are checked."""
import sys,time,subprocess,json
from pathlib import Path
sys.dont_write_bytecode=True
base=Path(__file__).resolve().parent
# The macro section lacks aircraft rays and may take a larger slice of frames.
ranges=[(0,164),(164,264)]
def run():
    for a,b in ranges:
        if (base.parent/'STOP').exists() or (base/'STOP').exists():raise SystemExit(37)
        cmd=[sys.executable,'-B','../gpu.py',sys.executable,'-B','-X','utf8','shoot.py','--start',str(a),'--stop',str(b)]
        now=time.perf_counter()
        print(f'Preparing {a}..{b-1}',flush=True)
        with (base/'render.log').open('a',encoding='utf8') as log:
            subprocess.run(cmd,cwd=base,stdout=log,stderr=subprocess.STDOUT,check=True)
        times=[]
        for t in range(a,b):
            p=base/'receipts'/f'{t:04d}.json'
            times.append(json.loads(p.read_text('utf8'))['seconds'])
        print(f'Completed {a}..{b-1} in {sum(times):.1f}s on GPU including optics; queue and encoding included {time.perf_counter()-now:.1f}s',flush=True)
    subprocess.run([sys.executable,'-B','-X','utf8','verify.py','--final'],cwd=base,check=True)
if __name__=='__main__':run()
