"""Run after a complete native render. Decode every input, check signature and motion."""
from power import *
from concurrent.futures import ThreadPoolExecutor
from rig_test import validate
from render import sheet
from native4k import settings, signature, RES, LENS, BRDF

def one(item):
    f,row,folder=item
    path=folder/f'{f:04d}.png'
    assert f==row['f']
    assert row['sha256']==sha(path),f'digest mismatch {f}'
    assert (row['samples'],row['rays'])==(LENS,BRDF)
    c,exposure=settings(f)
    assert abs(row['shutter']-exposure)<1e-10 and c[-2]<.002
    assert json.dumps(c,default=lambda x:x.tolist())==json.dumps(row['camera']),f'camera differs {f}'
    with Image.open(path) as im:
        assert im.mode=='RGB' and im.size==RES
        im.load()
        small=np.asarray(im.resize((480,201),Image.Resampling.BOX),dtype=np.uint8)
    return small
def report(folder,keys,require_final=True):
    log=[json.loads(x) for x in (folder/'measure.jsonl').read_text(encoding='utf8').splitlines() if x.strip()]
    records={r['f']:r for r in log}
    if require_final:
        assert sorted(folder.glob('*.png'))==[folder/f'{f:04d}.png' for f in keys]
    assert {records[f]['signature'] for f in keys}=={signature(HERE/'native_studio.glsl', HERE/'cache')}
    assert len({records[f]['sha256'] for f in keys})==len(keys)
    with ThreadPoolExecutor(max_workers=3) as pool:
        pictures=np.stack(list(pool.map(one,[(f,records[f],folder) for f in keys])))
    y=np.tensordot(pictures,np.array([.2126,.7152,.0722],'f'),axes=(3,0))
    means=y.mean(axis=(1,2));sd=y.std(axis=(1,2))
    assert np.min(means)>7 and np.max(means)<205, 'blank or white frame'
    assert sd.min()>9
    data={'frame_count':len(keys),'fps':24,'size':list(RES),'format':'RGB 8-bit PNG',
        'signature':records[keys[0]]['signature'],'seconds':len(keys)/24,
        'sampling':{'lens_positions_per_frame':LENS,'brdf_per_lens':BRDF},
        'sum_render_s':float(sum(records[k]['elapsed'] for k in keys)),
        'mean_luma_range':[float(means.min()),float(means.max())],
        'minimum_frame_rms_contrast':float(sd.min())}
    if not require_final:
        for i,k in enumerate(keys): print('sample',k,means[i].round(2),sd[i].round(2),np.median(pictures[i],axis=(0,1)))
        return data
    data['checks']=validate()
    data['within_cut']=[]
    for first,stop in [(0,59),(59,119),(119,178),(178,238)]:
        mae=np.mean(np.abs(np.diff(y[first:stop],axis=0)),axis=(1,2))
        mean_jump=np.abs(np.diff(means[first:stop]))
        median=np.median(np.lib.stride_tricks.sliding_window_view(np.pad(mae,2,mode='edge'),5),axis=1)
        spike=float(np.max(np.abs(mae-median)))
        assert mae.min()>.25 and mae.max()<51, (first,mae.min(),mae.max())
        assert spike<14, (first,'isolated change',spike)
        assert np.max(mean_jump)<15, (first,'luma shift',np.max(mean_jump))
        data['within_cut'].append({'first':first,'last':stop-1,
          'max_mean_shift':float(mean_jump.max()),'mean_shift_at':int(np.argmax(mean_jump))+first,
          'diff_range':[float(mae.min()),float(mae.max())],
          'peak_motion_at':first+int(mae.argmax()),'max_spike':spike})
    # The shaft surfaces must remain visibly distinct even in a small downscaled picture.
    xslice=slice(145,336);yslice=slice(58,144)
    center=pictures[119:178,yslice,xslice,:].astype('f')
    orange=(center[:,:,:,0]-center[:,:,:,2])>30
    steel=(center[:,:,:,2]-center[:,:,:,0])>47
    mins=[float(np.min(a.mean(axis=(1,2)))) for a in [orange,steel]]
    assert min(mins)>.003,('two spools not distinct',mins)
    data['min_orange_steel_fraction_center']=mins
    last=pictures[-1].astype('f')
    warm=float((last[:,:,0]-last[:,:,2]).mean())
    assert warm>49,'exhaust did not heat up'
    data['last_mean_red_minus_blue']=warm
    data['source_sha256']={str(p):sha(p) for p in [SOURCE/'mesh.npy',SOURCE/'rig.json',A/'stella.py',A/'trace10.glsl',A/'portraits.py',A/'bvh.py',A/'forge8.py']}
    data['sources_local_sha256']={p.name:sha(p) for p in [HERE/n for n in ['power.py','native4k.py','render.py','power_tail.glsl','native_studio.glsl','finish4k.glsl','visibility.py','framing.cpp','rig_test.py','check4k.py','projection.json','axis_xy_3840.csv','delivery4k.py','quality4k.py']]}
    if folder.name=='final4k':
        sheet(folder,PROOF)
        (folder/'SHA256.txt').write_text(''.join(f"{records[k]['sha256']}  {k:04d}.png\n" for k in keys),encoding='utf8')
        data['list_sha256']=sha(folder/'SHA256.txt')
        (HERE/'READY.json').write_text(json.dumps(data,indent=2),encoding='utf8')
        (folder/'READY.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    return data
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--keys',type=int,nargs='+')
    ap.add_argument('--folder',default='final4k')
    opt=ap.parse_args()
    result=report(HERE/opt.folder,opt.keys or list(range(238)),opt.keys is None)
    print(json.dumps(result,indent=2))
