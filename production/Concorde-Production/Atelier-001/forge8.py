"""ATELIER 001 | a staged relationship model, not an assembly manual.
Original measurements are metres: +x nose, +y port, +z zenith.
"""
import sys,os,math,json,hashlib,time,collections
from pathlib import Path
import numpy as np
from math import pi,sin,cos,sqrt
R=Path(__file__).resolve().parent
A=R.parent/'concorde/editor/locked/CloudA/airframe'
f=np.float32
V=lambda *x: np.array(x,'f')
O=V(0,0,0)
X,Y,Z=np.eye(3,dtype='f')
def norm(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-12)
def plane(k):
 v=list(D.values())[k]
 return M[v['first']:v['first']+v['n']]
def pts(g):return g[:,:18].reshape(-1,3,6)[:,:,:3]
def getmat(k,i):return np.all(plane(k)[:,18:]==np.array(list(list(D.values())[k]['materials'].values())[i],'f'),axis=1)
source=hashlib.sha256((A/'plane.bin').read_bytes()).hexdigest()
assert source=='e530463a3091c00fa0e81e38af58af66756cd9f90c8550e2143b7d1cc49c17d8'
D=json.loads((A/'plane.json').read_text(encoding='utf8'))
M=np.fromfile(A/'plane.bin','<f').reshape(-1,25)
# metal, roughness, emitted luminance, clear coat
AL=(.44,.49,.53,.82,.31,0,.10)
NI=(.51,.49,.435,.88,.26,0,.18)
TI=(.138,.166,.20,.76,.34,0,.07)
ST=(.050,.066,.086,.70,.4,0,.12)
SS=(.68,.705,.72,.93,.2,0,.16)
AU=(.55,.282,.073,.82,.34,0,.09)
CU=(.34,.144,.053,.77,.29,0,.15)
CORK=(.21,.167,.085,.36,.44,0,.05)
BK=(.011,.015,.018,.02,.64,0,.01)
BL=(.012,.068,.10,.27,.36,0,.23)
IV=(.69,.69,.635,.16,.34,0,.22)
RD=(.36,.035,.024,.23,.33,0,.21)
GL=(.009,.046,.066,.36,.123,0,.91)
AM=(.88,.238,.033,.35,.26,.72,.35)
CY=(.055,.46,.59,.23,.27,.48,.42)
def tris(positions,material,normals=None):
 p=np.asarray(positions,'f').reshape(-1,3,3)
 a=np.empty((len(p),25),'f');w=a[:,:18].reshape(-1,3,6);w[:,:,:3]=p
 if normals is None:
  n=norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]));w[:,:,3:]=n[:,None,:]
 else:w[:,:,3:]=np.asarray(normals,'f').reshape(-1,3,3)
 a[:,18:]=material
 return a
def tile(p,mat,n=None):
 order=[0,1,2,0,2,3];p=np.asarray(p,'f').reshape(-1,4,3)
 return tris(p[:,order],mat,None if n is None else np.asarray(n,'f').reshape(-1,4,3)[:,order])
def net(p,mat,n=None):
 def faces(p):return np.stack([p[:-1,:-1],p[1:,:-1],p[1:,1:],p[:-1,1:]],axis=2)
 return tile(faces(p),mat,None if n is None else faces(n))
def axisframe(axis):
 u=norm(np.asarray(axis,'f')); v=norm(np.cross(u,Y if abs(u[1])<.91 else Z));return u,v,np.cross(u,v)
def lathe(o,u,profile,mat,N=40,ang=(0,2*pi),scale=1):
 o=np.asarray(o,'f');u,v,w=axisframe(u);a=np.linspace(*ang,N+1,dtype='f')[:,None]
 r=v*np.cos(a)+w*np.sin(a)*scale
 sr=norm(v*np.cos(a)+w*np.sin(a)/scale)
 prof=np.asarray(profile,'f')
 pos=o+prof[:,None,0:1]*u+prof[:,None,1:2]*r
 p0,p1=pos[:-1],pos[1:]
 q=np.stack([p0[:,:-1],p0[:,1:],p1[:,1:],p1[:,:-1]],axis=2)
 delta=np.diff(prof,axis=0)
 ns=norm(delta[:,None,:1]*sr-delta[:,None,1:]*u)
 ns=np.stack([ns[:,:-1],ns[:,1:],ns[:,1:],ns[:,:-1]],axis=2)
 return tile(q,mat,ns)
