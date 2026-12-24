"""Single-shot sequential invocation, releases the shared byte-range lock at chunk boundaries.
Run only after reviewing the sample frames.
"""
from pathlib import Path
import sys,subprocess,argparse
D=Path(__file__).resolve().parent
def run():
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['eye','layer'])
    p.add_argument('--count',type=int,default=None)
    p.add_argument('--start',type=int,default=0)
    p.add_argument('--stop',type=int)
    p.add_argument('--spp',type=int,default=512)
    p.add_argument('--technical',type=int,default=128)
    a=p.parse_args()
    dest='eye4k' if a.mode=='eye' else 'final4k'
    count=a.count or (18 if a.mode=='eye' else 36)
    last=a.stop or (56 if a.mode=='eye' else 178)
    assert count>0 and a.start<last
    for j in range(a.start,last,count):
        if (D/'STOP').exists() or (D.parent/'STOP').exists():sys.exit(37)
        stop=min(last,j+count)
        cmd=[sys.executable,'-B','../gpu.py',sys.executable,'-B','run.py',a.mode,
             '--out',dest,'--start',str(j),'--stop',str(stop),'--spp',str(a.spp),
             '--technical',str(a.technical)]
        print('Batch',dest,j,stop,flush=True)
        code=subprocess.call(cmd,cwd=D)
        if code:sys.exit(code)
    if last==(56 if a.mode=='eye' else 178):
        subprocess.run([sys.executable,'-B','validate.py',a.mode],cwd=D,check=True)
if __name__=='__main__':run()
