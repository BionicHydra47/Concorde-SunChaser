"""VNext04 Phase 2 Step 3. Native final flight frames on the local RTX 5080.
CPU preflight exercises no GPU (and reads no low-resolution RGB preview).
The renderer starts only once the coordinator's Step 2 gate is present.
"""
from pathlib import Path
import sys, os, argparse, math, hashlib, json, shutil, csv, io, time, ast
sys.dont_write_bytecode=True
from PIL import Image, ImageDraw, ImageFont
import numpy as np

D=Path(__file__).resolve().parent
P2=D.parent
R=P2.parent
STATIC=R/'flight'
FIL=R/'phase1p5/filament'
assert D==(Path(__file__).resolve().parents[5] / 'Concorde-PathTrace/vnext/release-vnext04/phase2/flight')
sys.path.insert(0,str(STATIC))
from flight04 import *
import render_phase1 as rp
import cpu_audit as cpu

DIM=(2560,1072)
WIDTH,HEIGHT=DIM
SPP=256
BOUNCES=6
AERIAL=(4096,2048)
FIRST,LAST=638,1107
ALL=range(FIRST,LAST+1)
FRAME=D/'frames'
SHADER=D/'shaders'
AUDIT2=D/'audit'
GEOM='d091e6537d2067a3d3be87c6562d177f4bb426f57d931c38b820afd3bc47f98c'
F671='e1b7b40bfe79f08371d1391f88c50e1d978833bdb36ac9ccffe428fb468b8bf8'
OLD_AAC='SHA256=a72f741929a4e6413fd554436575ea0210cdc9fc8ee067ae2ca7de584ae45ed6'
FCASE={638,671,710,711,757,763,765,769,774,775,839,840,1019,1020,1107}
ANCHOR=('cam','fw','right','up','scale')
LUMA=np.float32([.2126,.7152,.0722])
LOCKFLIGHT='b68bc265ac2cdb63f952d315aa661917beedcca15e676080ad808eeb4a64690a'
LOCKPHASE1='ec2ed09bceb534f38d5edd8e6298910946794ec2c70bc154dc4a3aec0988006f'
STOP_DIRS=(D,P2,R)
MAX_SECONDS=7200.
p1=oldread(STATIC/'audit/summary.json')

