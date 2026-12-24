"""Reopen every PNG and check alpha against rendered hits. Independent 16-bit decoder via FFmpeg."""
from cover import *
from PIL import Image,ImageDraw
import subprocess,hashlib

def screen_box(rig,lens,size):
    w,h=size
    vp=lens.camera(size)[0]
    lows=np.full((len(rig.parts),2),np.inf)
    highs=-lows.copy()
    for begin,vertices,affine in posed(rig,lens.tr):
        ids=rig.vertex[begin:begin+len(vertices),0,13].astype('i4')
        p=vertices@vp[:,:3].T+vp[:,3]
        xy=p[:,:,:2]/p[:,:,3:]*[w*.5,-h*.5]+[w*.5,h*.5]
        np.minimum.at(lows,ids,xy.min(1))
        np.maximum.at(highs,ids,xy.max(1))
    assert np.isfinite(lows).all() and np.isfinite(highs).all()
    assert (lows.min(0)>np.array([.045*w,.056*h])).all()
    assert (highs.max(0)<np.array([.955*w,.944*h])).all()
    out={}
    for group in ('Body','Fin','Wing','Olympus','Science','Gear'):
        select=np.asarray([p.startswith(group+'/') for p in rig.names])
        out[group]=np.r_[lows[select].min(0),highs[select].max(0)].round(2).tolist()
    names=[rig.names[j] for j in (lows[:,0].argmin(),lows[:,1].argmin(),highs[:,0].argmax(),highs[:,1].argmax())]
    envelope=np.r_[lows.min(0),highs.max(0)].round(2)
    return dict(LTRB=envelope.tolist(),extreme_parts=names,families=out)

def decode16(d,rgba8,alpha16):
    h,w=rgba8.shape[:2]
    command=['ffmpeg','-nostdin','-v','error','-threads','1','-i',str(d/'rgba16.png'),
              '-map','0:v:0','-frames:v','1','-threads','1','-pix_fmt','rgba64le','-f','rawvideo','-']
    proc=subprocess.Popen(command,stdout=subprocess.PIPE)
    digest16=hashlib.sha256()
    try:
        for y in range(0,h,32):
            stop=min(y+32,h)
            data=proc.stdout.read((stop-y)*w*8)
            assert len(data)==(stop-y)*w*8
            digest16.update(data)
            raw=np.frombuffer(data,dtype='<u2').reshape(stop-y,w,4)
            assert np.array_equal(raw[:,:,3],alpha16[y:stop])
            assert np.array_equal((raw.astype('u4')+128)//257,rgba8[y:stop])
        assert proc.stdout.read(1)==b'' and proc.wait()==0
    finally:
        proc.stdout.close()
        if proc.poll() is None:proc.wait()
    return digest16.hexdigest()

def sheet(d,im):
    # Six 1:1 crops, the same half in each row on a dark/bright background.
    centers=[(3900,389),(1520,2910),(3030,1630),(3950,1770),(3871,2495),(4966,1970)]
    result=Image.new('RGB',(1682,1188),'#0b121f')
    dr=ImageDraw.Draw(result)
    for i,(x,y) in enumerate(centers):
        x=round(x*im.width/6144);y=round(y*im.height/3456)
        x0=min(max(0,x-420),im.width-840)
        y0=min(max(0,y-186),im.height-372)
        crop=im.crop((x0,y0,x0+840,y0+372))
        sx=i%2*842;sy=i//2*396
        bg=Image.new('RGB',crop.size,'#111a27' if i%2==0 else '#ded5c7')
        bg.paste(crop,mask=crop.getchannel('A'))
        result.paste(bg,(sx,sy))
        dr.text((sx+5,sy+375),f'1:1   /   {x0}   {y0}',fill='white')
    result.save(d/'edges.png',compress_level=3)

def check(name):
    d=ROOT/name
    record=json.loads((d/'receipt.json').read_text())
    assert record['trace'] and record['straight_color']
    assert record['source_sha256']==versions()
    for path,sha in record['outputs_sha256'].items():assert digest(d/path)==sha,path
    w,h=record['size'];spp=record['samples']
    if name=='final':assert (w,h,spp)==(*SHAPE,510)
    rig=cine.Animated10(SRC/'D10-rig')
    lens=Pose(rig,record['lens']['name'])
    geom=screen_box(rig,lens,(w,h))
    del rig
    with Image.open(d/'straight.png') as im:
        assert im.mode=='RGBA' and im.size==(w,h)
        rgba=np.asarray(im)
        sheet(d,im)
    with Image.open(d/'alpha.png') as alpha:
        assert alpha.mode=='L' and np.array_equal(np.asarray(alpha),rgba[:,:,3])
        bb=alpha.getbbox()
    with Image.open(d/'color.png') as color:
        assert color.mode=='RGB' and np.array_equal(np.asarray(color),rgba[:,:,:3])
    with Image.open(d/'alpha16.png') as alpha:
        high=np.asarray(alpha)
    words=(np.arange(spp+1,dtype='i4')*65535+spp//2)//spp
    hist=np.bincount(high.ravel(),minlength=65536)
    assert np.array_equal(hist[words],record['coverage_histogram'])
    assert hist[words].sum()==h*w
    assert abs(np.array(bb)-geom['LTRB']).max()<3.,(bb,geom['LTRB'])
    eps=0;dark=0
    for y in range(0,h,64):
        row=rgba[y:y+64];a=row[:,:,3]
        assert not row[:,:,:3][a==0].any()
        partial=(a>0)&(a<255)
        eps+=int(partial.sum())
        dark+=int((partial&(row[:,:,:3].max(2)<4)).sum())
    assert eps>1000 and dark<.005*eps
    pixels=decode16(d,rgba,high)
    qc=dict(size=[w,h],samples=spp,visible_bbox=bb,projected=geom,
            partial_pixels=eps,partial_near_black=dark,coverage_identical=True,
            rgba64le_sha256=pixels,source_checked=True,
            rgb_and_alpha_equal_straight=True,bit_depths=[8,16])
    (d/'checks.json').write_text(json.dumps(qc,indent=2))
    print(qc)
if __name__=='__main__':check(sys.argv[1] if len(sys.argv)>1 else 'final')
