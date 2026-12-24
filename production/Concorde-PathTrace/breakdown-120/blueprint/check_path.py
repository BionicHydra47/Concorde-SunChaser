from move import *
import json,itertools
rig=cine.Animated10(SRC/'D10-rig')
def extents(f):
 vp,eye,M,fo=camera(f)
 moved=transforms(rig,f)
 cx=np.einsum('nij,nkj->nki',moved[:,:3,:3],boxes)+moved[:,None,:3,3]
 proj=np.einsum('ij,nkj->nki',vp[:,:3],cx)+vp[:,3]
 xy=proj[:,:,:2]/proj[:,:,3:]
 x=xy[:,:,0];y=xy[:,:,1]
 return [round(float(v),4) for v in [x.min(),x.max(),y.min(),y.max()]]
boxes=np.asarray([list(itertools.product(*np.array(p['bounds']).T)) for p in rig.parts])
if __name__=='__main__':
 log=[extents(k) for k in range(119)]
 for k,entry in enumerate(log):
  if k%6==0 or max(abs(a) for a in entry)>1:print(k,entry)
 print('transition',[(k,np.round(wide(k)[0],3),np.round(wide(k)[1],2)) for k in range(108,120)])
 print('match error',np.max(abs(camera(118)[0]-match.camera(-1)[0])))
 print('tunnel X range',interior(119)[0],interior(177)[0])
 print('F55-F59 rig delta',[(f,np.max(abs(rig.calc(chassis(f))-rig.calc(114)))) for f in range(52,60)])
