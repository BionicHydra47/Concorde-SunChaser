"""Independent validation and render account for the native 3840x1608 diamond take. CPU only."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import sys,json,hashlib,argparse
import numpy as np
from PIL import Image,ImageDraw
from rail import HOME,ROOT,SRC,tr,sample
from centre import nearest,geometry
prints=HOME/'final4k'
receipts=HOME/'receipt4k'
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text('utf8'))
def get(t):return read(receipts/f'{t:04d}.json')
def measure_limb(q,im):
    # Independently measure contrast along the expected 4K projection of the disk.
    # Avoid relying on any one direction; the aircraft covers a changing fraction of the edge.
    a=np.arange(720)*np.pi/360.
    r=q['radius']*1.5
    c=np.asarray(q['eye'])*1.5
    delta=max(9.,.019*r)
    v=np.stack((np.cos(a),np.sin(a)),axis=1)
    samples=np.stack((c+(r-delta)*v,c+(r+delta)*v)).astype(np.int32)
    valid=((samples>=0)&(samples<np.array(im.size))).all(axis=(0,2))
    samples=samples[:,valid]
    assert valid.sum()>100
    pixels=np.asarray(im)[:,:,1]
    lum=pixels[samples[:,:,1],samples[:,:,0]].astype('int16')
    loft=lum[1]-lum[0]
    assert np.percentile(loft,85)>115 and (loft>100).sum()>50,(q['t'],np.percentile(loft,[20,85]))
    return int((loft>100).sum())
def inspect(t):
    p=prints/f'{t:04d}.png';s=get(t);c=s['coverage']
    assert s['t']==c['shot']==t and digest(p)==s['sha256']
    assert s['dimensions']==[3840,1608] and s['sample_ratio']==1.5 and s['limb_aa']
    assert s['depth']==4 and s['steps']==320 and s['sky_strata']==32 and s['aircraft_samples']==512
    assert c['grid']==97 and c['shutter_strata']==32 and c['shutter_frames']==.38
    assert s['bead_lock_error']<.025
    a=sample(t)
    for name in ('eye','radius','nose','tail','bead','fmm','port_tip','star_tip'):
        assert np.max(np.abs(np.subtract(s[name],a[name])))<1.e-6
    with Image.open(p) as im:
        assert im.mode=='RGB' and im.size==(3840,1608)
        im.load()
        assert im.getbbox()==(0,0,3840,1608)
        l=measure_limb(s,im)
        # Follow the projected horizontal glint in the decoded RGB, independently of its flux table.
        bx,by=np.rint(np.array(s['bead'])*1.5).astype(int)
        s['measured_streak_G']=float(np.median(np.asarray(im.crop((bx+40,by-2,bx+180,by+2)))[:,:,1]))

        thumb=np.asarray(im.resize((384,161),Image.Resampling.BOX)).astype('float32')
        assert np.ptp(thumb)>185 and np.std(thumb)>15
    return s,thumb,l
def sheet():
    keys=[0,10,22,38,50,58,63,74,90,105,116,119,121,126,142,160,177,195,214,227,237]
    board=Image.new('RGB',(1824,258*7),'#10151E');d=ImageDraw.Draw(board)
    for i,t in enumerate(keys):
        with Image.open(prints/f'{t:04d}.png') as pic:
            x=i%3*608;y=i//3*258
            board.paste(pic.resize((608,255),Image.Resampling.LANCZOS),(x,y))
            d.text((x+9,y+7),f'{t:03d}',fill='#fff3de',stroke_width=1,stroke_fill='#01040c')
    board.save(HOME/'contact4k.jpg',quality=96,subsampling=0)
    detail=Image.new('RGB',(1792,960),'#10151E');d=ImageDraw.Draw(detail)
    for i,t in enumerate([55,57,58,59,60,61,62,64,114,116,117,118,119,120,121,123]):
        shot=get(t)
        cx,cy=map(round,1.5*np.array(shot['bead']))
        x=i%4*448;y=i//4*240
        with Image.open(prints/f'{t:04d}.png') as pic:detail.paste(pic.crop((cx-224,cy-120,cx+224,cy+120)),(x,y))
        d.text((x+9,y+8),f"{t:03d}  {shot['coverage']['visible_flux']*100:.1f}%",fill='#fff3de',stroke_width=1,stroke_fill='#01040c')
    detail.save(HOME/'glints4k.jpg',quality=97,subsampling=0)
def sources():
    source=read(HOME/'final4k-sources.json')
    b2=SRC.parent/'phase1'/'optics-hemisphere'/'optics-bead-nearside.comp'
    for name,want in source['hashes'].items():
        path=tr.PLANE if name=='plane.bin' else b2 if name==b2.name else ROOT/'flight'/name if name=='path.comp' else HOME/name if (HOME/name).is_file() else SRC/name
        assert digest(path)==want,name
    assert digest(Path(source['parts']['sah']))==source['parts']['sah_sha256']
    stamp=hashlib.sha256((json.dumps(source['hashes'],sort_keys=True)+'native-3840x1608').encode()).hexdigest()
    assert source['stamp']==stamp
    return source
def run():
    p=argparse.ArgumentParser()
    p.add_argument('--partial',action='store_true');args=p.parse_args()
    keys=sorted(int(p.stem) for p in receipts.glob('*.json'))
    master=sources()
    if not args.partial:
        assert keys==list(range(238)) and sorted(p.stem for p in prints.glob('*.png'))==[f'{t:04d}' for t in range(238)]
    with ThreadPoolExecutor(max_workers=2) as jobs:
        data=list(jobs.map(inspect,keys))
    assert all(z[0]['stamp']==master['stamp'] for z in data)
    assert len({s['sha256'] for s,_,_ in data})==len(data)
    print('Native RGB and hashes verified',len(data),'min resolved sectors',min(x[2] for x in data))
    geometryData=geometry()
    err=[];flux=[];expected=[]
    for t,(z,_,_) in zip(keys,data,strict=True):
        ref=nearest(t,geometryData);r=z['coverage']
        assert r['hit_centre']==int(ref is not None)
        expected.append(ref)
        if ref:
            hit=np.array([r['hit_body_x'],r['hit_body_y'],r['hit_body_z']])
            err.append(float(np.linalg.norm(hit-ref['body'])))
        flux.append(r['visible_flux'])
    if err:assert max(err)<1.e-4
    with Image.open(prints/'0011.png') as im:
        patch=im.crop((2415,542,3320,738))
        patch.save(HOME/'limb-1x.png')
        edge=abs(np.diff(np.asarray(patch)[:,:,1].astype('int16'),axis=0)).max(axis=0)
        assert edge.max()<85,(edge.min(),edge.max())
    print('CPU rays checked',len(expected),'max error',max(err,default=0.),'F0011 max G jump',edge.max())
    if args.partial:return
    out=np.stack([v[1] for v in data])
    difs=np.abs(np.diff(out,axis=0)).mean(axis=(1,2,3))
    assert .01<difs.min()<=difs.max()<14.
    assert np.max(np.abs(np.diff(out.mean(axis=(1,2,3)))))<7.
    assert np.all(np.diff(flux[:65])<=0)
    assert np.all(np.diff(flux[105:])>=-1.e-6)
    assert .50<flux[59]<.65 and .46<flux[119]<.54
    streak=[z[0]['measured_streak_G'] for z in data]
    assert streak[55]>145 and streak[59]>125 and streak[61]<100 and streak[74]<55
    assert streak[119]>163 and streak[121]>200
    assert streak[55]-streak[74]>90 and streak[121]-streak[74]>110

    assert max(flux[64:106])<.001 and min(flux[124:])>.999
    assert all('delta wing' in q['hit'] for q in expected[60:74])
    assert all('Olympus 593' in q['hit'] for q in expected[74:120])
    nose=np.array([z[0]['nose'] for z in data])*1.5
    assert nose[:,0].max()<3720 and nose[:,1].min()>150
    assert nose[0,0]<nose[24,0] and nose[0,1]>nose[24,1]
    assert nose[-1,0]>nose[197,0] and nose[-1,1]<nose[197,1]
    moon=np.array([z[0]['radius'] for z in data])*1.5
    assert np.all(np.diff(moon)<=1.e-4) and moon[0]/moon[-1]>7.5
    batches=[read(q) for q in sorted((HOME/'batch4k').glob('final4k_*.json'))]
    assert all(q['stamp']==master['stamp'] for q in batches)
    ran=sorted(t for q in batches for t in q['frames'])
    assert ran==keys,(len(ran),len(keys))
    timings={name:sum(q[name] for q in batches) for name in ('wall_seconds','init_seconds','occultation_seconds','render_and_save_s')}
    timings.update({name:sum(z[0][name] for z in data) for name in ('seconds','aircraft_time','sky_time','mix_time','gpu_scene_time')})
    result=dict(frames=238,fps=24,seconds=238/24,size=[3840,1608],mode='RGB',n_unique=238,
          source_stamp=master['stamp'],source_manifest_hash=digest(HOME/'final4k-sources.json'),
          input_hashes_matched=True,output_hashes_matched=True,independent_ray_visibility_count=238,
          max_cpu_vs_gpu_m=max(err),wing_centre_hit=[60,73],nozzle_centre_hit=[74,119],
          motion_mad_range=[float(difs.min()),float(difs.max())],rightmost_nose=float(nose[:,0].max()),
          radius_first_last=[float(moon[0]),float(moon[-1])],native_limb_max_G_jump_F11=int(edge.max()),
          timed_batches=len(batches),timings=timings)
    print(result)
    result.update(visible_flux=flux,streak_G=streak,adjacent_mad=difs.tolist(),resolved_limb_sectors=[s[2] for s in data],
          hashes={f'{s["t"]:04d}.png':s['sha256'] for s,_,_ in data})
    sheet()
    (HOME/'QC4k.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf8')
    print('QC SHA-256',digest(HOME/'QC4k.json'))
if __name__=='__main__':run()
