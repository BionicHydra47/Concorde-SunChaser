"""Verification is CPU only; use python -B -X utf8 verify.py [--plates|--final]."""
import json,hashlib,sys,math
from pathlib import Path
from PIL import Image,ImageDraw
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from shoot import home,stamp,sheet,DEFAULT,sha
def load(p):return json.loads(p.read_text('utf8'))
def record(path,data):
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf8')
def measure(path):
    # Locate the geometric limb by flux-weighted gradients along 1,440 radial profiles.
    meta=load(path.with_suffix('.json'))
    expected=np.array(meta['moonXY'],dtype=float)
    r=meta['radius']
    assert meta['sha256']==sha(path) and meta['bits'] in (8,16)
    assert meta['script']==sha(home/'clean.py')
    h=path.read_bytes()[:31]
    assert h[24]==meta['bits'] and h[25]==2
    with Image.open(path) as p:
        assert list(p.size)==meta['dimensions'] and p.mode=='RGB'
        p.load();luma=np.asarray(p.convert('L'))
    ang=np.arange(1440)*2.*np.pi/1440
    directions=np.column_stack((np.cos(ang),np.sin(ang)))
    pix=[]
    for offset in np.arange(-10,10.01,.1):
        u=expected+directions*(r+offset)-.5
        ij=u.astype('int32');q=u-ij;x,y=ij.T
        val=luma[y,x]*(1.-q[:,0])*(1.-q[:,1])+luma[y,x+1]*q[:,0]*(1.-q[:,1])+luma[y+1,x]*(1.-q[:,0])*q[:,1]+luma[y+1,x+1]*q[:,0]*q[:,1]
        pix.append(val)
    display=np.asarray(pix)
    # A display-space gradient is displaced into the black disc by the B2
    # highlight compression. Invert stock(), using green-base luminance.
    # Keep the original display-biased result as a diagnostic.
    ds=np.maximum(0,np.diff(display,axis=0))
    strong=ds.sum(0)>80
    offsets=np.arange(-9.95,10.,.1)
    display_bias=(offsets@ds)/np.maximum(ds.sum(0),1.e-9)
    y=np.clip((display/255.-.029)/.971,0.,1.)**2.2
    k=1.069-1.011*y
    a=y*(1.+.00185*1.011)
    exposed=(a+np.sqrt(a*a+4.*k*.00185*y))/(2.*k)
    slopes=np.maximum(0,np.diff(exposed,axis=0))
    radius=r+(offsets@slopes)/np.maximum(slopes.sum(0),1.e-9)
    assert np.mean(strong)>.95
    xy=(expected+directions*radius[:,None])[strong]
    q=np.column_stack((2.*xy,np.ones(len(xy))))
    params=np.linalg.lstsq(q,(xy*xy).sum(1),rcond=None)[0]
    centre=params[:2];r2=np.sqrt(centre@centre+params[2])
    d=np.linalg.norm(centre-expected)
    print(path.name,'estimated',centre,r2,'errors',d,abs(r2-r))
    assert d<.85 and abs(r2-r)<.85
    return dict(xy=expected.tolist(),r=r,estimated_centre=centre.tolist(),estimated_radius=float(r2),
      error_centre=float(d),error_radius=float(abs(r2-r)),profiles=int(strong.sum()),display_bias_px=float(np.mean(display_bias[strong])),sha256=meta['sha256'],resolution=meta['dimensions'],bits=meta['bits'])
def plates():
    root=home/'clean'
    result={n:measure(root/n) for n in ('F1440-clean-wide.png','F1440-wide.png','F1440.png')}
    sq=np.asarray(Image.open(root/'F1440-clean-wide.png').crop((0,1116,3840,2724)),dtype='int16')
    crop=np.asarray(Image.open(root/'F1440.png'),dtype='int16')
    delta=abs(sq-crop)
    mae=float(delta.mean())
    assert mae<2.
    result['matching_crop_mean_abs_rgb_8']=mae
    print('square vs crop',mae)
    record(root/'QC.json',result)
    Image.fromarray(crop.astype('uint8')).resize((1120,469),Image.Resampling.LANCZOS).save(root/'look.jpg',quality=96)
def check_frame(t,folder='final4k'):
    name=f'{t:04d}'
    repo=home/'receipts' if folder=='final4k' else home/folder
    data=load(repo/(name+'.json'))
    path=home/folder/(name+'.png')
    assert data['index']==t and sha(path)==data['png_sha256']
    assert data['dimensions']==[3840,1608] and data['sky_steps']==384
    assert data['temporal_strata'] in (24,32) and data['depth']==4
    assert data['aircraft_spp']==(512 if t>=100 else 0)
    assert np.isclose(data['frame'],1398+t) if t>=104 else True
    with Image.open(path) as im:
        assert im.size==(3840,1608) and im.mode=='RGB'
        raw=np.asarray(im)
        assert raw.min()<48 and raw.max()>160 and np.std(raw[::10,::10])>3.,(t,raw.min(),raw.max(),np.std(raw[::10,::10]))
        scale=np.asarray(im.resize((480,201),Image.Resampling.BOX)).astype('float32')
        return data,scale
