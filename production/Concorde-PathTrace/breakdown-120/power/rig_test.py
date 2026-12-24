"""CPU-only acceptance tests. Separated-view artwork, not an engineering tolerance simulation."""
from power import *
from visibility import groups
def validate():
    rig=Machine()
    ids=groups(rig)
    assert len(rig.parts)==85 and len(set(p['src_id'] for p in rig.parts))==81
    assert len(ids['lp_rotors'])==len(ids['hp_rotors'])==7
    assert len(ids['low'])==len(ids['high'])==10
    assert len(ids['combustors'])==10
    assert len(ids['casing'])==32
    label=rig.names.index
    axes=[(label('compressor_shaft'),label('compressor_shaft_aft')),(label('hp_tube'),label('hp_tube_aft'))]
    points=lambda i:rig.chunks[i][:,:18].reshape(-1,6)[:,:3]
    joints=[(float(points(pair[0])[:,0].min()),float(points(pair[1])[:,0].max())) for pair in axes]
    roll_matrices=[]; max_gap=-100;min_occlusion=np.inf
    for k in range(238):
        for frac in (-.225,0.,.225):
            m=rig.calc(k+frac)
            M=m[:,:3,:3]
            assert np.max(np.abs(np.linalg.det(M)-1.))<4e-6
            assert np.array_equal(M[rig.labels==0],np.broadcast_to(np.eye(3),M[rig.labels==0].shape))
            for group_id in [1,2]:
                selected=np.flatnonzero(rig.labels==group_id)
                assert np.max(np.ptp(M[selected],axis=0))<1e-6
                assert np.max(np.abs(m[selected,1:3,3]))<1e-6
                assert np.max(abs(M[selected,:,0]-np.array([1,0,0])))<1e-6
            for (a,b),(front,aft) in zip(axes,joints):
                gap=front+m[a,0,3]-aft-m[b,0,3]
                max_gap=max(max_gap,float(gap))
                assert gap<=1.e-5
            if frac==0:
                roll_matrices.append(np.stack([M[a] for a,b in axes]))
    mat=np.stack(roll_matrices)
    delta=mat[1:]@mat[:-1].transpose(0,1,3,2)
    speed=np.rad2deg(np.arctan2(delta[:,:,2,1],delta[:,:,1,1]))
    assert np.max(np.abs(speed-[1.62,2.68]))<0.0001
    # Equivalent angular speed below half a blade spacing in each set.
    assert float(speed[:,0].max())*38<180
    assert float(speed[:,1].max())*46<180
    projections=json.loads((HERE/'projection.json').read_text())
    assert [p['f'] for p in projections]==list(range(238))
    assert max(q['inlet'] for q in projections)<.4
    assert min(q['nearest'] for q in projections)>1.0
    assert min(q['coverage'] for q in projections)>.18
    assert max(q['lp_rotors'] for q in projections[:59])>.26
    assert max(q['casing'] for q in projections[59:119])>.275
    assert min(q['lp_axis'] for q in projections[119:178])>.008
    assert min(q['hp_axis'] for q in projections[119:178])>.006
    assert min(q['lp_rotors'] for q in projections[119:178])>.12
    assert min(q['hp_rotors'] for q in projections[119:178])>.11
    assert projections[-1]['outlet']>.6
    return {'drive_degrees_per_frame':speed.mean(axis=0).tolist(),'largest_shaft_open_gap_m':max_gap,
       'triangles_after_cuts':len(rig.mesh),'source_slot_count':81,'display_slot_count':len(rig.parts),
       'nearest_visible_depth_m':min(q['nearest'] for q in projections),
       'max_intake_fraction':max(q['inlet'] for q in projections),
       'double_shaft_frames':sum(1 for q in projections[119:178] if q['lp_axis']>0 and q['hp_axis']>0),
       'outlet_coverage_last':projections[-1]['outlet']}
if __name__=='__main__':
    data=validate()
    print(json.dumps(data,indent=2))
    (HERE/'rig_qa.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
