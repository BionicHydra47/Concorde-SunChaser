"""CPU-only native source vs. remix QA. No images are altered by these checks."""
from release import *
from optics import widths,regress
def read(name):
    with name.open('r',encoding='utf-8-sig',newline='') as fp:return list(csv.DictReader(fp))
def sample(im):
    return np.asarray(im.resize((800,335),Image.Resampling.BOX),dtype='i2')
def assess():
    src=sources()
    assert json.loads((BASE/'versions.json').read_text())==src
    assert sorted(int(x.stem) for x in DEST.glob('*.png'))==FRAMES
    old=read(OLD/'travel.csv')
    new=read(BASE/'travel.csv')
    short=read(BASE/'return-travel.csv')
    assert len(new)==len(old) and [x['frame'] for x in new]==[x['frame'] for x in old]
    assert [list(x.keys()) for x in new]==[list(x.keys()) for x in old]
    assert short==[x for x in new if int(x['frame'])>=238]
    assert [x for x in new if int(x['frame'])<238]==[x for x in old if int(x['frame'])<238]
    assert all(row==prev for row,prev in zip(new,old) if int(row['frame']) not in CHANGED)
    regress()
    rows=[];ht=[];unique=set();last=None;prior=None
    for f in FRAMES:
        assert verify(f)
        p=DEST/f'{f:04}.png';q=OLD/'final4k'/p.name
        record=json.loads((PARTS/f'{f:04}.json').read_text())
        ref=json.loads((OLD/'final4k/receipts'/f'{f:04}.json').read_text())
        assert sha(q)==ref['png'],q
        with Image.open(p) as im:
            assert im.mode=='RGB' and im.size==(3840,1608),f
            pixel=hashlib.sha256(im.tobytes()).hexdigest()
            assert record['rgb']==pixel
            unique.add(pixel)
            y=np.asarray(im.convert('L'))
            thumb=sample(im)
            edges=widths(y)['central_edges']
            assert edges['count']>1500 and edges['median_px']<2.5,(f,edges)
            assert 10<y.mean()<180 and (y>253).mean()<.025
        if f in CHANGED:
            assert ref['png']!=record['png'] and ref['samples']<record['samples']
            with Image.open(q) as im:
                prev=sample(im)
                original_edges=widths(np.asarray(im.convert('L')))['central_edges']
        else:
            assert ref['png']==record['png'] and ref['rgb']==pixel
            prev=thumb;original_edges=edges
        if last is None:last=thumb;prior=prev
        change=abs(thumb-last)
        before=abs(prev-prior)
        last=thumb;prior=prev
        row=dict(frame=f,action=record['action'],samples=record['samples'],seconds=record['seconds'],bytes=p.stat().st_size,
                 delta=round(float(change.mean()),5),prior_delta=round(float(before.mean()),5),
                 moving_px=int((change.max(2)>8).sum()),prior_moving_px=int((before.max(2)>8).sum()),
                 width_median=edges['median_px'],prior_width_median=original_edges['median_px'],n=edges['count'],
                 width_p90=edges['p90_px'],mean_y=round(float(y.mean()),3),png=record['png'])
        ht.append(f"{record['png']}  final4k/{p.name}\n")
        rows.append(row)
    slow=[r for r in rows if 283<=r['frame']<=296]
    snap=[r for r in rows if 297<=r['frame']<=300]
    hold=[r for r in rows if r['frame']>=301]
    retimed=[r for r in rows if r['frame'] in CHANGED]
    assert len(unique)==len(FRAMES)
    assert min(r['delta'] for r in slow)>.5
    assert min(r['delta'] for r in slow)>5.*max(r['prior_delta'] for r in slow)
    assert min(r['moving_px'] for r in slow)>2500
    assert all(a['delta']>b['delta'] for a,b in zip(slow,slow[1:]))
    assert max(snap,key=lambda r:r['delta'])['frame']==298
    assert max(r['delta'] for r in hold)<.5
    assert max(r['moving_px'] for r in hold)<25
    assert max(r['width_median'] for r in retimed)<=1.75
    result=dict(frames=len(rows),unique=len(unique),range=[238,312],width=3840,height=1608,fps=24,
        rebuilt=[271,300],copies=[[238,270],[301,312]],exact_copy_count=len(FRAMES)-len(CHANGED),
        take_seconds=round(sum(q['seconds'] for q in retimed),3),fixed_camera=True,
        max_median_edge_width_px=max(r['width_median'] for r in retimed),
        full_cut_slow=[r['delta'] for r in slow],prior_slow=[r['prior_delta'] for r in slow],
        smallest_motion_area=min(r['moving_px'] for r in slow),largest_prior_area=max(r['prior_moving_px'] for r in slow),
        snap=[r['delta'] for r in snap],peak_frame=max(snap,key=lambda r:r['delta'])['frame'],
        max_settle_delta=max(r['delta'] for r in hold),bytes=sum(r['bytes'] for r in rows))
    csv_out('measurements.csv',rows);json_out('QC.json',result)
    with (BASE/'frames.sha256').open('x',encoding='utf8') as fp:fp.writelines(ht)
    print(result)
if __name__=='__main__':assess()
