"""Deterministic decorrelation of shutter, sensor, pupil and ray sequences."""
from functools import lru_cache
from pathlib import Path
import numpy as np,json
@lru_cache(maxsize=64)
def pattern(n):
 """Return dt, jx, jy, ox, oy per illumination seed.
 dt is a time fraction in [-.5,.5], jx/jy subpixel offsets, ox/oy unit-disc lens offsets.
 """
 if n<=1:return [(0.,0.,0.,0.,0.)]
 j=np.arange(n,dtype=np.float64)
 z=(j+.5)/n
 # Importance sample a flat-top shutter. The outer quarter on each edge follows a
 # raised cosine. Integrating its inverse CDF keeps the optical accumulation linear.
 u=np.linspace(-.5,.5,16385)
 weights=.5+.5*np.cos(np.pi*np.clip((np.abs(u)-.25)*4.,0.,1.))
 cdf=np.cumsum(np.r_[0.,.5*(weights[1:]+weights[:-1])]);cdf/=cdf[-1]
 shutter=np.interp(z,cdf,u)
 # Latinise the Hammersley projection so both pixel axes have exact zero mean.
 inv=np.zeros(n)
 for bit in range(int(np.ceil(np.log2(n)))):
  inv+=((j.astype(int)>>bit)&1)/(2.**(bit+1))
 sx=z-.5;sy=z[np.argsort(np.argsort(inv))]-.5
 # Symmetric sunflower pairs let the pupil centre cancel for each ring.
 a=np.arange((n+1)//2)
 r=np.sqrt((a+.5)/len(a));phi=a*2.399963229728653+.19
 xy=np.stack([r*np.cos(phi),r*np.sin(phi)],1)
 pupil=np.stack([xy,-xy],1).reshape(-1,2)[:n]
 if n%2:pupil[-1]=0.
 # Assign permutations independently; minimise cross covariance with the actual
 # golden-angle and radial progressions in the illumination shader, not the image itself.
 ray=np.column_stack([np.cos(j*2.399963),np.sin(j*2.399963),np.cos(j*.56984029*2.*np.pi),np.sin(j*.56984029*2.*np.pi)])
 rng=np.random.default_rng(3001+n)
 def assign(base,vals):
  def standardize(a):
   d=a-a.mean(axis=0)
   return d/np.maximum(np.linalg.norm(d,axis=0),1.e-12)
  base=standardize(base);Q=standardize(vals)
  candidates=np.argsort(rng.random((256,n)),axis=1)
  corr=np.abs(np.swapaxes(Q[candidates],1,2)@base)
  error=np.max(corr,axis=(1,2))+.29*np.mean(corr,axis=(1,2))
  return vals[candidates[error.argmin()]]
 sensor=assign(ray,np.stack([sx,sy],1))
 lens=assign(np.column_stack([ray,sensor]),pupil)
 time=assign(np.column_stack([ray,sensor,lens]),shutter[:,None])
 result=np.column_stack([time,sensor,lens])
 assert np.abs(result.mean(0)).max()<1.e-9
 return [tuple(map(float,x)) for x in result]
