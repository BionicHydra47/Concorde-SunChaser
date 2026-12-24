"""Native 4K D10 part identification and unobscured reference coverage.
All updates use the same camera, depth and rig matrices as the colour images.
"""
from locator import *
from tele import Tele
from travel import FRAMES
def isolated(scene,lens,rec,parts):
    b=rec['projected_bounds']
    x0,y0=max(0,math.floor(b[0])-1),max(0,math.floor(b[1])-1)
    x1,y1=min(3840,math.ceil(b[2])+1),min(1608,math.ceil(b[3])+1)
    if x0>=x1 or y0>=y1:return 0
    roi=(x0,1608-y1,x1-x0,y1-y0)
    scene.insbuf.use();scene.insbuf.clear(0,0,0,0,depth=1)
    scene.c.enable_only(gl.DEPTH_TEST)
    cine.matrix(scene.visible,'VP',lens.project()[0])
    start=parts[0];last=start
    def group(u,v):
        a=scene.scene.parts[u];b=scene.scene.parts[v]
        scene.fullids.render(first=a['start']*3,vertices=3*(b['start']+b['n']-a['start']))
    for i in parts[1:]:
        if i!=last+1:
            group(start,last);start=i
        last=i
    group(start,last)
    buf=scene.insbuf.read(viewport=roi,components=1,dtype='f2',alignment=1)
    return int(np.count_nonzero(np.frombuffer(buf,dtype='f2')))
def through(scene,lens):
    vp=lens.project()[0]
    scene.prepass(119.,0,144,vp)
    scene.gbuf.use();scene.gbuf.clear(0,0,0,0,depth=1)
    scene.c.enable_only(gl.DEPTH_TEST)
    cine.matrix(scene.geom,'VP',vp)
    scene.vao.render()
    return np.frombuffer(scene.g[0].read(),dtype='f4').reshape(1608,3840,4)[::-1,:,3].astype('i2')-1
def survey(frame,scan,save=False):
    stage=scan.stage;key='T' if 90<=frame<=148 else 'B'
    lens=stage.cameras[key];mat=stage.mover.full(command(frame))
    out=scan.measure(lens,mat,folder/f'{key}-{frame}-solid.png' if save else None)
    if key=='T':
        transmitted=scan.measure(lens,mat,folder/f'{key}-{frame}-exposed.png' if save else None,through(stage,lens))
        exposure=round(144*(1.-stage.opacity))/144
    else:transmitted=out;exposure=0.
    for name,r in out.items():
        n=isolated(stage,lens,r,scan.indices[name])
        assert r['visible_px']<=n,(frame,name,r,n)
        q=transmitted[name]
        r['unobscured_px']=n
        r['visibility']=round(r['visible_px']/n,6) if n else None
        r['exposed_px']=q['visible_px']
        r['effective_px']=round((1.-exposure)*r['visible_px']+exposure*q['visible_px'],3)
        r['exposed_aim']=q['aim']
    return out
def pack(rows):
    fields=[];wide=[]
    for f in FRAMES:
        key='T' if 90<=f<=148 else 'B'
        row=dict(frame=f,camera=key)
        for name,info in rows[str(f)].items():
            p=info['aim'] or [None,None,None]
            X,Y=info['projected']
            item=dict(frame=f,camera=key,part=name,visible_px=info['visible_px'],
                anchor_x=p[0],anchor_y=p[1],safe_radius=p[2],project_x=X,project_y=Y,
                unoccluded_px=info['unobscured_px'],vis=info['visibility'],
                exposed_px=info['exposed_px'],effective_px=info['effective_px'])
            fields.append(item)
            if name in ('s0','s1','s2','s3','photo','barrel','w1','glass1','camera'):
                row[name+'_x']=p[0];row[name+'_y']=p[1];row[name+'_cx']=X;row[name+'_cy']=Y
        wide.append(row)
    for filename,items in [('anchors.csv',fields),('tracks.csv',wide)]:
        with (folder/filename).open('x',encoding='utf-8',newline='') as fp:
            w=csv.DictWriter(fp,fieldnames=items[0].keys());w.writeheader();w.writerows(items)
if __name__=='__main__':
    folder=ROOT/'stations'
    folder.mkdir(exist_ok=False)
    scene=Tele(3840)
    scan=Locator(scene)
    cache={}
    def get(f,save=False):
        key=('T' if 90<=f<=148 else 'B',command(f))
        if key not in cache:cache[key]=survey(f,scan,save)
        return cache[key]
    for k in [75,90,300]:
        sample=get(k,True)
        d={p:sample[p] for p in ('s0','s1','s2','s3','photo','barrel','w1','glass1')}
        print(k,[(p,q['aim'],q['projected']) for p,q in d.items()],flush=True)
        write(folder/f'F{k}.json',d)
    rows={str(f):get(f) for f in FRAMES}
    write(folder/'all.json',rows)
    pack(rows)
    print('poses',len(cache),'frames',len(rows))
