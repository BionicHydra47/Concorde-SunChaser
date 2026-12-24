"""CPU validation for the new pursuit shot. Fully decode and compare all delivered frames."""
from camera import *
import runpy
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
D=Path(__file__).resolve().parent
W,H=3840,1608
out=D/'final4k'
mod=runpy.run_path(str(D/'render4k.py'))
configuration=mod['config'](SimpleNamespace(spp=512,bounces=6),W,H)
assert json.loads((out/'config.json').read_text('utf8'))==configuration
def validate(f):
    path=out/f'{f:04d}.png'
    x=json.loads(path.with_suffix('.json').read_text('utf8'))
    assert digest(path)==x['sha256'] and x['frame']==f,f
    assert x['nonfinite']==0 and x['on']>W*H*.01 and x['off']>W*H*.02
    assert x['primary_hits']>0 and x['reflected_hits']>0 and x['bvh_hits_after2']>0
    assert x['primary_hits']<W*H*configuration['spp'] and x['primary_hits']>=x['primary_sunlit_sector']
    if f>=205:assert x['primary_sunlit_sector']==0,(f,x['primary_sunlit_sector'])
    if f<199:assert x['primary_sunlit_sector']==x['primary_hits'],f
    assert abs(x['source_pose']-source(f))<1e-7
    assert 46.-1.e-8<=x['shutter_degrees']<=132.+1.e-8
    assert abs(x['shutter_degrees']-(132.-26.*ss(23.,58.,f)+18.*ss(215.,254.,f)-60.*ss(103.,142.,f)*(1.-ss(191.,221.,f))))<1.e-7
    geo=x['camera']; st=pose(f)
    assert all(np.allclose(st[k],geo[k],rtol=0.,atol=1.e-10) for k in st)
    p=np.stack([st[k] for k in ['fw','right','up']])
    assert np.max(np.abs(p@p.T-np.eye(3)))<1e-8
    assert np.linalg.det(p)<-.9999
    t=st['worldPlane']-17.*st['sunWorld'][:2]/st['sunWorld'][2]
    depth=(np.linalg.norm((t-st['umbraCenter'])/[154.,125.])-1.)*125.
    assert abs(depth-x['signed_km'])<1.e-8
    px,z=route.project(st,route.FUSE[:1],W,H)
    u,v=px[0]
    assert z[0]>0. and .02*W<u<.98*W and .03*H<v<.97*H,(f,u,v,z)
    with Image.open(path) as im:
        im.load()
        assert im.size==(W,H) and im.mode=='RGB' and im.format=='PNG'
        small=np.asarray(im.resize((640,268),Image.Resampling.BILINEAR).convert('L'),np.float32)
    avg,sd=float(small.mean()),float(small.std())
    assert avg>18 and sd>8 and avg<212,(f,avg,sd)
    return dict(frame=f,h=x['sha256'],eye_distance_km=round(float(depth),6),
                nose_px=[round(float(u),3),round(float(v),3)],
                p50_jet=x['aircraft_luma'][1],p50_other=x['sky_luma'][1],
                mean=round(avg,3),sd=round(sd,3),on=x['on'],sunlit_sector=x['primary_sunlit_sector'],
                render_s=x['render_s'],gpu=x['gpu']),small
def main():
    assert sorted(p.name for p in out.glob('*.png'))==[f'{i:04d}.png' for i in range(N)]
    rows=[];prev=None
    with ThreadPoolExecutor(max_workers=3) as pool:
        for f,(stats,im) in enumerate(pool.map(validate,range(N))):
            if prev is not None:
                delta=np.abs(prev-im).mean()
                assert .04<delta<34,(f,delta)
                assert abs(stats['mean']-rows[-1]['mean'])<12,(f,stats,rows[-1])
                stats['luma_mae']=round(float(delta),4)
            prev=im;rows.append(stats)
    assert len({r['h'] for r in rows})==N
    dist=np.array([r['eye_distance_km'] for r in rows])
    assert dist[202]>0. and dist[203]<0. and np.all(np.diff(dist)<0.)
    points=[pose(i) for i in range(N)]
    path=np.stack([p['cam'] for p in points]);axes=np.stack([p['fw'] for p in points])
    steps=np.linalg.norm(np.diff(path,axis=0),axis=1)
    swing=np.degrees(np.arccos(np.clip(np.sum(axes[1:]*axes[:-1],axis=1),-1.,1.)))
    assert steps.min()>.2 and steps.max()<.9 and swing.max()<3.
    assert np.max(np.linalg.norm(np.diff(path,n=2,axis=0),axis=1))<.08
    assert np.max(np.linalg.norm(np.diff(axes,n=2,axis=0),axis=1))<.004
    full=np.memmap(MESH,'<f','r').reshape(-1,25)[:,:18].reshape(-1,6)[:,:3]
    pts=np.vstack([full, np.load(ROOT/'pursuit/cowl-r2/addon.npy',allow_pickle=False)[:,:,:3].reshape(-1,3)])
    lo=pts.min(0); hi=pts.max(0)
    # Conservative lower bound on stand-off using occupied 2 m cells of actual vertices.
    occupied=np.unique(np.floor(pts/2.).astype(np.int32),axis=0).astype(float)*2.+1.
    closest=np.min(np.linalg.norm(path[:,None,:]-occupied[None,:,:],axis=2))-np.sqrt(3.)
    assert closest>3.0,closest
    georoot=MESH.parent.parent/'world'
    from geometry_check import main as geometry_main
    geometry_file=D/'geometry4k.json'
    if (not geometry_file.exists() or json.loads(geometry_file.read_text('utf8')).get('camera_sha256')!=digest(D/'camera.py') or json.loads(geometry_file.read_text('utf8')).get('test_sha256')!=digest(D/'geometry_check.py')):geometry_main()
    independent=json.loads(geometry_file.read_text('utf8'))
    assert independent['continuous_clearance_lower_bound_m']>7. and independent['count_full']>=170
    chain=hashlib.sha256(b''.join(bytes.fromhex(row['h']) for row in rows)).hexdigest()
    summary=dict(frames=N,unique=N,rgb8=[W,H],fps=24,duration=N/24,
                 camera_checks=independent,sha256_of_ordered_png_hashes=chain,
                 primary_camera_samples=W*H*N*configuration['spp'],settings=configuration,source_F=[source(0),source(N-1)],
                 crossing=[202,203],projected_nose_fully_inside=True,
                 max_camera_step_m=float(steps.max()),total_relative_camera_path_m=float(steps.sum()),
                 min_vertex_clearance_lower_bound_m=float(closest),max_degrees_per_frame=float(swing.max()),
                 peak_delta=max((r.get('luma_mae',0),r['frame']) for r in rows),
                 accumulated_render_s=round(sum(r['render_s'] for r in rows),2),
                 parent_assets={p.name:digest(p) for p in [MESH,georoot/'adrar.bin',georoot/'sahel.aer']},
                 local_source={k:digest(D/k) for k in ['render4k.py','camera.py','limb.glsl','grade.glsl','verify4k.py','geometry_check.py','rebuild4k.ps1','crops.py']})
    print(json.dumps(summary,indent=2))
    summary['frames_info']=rows
    mod['record'](D/'QC4k.json',summary)
    mod['contact'](out,KEY)
if __name__=='__main__':main()