def cyl(p,q,r,mat,N=16,r2=None,cap=True):
 p=np.asarray(p,'f');q=np.asarray(q,'f');l=np.linalg.norm(q-p);r2=r if r2==None else r2
 return lathe(p,q-p,[(0,0),(0,r),(l,r2),(l,0)] if cap else [(0,r),(l,r2)],mat,N)
def ring(p,axis,r,t,b,mat,N=48,ang=(0,2*pi)):
 return lathe(p,axis,[(-b/2,r-t),(-b/2,r),(b/2,r),(b/2,r-t),(-b/2,r-t)],mat,N,ang)
def box(o,d,mat,basis=None):
 p=np.asarray(o,'f');s=np.asarray(d,'f')*.5
 qq=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],'f')*s
 if basis is not None:qq=qq@np.asarray(basis,'f')
 return tile((p+qq)[[[0,3,2,1],[4,5,6,7],[0,1,5,4],[3,7,6,2],[0,4,7,3],[1,2,6,5]]],mat)
def bar(p,q,w,b,mat):
 p=np.asarray(p,'f');q=np.asarray(q,'f')
 return box(.5*(p+q),(np.linalg.norm(q-p),w,b),mat,axisframe(q-p))
def split(g,values):
 # Exact interpolated seams. Preserve all original triangle area and interpolate original normals.
 v=np.asarray(values,'f')
 if not len(g):return g,g
 left=np.max(v,1)<=0;right=(np.min(v,1)>=0)&~left
 out=[g[left],g[right]];cross=~(left|right)
 h=g[cross];s=v[cross]
 if not len(h):return tuple(out)
 old=h[:,:18].reshape(-1,3,6)
 for side in [0,1]:
  # Isolate the single vertex on one side; cyclic permutations preserve winding.
  mask=(s<=0) if not side else (s>0)
  i=np.where(mask.sum(1)==1)[0]
  if not len(i):continue
  j=np.argmax(mask[i],1); k=(j+1)%3; l=(j+2)%3
  a,b,c=old[i,j],old[i,k],old[i,l];va=s[i,j]
  def interp(b,vb):
   w=(va/(va-vb))[:,None];return (1-w)*a+w*b
  e=interp(b,s[i,k]);r=interp(c,s[i,l])
  def emit(dst,p,q,u):
   t=h[i].copy(); t[:,:18]=np.stack([p,q,u],1).reshape(-1,18)
   out[dst]=np.concatenate((out[dst],t))
  emit(side,a,e,r);emit(1-side,e,b,c);emit(1-side,c,r,e)
 return tuple(out)
def cuts(g,ax,coords):
 for x in coords:
  a,g=split(g,pts(g)[:,:,ax]-x)
  yield a
 yield g
def by(g,labels):
 for i in np.unique(labels):yield i,g[labels==i]
class Book:
 def __init__(self):self.data=[];self.meta=[];self.count=0
 def add(self,label,mesh,major=O,minor=O,fine=O,spin=O,pivot=None,stagger=0,source=False):
  if type(mesh) in (list,tuple):mesh=np.concatenate(mesh)
  if not len(mesh):return
  assert np.all(np.isfinite(mesh)),label
  bbox=np.array([pts(mesh).min((0,1)),pts(mesh).max((0,1))])
  if pivot is None:pivot=bbox.mean(0)
  self.meta.append(dict(i=len(self.meta),name=label,start=self.count,n=len(mesh),source=source,bounds=bbox.tolist(),wave=float(stagger),
   move=np.array([major,minor,fine],float).tolist(),spin=np.asarray(spin).tolist(),pivot=np.asarray(pivot).tolist()))
  self.data.append(mesh);self.count+=len(mesh)
 def save(self,folder):
  folder.mkdir(exist_ok=True,parents=True)
  joined=np.concatenate(self.data)
  # Relative area between every cell of the original and every separated fragment.
  def area(g):
   p=pts(g).astype('d');return np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1).sum()*.5
  area0=area(M);area1=sum(area(g) for g,m in zip(self.data,self.meta) if m['source'])
  print('ORIGINAL / SPLIT area',area0,area1,'fraction',area1/area0,flush=True)
  assert abs(area1/area0-1)<2e-5
  np.save(folder/'mesh.npy',joined)
  doc=dict(original=source,source_area_m2=area0,separated_area_m2=area1,n=len(joined),parts=self.meta)
  (folder/'rig.json').write_text(json.dumps(doc,ensure_ascii=False,indent=1),encoding='utf8')
  print('RIG',len(self.meta),len(joined),collections.Counter(m['name'].split('/')[0] for m in self.meta),flush=True)
