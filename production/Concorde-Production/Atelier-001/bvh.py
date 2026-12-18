"""ATELIER 001 | object-space reusable BVHs and per-frame top-level refit.
No OS or driver changes. Buffers transient; single bounce traced on 5080.
"""
from pathlib import Path
import numpy as np,math,time,sys,os
def make_tree(points,faces,ids,maxleaf,slot=0,record=0):
 # Preorder rope encoding. left child follows its parent; right child follows left subtree.
 # sentinel node indices are absolute across all geometry subtrees.
 n=len(points)
 D=max(0,math.ceil(math.log2(n/maxleaf)))
 count=1<<D
 leaf=(n+count-1)//count
 padded=leaf*count
 order=np.arange(padded,dtype=np.int32);order[n:]=np.arange(padded-n)
 for level in range(D):
  rows=1<<level
  groups=order.reshape(rows,-1)
  centers=points[groups]
  axis=np.ptp(centers,axis=1).argmax(1)
  span=centers[np.arange(rows)[:,None],np.arange(groups.shape[1])[None,:],axis[:,None]]
  groups[:]=np.take_along_axis(groups,np.argpartition(span,groups.shape[1]//2,axis=1),axis=1)
 nodes=np.zeros((2*count-1,2,4),'f')
 node=np.arange(count,dtype='i4')
 # preorder of leaf by a path of right/left bits of decreasing subtree sizes
 loc=np.zeros(count,dtype='i4')
 for j in range(D):
  loc+=np.where((node>>(D-j-1))&1,1<<(D-j),1)
 p=faces[order].reshape(count,-1,3)
 nodes[loc,0,:3]=p.min(1)-.00012;nodes[loc,1,:3]=p.max(1)+.00012
 # .w: positive escape for internal, negative start+1 for leaf. .w end is count or object index.
 nodes[loc,0,3]=-(1.+record+node*leaf)
 nodes[loc,1,3]=leaf if ids is None else ids[order]
 for j in range(D-1,-1,-1):
  right=loc[1::2];left=loc[::2];loc=left-1
  nodes[loc,0,:3]=np.minimum(nodes[left,0,:3],nodes[right,0,:3])
  nodes[loc,1,:3]=np.maximum(nodes[left,1,:3],nodes[right,1,:3])
  nodes[loc,0,3]=loc+(1<<(D-j+1))-1+slot
 return nodes,order
def forest(rig,directory):
 directory.mkdir(exist_ok=True,parents=True);start=time.monotonic()
 geoms=[];nodes=[];bounds=[];beg=slot=0
 for part in rig.parts:
  s=part['start'];v=rig.mesh[s:s+part['n']];p=v[:,:18].reshape(-1,3,6)[:,:,:3]
  tree,order=make_tree(p.mean(1),p,None,7,slot,beg)
  lo=tree[0,0,:3];hi=tree[0,1,:3]
  bounds.append([*(lo+hi)*.5,slot,*(hi-lo)*.5,slot+len(tree)])
  nodes.append(tree);slot+=len(tree)
  h=np.zeros((len(order),4,4),'f')
  h[:,:3,:3]=p[order]
  h[:,1,:3]-=h[:,0,:3];h[:,2,:3]-=h[:,0,:3]
  h[:,3,:]=v[order,18:22]
  h[:,0,3]=v[order,22];h[:,1,3]=v[order,23];h[:,2,3]=v[order,24]
  geoms.append(h);beg+=len(h)
 geom=np.concatenate(geoms);tree=np.concatenate(nodes);bounds=np.array(bounds,'f')
 print('BVH',len(geom),'padded primitives',len(tree),'nodes',len(bounds),'instances',time.monotonic()-start,flush=True)
 for name,data in [('points',geom),('trees',tree),('bounds',bounds)]:
  np.save(directory/(name+'.npy'),data)
def perframe(bounds,m):
 ctr=(m[:,:3,:3]@bounds[:,:3,None])[:,:,0]+m[:,:3,3]
 rad=(np.abs(m[:,:3,:3])@bounds[:,4:7,None])[:,:,0]
 boxes=np.stack([ctr-rad,ctr+rad],axis=1)
 tl,order=make_tree(ctr,boxes,np.arange(len(ctr)),1)
 return tl
if __name__=='__main__':
 from motion6 import Animated6,R
 folder=R/sys.argv[1];dest=R/sys.argv[2]
 rig=Animated6(folder)
 forest(rig,dest)
 tl=perframe(np.load(dest/'bounds.npy'),rig.calc(112))
 print('top level',tl[0],len(tl),flush=True)

