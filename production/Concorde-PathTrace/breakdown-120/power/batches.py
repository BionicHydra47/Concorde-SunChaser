"""Queue one render batch at a time using the production's GPU serialisation wrapper."""
from pathlib import Path
import subprocess, sys, time, json, argparse
root=Path(__file__).resolve().parent
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--start',type=int,default=0)
    ap.add_argument('--end',type=int,default=238)
    ap.add_argument('--batch',type=int,default=20)
    ap.add_argument('--samples',type=int,default=24)
    ap.add_argument('--rays',type=int,default=2)
    opt=ap.parse_args()
    assert 0<=opt.start<opt.end<=238 and 1<=opt.batch<=60
    for first in range(opt.start,opt.end,opt.batch):
        if (root.parent/'STOP').exists() or (root/'STOP').exists():raise SystemExit(37)
        final=min(first+opt.batch,opt.end)
        start=time.monotonic()
        cmd=['python','-B','../gpu.py','python','-B','render.py','--samples',str(opt.samples),'--rays',str(opt.rays),'--start',str(first),'--end',str(final)]
        with (root/'output.log').open('a',encoding='utf8') as file:
            run=subprocess.run(cmd,cwd=root,stdout=file,stderr=subprocess.STDOUT)
        report={'first':first,'end_exclusive':final,'code':run.returncode,'total_seconds_including_queue':round(time.monotonic()-start,3)}
        with (root/'batches.jsonl').open('a',encoding='utf8') as file:file.write(json.dumps(report)+'\n')
        print(report,flush=True)
        if run.returncode!=0:raise SystemExit(run.returncode)
        for k in range(first,final):
            assert (root/'frames'/f'{k:04d}.png').stat().st_size>10000
