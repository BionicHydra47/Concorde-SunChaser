"""One normal GPU slot for the approved G camera. Call through ../../gpu.py only."""
import sys,gc,time
from verify import check
from cover import ROOT,draw,versions,package
def release(name,width,spp):
    out=ROOT/name
    if (out/'receipt.json').exists():
        check(name)
        return
    if any((p/'STOP').exists() for p in [ROOT,ROOT.parent,ROOT.parents[1]]):sys.exit(37)
    out.mkdir(exist_ok=True)
    data,log=draw('G',(width,width*9//16),spp,1.72,1.)
    log['source_sha256']=versions()
    package.save(out,data,log)
    del data;gc.collect()
    check(name)
    print('checked',name,flush=True)
if __name__=='__main__':
    start=time.perf_counter()
    release('trial',1920,48)
    release('final',6144,510)
    print('Completed seconds',time.perf_counter()-start,flush=True)
