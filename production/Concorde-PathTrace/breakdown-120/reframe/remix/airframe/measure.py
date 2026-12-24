"""Match the original CSV schema. Each group follows its own measured D10 distance curve."""
from release import *
def read(name):
    with name.open('r',encoding='utf-8-sig',newline='') as fp:return list(csv.DictReader(fp))
def arc(m):
    qs=np.linspace(0.,1.,601)
    boxes=np.asarray([list(itertools.product(*np.asarray(p['bounds']).T)) for p in m.r.parts])
    def world(t):return boxes@t[:,:3,:3].transpose(0,2,1)+t[:,None,:3,3]
    previous=world(m.t.full(0.))
    lengths=np.zeros((len(qs),len(NAMES)),'f8')
    for j,q in enumerate(qs[1:],1):
        pos=world(m.t.full(q))
        step=np.linalg.norm(pos-previous,axis=2).mean(1)
        lengths[j]=lengths[j-1]+[step[m.group==i].sum() for i in range(len(NAMES))]
        previous=pos
    return qs,lengths
def controls_csv():
    rig=cine.Animated10(PROD/'D10-rig')
    m=Retimed(rig)
    lengths=m.check(SELECT)
    qs,travel=arc(m)
    all_rows=read(OLD/'travel.csv')
    src={int(row['frame']):row for row in all_rows}
    rows=projected(m,SELECT)
    offsets={row['frame']:row for row in rows}
    subset=[]
    for f in FRAMES:
        old=src[f];item=old.copy()
        ctrl=controls(f,SELECT)
        stroke=smooth((ctrl[m.group,None]-m.t.lo)/m.t.span)
        distance=np.array([np.interp(x,qs,travel[:,j]) for j,x in enumerate(ctrl)])
        # An equivalent single q is available for existing displays: same total
        # distance left across the whole model on the original common curve.
        qeff=float(np.interp(distance.sum(),travel.sum(axis=1),qs)) if distance.sum()>0. else 0.
        item.update(q=round(qeff,8),projection_step_B_median_px=offsets[f]['median'],
                     projection_step_B_max_px=offsets[f]['peak'])
        for j,g in enumerate(NAMES):
            rel=float(distance[j]/travel[-1,j])
            item[g]=round(rel,7)
            item[g+'_join']=round(1.-rel,7)
            i=int(np.nonzero(m.group==j)[0][0])
            for ix,k in enumerate(('release','panel','detail')):
                item[g+'_'+k]=round(float(stroke[i,ix]),7)
        item['Olympus_rail']=round(float(smooth((ctrl[NAMES.index('Olympus')]-.17)/.59)),7)
        if f<=271 or f>=301:
            for k,v in old.items():
                if k in ('frame','gate','q'):continue
                assert abs(float(v)-float(item[k]))<1.e-5,(k,f,v,item[k])
            item=old.copy()
        subset.append(item)
    assert [int(z['frame']) for z in subset]==FRAMES
    assert all(list(row)==list(all_rows[0]) for row in subset)
    for g in NAMES:
        j=np.asarray([float(row[g+'_join'])for row in subset])
        assert j[0]==0 and j[-1]==1 and np.min(np.diff(j))>=0
        assert np.min(np.diff(j[282-238:297-238]))>0.,g
    slow=[row for row in rows if 283<=row['frame']<=296]
    assert min(r['median'] for r in slow)>2.
    assert min(r['Wing_p95'] for r in slow)>4.
    assert min(r['Gear_p95'] for r in slow)>12.
    snap=[r for r in rows if r['frame']>=296]
    assert max(snap,key=lambda r:r['peak'])['frame']==298
    assert max(snap,key=lambda r:r['median'])['frame']==298
    assert max(r['peak'] for r in rows if r['frame']>=301)==0
    mapped={int(z['frame']):z for z in subset}
    output=[mapped.get(int(row['frame']),row) for row in all_rows]
    assert [r['frame'] for r in output]==[r['frame'] for r in all_rows]
    csv_out('travel.csv',output)
    csv_out('return-travel.csv',subset)
    csv_out('step-pixels.csv',rows)
    rates=[]
    for j,g in enumerate(NAMES):
        rates.append(dict(group=g,brake_frames=round(lengths[j],4),
                    q296=float(controls(296,SELECT)[j]),slope296=-float(OPTIONS[SELECT][j,1]),
                    joining_at=round(296+float(OPTIONS[SELECT][j,3]),2),
                    p95_motion_F283=slow[0][g+'_p95'],p95_motion_F296=slow[-1][g+'_p95'],
                    p95_motion_F298=offsets[298][g+'_p95']))
    json_out('timing.json',dict(groups=rates,curve=SELECT,handoff=BREAK,entry_q=START,entry_derivative=-SPEED,
             handoff_acceleration=0.,peak_frame=298,camera=m.eye.data,
             totals=dict(assembly_rows=len(subset),matching_schema_rows=len(output))))
    print('travel',len(output),len(subset))
    print(rates)
if __name__=='__main__':controls_csv()
