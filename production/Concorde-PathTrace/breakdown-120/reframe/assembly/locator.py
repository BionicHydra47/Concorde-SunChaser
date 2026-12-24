"""Native camera depth masks. Coordinates are measured from top left of the 3840 x 1608 picture."""
from board import *
def screen(vp,tri):
    c=tri@vp[:,:3].T+vp[:,3]
    return c[...,:2]/c[...,3:]*[1920,-804]+[1920,804]
def anchor(xs,ys):
    # Pixel inside the visible part with the largest clear surrounding square.
    xmin=int(xs.min());ymin=int(ys.min())
    st=np.zeros((ys.max()-ymin+3,xs.max()-xmin+3),bool)
    st[ys-ymin+1,xs-xmin+1]=True
    radius=0
    for r in range(1,30):
        q=st[1:-1,1:-1].copy()
        for a in range(3):
            for b in range(3):
                if a!=1 or b!=1:q&=st[a:a+q.shape[0],b:b+q.shape[1]]
        if not q.any():break
        st[1:-1,1:-1]=q;radius=r
    yy,xx=np.nonzero(st)
    xx=xx+xmin-1;yy=yy+ymin-1
    i=np.argmin((xx-xs.mean())**2+(yy-ys.mean())**2)
    return [int(xx[i]),int(yy[i]),radius]
class Locator:
    def __init__(self,stage):
        self.stage=stage
        self.rig=stage.scene
        assert stage.size==(3840,1608)
        self.indices=stage.sets.copy()
        self.indices['photo']=[350,351,352,353]
        self.indices['instruments']=[i for j in range(4) for i in self.indices['s'+str(j)]]
        self.groups={}
        for i in np.nonzero(self.rig.cls=='Science')[0]:
            part=self.rig.parts[i]
            self.groups[i]=np.asarray(self.rig.vertex[part['start']:part['start']+part['n'],:,:3].reshape(-1,3),dtype='f4')
    def measure(self,lens,t,plot=None,buffer=None):
        stage=self.stage
        stage.move(t)
        hit=stage.render_ids(lens) if buffer is None else buffer
        assert hit.shape==(1608,3840)
        vp=lens.project()[0]
        xy={}
        for i,vertices in self.groups.items():
            tr=t[i]
            p=screen(vp,vertices@tr[:3,:3].T+tr[:3,3])
            xy[i]=np.asarray([p.min(0),p.max(0)])
        mask=(hit>=335)&(hit<=373)
        ys,xs=np.nonzero(mask);vis=hit[ys,xs]
        out={}
        for group,parts in self.indices.items():
            ext=np.vstack([xy[i] for i in parts])
            box=np.r_[ext.min(0),ext.max(0)].round(2).tolist()
            ctr=.5*(ext.min(0)+ext.max(0))
            ok=np.isin(vis,parts)
            xx,yy=xs[ok],ys[ok]
            item=dict(projected=ctr.round(2).tolist(),projected_bounds=box,visible_px=int(len(xx)),aim=None,visible_bounds=None)
            if len(xx):
                marker=anchor(xx,yy)
                assert hit[marker[1],marker[0]] in parts
                item['aim']=marker
                item['visible_bounds']=[int(xx.min()),int(yy.min()),int(xx.max())+1,int(yy.max())+1]
            out[group]=item
        if plot:
            rgb=np.empty((1608,3840,3),'u1')
            rgb[:]=[7,14,23]
            rgb[hit>=0]=[53,69,87]
            shades=[[48,188,219],[255,143,52],[227,206,148],[128,184,128]]
            for j in range(4):
                for part in ('s','w'):
                    valid=np.isin(vis,self.indices[f'{part}{j}'])
                    rgb[ys[valid],xs[valid]]=shades[j]
            valid=np.isin(vis,[345,350])
            rgb[ys[valid],xs[valid]]=[255,255,255]
            Image.fromarray(rgb).save(plot,compress_level=2)
        return out
if __name__=='__main__':
    stage=Gate(3840)
    scan=Locator(stage)
    output=ROOT/'size-proof'
    output.mkdir(exist_ok=False)
    for key in 'BWT':
        summary=scan.measure(stage.cameras[key],stage.mover.open,output/(key+'.png'))
        write(output/(key+'.json'),summary)
        print(key,[(name,v['visible_px'],v['aim'],v['visible_bounds']) for name,v in summary.items() if name in ('s0','s1','s2','s3','w1','barrel','glass1','instruments')],flush=True)
    native=Image.open(output/'B.png')
    native.crop((1050,255,1710,915)).save(output/'B-detail.png')