F=Book()
# Profile of actual skin from mesh station crossings, not a round cylinder.
def bodyprofile():
 p=pts(plane(0)[getmat(0,0)]).reshape(-1,3)
 ix,n=np.unique(p[:,0],return_counts=True);ix=ix[n>=460]
 P=[p[p[:,0]==x] for x in ix];tab=np.array([[x,p[:,1].max(),p[:,2].min(),p[:,2].max()] for x,p in zip(ix,P)])
 return tab
tab=bodyprofile()
def profile(x):
 r,b,t=[np.interp(x,tab[:,0],c) for c in tab.T[1:]]
 return r,(t-b)*.5,(t+b)*.5
def former(x,mat=NI,w=.047,t=.066,gap=.067):
 r,h,z=profile(x);r-=gap;h-=gap
 # For the X axis the first radial basis is +Z.
 return lathe(V(x,0,z),X,[(-w/2,h-t),(-w/2,h),(w/2,h),(w/2,h-t),(-w/2,h-t)],mat,48,scale=r/h)
windows=[-10.91,-7.53,-5.41,-2.92]
segments=[(-28.2,-24.62,-7.35),(-24.62,-18.1,-4.7),(-18.1,-12.4,-2.6),(-12.4,-7.76,-1.4),(-7.76,1.12,0),(1.12,7.06,1.32),(7.06,11.98,2.6),(11.98,18.84,4.42),(18.84,21.73,6.36),(21.73,28.22,9.15)]
def lining(g,t=.034,shade=TI,edge=NI,keep=None,skin="body"):
 # Recessed lining and boxed cut faces. Livery triangles are not treated as load-carrying sheet.
 if not len(g):return []
 h=g[keep] if keep is not None else g
 if not len(h):return []
 p=h[:,:18].reshape(-1,3,6)
 q=p[:,:,:3];n=norm(p[:,:,3:])
 # Interior surfaces must contract into the local chamber, even when a decal contains inverted normals.
 backing=q.copy()
 if skin=='fin':
  backing[:,:,1]*=.79
 elif skin=='wing':
  backing[:,:,2]-=np.clip(n[:,:,2],-1,1)*t*.59
  # Disallow thin upper/lower tip strips reversing the normal.
  a=np.abs(q[:,:,1]); backing[:,:,1]-=np.sign(q[:,:,1])*np.clip((a-12.7)*.15,0,.02)
 elif skin=='body':
  rr,hh,zz=profile(q[:,:,0])
  backing[:,:,1]*=.968
  backing[:,:,2]=zz+(q[:,:,2]-zz)*.968
  backing[:,:,0]=q[:,:,0]-np.sign(q[:,:,0])*np.clip((abs(q[:,:,0])-24.5)*.006,0,.022)
 else:
  mid=np.sign(q[:,:,1])*4.927
  backing[:,:,1]=mid+.948*(q[:,:,1]-mid)
  backing[:,:,2]=-1.54+.951*(q[:,:,2]+1.54)
 # Boundary incidence in object space, shared vertices welded at a tenth of a millimetre.
 a=np.arange(3*len(q));b=(a//3)*3+(a+1)%3
 ints=np.round(q.reshape(-1,3)*10000).astype('i8')
 key=(ints[:,0]+320000)*2**39+(ints[:,1]+140000)*2**20+ints[:,2]+90000
 edges=np.stack((np.minimum(key[a],key[b]),np.maximum(key[a],key[b])),1)
 _,indices,counts=np.unique(edges,axis=0,return_index=True,return_counts=True)
 i=indices[counts==1];i0=a[i];i1=b[i]
 qflat=q.reshape(-1,3);bflat=backing.reshape(-1,3)
 cap=np.stack([qflat[i0],qflat[i1],bflat[i1],bflat[i0]],axis=1)
 return [tris(backing[:,::-1],shade,-n[:,::-1]),tile(cap,edge)]
def soffit(name,g,major=O,minor=O,fine=O,spin=O,stagger=0,skin='body',thick=.035):
 if not len(g):return
 pivot=(pts(g).min((0,1))+pts(g).max((0,1)))*.5
 F.add(name,g,major,minor,fine,spin,pivot,stagger,True)
 if skin=='body':keep=(g[:,18]>.783)&(g[:,18]<.788)
 elif skin=='wing':keep=(g[:,18]>.712)&(g[:,18]<.716)
 elif skin=='fin':keep=(g[:,18]>.783)&(g[:,18]<.788)
 else:keep=(g[:,18]>.69)|(np.linalg.norm(np.cross(pts(g)[:,1]-pts(g)[:,0],pts(g)[:,2]-pts(g)[:,0]),axis=1)>.10)
 h=lining(g,thick,TI if skin=='body' else ST,NI,keep,skin)
 if h:F.add(name+'-return',h,major,minor,fine,spin,pivot,stagger,False)

def hull():
 outer=np.concatenate([plane(k) for k in [0,2,3]])
 # Cut the two matching decorated side belts independently along seams BETWEEN words.
 aft,main,forward=cuts(outer,0,[-12.4,11.98])
 belly,q=split(main,pts(main)[:,:,2]+.88)
 belt,crown=split(q,pts(q)[:,:,2]-.985)
 outer=np.concatenate([aft,belly,crown,forward])
 for side,pieces in enumerate(split(belt,pts(belt)[:,:,1])):
  s=2*side-1
  for k,part in enumerate(cuts(pieces,0,[-7.72,1.10,7.03] if side==0 else [-5.65,1.10,4.92])):
   key='starboard' if s==-1 else 'port'
   move=s*(Y*3.16+Z*.38)
   soffit('Body/%02d/'%(k+3)+key,part,X*[-1.4,0,1.32,2.6][k],move,move*.18,spin=X*s*12,stagger=.21*k)
 for i,(g,(lo,hi,dx)) in enumerate(zip(cuts(outer,0,[q[1] for q in segments[:-1]]),segments)):
  base=X*dx;pre='Body/%02d/'%i; wave=(i%4)*.12
  if i==9:
   cone,pitot=split(g,pts(g)[:,:,0]-27.54)
   soffit(pre+'nose',cone,base,X*1.4,X*.6)
   F.add(pre+'pitot',pitot,base,X*1.4,X*2.7,source=True)
  elif i==0:soffit(pre+'tailcone',g,base,-X*1.15,-X*.3)
  else:
   zmid=profile((lo+hi)*.5)[2];low,g=split(g,pts(g)[:,:,2]+(.88 if i>1 else .46))
   sides,top=split(g,pts(g)[:,:,2]-(.985 if i!=8 else .25))
   st,pt=split(sides,pts(sides)[:,:,1])
   for n,h,move,ang in [('crown',top,Z*(3.4+.3*(i%2)),0),('keel',low,-Z*2.48,0),('starboard',st,-Y*3.16-Z*.46,-13),('port',pt,Y*3.2+Z*.22,12)]:
    soffit(pre+n,h,base,move,move*.18,spin=X*ang,stagger=wave)
  if i in (0,9):
   x=hi-.07 if i==0 else lo+.07
   F.add(pre+'coupling',former(x,AU,.14,.082),base,-np.sign(dx)*X*.62)
   continue
  x0=lo+.115;x1=hi-.115
  n=int(np.ceil((x1-x0)/.65))+1
  for j,x in enumerate(np.linspace(x0,x1,n)):
   ex=j in [0,n-1]
   rim=former(x,NI if ex else AL,.078 if ex else .041,.094 if ex else .053)
   r,h,z=profile(x); mesh=[rim]
   if ex:mesh.append(former(x,AU,.057,.025,.15))
   if i>1:
    floor=z-h*.37
    mesh.append(box((x,0,floor),(.075,1.68*r,.082),NI))
    for s in (-1,1):
     y=s*r*.64;mesh.append(cyl((x,y,floor),(x,y*.68,z-h*.81),.025,NI,8))
   F.add(pre+'frame%02d'%j,mesh,base,O,X*(j/(n-1)-.5)*.54,stagger=.11*j)
  for k in range(12):
   a=(k+.5)*pi/6
   def q(x):
    r,h,z=profile(x);return V(x,sin(a)*(r-.14),z+cos(a)*(h-.14))
   Xs=np.linspace(x0,x1,5)
   F.add(pre+'stringer%d'%k,[cyl(q(a0),q(a1),.02 if k%3 else .032,AU if k%3==0 else TI,8) for a0,a1 in zip(Xs[:-1],Xs[1:])],base,O,V(0,sin(a),cos(a))*.38)
  if i>1:
   x=(lo+hi)/2;r,h,z=profile(x);floor=z-h*.37+.059
   mesh=[box((x,0,floor),(hi-lo-.3,1.625*r,.052),ST)]
   for u in (-.69,-.29,.29,.69):
    mesh.append(box((x,u*r,floor+.032),(hi-lo-.25,.041,.018),NI))
   F.add(pre+'deck',mesh,base,-Z*.65)
   for s in (-1,1):
    for j in range(3):
     a=V(x-(hi-lo)*.43,s*(.50+j*.08)*r,floor-(.16+j*.047))
     F.add(pre+'conduit%d.%d'%(s,j),cyl(a,a+X*(hi-lo)*.86,.044,[CU,NI,BL][j],10),base,-Z*.89,V(0,s*j*.07,-j*.087))
   if i<8:
    for j,xq in enumerate(np.arange(lo+.85,hi-.52,1.43)):
     # Prototype electronics racks, not production-airline seats.
     s=(-1)**(j+i)
     if any(abs(xq-xw)<.79 for xw in windows):continue
     o=V(xq,s*.58,floor+.415)
     mesh=[box(o,(.8,.525,.78),TI)]
     for a in [-1,1]:
      for b in [-1,1]:mesh.append(box(o+V(a*.39,b*.267,0),(.034,.031,.83),AL))
     for jj in range(4):
      v=o+V(0,-s*.273,(jj-1.5)*.18)
      mesh.append(box(v,(.734,.025,.147),[NI,AL,AU,BL][jj]))
      for l in range(4):mesh.append(box(v+V((l-1.5)*.135,-s*.022,0),(.069,.021,.042),AM if l==0 and jj==1 else BK))
     F.add(pre+'rack%d'%j,mesh,base,Y*s*.35,Z*(.38+j*.09))
   else:
    for s in [-1,1]:
     o=V(19.33,s*.475,-.35)
     mesh=[box(o,(.62,.53,.19),ST),box(o+V(-.253,0,.371),(.143,.55,.80),BK),box(o+V(-.21,0,.81),(.19,.42,.22),ST)]
     for q in [-1,1]:mesh.append(bar(o+V(-.188,q*.257,.5),o+V(-.028,q*.207,.12),.047,.021,CORK))
     F.add(pre+'seat%d'%s,mesh,base,Y*s*.37,Z*.75)
    panel=[box((20.355,0,.038),(.32,1.753,.37),TI)]
    for x in range(2):
     for y in range(12):
      o=V(20.195,(y-5.5)*.137,x*.144-.042)
      panel.extend([cyl(o,o-X*.048,.057,NI,12),cyl(o-X*.048,o-X*.051,.047,BK,12)])
    F.add(pre+'flightdeck',panel,base,X*.78,Z*1.04)

