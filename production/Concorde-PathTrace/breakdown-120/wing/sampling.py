"""Independent temporal order and 2-D low-discrepancy pixel coverage."""
import numpy as np
import functools
@functools.lru_cache(30)
def taps(n):
 if n==1:return np.zeros((1,3))
 # X and Y are the latinized R2 sequence; use a fixed, deterministic permutation
 # of the complete time strata, selected for uniform pair projections and weak correlation.
 idx=np.arange(n);u=(idx+.5)/n;mid=u-.5
 a=(np.outer(idx+.5,[.754877666246693,.569840290998053]))%1
 acc=mid[a.argsort(0).argsort(0)]
 if n==2:return np.c_[acc,mid]
 rng=np.random.default_rng(n*14077)
 q=np.argsort(rng.random((1024,n)),axis=1)
 t=mid[q]
 stat=abs(t@acc).max(1)/(mid@mid)
 for e in [2,3,4]:
  stat+=.045*abs((t**e-np.mean(mid**e))@acc).max(1)/max(.01,(mid**(e+1)).sum())
 tiles=max(1,int(np.sqrt(n/2)))
 for axis in (0,1):
  v=((acc[None,:,axis]+.5)*tiles).astype(int)+((t+.5)*tiles).astype(int)*tiles
  u=np.arange(1024)[:,None]*(tiles**2)
  hist=np.bincount((v+u).flatten(),minlength=1024*tiles**2).reshape(1024,-1)
  stat+=.033*np.std(hist,axis=1)
 return np.c_[acc,t[np.argmin(stat)]]
if __name__=='__main__':
 for n in [4,6,12,16,24,32,48,64,80,96]:
  p=taps(n)
  assert abs(p.mean(0)).max()<1e-7
  assert (np.sort(p,axis=0)==np.sort(p[:,0],axis=0)[:,None]).all()
  print(n,np.corrcoef(p.T)[2,:2].round(4))