def detail(folder,keys,name,ww=520,hh=320,cols=3):
    root=home/folder if folder!='final4k' else home/'receipts'
    board=Image.new('RGB',(cols*ww,math.ceil(len(keys)/cols)*(hh+21)),(8,14,20))
    d=ImageDraw.Draw(board)
    for j,t in enumerate(keys):
        p=home/folder/f'{t:04d}.png'
        meta=load(root/f'{t:04d}.json')
        spot=meta['bead'];bx=int(spot['bead_x']*1.5);by=int(spot['bead_y']*1.5)
        x=j%cols*ww;y=j//cols*(hh+21)
        with Image.open(p) as im:
            board.paste(im.crop((bx-ww//2,by-hh//2,bx+ww//2,by+hh//2)),(x,y))
        d.text((x+8,y+hh+2),f"{t:03d}   flux {spot['visible_flux']:.4f}",fill='#ffc482')
    board.save(home/name,compress_level=3)
def final():
    folder=home/'final4k'
    assert sorted(f.name for f in folder.glob('*.png'))==[f'{i:04d}.png' for i in range(264)]
    source=load(home/'final4k-sources.json')
    assert (source['hashes'],source['stamp'])==stamp()
    # Camera03 uses the original CloudA hull, not the rebuilt pursuit BVH.
    mesh=Path(source['geo']['mesh'])
    parts=load(mesh.with_suffix('.json'))
    baseline=load(home.parents[1]/'vnext/release-vnext04/vfx/phase1/mesh-audit.json')
    assert sha(mesh)==baseline['mesh_sha256']==source['geo']['sha256']
    assert source['geo']['triangles']==baseline['triangles']==447176
    assert mesh.stat().st_size==baseline['triangles']*100
    assert sum(p['n'] for p in parts.values())==baseline['triangles']
    assert sha(Path(source['geo']['sah']))==source['geo']['sah_sha256']
    cpu=load(home/'cpu-geometry.json')
    assert len(cpu)==264
    with ThreadPoolExecutor(3) as jobs:
        entry=list(jobs.map(check_frame,range(264)))
    frames=[e[0] for e in entry]
    all_rgb=np.stack([e[1] for e in entry])
    assert len({q['png_sha256'] for q in frames})==264
    mad=np.abs(np.diff(all_rgb,axis=0)).mean(axis=(1,2,3))
    light=all_rgb.mean(axis=(1,2,3))
    peak=all_rgb.max(axis=(1,2,3))
    print('MAD range',mad.min(),mad.max(),mad.argmax(),'brightness',light.min(),light.max(),'peak',peak.min(),peak.max())
    assert float(mad.max())<27 and float(mad.min())>0
    errors=[]
    for j,(c,g) in enumerate(zip(cpu,frames,strict=True)):
        assert g['stamp']==source['stamp'] and c['index']==g['index']
        assert np.linalg.norm(np.array(c['moon'])-np.array(g['moonXY_2560'])*1.5)<1e-4
        assert abs(c['radius']-g['radius_2560']*1.5)<1e-5
        b=g['bead']
        assert np.linalg.norm(np.array(c['spot'])-np.array([b['bead_x'],b['bead_y']])*1.5)<1.e-4
        if j<100:continue
        assert b['grid']==97 and b['shutter_strata']==32
        assert bool(c['hit'])==bool(b['hit_centre']),j
        if c['hit']:
            err=float(np.linalg.norm(np.array(c['xyz'])-np.array([b['hit_body_x'],b['hit_body_y'],b['hit_body_z']])))
            errors.append(err)
    print('hits',len(errors),'max xyz difference',max(errors))
    flux=np.array([g['bead']['visible_flux'] for g in frames])
    assert np.min(flux[:167])>.99 and np.max(flux[173:221])<.001 and np.min(flux[225:])>.99
    assert np.max(np.diff(flux[166:174]))<.001 and np.min(np.diff(flux[220:226]))>-.001
    first=np.array(Image.open(folder/'0000.png'),dtype='int16')
    clean=np.array(Image.open(home/'clean/F1440.png'),dtype='int16')
    entrance=float(np.abs(first-clean).mean())
    assert entrance<2.
    result=dict(frames=264,dimensions=[3840,1608],fps=24,seconds=11,old_image_inputs=0,
      full_decode=True,unique_rgb_files=264,all_hashes_match=True,source_stamp=source['stamp'],
      elapsed_gpu_wall_s=round(sum(x['seconds'] for x in frames),2),steps=384,aircraft_spp=512,triangle_count=source['geo']['triangles'],
      first_vs_clean_mae=entrance,central_ray_intersections=len(errors),maximum_xyz_error=max(errors),bead_flux=flux.tolist(),
      bright=light.tolist(),mean_abs_step=mad.tolist(),hashes={f"{q['index']:04d}.png":q['png_sha256'] for q in frames})
    record(home/'QC.json',result)
    sheet(folder,list(map(int,DEFAULT.split(','))))
    detail('final4k',[0,28,48,166,168,172,179,221,224,225,234,263],'limb-detail.png')
    print('verified',result['elapsed_gpu_wall_s'])
if __name__=='__main__':
    if '--plates' in sys.argv:plates()
    if '--final' in sys.argv:final()

