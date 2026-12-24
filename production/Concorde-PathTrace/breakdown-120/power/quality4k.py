"""Assess the same crop at a common 2560x1072 sampling pitch.
Native frames are reduced only in this diagnostic; the scene never reads these comparisons.
"""
from delivery4k import *
def evaluate(a,b):
    r1=[];r2=[];dh=[]
    for im in [a,b]:
        luma=np.asarray(im.convert('L'),dtype='f')
        sx=np.abs(luma[1:,1:]-luma[:-1,1:]);sy=np.abs(luma[1:,1:]-luma[1:,:-1])
        grad=np.maximum(sx,sy)
        diag=luma[1:,1:]+luma[:-1,:-1]-luma[:-1,1:]-luma[1:,:-1]
        n0=luma.shape[0]//12*12;n1=luma.shape[1]//12*12
        blocks=luma[:n0,:n1].reshape(n0//12,12,n1//12,12)
        mid=blocks.mean(axis=(1,3));spread=blocks.std(axis=(1,3))
        mask=(mid>39)&(mid<225)&(spread<7.)
        r1.append(mask.repeat(12,axis=0).repeat(12,axis=1)[:n0-1,:n1-1])
        r2.append(diag[:n0-1,:n1-1])
        dh.append(grad[:n0-1,:n1-1])
    flat=r1[0]&r1[1]
    assert flat.sum()>100
    # Coupled samples over low-variation interior squares, retaining modest tonal slopes.
    mf=[float(np.sqrt(np.mean(np.minimum(196.,m[flat]**2)))/2) for m in r2]
    v=[float(np.percentile(x,[98.5])[0]) for x in dh]
    w=[float(np.mean(np.clip(x-16,0,None)**2)**.5) for x in dh]
    return dict(flat_subpixels=int(flat.sum()),flat_residual_rms_2560_vs_4k=mf,edge_p985_2560_vs_4k=v,strong_edge_energy_2560_vs_4k=w)
def compare():
    results=[]
    # All visible material types except the deliberately soft, emissive exhaust interior.
    for i,k in enumerate(PILOT):
        if k>216:continue
        low=HERE/'frames'/f'{k:04d}.png'
        high=HERE/'final4k'/f'{k:04d}.png'
        if not high.is_file(): continue
        with Image.open(low) as old, Image.open(high) as new:
            assert old.size==(2560,1072) and new.size==RES
            small=new.resize(old.size,Image.Resampling.LANCZOS)
            x,y=subjects[i]
            box=(x-380,y-246,x+380,y+246)
            metric=evaluate(old.crop(box),small.crop(box))
            metric.update(frame=k,rect_2560=list(box))
            results.append(metric)
            print(k,metric)
    data={'frames':results,'size_for_diagnostic_only':[2560,1072]}
    for key in ['flat_residual_rms_2560_vs_4k','strong_edge_energy_2560_vs_4k']:
        v=np.array([row[key] for row in results])
        data['median_'+key+'_ratio']=float(np.median(v[:,1]/v[:,0]))
    (HERE/'quality4k.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    return data
if __name__=='__main__':compare()
