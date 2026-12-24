"""Verify source, GPU receipts, shadow geometry and full review frames."""
from pursuit import *
from run import sheet,EYES,SHOTS
def eye_dist(f,x,y,height,width=3840,ht=1608):
    t=f/24.;v=getscene(t)
    cam=v['cam']
    d=v['fw']+v['scale']*((2*x/width-1)*v['right']+((ht-2*y)/width)*v['up'])
    a=(cam[2]-.46)/(-d[2])
    for _ in range(8):
        p=cam+a*d
        i=(872.7-.064*p[0]-.99795*p[1]-540.)*12.5-.5
        j=(2400.-2318.-.99795*p[0]+.064*p[1])*12.5-.5
        assert 0<=i<4499 and 0<=j<3599,(f,x,y,i,j)
        u=i-int(i);v0=j-int(j)
        a0,b0,c0,d0=height[int(j):int(j)+2,int(i):int(i)+2].ravel()
        h=((1-u)*a0+u*b0)*(1-v0)+((1-u)*c0+u*d0)*v0
        r=(p[0]-cam[0])**2+(p[1]-cam[1])**2
        a=(cam[2]-h+r/12742.)/(-d[2])
    yy=p[1]-.09*h+8.-t*1.2
    dx=p[0]+.14*h-(-55.+48.*t+6.73*t*t)+.0091*yy*yy+.00000094*yy**4
    return float(.003+.24*ss(-12.,21.,dx)+.235*ss(-6.,4.5,dx)+.522*ss(-1.5,2.95,dx))
def trajectory():
    rgba,hi,height=tb.land()
    proof=dict(camera_coverage=[],shadow_center_row_x_at_half_light=[],aircraft_umbra_signed_km=[])
    for f in range(56):
        for x,y in ((0,0),(3839,0),(3839,1607),(0,1607)):
            eye_dist(f,x,y,height)
        a,b=0.,3840.
        for _ in range(19):
            c=(a+b)*.5
            if eye_dist(f,c,804,height)<.5:a=c
            else:b=c
        proof['shadow_center_row_x_at_half_light'].append(round((a+b)*.5,3))
    cols=proof['shadow_center_row_x_at_half_light']
    assert cols[0]<1300 and cols[-1]>3300 and np.min(np.diff(cols))>=-.1
    for f in range(178):
        v=pose(f)
        R=np.array([v['right'],v['up'],-v['fw']])
        assert np.max(abs(R@R.T-np.eye(3)))<1e-10
        xy,z=route.project(v,route.FUSE,3840,1608)
        if f>=47:
            assert z.min()>0 and xy.min()>0 and xy[:,0].max()<3840 and xy[:,1].max()<1608
        depth=signed(v)
        if f>=67:
            original=meta(793+f)
            assert abs(depth-original['signed_center_km'])<1e-7
        proof['camera_coverage'].append(xy.round(3).tolist())
        proof['aircraft_umbra_signed_km'].append(round(depth,7))
    dist=proof['aircraft_umbra_signed_km']
    assert min(dist[:139])>0 and max(dist[139:])<0 and max(np.diff(dist))<0
    proof['geography']='Richat and pursuit use distinct survey coordinates in Adrar.'
    js(D/'geometry-proof.json',proof)
    print('Shadow front:',[cols[i] for i in (0,10,20,30,40,55)])
    print('Plane centre [km]:',dist[138:140])
def review(path,mode,count):
    technical=mode=='layer'
    prev=None;seen=set();rows=[]
    expected=sha(D/('pursuit.py' if technical else 'pipeline.py'))
    assert len(list(path.glob('*.png')))==count
    for f in range(count):
        file=path/f'{f:04d}.png'
        info=json.loads(read(file.with_suffix('.json')))
        assert info['dimension']==[3840,1608] and info['frame']==f and info['builder']==expected
        assert info['rejected_external_rgb_read'] and info['host']==sha(D/'run.py')
        if technical:
            assert info['traced']==(f>=80) and info['instrumented']==(f<125)
            assert info['technical']>=64 and info['triangles']==486632
            assert info['geometry']==hw.PLANE_GEO
            if f in [80,99,115,124,125,135,138,139,153,177]:
                assert info['primary_hits']>0 and info['terrain_primary']>0 and info['secondary_hits']>0
                if f>139:assert info['lit_hull_hits']==0
        else:
            if f in [0,12,24,32,39,55]:
                assert info['step_exhaustions']==0 and info['dem_hits']>.99*3840*1608*info['spp']
        assert info['spp']>=256
        digest=sha(file)
        assert info['sha256']==digest
        with Image.open(file) as im:
            assert im.size==(3840,1608) and im.mode=='RGB'
            raw=hashlib.sha256(im.tobytes()).hexdigest()
            assert raw==info['rgb_sha256'] and raw not in seen
            seen.add(raw)
            thumb=np.asarray(im.resize((480,201),Image.Resampling.BOX),dtype='f')
            L=thumb@np.array([.2126,.7152,.0722])
        delta=0 if prev is None else float(np.mean(np.abs(prev-L)))
        assert 5<np.mean(L)<243 and np.std(L)>2.4
        if f:assert .12<delta<30,(f,delta)
        prev=L.copy()
        rows.append(dict(frame=f,sha256=digest,mean=round(float(L.mean()),4),MAE=round(delta,4),dev=round(float(L.std()),4)))
    assert len({q['sha256'] for q in rows})==count
    if technical:
        assert rows[165]['mean']<rows[118]['mean']
    else:
        assert rows[0]['mean']>rows[55]['mean']*1.8
    js(path/'QC.json',dict(checked_frames=count,resolution=[3840,1608],fps=24,renderer=expected,
       unique_raw_hashes=len(seen),max_step=max(rows,key=lambda x:x['MAE']),lowest_luma=min(rows,key=lambda x:x['mean']),rows=rows))
    (path/'SHA256.txt').write_text(''.join('%s  %04d.png\n'%(q['sha256'],q['frame']) for q in rows),encoding='utf8')
    sheet(path,SHOTS if technical else EYES)
    print('Verified',path.name,count,'mean Y',[s['mean'] for s in rows[::20]],'max step',max(q['MAE'] for q in rows))
if __name__=='__main__':
    cases=sys.argv[1:] or ['trajectory','eye','layer']
    for key in cases:
        if key=='trajectory':trajectory()
        elif key=='eye':review(D/'eye4k','eye',56)
        elif key=='layer':review(D/'final4k','layer',178)
        else:raise ValueError(key)
