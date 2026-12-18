"""Offline CPU audit. No GL context; all live-frame coordinates in 2560 x 1072."""
from flight04 import *
import io
KEYS=('cam','fw','right','up','scale')
def camvec(x):
    v=pose(x);return np.r_[v['cam'],v['fw'],v['right'],v['up'],v['scale']]
def tangents(f):
    h=1.e-4;l=(camvec(f)-camvec(f-h))/h;r=(camvec(f+h)-camvec(f))/h
    err=np.abs(l-r)
    assert np.max(err[:3])<1.e-5 and np.max(err[3:12])<2.e-7 and err[12]<1.e-8
    return dict(h_frames=h,component_order='cam, fw, right, up, scale',left_per_frame=l.tolist(),right_per_frame=r.tolist(),max_position_rate_error_m=float(err[:3].max()),max_axis_rate_error=float(err[3:12].max()),scale_rate_error=float(err[12]))
def source_audio():
    src=['ffmpeg','-nostdin','-loglevel','error','-xerror','-i',str(VIDEO),'-map','0:a:0']
    packets=sp.check_output(src+['-c:a','copy','-f','framehash','-hash','sha256','pipe:1']).decode()
    q=[r.split(',') for r in packets.splitlines() if r and r[0]!='#']
    assert len(q)==3462 and list(map(lambda x:int(x[2]),q))==list(range(-1024,3544000,1024))
    digest=sp.check_output(src+['-c:a','copy','-f','hash','-hash','sha256','pipe:1']).decode().strip()
    assert digest==oldread(VIDEO.with_name('QC.json'))['aac_bitstream_sha256']
    pcm=sp.check_output(src+['-f','f32le','pipe:1'])
    a=np.frombuffer(pcm,'<f4').reshape(-1,2)[:1772*2000].reshape(1772,2000,2)
    peak=np.abs(a[670:673]).max((1,2))
    assert int(peak.argmax())+670==671
    return dict(source=str(VIDEO),source_aac_hash=digest,packets=len(q),fps=24,sample_rate=48000,
        F0671_pcm_stereo_pairs_half_open=[1342000,1344000],
        F0671_pcm_sha256=hashlib.sha256(a[671].tobytes()).hexdigest(),
        F0670_F0671_F0672_local_stereo_peak_dBFS=(20*np.log10(peak)).tolist(),
        source_audio_f671_unchanged=True,note='VNext02 source checked only. F0671 is the locked edit cue, also the local sample peak among F670-672; no wider/global peak claim. Phase 1 contains no audio.')
def geometry():
    # Full certified 486632 triangle mesh, not the four datum points alone.
    v,_,g=t.geometry(True)
    assert len(v)==486632
    points=np.ascontiguousarray(v[:,:,:3].reshape(-1,3),np.float32)
    return points
def frame_bounds(pts,v):
    a=pts@np.array([v['right'],v['up'],v['fw']],dtype='f').T
    a-=v['cam']@np.array([v['right'],v['up'],v['fw']]).T
    assert np.min(a[:,2])>0.
    a[:,:2]/=a[:,2:]
    fac=W*.5/v['scale']
    return [float(W*.5+fac*a[:,0].min()),float(Y*.5-fac*a[:,1].max()),float(W*.5+fac*a[:,0].max()),float(Y*.5-fac*a[:,1].min())]
def sun_clear(pts,v):
    # Project the entire triangle soup onto the angular beam axis. If every point
    # lies beyond +1, not even an eclipsed part of the sun can still be hidden.
    axis=v['right']*BEAM[0]+v['up']*BEAM[1]
    b=pts-v['cam'].astype('f')
    r=b@axis.astype('f')/np.linalg.norm(b,axis=1)
    return float((r.min()-v['sun']@axis)/.004582)
