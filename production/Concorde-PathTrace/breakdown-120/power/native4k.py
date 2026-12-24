"""Native 3840 x 1608. Run via python -B ../gpu.py python -B native4k.py."""
from power import *
from render import mesh, sheet, write, shader
from concurrent.futures import ThreadPoolExecutor
RES=(3840,1608);LENS=24;BRDF=4
PILOT=[0,40,58,74,100,127,147,165,195,216,228,237]

def shader4k():
    legacy=shader().read_text(encoding='utf8')
    before=legacy.index(' float phi=hash12(gl_FragCoord.xy')
    after=legacy.index(' mat3 shadowBasis',before)
    target=legacy[:before]+"""
 // Cranley-Patterson shifted rank-1 lattice over the full shutter window.
 // Every material uses the actual surface frame, fixed ray sequence seed across frames.
 vec2 pixel=vec2(pix);
 float phi=hash12(pixel+vec2(.173,.887));
 float idx=hash12(pixel.yx+vec2(.486,.133));
 """+legacy[after:]
    old="""  float u=fract((float(i)+idx)/float(nSamples));
  float a=phi+float(i)*2.399963;"""
    assert old in target
    target=target.replace(old,"""  float k=mod(17.*float(seed*nSamples+i),96.);
  float u=fract((k+.5)/96.+idx);
  float a=2.*PI*fract(.61803398875*k+phi);""")
    target=target.replace('float detail=(mid-.5)*.036+(grain-.5)*.08;','float detail=(mid-.5)*.018+(grain-.5)*.026;')
    out=HERE/'native_studio.glsl'
    out.write_text(target,encoding='utf8')
    stella.FIN=(HERE/'finish4k.glsl').read_text(encoding='utf-8')
    return out
def settings(k):
    # Aperture diameter and shutter are kept tighter for close-up, rapidly moving hardware.
    p=shot(k)
    if k<59:
        aperture=.0012-.00064*ramp(9,46,k)
        shutter=.056+.024*ramp(26,55,k)
    elif k<119:
        aperture=.00191;shutter=.070
    elif k<178:
        aperture=.00118;shutter=.067
    else:
        aperture=.00109;shutter=.049+.038*ramp(212,235,k)
    return (*p[:6],aperture,p[7]),shutter
def image(st,f):
    pose,shutter=settings(f)
    optics=Lens(pose[6],LENS,focus=pose[7])
    def adapted(*args):
        vp,eye=optics(*args)
        near=.012;far=74.
        vp[2]=vp[3]*((far+near)/(far-near));vp[2,3]-=2.*far*near/(far-near)
        return vp,eye
    old=stella.view;stella.view=adapted
    try:return st.draw(f,BRDF,LENS,shutter,1,120,camera=lambda g:shot(g)[:6])
    finally:stella.view=old
def signature(rt,cache):
    return hashlib.sha256((''.join(sha(p) for p in [HERE/'power.py',HERE/'native4k.py',HERE/'finish4k.glsl',rt,A/'stella.py',cache/'mesh.sha256'])+str([LENS,BRDF,RES])).encode()).hexdigest()
def run():
    ap=argparse.ArgumentParser()
    ap.add_argument('--keys',type=int,nargs='+');ap.add_argument('--pilot',action='store_true')
    ap.add_argument('--start',type=int,default=0);ap.add_argument('--end',type=int,default=238)
    ap.add_argument('--name',default='final4k')
    opt=ap.parse_args()
    folder=HERE/opt.name
    assert folder.resolve().parent==HERE and opt.name not in ('frames','preview','preview2')
    folder.mkdir(exist_ok=True)
    rig,cache=mesh()
    rt=shader4k();sig=signature(rt,cache)
    log=folder/'measure.jsonl'
    prev={item['f']:item for item in ([json.loads(x) for x in log.read_text().splitlines() if x.strip()] if log.exists() else [])}
    keys=opt.keys or (PILOT if opt.pilot else range(opt.start,opt.end))
    st=stella.Stella(rig,cache,RES,str(rt))
    begin=time.monotonic()
    with ThreadPoolExecutor(max_workers=1) as writer:
        pending=None
        for k in keys:
            if (HERE.parent/'STOP').exists() or (HERE/'STOP-4K').exists():raise SystemExit(37)
            dst=folder/f'{k:04d}.png'
            if k in prev and prev[k].get('signature')==sig and dst.exists() and prev[k]['sha256']==sha(dst):continue
            start=time.monotonic();im=image(st,k);elapsed=round(time.monotonic()-start,4)
            assert im.size==RES and im.mode=='RGB'
            if pending is not None: pending.result()
            cam,exposure=settings(k)
            meta={'f':k,'camera':cam,'shutter':exposure,'samples':LENS,'rays':BRDF,'elapsed':elapsed,'signature':sig}
            pending=writer.submit(write,im,dst,log,meta)
            print(k,elapsed,round(time.monotonic()-begin,3),flush=True)
        if pending is not None:pending.result()
    st.ctx.release()
    sheet(folder,PILOT if opt.pilot else PROOF)
if __name__=='__main__':run()
