"""Full-frame checks for the new diamond pass. CPU only. All frame IDs are local to this take."""
import json,hashlib,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image,ImageDraw
from rail import HOME,ROOT,SRC,tr
from develop import negative,prints,checks,digest
def read(p):return json.loads(p.read_text(encoding='utf8'))
def verify(t):
    key=f'{t:04d}'
    render=read(negative/(key+'.json'));p=read(checks/(key+'.json'))
    assert t==render['t']==p['t']
    assert p['raw']==render['sha256']==digest(negative/(key+'.png'))
    assert p['output']==digest(prints/(key+'.png'))
    assert p['script']==digest(HOME/'develop.py') and p['diff_outside']==0
    assert render['aircraft_samples']==192 and render['steps']==192 and render['sky_strata']==16
    assert render['coverage']['grid']==97 and render['coverage']['shutter_strata']==24
    assert 0<p['n']<80000 and render['bead_lock_error']<.025
    with Image.open(prints/(key+'.png')) as im:
        assert im.mode=='RGB' and im.size==(2560,1072)
        thumb=np.asarray(im.resize((320,134),Image.Resampling.BOX)).astype('float32')
        assert np.ptp(thumb)>185 and np.std(thumb)>15
        assert im.getbbox()==(0,0,2560,1072)
    return render,p,thumb
def sheet():
    keys=[0,10,22,38,50,58,63,74,90,105,116,119,121,126,142,160,177,195,214,227,237]
    board=Image.new('RGB',(1824,258*7),'#10151E')
    d=ImageDraw.Draw(board)
    for i,t in enumerate(keys):
        with Image.open(prints/f'{t:04d}.png') as pic:
            x=i%3*608;y=i//3*258
            board.paste(pic.resize((608,255),Image.Resampling.LANCZOS),(x,y))
            d.text((x+9,y+7),f'{t:03d}',fill='#fff3de',stroke_width=1,stroke_fill='#01040c')
    board.save(HOME/'contact.jpg',quality=96,subsampling=0)
    detail=Image.new('RGB',(1600,800),'#10151E');d=ImageDraw.Draw(detail)
    for i,t in enumerate([55,57,58,59,60,61,62,64,114,116,117,118,119,120,121,123]):
        shot=read(negative/f'{t:04d}.json')
        cx,cy=map(round,shot['bead'])
        x=i%4*400;y=i//4*200
        with Image.open(prints/f'{t:04d}.png') as pic:detail.paste(pic.crop((cx-200,cy-100,cx+200,cy+100)),(x,y))
        d.text((x+9,y+8),f"{t:03d}  {shot['coverage']['visible_flux']*100:.1f}%",fill='#fff3de',stroke_width=1,stroke_fill='#01040c')
    detail.save(HOME/'glints.jpg',quality=97,subsampling=0)
def run():
    assert sorted(p.stem for p in prints.glob('*.png'))==[f'{t:04d}' for t in range(238)]
    with ThreadPoolExecutor(max_workers=3) as jobs:
        data=list(jobs.map(verify,range(238)))
    print('all 238 prints decoded, hashes matched')
    source=read(HOME/('frames-sources.json' if (HOME/'frames-sources.json').exists() else 'negative-sources.json'))
    b2=SRC.parent/'phase1'/'optics-hemisphere'/'optics-bead-nearside.comp'
    for name,want in source['hashes'].items():
        path=tr.PLANE if name=='plane.bin' else b2 if name==b2.name else HOME/name if (HOME/name).is_file() else SRC/name
        assert digest(path)==want,name
    assert all(z[0]['stamp']==source['stamp'] for z in data)
    assert len({p['output'] for _,p,_ in data})==238
    out=np.stack([v[2] for v in data])
    difs=np.abs(np.diff(out,axis=0)).mean(axis=(1,2,3))
    assert .01<difs.min()<=difs.max()<14.
    assert np.max(np.abs(np.diff(out.mean(axis=(1,2,3)))))<7.
    expected=read(HOME/'centre-rays.json')
    assert len(expected)==len(data)==238
    err=[];flux=[]
    for t,(z,p,_) in enumerate(data):
        ref=expected[t];r=z['coverage']
        assert r['shot']==t and r['hit_centre']==int(ref is not None)
        if ref:
            hit=np.array([r['hit_body_x'],r['hit_body_y'],r['hit_body_z']])
            err.append(float(np.linalg.norm(hit-ref['body'])))
        flux.append(r['visible_flux'])
    assert max(err)<1.e-4
    assert np.all(np.diff(flux[:65])<=0)
    assert np.all(np.diff(flux[105:])>=-1.e-6)
    assert .50<flux[59]<.65 and .46<flux[119]<.54
    assert max(flux[64:106])<.001 and min(flux[124:])>.999
    assert all('delta wing' in q['hit'] for q in expected[60:74])
    assert all('Olympus 593' in q['hit'] for q in expected[74:120])
    nose=np.array([z[0]['nose'] for z in data])
    assert nose[:,0].max()<2480 and nose[:,1].min()>100
    assert nose[0,0]<nose[24,0] and nose[0,1]>nose[24,1]
    assert nose[-1,0]>nose[197,0] and nose[-1,1]<nose[197,1]
    moon=np.array([z[0]['radius'] for z in data])
    assert np.all(np.diff(moon)<=0) and moon[0]/moon[-1]>7.5
    result=dict(frames=238,fps=24,seconds=238/24,size=[2560,1072],mode='RGB',n_unique=238,
          input_hashes_matched=True,negative_and_print_hashes_matched=True,same_pixels_outside_limb_band=True,
          independent_ray_visibility_count=238,max_cpu_vs_gpu_m=max(err),wing_centre_hit=[60,73],nozzle_centre_hit=[74,119],
          motion_mad_range=[float(difs.min()),float(difs.max())],rightmost_nose=float(nose[:,0].max()),
          radius_first_last=[float(moon[0]),float(moon[-1])],cumulative_gpu_frame_s=sum(z[0]['seconds'] for z in data))
    print(result)
    result.update(visible_flux=flux,adjacent_mad=difs.tolist(),hashes={f'{p["t"]:04d}.png':p['output'] for _,p,_ in data})
    (HOME/'QC.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf8')
    sheet()
if __name__=='__main__':run()