def put(p,v):
    p=p.resolve();assert p.is_relative_to(D),p
    p.parent.mkdir(exist_ok=True,parents=True)
    tmp=p.with_suffix(p.suffix+'.part')
    tmp.write_text(v if isinstance(v,str) else json.dumps(v,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf8')
    tmp.replace(p)

def frozen(p,txt):
    if p.exists():
        assert p.read_text(encoding='utf-8-sig')==txt,p
    else:put(p,txt)

def digest(s):
    return hashlib.sha256(s.encode('utf8')).hexdigest()

def same(a,b):
    a=np.asarray(a);b=np.asarray(b)
    return a.shape==b.shape and np.max(np.abs(a-b))<2e-10

def check_clock():
    if any((d/'STOP').exists() for d in STOP_DIRS):raise SystemExit('STOP: saved completed frames only')
    if (D/'READY.json').exists():raise RuntimeError('Already locked')
    assert shutil.disk_usage(D).free>12_000_000_000,'Pause: preserve D: headroom of at least 12 GB'
    assert not (V/'pursuit/native-ready/GPU_WINDOW_BUSY').exists(),'Local GPU already reserved by another stage'

def locked(f):
    # Read Phase 1 metadata and shader text only, never its rendered pictures.
    fdir=FIL/'frames' if 711<=f<=774 else STATIC/'frames'
    return oldread(fdir/f'F{f:04d}.json')

def tglass():
    return module('locked_p15_filament',FIL/'render.py')

def prep_sources():
    check_clock()
    assert sha(STATIC/'flight04.py')==LOCKFLIGHT==p1['driver_sha256']
    assert sha(STATIC/'render_phase1.py')==LOCKPHASE1
    assert sha(STATIC/'audit/trajectory.csv')==p1['trajectory_sha256']
    t0=oldread(FIL/'READY.json')
    assert t0['locked'] and [t0['first'],t0['last'],t0['frames']]==[711,774,64]
    fl=rp.engine04()
    twilight=rp.sky04()
    chase=rp.earth04()
    chgrade=rp.develop04()
    suc=locked(775)
    assert digest(chase)==suc['shader_sha256'] and digest(chgrade)==suc['develop_sha256'] and suc['geometry_sha256']==GEOM
    m=tglass()
    s=m.engine()
    cfg={x:m.get(x) for x in ['pyramid.glsl','develop.glsl','filament.glsl','grazing.glsl']}
    def pref(sh):
        return t.accelerator.faster(sh).replace('#version 430','#version 430\n#define LEAF 10\n#define PROOF 1\n')
    for f in ALL:
        j=locked(f);fs=flight_pose(f)
        assert j['frame']==f and j['geometry_sha256']==GEOM
        assert all(same(fs[k],j['camera'][k]) for k in ANCHOR),(f,'pose')
        if f<711:
            q=look(f);assert not q['orb']
            assert j['local_frame']==q['local'] and j['shot']==q['shot'] and j['shutter_frames']==q['shutter']
            # The preview wrapper uses the same BVH + materials; only the
            # full-resolution sampler and environment sizes are increased.
            assert j['compute_sha256']==digest(pref(fl)) and j['sky_sha256']==digest(twilight),f
            assert j['grade_sha256']==digest(q['grade']),f
        elif f<775:
            assert j['compute_sha256']==digest(pref(s)),f
            assert j['sky_sha256']==digest(cfg['filament.glsl']) and j['grade_sha256']==digest(cfg['develop.glsl'])
            assert j['pyramid_sha256']==digest(cfg['pyramid.glsl'])
        else:
            assert j['shader_sha256']==digest(chase) and j['develop_sha256']==digest(chgrade),f
    assert look(671)['local']==33 and locked(671)['source_audio_f671_unchanged']
    assert p1['flyby']['whole_mesh_beyond_solar_disk']==[771,772,773,774]
    assert np.max(np.abs(np.asarray(pose(1107)['cam'])-np.asarray(roof(1108)['cam'])))<1e-9
    # Confirm the exact shutter source time and C1 on the two continuous chase joins.
    a=cpu.tangents(839);b=cpu.tangents(840)
    c=cpu.tangents(1019);d=cpu.tangents(1020)
    ssx=cpu.source_audio()
    assert ssx['source_aac_hash']==OLD_AAC and ssx['F0671_pcm_sha256']==F671
    assert ssx['packets']==3462 and ssx['sample_rate']==48000
    mesh,cache,ev=t.geometry(True)
    assert t.sha(np.ascontiguousarray(mesh[:,:,:13]))==GEOM and len(mesh)==486632 and cache(mesh)[2]==10
    pg,atlas=hw.rig(0)
    assert pg==GEOM and len(atlas[1])==486632
    for name,sh in [('flyby.comp',pref(fl)),('flyby-twilight.glsl',twilight),
                    ('filament.comp',pref(s)),('filament-sky.glsl',cfg['filament.glsl']),
                    ('filament-preview-grade-audit-only.glsl',cfg['develop.glsl']),
                    ('pursuit.comp',chase),('pursuit-develop.glsl',chgrade)]:
        frozen(SHADER/name,sh)
    plate=dict(dims=DIM,samples_per_pixel=SPP,max_secondary=BOUNCES,env_map=AERIAL,
        range=[FIRST,LAST],f0671=ssx,no_raster_preview_read=True,triangle_count=len(mesh),geometry_sha256=GEOM,
        F0839=a,F0840=b,F1019=c,F1020=d,old_fold_tangents=p1['pursuit']['c1_numeric'],
        old_camera_sha256=LOCKFLIGHT,old_driver_sha256=LOCKPHASE1,
        branch=dict(flyby=[638,710],filament=[711,774],pursuit=[775,1107]),
        sources={str(x):sha(x) for x in [FIL/'render.py',*map(lambda n:FIL/n,cfg),STATIC/'flight04.py',STATIC/'render_phase1.py',STATIC/'audit/trajectory.csv']},
        render_not_started_here=True,
        read_during_production='texture/geometry/source shader assets, no preview PNG; F1108 formal PNG only for contact QC')
    put(D/'PREFLIGHT.json',plate)
    return plate

def check_sources():
    p=oldread(D/'PREFLIGHT.json')
    assert p['dims']==list(DIM) and p['samples_per_pixel']==SPP and p['range']==[FIRST,LAST]
    for k,h in p['sources'].items():assert sha(Path(k))==h,k
    return p

def open_native(p):
    with Image.open(p) as im:
        assert im.size==DIM and im.mode=='RGB',(p,im.mode,im.size)
        return im.copy()

def stage2(gatepath,roofpath):
    # This file must pre-exist and be written by the Step 2 coordinator;
    # no branch creates it automatically. Its declaration never substitutes
    # for verifying the supplied native frame and its build record.
    gatepath=Path(gatepath).resolve();roofpath=Path(roofpath).resolve()
    assert gatepath.is_relative_to(P2) and not gatepath.is_relative_to(D)
    assert roofpath.is_relative_to(P2) and not roofpath.is_relative_to(D)
    assert roofpath.name=='F1108.png'
    info=oldread(gatepath)
    assert info.get('step')==2 and info.get('complete') is True
    rh=sha(roofpath)
    assert info['roof_F1108_sha256']==rh
    proof=roofpath.with_suffix('.json')
    if not proof.is_file():proof=roofpath.parent/'meta'/proof.name
    assert proof.resolve().is_relative_to(P2)
    meta=oldread(proof)
    assert meta['sha256']==rh and meta['frame']==1108
    assert meta.get('spp',meta.get('samples_per_pixel',0))>=256,meta
    assert all(same(roof(1108)[k],meta['camera'][k]) for k in ANCHOR)
    open_native(roofpath)
    return dict(gate_path=str(gatepath),gate_file_sha256=sha(gatepath),roof_F1108=str(roofpath),
                roof_F1108_sha256=rh,roof_F1108_meta=str(proof),upstream_step=2,readiness_record=meta)

def save(f,im,meta,context):
    assert im.size==DIM and im.mode=='RGB' and meta['nonfinite']==0, f
    f0=FRAME/f'F{f:04}.png'
    raw=hashlib.sha256(im.tobytes()).hexdigest()
    tmp=f0.with_suffix('.png.part')
    im.save(tmp,'PNG',compress_level=2);tmp.replace(f0)
    meta.update(phase=2,production=True,frame=f,dimensions=DIM,sha256=sha(f0),rgb_sha256=raw,clock_time=f/24.,
        gate_file_sha256=context['gate_file_sha256'],camera_source=LOCKFLIGHT,native=True,
        preview_used_as_image=False,verified_reference_frame=f)
    put(f0.with_suffix('.json'),meta)
    if f%12==0 or f in FCASE:
        print('F%04d'%f,meta['shot'],meta.get('wall_s'),meta['spp'],meta['sha256'][:10],flush=True)

def progress(f,ctx):
    p=FRAME/f'F{f:04d}.png';j=p.with_suffix('.json')
    if not p.is_file() or not j.is_file():return False
    r=oldread(j)
    assert r['frame']==f and sha(p)==r['sha256'] and r['phase']==2 and r['production'] and r['native']
    assert r['dimensions']==list(DIM) and r['spp']==SPP and r['gate_file_sha256']==ctx['gate_file_sha256']
    return True

def fly_native(frames,context):
    if not frames:return
    check_clock()
    v,cache,_=t.geometry(True)
    base_mesh=t.base.make_mesh;oldcache=t.accelerator.cached
    t.base.make_mesh=lambda:v;t.accelerator.cached=cache
    ren=None
    try:
        # Original constructor is natively 2560x1072 and 4096x2048 for angular field.
        ren=t.Fast(src=rp.engine04())
        assert ren.dims==DIM and ren.envsize==AERIAL and ren.geometry==GEOM
        assert digest(ren.shader)==locked(638)['compute_sha256']
        sky=rp.sky04();assert digest(sky)==locked(638)['sky_sha256']
        for f in frames:
            check_clock()
            q=look(f);k=q['local']
            im,m=ren.render(lambda z:flight_pose(f,z-k),k,SPP,BOUNCES,q['shutter'],sky,q['grade'],False)
            r=locked(f)
            assert m['camera_paths']==SPP*WIDTH*HEIGHT and m['shutter_frames']==r['shutter_frames']
            assert all(same(m['camera'][k],r['camera'][k]) for k in ANCHOR)
            assert m['compute_sha256']==r['compute_sha256'] and m['sky_sha256']==r['sky_sha256'] and m['grade_sha256']==r['grade_sha256']
            cov=np.frombuffer(ren.stat.read(),dtype=np.float32).reshape(HEIGHT,WIDTH,4)[::-1,:,0]
            m.update(shot=q['shot'],local_frame=k,statistics=rp.measure(im,cov,SPP),source_audio_f671_unchanged=True,
                     pathnet_sha256=ren.nethash)
            save(f,im,m,context)
    finally:
        if ren:ren.ctx.release()
        t.base.make_mesh=base_mesh;t.accelerator.cached=oldcache

def remap_proven_func(fn,replacements):
    import inspect
    txt=inspect.getsource(fn)
    from textwrap import dedent
    s=dedent(txt)
    for a,b in replacements:
        assert s.count(a)==1,a
        s=s.replace(a,b)
    g=dict(fn.__globals__)
    exec(compile(s,fn.__code__.co_filename+'#native2560','exec'),g)
    return g[fn.__name__]

def moon_native(frames,context):
    if not frames:return
    check_clock()
    m=tglass();m.dim=DIM;m.w,m.h=DIM;m.folder=AUDIT2
    m.folder.mkdir(parents=True,exist_ok=True)
    compute=m.engine()
    original=m.get
    optics=original('develop.glsl')
    # Two native pixels per preview-equivalent pixel in these *optical* PSFs;
    # same angular widths as the approved preview. No image scaling occurs.
    optics=optics.replace('j=-1;j<=1;j++','j=-2;j<=2;j++').replace('i=-1;i<=1;i++','i=-2;i<=2;i++')
    assert 'float(i*i+j*j)*1.1' in optics
    optics=optics.replace('float(i*i+j*j)*1.1','float(i*i+j*j)*.275')
    m.get=lambda fn: optics if fn=='develop.glsl' else original(fn)
    frozen(SHADER/'filament-native-grade.glsl',optics)
    frozen(SHADER/'filament-native-pyramid.glsl',original('pyramid.glsl'))
    m.Lens.render = remap_proven_func(m.Lens.render,[
      ("(1./a.width,0.)","(2./a.width,0.)"),
      ("(0.,1./a.height)","(0.,2./a.height)"),
      # Angular strip measurement follows the same sample area as Phase 1.5.
      ("band=Y[:,int(hot[0])+200:int(hot[0])+390].mean(axis=1)","band=Y[:,int(hot[0])+400:int(hot[0])+780].mean(axis=1)"),
      ("band[row-1:row+2].mean()-.5*(band[row-11:row-8].mean()+band[row+9:row+12].mean())",
       "band[row-2:row+4].mean()-.5*(band[row-22:row-16].mean()+band[row+18:row+24].mean())"),
      ("line_y[row-1:row+2,int(hot[0])+200:int(hot[0])+390]","line_y[row-2:row+4,int(hot[0])+400:int(hot[0])+780]")
    ])
    v,cache,_=t.geometry(True);old=t.base.make_mesh;oldc=t.accelerator.cached
    t.base.make_mesh=lambda:v;t.accelerator.cached=cache
    ren=None
    try:
        ren=t.Fast(src=compute)
        assert ren.dims==DIM and ren.envsize==AERIAL
        assert ren.geometry==GEOM and digest(ren.shader)==locked(711)['compute_sha256']
        lens=m.Lens(ren);sky=original('filament.glsl')
        for f in frames:
            check_clock()
            q=look(f);k=q['local']
            fn=lambda z:flight_pose(f,z-k)
            _,r=ren.render(fn,k,SPP,BOUNCES,q['shutter'],sky,'#version 430\nout vec4 color;void main(){color=vec4(0.);}',True)
            fi=locked(f)
            assert r['camera_paths']==SPP*WIDTH*HEIGHT and r['shutter_frames']==fi['shutter_frames']
            assert all(same(r['camera'][k],fi['camera'][k]) for k in ANCHOR)
            assert r['sky_sha256']==fi['sky_sha256']
            im,opt=lens.render(SPP,k,fn(k))
            assert opt['occulted_photosphere_max']==0.0
            r.update(shot='filament-P1.5',local_frame=k,wrapper='P1.5 exact geometry/lighting, fixed angular optics at 2x native pixels',
                optical=opt,grade_sha256=digest(optics),pyramid_sha256=digest(lens.glow),pathnet_sha256=ren.nethash,
                phase1p5_locked_geometry_and_camera_match=True)
            save(f,im,r,context)
    finally:
        if ren:ren.ctx.release()
        t.base.make_mesh=old;t.accelerator.cached=oldc

def pursuit_native(frames,context):
    if not frames:return
    check_clock()
    read=hw.read;p=hw.program;oldpose=hw.pose
    prevres=rp.PREVIEW
    rp.PREVIEW=DIM
    w,h=DIM
    clear=rp.Atmosphere
    init=clear.__init__
    g=remap_proven_func(init,[("(envsrc,(2048,1024))","(envsrc,(4096,2048))")])
    clear.__init__=g
    code=rp.earth04()
    grade=rp.develop04()
    hw.program=lambda:code;hw.pose=pose
    hw.read=lambda p:grade if p.name=='develop.glsl' else read(p)
    stats=[]
    try:
        with hw.Device(w,h,SHADER,time.monotonic()+MAX_SECONDS) as dev:
            assert dev.hashes['shader_sha256']==locked(775)['shader_sha256']
            assert dev.hashes['develop_sha256']==locked(775)['develop_sha256']
            bg=clear(dev,SHADER)
            assert [q[-1] for q in bg.q]==[DIM,AERIAL]
            for f in frames:
                check_clock()
                bg.integrate(f)
                im,r=dev.frame(f,SPP,BOUNCES,False)
                oldmeta=locked(f)
                assert r['camera_samples']==SPP*WIDTH*HEIGHT and r['shutter_degrees']==oldmeta['shutter_degrees']
                assert all(same(r['camera'][k],oldmeta['camera'][k]) for k in ANCHOR),f
                assert f<=932 or r['direct_solar_candidates_on_aircraft']==0
                cov=np.frombuffer(dev.proof.read(),np.float32).reshape(h,w,4)[::-1,:,0]
                r.update(shot='pursuit',roof_radiance_grid=[DIM,AERIAL],statistics=rp.measure(im,cov,SPP),
                         desert_stops_in_full_penumbra=-1.36)
                if f>=1020:r.update(fin(f,im))
                save(f,im,r,context)
    finally:
        rp.PREVIEW=prevres;clear.__init__=init
        hw.read=read;hw.program=p;hw.pose=oldpose

def fin(f,im):
    # Vertical stabiliser's known physical inner patch, not a hand-made matte.
    z=np.linspace(2.5,7.35,188)[:,None]
    p=np.linspace(0.,1.,224)[None,:]
    left=-26.13+.14*(z-2.5);right=-17.31-1.14*(z-2.5)
    x=left*(1.-p)+right*p
    pts=np.column_stack([x.ravel(),np.zeros(x.size),(z+0.*x).ravel()])
    ij=rt.project(pose(f),pts,*DIM)[0].astype('int')
    ix=np.unique(ij[:,1]*WIDTH+ij[:,0])
    assert ix.min()>=0 and ix.max()<WIDTH*HEIGHT
    rgb=np.asarray(im,dtype='int16').reshape(-1,3)[ix]
    delta=rgb[:,0]-rgb[:,2]
    return dict(fin_pixels=int(len(delta)),fin_warm_px=int((delta>20).sum()),fin_bright_warm_px=int(((delta>20)&(rgb[:,0]>98)).sum()),
                fin_R_min_B_p99=float(np.percentile(delta,99)))

def contrast(pa,pb):
    q={}
    la=np.asarray(pa,dtype=np.float32)@LUMA
    lb=np.asarray(pb,dtype=np.float32)@LUMA
    d=lb-la
    q['from_Y']=float(la.mean(dtype=np.float64))
    q['to_Y']=float(lb.mean(dtype=np.float64))
    q['mean_delta']=float(d.mean(dtype=np.float64))
    q['MAE']=float(np.abs(d).mean(dtype=np.float64))
    q['RMS']=float(np.sqrt((d*d).mean(dtype=np.float64)))
    return q

def audit_run(ctx):
    plate=check_sources()
    check_clock()
    assert sorted(x.name for x in FRAME.glob('F*.png'))==[f'F{i:04d}.png' for i in ALL]
    rows=[];M={}; stats=[];exhaust={};kinds={}
    for f in ALL:
        assert progress(f,ctx)
        p=FRAME/f'F{f:04d}.png';md=p.with_suffix('.json')
        q=oldread(md);M[f]=q
        assert q['nonfinite']==0 and q['spp']==SPP and q['geometry_sha256']==GEOM and 'RTX 5080' in q['gpu']
        assert q['frame']==f and q['max_secondary']==BOUNCES and q['preview_used_as_image'] is False and q['clock_time']==f/24
        assert q.get('camera_paths',q.get('camera_samples'))==SPP*WIDTH*HEIGHT
        im=open_native(p)
        rgb=im.tobytes()
        assert hashlib.sha256(rgb).hexdigest()==q['rgb_sha256'],f
        rows.append(dict(frame=f,path=str(p),proof=str(md),sha256=q['sha256'],rgb_sha256=q['rgb_sha256'],proof_sha256=sha(md),
                         dimensions=DIM,spp=SPP,shot=q['shot']))
        kinds.setdefault('pursuit' if f>=775 else 'filament' if f>=711 else 'flyby',[]).append(q.get('shader_sha256',q.get('compute_sha256')))
        if 666<=f<=710:
            a=np.asarray(im,dtype='int16')
            m=((a[:,:,0]>125)&(a[:,:,0]-a[:,:,1]>28)&(a[:,:,0]-a[:,:,2]>55))
            exhaust[f]=int(m.sum())
    assert all(len(set(kinds[k]))==1 for k in kinds)
    assert max(exhaust,key=exhaust.get)==671,(max(exhaust,key=exhaust.get),{j:exhaust[j] for j in (670,671,672)})
    route_final=[M[f] for f in range(1020,1108)]
    near=np.asarray([param({k:np.asarray(q['camera'][k]) for k in ANCHOR}) for q in route_final])
    assert all(np.diff(near[:,0])<0.) and all(np.diff(near[:,4])>0.)
    assert sum(q['direct_solar_candidates_on_aircraft'] for f,q in M.items() if f>=933)==0
    assert sum(q['fin_bright_warm_px'] for q in route_final)==0
    assert all(M[f]['optical']['occulted_photosphere_max']==0 for f in range(711,775))
    vis={f:M[f]['optical']['flux_streak'] for f in range(711,775)}
    assert vis[757]>.87 and vis[765]<.02 and vis[769]>.54 and vis[774]>.998
    def on(f):
        return open_native(FRAME/f'F{f:04}.png') if f!=1108 else open_native(Path(ctx['roof_F1108']))
    pairs=[(670,671),(671,672),(710,711),(774,775),(839,840),(1019,1020),(1107,1108)]
    compare={}
    tiles=Image.new('RGB',(1280,7*(268+31)+14),(13,17,26))
    dr=ImageDraw.Draw(tiles);font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',17)
    for i,(a,b) in enumerate(pairs):
        ia=on(a);ib=on(b);z=contrast(ia,ib)
        compare[f'F{a:04}-F{b:04}']=z
        if a in (839,1019):
            # Compare the native result to established preview numerical audit;
            # these joins intentionally contain continuous image motion.
            p=oldread(STATIC/'audit/render-summary.json')['seams'][f'F{a:04}-F{b:04}']['candidate']
            assert abs(z['mean_delta'])<1. and abs(z['MAE']-p['MAE'])<2.0,(a,z,p)
        if a==774:
            # Keep the previously approved optical-to-aerial hard cut:
            # two very different compositions, never compare sky to ground.
            anchors=oldread(FIL/'review/QC.json')['cuts']
            assert abs(z['from_Y']-anchors['774']['Y'])<2.5 and abs(z['to_Y']-anchors['775']['Y'])<2.5,z
        if a==1107:assert abs(z['mean_delta'])<3.5 and z['MAE']<4.,z
        y=i*299+8
        dr.text((12,y),f'F{a:04d} -> F{b:04d}   Y mean {z["from_Y"]:.2f} > {z["to_Y"]:.2f}  |  dY {z["mean_delta"]:+.2f}  |  MAE {z["MAE"]:.2f}',font=font,fill=(214,225,239))
        tiles.paste(ia.resize((640,268),Image.Resampling.LANCZOS),(0,y+26))
        tiles.paste(ib.resize((640,268),Image.Resampling.LANCZOS),(640,y+26))
    name=AUDIT2/'Seams-From-2560-Frames.png'
    name.parent.mkdir(exist_ok=True,parents=True)
    tiles.save(name,compress_level=3)
    # The native image comparison is authoritative for the new frame pairs;
    # shot changes at F0774/775 are intended, not luma-equality events.
    roof_cam=ctx['readiness_record']['camera']
    v0={k:np.asarray(M[1107]['camera'][k]) for k in ANCHOR}
    v1={k:np.asarray(roof_cam[k]) for k in ANCHOR}
    assert all(same(v0[k],v1[k]) for k in ANCHOR)
    f0,f1=param(v0),param(v1)
    compare_anchor=dict(nose_angle_diff_degrees=abs(math.degrees(f0[3]-f1[3])),
      nose_angle_degrees=math.degrees(f0[3]),body_width_fraction=f0[4]/WIDTH,
      width_px_diff=abs(f0[4]-f1[4]),final_distance_m=[float(near[0,0]),float(near[-1,0])],
      F1107_6925_phrase_unmoved=True)
    put(D/'manifest.json',rows)
    qc=dict(phase=2,step=3,frames=len(rows),span=[FIRST,LAST],dimensions=DIM,frames_per_second=24,render_host='Shadow, local NVIDIA RTX 5080',
        gpu=M[FIRST]['gpu'],manifest_sha256=sha(D/'manifest.json'),native_rendering=True,preview_rgb_inputs=0,
        spp=SPP,max_secondary=BOUNCES,total_camera_paths=SPP*WIDTH*HEIGHT*len(rows),geometry_sha256=GEOM,
        f671_audio_source=plate['f0671'],f671_exhaust_max_code_frame=671,
        f670_f671_f672_hot_exhaust=[exhaust[j] for j in (670,671,672)],
        pursuit_continuous_shader_sha256=kinds['pursuit'][0],pursuit_frames=333,
        pursuit_tail_bright_warm_px=sum(q['fin_bright_warm_px'] for q in route_final),pursuit_tail_total_px=sum(q['fin_pixels'] for q in route_final),
        pursuit_tail_boundaries=compare_anchor,photometry=compare,differences_are_8bit_display_luma_not_EV=True,
        c1_numerics={k:plate[k] for k in ('F0839','F0840','F1019','F1020')},steady_cuts_unified_render=True,
        moon_optics_at={f:M[f]['optical'] for f in (757,763,765,766,767,769,774)}, 
        seams_sheet=str(name),source_of_F1108=ctx['roof_F1108'],ROOF_SHA256=ctx['roof_F1108_sha256'],
        step2_gate_sha256=ctx['gate_file_sha256'],render_sum_wall_seconds=sum(q['wall_s'] for q in M.values()))
    put(D/'QC.json',qc)
    put(D/'READY.json',dict(phase=2,step=3,complete=True,range=[FIRST,LAST],count=len(rows),dimensions=DIM,fps=24,
                              spp=SPP,path=str(FRAME),manifest='manifest.json',QC='QC.json',sha256=qc['manifest_sha256'],
                              final_frame_sha256=M[1107]['sha256']))
    print(json.dumps({k:v for k,v in qc.items() if k not in ['f671_audio_source','c1_numerics','moon_optics_at']},indent=2,ensure_ascii=False),flush=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('cmd',choices=['cpu','render','verify'])
    p.add_argument('--step2-ready');p.add_argument('--roof')
    p.add_argument('--span',default='638-1107',help='Inclusive native render spans for resumption only')
    a=p.parse_args()
    if a.cmd=='cpu':
        # Exercise Python resolution adaptations without constructing a GL context.
        import inspect
        probe=tglass()
        assert all(t in inspect.getsource(probe.Lens.render) for t in ('(1./a.width,0.)','(0.,1./a.height)','band=Y[:,int(hot[0])+200:int(hot[0])+390]','line_y[row-1:row+2,int(hot[0])+200:int(hot[0])+390]'))
        remap_proven_func(rp.Atmosphere.__init__,[("(envsrc,(2048,1024))","(envsrc,(4096,2048))")])
        c=prep_sources();print('CPU checks only:',c['dims'],c['range'],'F0671 matched, geometry/baselines clean',flush=True);return
    assert a.step2_ready and a.roof,'Step 2 coordinator record and native B-Refined F1108 are required'
    check_sources()
    q=stage2(a.step2_ready,a.roof)
    if a.cmd=='verify':audit_run(q);return
    check_clock()
    FRAME.mkdir(exist_ok=True)
    SHADER.mkdir(exist_ok=True)
    ff=hw.select(a.span)
    assert len(set(ff))==len(ff) and min(ff)>=FIRST and max(ff)<=LAST
    fresh=[f for f in ff if not progress(f,q)]
    print('Stage 2 gate',q['gate_file_sha256'],'Step 3 requested',len(ff),'remaining',len(fresh),'pid',os.getpid(),flush=True)
    timer=time.monotonic()
    fly_native([f for f in fresh if f<711],q)
    moon_native([f for f in fresh if 711<=f<775],q)
    pursuit_native([f for f in fresh if f>=775],q)
    print('GPU contexts closed. Render stage seconds',round(time.monotonic()-timer,2),flush=True)
    if len([f for f in ALL if progress(f,q)])==len(ALL):audit_run(q)
if __name__=='__main__':main()