def measure(f,v):
    b=np.array([v['right'],v['up'],v['fw']])
    assert np.max(abs(b@b.T-np.eye(3)))<1.e-8
    r=norm(v['cam']);delta=param(v)
    row=dict(frame=f,seconds=f/24.,timecode='00:%02d:%02d:%02d'%(f//1440,f//24%60,f%24),
             shot=('approach' if f<672 else 'release' if f<711 else 'filament' if f<775 else 'pursuit' if f<1108 else 'protected roof'),
             distance_m=float(r),scale=v['scale'],cam_elevation_deg=float(np.degrees(np.arcsin(v['cam'][2]/r))),
             fw_elevation_deg=float(np.degrees(np.arcsin(v['fw'][2]))))
    for name in KEYS[:-1]:
        for axis,num in zip('xyz',v[name]):row[name+'_'+axis]=float(num)
    a,d=rt.project(v,rt.FUSE)
    row['nose_bearing_deg']=float(np.degrees(delta[3])) if min(d[:2])>0 else ''
    row['length_px']=float(delta[4]) if min(d[:2])>0 else ''
    row['length_fraction']=float(delta[4]/W) if min(d[:2])>0 else ''
    for i,key in enumerate(['nose','tail','port_wing','starboard_wing']):
        for j,ax in enumerate('xy'):row[key+'_'+ax]=float(a[i,j]) if d[i]>0 else ''
    if 711<=f<775:
        row['sun_x']=float(W*.5+W*.5*(v['sun']@v['right'])/v['scale']/(v['sun']@v['fw']))
        row['sun_y']=float(Y*.5-W*.5*(v['sun']@v['up'])/v['scale']/(v['sun']@v['fw']))
        for name,p in [('nose',P0),('tail',P1)]:
            x,y,r,g=contact(v,p)
            row[name+'_sun_r']=r;row[name+'_moon_edge_r']=g
            row[name+'_on_filament']=int(r<=1. and g>=0.)
    if 775<=f<1108:
        rt.norm_pose(v)
        row['shadow_distance_km']=float(base.column(v['worldPlane'],base.ALT,v['umbraCenter']))
    return row
def run():
    AUDIT.mkdir(exist_ok=True)
    src=oldread(OLD/'proofs/F1108.json')
    assert src['source_camera_frame']==1116 and sha(src['path'])==src['sha256'] and sha(src['source_record'])==src['source_record_sha256']
    actual=oldread(src['source_record'])['camera']
    assert all(np.allclose(actual[n],roof(1108)[n],atol=1e-13,rtol=0.) for n in KEYS)
    pts=geometry()
    rows={}
    for f in range(638,1116):
        v=flight_pose(f);d=measure(f,v)
        if 638<=f<=710:
            assert all(np.array_equal(v[n],selected_pose(f)[n]) for n in KEYS)
        if 775<=f<1108:
            old=orig(f)
            for n in ['sun','worldPlane','sunWorld','umbraCenter','worldX','worldY','worldZ','shootTime','throttle']:
                assert np.array_equal(v[n],old[n])
            if 970<=f<1108:
                x0,y0,x1,y1=frame_bounds(pts,v)
                d.update(mesh_x0=x0,mesh_y0=y0,mesh_x1=x1,mesh_y1=y1)
                assert 0.<x0<x1<W and 0.<y0<y1<Y,(f,x0,y0,x1,y1)
        if 769<=f<=774:d['whole_mesh_min_on_solar_axis_r']=sun_clear(pts,v)
        rows[f]=d
    fields=list(dict.fromkeys(k for r in rows.values() for k in r))
    buf=io.StringIO();w=csv.DictWriter(buf,fieldnames=fields,lineterminator='\n')
    w.writeheader();w.writerows(rows.values());write(AUDIT/'trajectory.csv',buf.getvalue())
    distances=np.array([rows[f]['distance_m'] for f in range(970,1108)])
    lengths=np.array([rows[f]['length_px'] for f in range(970,1108)])
    shadow=np.array([rows[f]['shadow_distance_km'] for f in range(775,1108)])
    assert np.max(np.diff(distances))<0. and np.min(np.diff(lengths))>0.
    assert np.all(np.diff(shadow)<0.) and rows[931]['shadow_distance_km']>0.>rows[932]['shadow_distance_km']
    C1={i:tangents(i) for i in [970,999,1019,1020,1022,1057]}
    delta={n:float(np.max(abs(vv-np.asarray(actual[n])))) for n,vv in pose(1107).items() if n in KEYS}
    assert max(delta.values())<1e-10
    diffs={k:float(abs(rows[1107][k]-rows[1108][k])) for k in ['nose_bearing_deg','length_px','length_fraction','cam_elevation_deg','fw_elevation_deg']}
    assert max(diffs.values())<1.e-8
    original=contact(selected_pose(774))
    hits=[f for f in range(711,775) if rows[f]['nose_on_filament']]
    clear=[f for f in range(769,775) if rows[f]['whole_mesh_min_on_solar_axis_r']>1.01]
    assert hits==[757] and clear==list(range(771,775)),(hits,clear)
    assert all(selected_pose(670,x)['cam'][0]>-20.02>selected_pose(671,x)['cam'][0] for x in np.linspace(-.145,.145,17))
    principal=lambda f:{k:rows[f][k] for k in ['distance_m','scale','nose_bearing_deg','length_px','length_fraction','cam_elevation_deg','fw_elevation_deg','nose_x','nose_y','tail_x','tail_y']}
    summary=dict(phase='1 only / not a production authorization',source_clock='zero-based 24 fps; -y is upwards; all coordinate audit values at 2560x1072; camera in metres',
             count_new=470,preview_context='F1108-1115 unchanged, shown for match only',source_mesh_triangles=len(pts)//3,
             audit_range=[638,1115],audit_frames=len(rows),trajectory_sha256=sha(AUDIT/'trajectory.csv'),
             pursuit=dict(frames=333,source_contact_frame=931.5,continuous_shadow_entry=True,ground_and_sun_geometry_unchanged=True,
              radial_brake_frame=970,old_F1019_1020_delta_m=norm(orig(1020)['cam'])-norm(orig(1019)['cam']),
              maximum_delta_distance_m=float(np.max(np.diff(distances))),minimum_delta_length_px=float(np.min(np.diff(lengths))),
              minimum_mesh_margin_px=min(min(r['mesh_x0'],r['mesh_y0'],W-r['mesh_x1'],Y-r['mesh_y1']) for f,r in rows.items() if 970<=f<=1107),
              c1_numeric=C1,frames_for_review={f:principal(f) for f in [775,839,840,970,1019,1020,1050,1098,1107,1108]},
              roof_remap_actual_source=src,roof_pose_name='ROOF(roof, 8)',join_camera_error=delta,join_screen_error=diffs,phrase_cut_F=1107.6925),
             flyby=dict(frames=137,original_shutter_geometry_until=710,exhaust_gate_x=-20.02,original_F0671_local_frame=look(671)['local'],unchanged=True,
             filament_duration=64,filament_axis='descending left to right; solar centre x=.451 to .373 of gate',
             original_last_frame=774,original_F0774_nose_solar_radius=original[2],original_F0774_nose_signed_moon_edge=original[3],
             original_note='Before cut, the old nose was still just inside the opaque limb at its last centre sample. Offset is measured from the last frame, not a fabricated prior occultation.',
             nose_on_filament=hits,advance_from_F0774_frames=774-hits[0],tail_on_filament=[f for f in range(711,775) if rows[f]['tail_on_filament']],
             whole_mesh_beyond_solar_disk=clear,final_min_angular_projection_R=rows[774]['whole_mesh_min_on_solar_axis_r']),
             audio=source_audio(),driver_sha256=sha(H/'flight04.py'))
    write(AUDIT/'summary.json',summary)
    print('CPU PASS', 'F1020 -> F1107',principal(1020),principal(1107),'deltas',diffs,'clear',clear,'min mesh margin',summary['pursuit']['minimum_mesh_margin_px'],flush=True)
if __name__=='__main__':run()
