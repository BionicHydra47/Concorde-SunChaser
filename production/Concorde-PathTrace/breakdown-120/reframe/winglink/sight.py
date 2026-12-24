"""Independent CPU nearest-triangle test for the centres of the proposed callouts."""
from anchors import *
from scout import exterior
import ctypes as ct
sys.path.insert(0,str(ASSET))
from bvh import make_tree
from closeup import angle
def cast(positions,anchors,tri):
 fn=ct.CDLL(str(WING/'labels/check.dll')).depth
 fn.argtypes=[ct.c_int]*2+[ct.c_void_p]*6;fn.restype=None
 tree,order=make_tree(tri.mean(1),tri,None,6)
 faces=np.ascontiguousarray(tri[order],'d')
 n=len(positions)*len(anchors)
 goals=np.ascontiguousarray(np.tile(anchors,(len(positions),1)),'d')
 eyes=np.ascontiguousarray(np.repeat(positions,len(anchors),axis=0),'d')
 delta=np.zeros(n,'f');t=np.zeros(n,np.int32)
 fn(n,len(tree),*[a.ctypes.data for a in [tree,faces,eyes,goals,delta,t]])
 assert t.min()>=0
 return delta.reshape((len(positions),len(anchors)))
def poses(start,end):
 return np.stack([matrix(j+angle(j)*u)[1] for j in range(start,end+1) for u in (-.5,0,.5)])
def main():
 ext=exterior()
 intact=np.ascontiguousarray(ext[:,:,:3])
 s=cast(poses(0,28),np.stack([*hood,*nozzles,skin]),intact)
 detail=np.load(WING/'detail.npy',mmap_mode='r')
 # Once the upper wing clears the ray to the rivet, the bare interior is the reference.
 # The unchanged outer contours after the sweep still participate in both obstructions and the ID pass.
 fixed=((ext[:,0,13]!=1)&(ext[:,0,13]!=2)&(ext[:,0,13]!=4)&(ext[:,0,13]!=6))
 r=cast(poses(21,58),np.stack([rivet]),np.concatenate([np.array(detail[:,:,:3]),intact[fixed]]))
 out={}
 for i,vec in enumerate([s[:,0],s[:,1],s[:,2],s[:,3],s[:57,4],r[:,0]]):
  key=['inner_exit','outer_exit','inner','outer','skin','rivet'][i]
  out[key]=dict(n=len(vec),min_mm=float(vec.min()*1e3),max_mm=float(vec.max()*1e3),
                bad_frames=np.unique(np.flatnonzero(abs(vec)>.0001)//3+(21 if key=='rivet' else 0)).tolist())
 print(out)
 assert all(not rec['bad_frames'] for rec in out.values())
 (HERE/'sight.json').write_text(json.dumps(out,indent=1),'utf8')
if __name__=='__main__':main()
