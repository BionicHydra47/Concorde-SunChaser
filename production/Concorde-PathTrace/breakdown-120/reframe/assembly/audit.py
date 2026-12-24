"""CPU-only verification of native machine plates and assembly timing."""
from take import *
from travel import FRAMES
from optics import widths,regress
from PIL import ImageStat
IMAGES=ROOT/'final4k'
def check_versions():
    for tele,filename in ((False,'wide.json'),(True,'tele.json')):
        assert json.loads((IMAGES/filename).read_text())==setup(tele),filename
def verify_markers():
    data=json.loads((ROOT/'stations/all.json').read_text())
    assert [int(v) for v in data.keys()]==list(FRAMES)
    positions=json.loads((ROOT/'pin-check.json').read_text())
    for i,k in [(75,'B'),(90,'T'),(300,'closed')]:
        frame=data[str(i)]
        for key in ('barrel','glass1','photo','s1'):
            reference=positions[k][{'barrel':'barrel','glass1':'glass','photo':'photographic_system','s1':'s1'}[key]]
            assert np.max(np.abs(np.asarray(frame[key]['projected'])-reference))<.02,(i,key,reference,frame[key])
        if i<300:
            for key in ['s0','s1','s2','s3','barrel']:
                assert frame[key]['visible_px']>100,(i,key)
                assert frame[key]['visible_px']<=frame[key]['unobscured_px']
        if i==90:
            assert abs(frame['barrel']['projected'][0]-1920)<.1
            assert frame['barrel']['effective_px']>frame['barrel']['visible_px']
        if i==300:assert frame['glass1']['visible_px']>0
    assert data['75']==data['89']==data['238']
    assert data['90']==data['148']
    assert data['282']==data['296']
    assert data['0']==data['300']==data['312']
def captions():
    for name,indices in [('opening',[0,7,11,15,23,30,37,45,51,60,69,75,82,87,89]),
             ('telephoto',[90,92,96,101,107,113,119,126,135,142,148]),
             ('return',[238,244,249,253,259,263,268,274,282,296,297,298,299,300,312])]:
        # Three pictures per row, one strip for each camera.
        w=604;h=253
        result=Image.new('RGB',(3*(w+2),((len(indices)+2)//3)*(h+23)),'#070e18')
        draw=ImageDraw.Draw(result)
        for j,k in enumerate(indices):
            x=j%3*(w+2);y=j//3*(h+23)
            with Image.open(IMAGES/f'{k:04}.png') as im:
                result.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y))
            draw.text((x+6,y+h+4),f'F{k:03}    /    {spp(k)} spp',fill='#bedcf1')
        plate(ROOT/(name+'.jpg'),result)
def crop(name,marks,w=840,h=370):
    result=Image.new('RGB',(2*(w+2),((len(marks)+1)//2)*(h+22)),'#070e18')
    draw=ImageDraw.Draw(result)
    for i,(f,u,v) in enumerate(marks):
        with Image.open(IMAGES/f'{f:04}.png') as im:
            assert 0<=u<=3840-w and 0<=v<=1608-h
            tile=im.crop((u,v,u+w,v+h))
        x=i%2*(w+2);y=i//2*(h+22)
        result.paste(tile,(x,y))
        draw.text((x+7,y+h+3),f'F{f:03}    /    {u} {v}    /    native',fill='#bedcf1')
    p=ROOT/(name+'.png')
    with p.open('xb') as fp:result.save(fp,format='PNG',compress_level=3)
def check(folder=IMAGES):
    check_versions()
    verify_markers()
    regress()
    assert sorted(int(p.stem) for p in folder.glob('*.png'))==list(FRAMES)
    transitions=[0,90,238]
    held=[*range(283,297),*range(301,313)]
    tr={int(q['frame']):q for q in csv.DictReader((ROOT/'travel.csv').open())}
    assert list(tr)==list(FRAMES)
    prev=None;rows=[];sums=[];known=set()
    for k in FRAMES:
        p=folder/f'{k:04}.png'
        receipt=json.loads((folder/'receipts'/f'{k:04}.json').read_text())
        assert receipt['frame']==k and receipt['png']==sha(p)
        assert receipt['samples']==spp(k)
        assert receipt['camera']==tr[k]['gate']
        assert abs(receipt['travel']-float(tr[k]['q']))<1.e-7
        with Image.open(p) as im:
            assert im.size==(3840,1608) and im.mode=='RGB'
            digest=hashlib.sha256(im.tobytes()).hexdigest()
            assert digest==receipt['rgb']
            assert digest not in known or k in held
            known.add(digest)
            plane=np.asarray(im.convert('L'))
            metrics=widths(plane)['central_edges']
            assert metrics['count']>1500 and metrics['median_px']<2.5,(k,metrics)
            y=float(plane.mean())
            hot=float(np.mean(plane>253))
            assert 10.<y<180. and hot<.025,(k,y,hot)
            reduced=np.asarray(im.resize((800,335),Image.Resampling.BOX),dtype='i2')
        diff=0. if k in transitions else float(abs(reduced-prev).mean())
        if k in held:
            assert diff<.5,(k,diff)
            assert float(tr[k]['projection_step_B_max_px'])==0.
        prev=reduced
        rows.append(dict(k=k,Y=round(y,4),peak_fraction=round(hot,6),step=round(diff,5),median_px=metrics['median_px'],
                         edge_samples=metrics['count'],spp=spp(k),bytes=p.stat().st_size,seconds=receipt['seconds']))
        sums.append(f"{receipt['png']}  final4k/{p.name}\n")
    snap=[z for z in rows if 297<=z['k']<=300]
    assert max(snap,key=lambda v:v['step'])['k']==298,snap
    result=dict(frames=len(rows),unique_rgb=len(known),size=[3840,1608],fps=24,seconds=len(rows)/24,
        samples=sorted(set(v['spp'] for v in rows)),total_bytes=sum(v['bytes'] for v in rows),
        total_render_seconds=round(sum(v['seconds'] for v in rows),3),max_edge_median_px=max(r['median_px'] for r in rows),
        max_peak_fraction=max(r['peak_fraction'] for r in rows),
        max_hold_difference=max(r['step'] for r in rows if r['k'] in held),snap=snap,
        provenance_matched=True,projected_anchors_checked=True,full_scan=rows)
    print({k:v for k,v in result.items() if k not in ('full_scan','snap')})
    print('snap',[(v['k'],v['step']) for v in snap])
    write('QC.json',result)
    with (ROOT/'frames.sha256').open('x',encoding='utf8') as fp:fp.writelines(sums)
    captions()
    crop('stations-native',[(89,1098,623),(90,1290,400),(107,1690,382),(119,1460,414),(137,1470,396),(148,1660,430)])
    crop('lock-native',[(282,1860,525),(296,1860,525),(297,1860,525),(298,1860,525),(299,1860,525),(300,1860,525)])
if __name__=='__main__':check()
