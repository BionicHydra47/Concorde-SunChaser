"""Mechanical study. New topology is bonded to transformed original D11 starboard member coordinates."""
from pathlib import Path
import sys,hashlib,json,time,math
import numpy as np
ROOT=Path(__file__).resolve().parent
ASSET=ROOT.parents[2]/'Concorde-Production/Atelier-001'
R=ASSET/'D11-rig'
sys.dont_write_bytecode=True
X,Y,Z=np.eye(3)
O=np.zeros(3)
def V(*a):return np.array(a,float)
def unit(x):return x/np.maximum(1e-12,np.linalg.norm(x,axis=-1,keepdims=True))
def pathsha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
# Alloy, spar web, steel, bearing, dark seal, mounting, copper, orange, blue, gold, nickel, skin
AL,WEB,STEEL,PIN,SEAL,FIX,CU,RD,BLUE,GOLD,NI,SKIN,PLATE,INK,HOSE=range(15)
BANDS=np.array([[.53,.59,.63,.30],[.097,.136,.182,.43],[.265,.300,.32,.32],[.64,.67,.68,.225],[.012,.017,.021,.6],[.061,.085,.111,.34],[.563,.219,.054,.305],[.59,.099,.008,.31],[.012,.156,.191,.44],[.66,.39,.111,.318],[.414,.392,.329,.327],[.053,.061,.076,.49],[.23,.27,.29,.39],[.86,.79,.67,.4],[.03,.033,.037,.55]],'f')
class Mesh:
 def __init__(self):
  self.arrays=[];self.stats={};self.materials={};self.hard=0;self.chamfered=0;self.input=[];self.holes=[];self.rolled=0
 def emit(self,points,mat,normals=None):
  p=np.asarray(points,dtype='f').reshape(-1,3,3)
  f=np.empty((len(p),3,7),'f');f[:,:,:3]=p
  if normals is None:f[:,:,3:6]=unit(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]))[:,None,:]
  else:f[:,:,3:6]=np.asarray(normals,'f').reshape(-1,3,3)
  f[:,:,6]=mat
  self.arrays.append(f);self.materials[mat]=self.materials.get(mat,0)+len(p)
 def quads(self,p,mat,n=None):
  seq=[0,1,2,0,2,3]
  self.emit(np.asarray(p).reshape(-1,4,3)[:,seq],mat,None if n is None else np.asarray(n).reshape(-1,4,3)[:,seq])
 def shell(self,o,axis,shape,mat,count=24,facets=False):
  # Surface of revolution with optional flat cut facets.
  u=unit(axis);v=unit(np.cross(u,Y if abs(u[1])<.86 else Z));w=np.cross(u,v)
  a=np.linspace(0,2*np.pi,count+1)[:,None];r=v*np.cos(a)+w*np.sin(a)
  h=np.array(shape);p=o+h[:,None,0:1]*u+h[:,None,1:2]*r
  pp=np.stack([p[:-1,:-1],p[:-1,1:],p[1:,1:],p[1:,:-1]],axis=2)
  if facets:self.quads(pp,mat);return
  dh=np.diff(h,axis=0);n=unit(dh[:,None,:1]*r-dh[:,None,1:]*u)
  self.quads(pp,mat,np.stack([n[:,:-1],n[:,1:],n[:,1:],n[:,:-1]],axis=2))
 def stud(self,p,axis,r=.010,hexed=False):
  # Three dimensional metal rivets, nuts and washers. Tapered crown, flat perimeter.
  self.hard+=1
  a=unit(axis)
  if hexed:
   self.shell(p,a,np.array([[-.18,1.33],[.13,1.33],[.23,1.19],[.23,.40]])*r,STEEL,20)
   self.shell(p,a,np.array([[.14,1.02],[.67,1.02],[.77,.88],[.77,.51],[.69,.44],[.45,.44]])*r,NI,6,True)
   self.shell(p,a,np.array([[.46,.48],[.46,0]])*r,FIX,6,True)
  else:
   self.shell(p,a,np.array([[-.08,1.13],[.05,1.13],[.20,.98],[.30,.68],[.32,0]])*r,PIN,14)
 def tube(self,a,b,r,mat,n=18):
  d=b-a;l=np.linalg.norm(d)
  self.shell(a,d,[(0,r),(l,r)],mat,n)
 def box(self,p,xyz,mat,basis=None,c=.0022):
  r=np.array(xyz)*.5;c=min(c,min(r)*.78)
  m=np.eye(3) if basis is None else np.asarray(basis)
  b=r-c
  # Parametric rounded cuboid. Surfaces, edge bands and corner triangles.
  faces=[];ns=[];tri=[];tn=[]
  for ax in range(3):
   j=(ax+1)%3;k=(ax+2)%3
   for side in [-1,1]:
    q=np.zeros((4,3));q[:,ax]=side*r[ax];q[:,j]=b[j]*np.array([-1,1,1,-1]);q[:,k]=b[k]*np.array([-1,-1,1,1])
    n=np.zeros_like(q);n[:,ax]=side
    faces.append(q);ns.append(n)
   for s1 in [-1,1]:
    for s2 in [-1,1]:
     q=np.zeros((4,3));q[:,ax]=b[ax]*np.array([-1,1,1,-1]);q[:,j]=s1*b[j];q[:,k]=s2*b[k]
     n=np.zeros_like(q);n[:2,j]=s1;n[2:,k]=s2
     faces.append(q+c*n);ns.append(n)
  for x in [-1,1]:
   for y in [-1,1]:
    for z in [-1,1]:
     signs=np.array([x,y,z]);n=np.eye(3)*signs
     tri.append(b*signs+c*n);tn.append(n)
  self.quads(np.array(faces)@m+p,mat,np.array(ns)@m)
  self.emit(np.array(tri)@m+p,mat,np.array(tn)@m)
 def rail(self,old,mat):
  # Recover the exact axis frame and dimensions from paired original box faces.
  p=old[:,:18].reshape(-1,6)[:,:3];a=p[0];v=p[1]-a;u=p[5]-a;w=p[6]-a
  m=np.array([u,v,w]);r=np.linalg.norm(m,axis=1)
  assert np.max(abs(unit(m)@unit(m).T-np.eye(3))) < .001
  center=a+.5*m.sum(0)
  assert np.linalg.norm(center-p.mean(0))<.001
  self.box(center,r,mat,unit(m),c=.0025);self.chamfered+=1
  return center,unit(m),r
 def punched(self,points,radius,shift):
  # Preserve original D11 web perimeter. Form return thickness, rounded lips
  # and stiffened lightening holes on both sides of sufficiently broad panels.
  a,b,c,d=points
  center=(a+b+c+d)*.25+Y*shift
  self.holes.append([*center,radius])
  square=np.array([np.linspace(p,q,17)[:-1] for p,q in [(a,b),(b,c),(c,d),(d,a)]]).reshape(-1,3)
  edge=center+unit(square-center)*(radius+.013)
  ring=np.stack([square,np.roll(square,1,axis=0),np.roll(edge,1,axis=0),edge],axis=1)
  for sign in [-1,1]:
   self.quads(ring+sign*X*.003,WEB)
   self.shell(center,sign*X,[(-.001,radius),(.007,radius),(.010,radius+.002),(.012,radius+.004),(.012,radius+.010),(.007,radius+.015),(.002,radius+.021)],STEEL,96)
   if sign==1:
    for ang in np.arange(8)*np.pi*.25:
     self.stud(center+sign*X*.003+(np.cos(ang)*Z+np.sin(ang)*Y)*(radius+.033),sign*X,.0052)
 def guide(self,p0,p1):
  axis=unit(p1-p0)
  for x,off,mat in [(-.033,.014,CU),(.012,.018,STEEL),(.058,.014,HOSE)]:
   a=p0+x*X+Z*off;b=p1+x*X+Z*off
   self.tube(a,b,.014 if mat!=STEEL else .017,mat,48)
   self.shell((a+b)*.5,axis,[(-.034,.014),(-.029,.022),(-.018,.022),(-.016,.018),(.016,.018),(.018,.022),(.029,.022),(.034,.014)],AL,48)
   self.tube(a*.5+b*.5-.012*axis,a*.5+b*.5+.012*axis,.019,RD if mat!=HOSE else BLUE,48)
   for j in [1,-1]:
    self.shell(a if j==1 else b,axis*j,[(.013,.019),(.020,.0205),(.025,.0205),(.030,.0138 if mat!=STEEL else .0168)],SEAL,48)
    self.tube((a+b)*.5+.022*axis*j,(a+b)*.5+.024*axis*j,.0222,FIX,48)
 def rolled_bar(self,old,material):
  # D11 cylinder triangle bands are cap/shaft/cap. Lift original end-centres
  # and radial dimensions without changing the object axis or silhouette length.
  v=old[:,:18].reshape(-1,6)[:,:3]
  a=v[0];b=v[-2];r=float(np.linalg.norm(v[2]-a))
  assert .018<r<.028,(a,b,r)
  assert np.linalg.norm(b-a)>.18
  self.rolled+=1
  self.tube(a,b,r,material,40)
  if len(old)==42 and a[0]<-5 and a[1]>-8.:
   for inlet,outlet in [(a,b),(b,a)]:
    direction=unit(outlet-inlet)
    self.shell(inlet,direction,[(.067,r),(.071,r+.004),(.102,r+.004),(.106,r),(.11,r)],STEEL,32)
 def grip(self,position):
  self.box(position+Z*.023+X*.016,(.16,.033,.068),FIX,c=.0055)
  for x in [-.032,.018,.065]:
   self.stud(position+Z*.057+X*x,Z,.0068)
 def raw(self,v,mat,offset=O):
  p=v[:,:18].reshape(-1,6)
  self.emit(p[:,:3]+offset,mat,p[:,3:6])
 def generate(self):
  mesh=np.load(R/'mesh.npy',mmap_mode='r')
  parts=json.loads((R/'rig.json').read_text('utf8'))['parts']
  assert mesh.shape==(1709598,25)
  for rec in parts:
   name=rec['name']
   if rec['source'] and name.startswith('Body/') and int(name.split('/')[1]) in range(1,5) and ('/starboard' in name or '/crown' in name or '/keel' in name):
    g=mesh[rec['start']:rec['start']+rec['n']]
    mat=np.select([g[:,19]>.70,g[:,18]>g[:,19]*4,g[:,18]<.075,g[:,18]<.16],[13,7,4,5],12)
    for val in np.unique(mat):self.raw(g[mat==val],int(val))
    self.input.append([rec['i'],name,rec['n']]);continue
   if not name.startswith('Wing/Starboard/'):continue
   name=name.split('/')[-1]
   k=rec['i'];v=mesh[rec['start']:rec['start']+rec['n']]
   if k in range(735,741):
    # Show the underside lowered on assembly from the original rig.
    self.raw(v,SKIN,-Z*.14)
   elif name.startswith('spar'):
    j=int(name[-2:])
    for seg in range(0,len(v),2):
     pts=v[seg:seg+2,:18].reshape(-1,6)[:,:3]
     a,b,c,d=pts[[0,1,2,5]]
     mid=(a+b+c+d)*.25;h=np.linalg.norm(a-b)
     brace=-np.arange(1.45,12.21,.85)
     ydiff=float(mid[1]-brace[np.argmin(abs(mid[1]-brace))])
     shift=np.sign(ydiff)*min(.039,max(0,.20-abs(ydiff)))
     radius=min(.120,min(a[2]-b[2],d[2]-c[2])*.254,abs(ydiff)+abs(shift)-.065)
     if j<10 and mid[1]>-8.3 and h>.236 and mid[1]<-1.45 and seg//2%3!=0 and radius>.070:
      self.punched([a,b,c,d],radius,shift)
     else:
      for side in [-1,1]:
       self.raw(v[seg:seg+2],WEB,side*.003*X)
     if j<=8 and -8<mid[1] and h>.16:
      for s in (-1,1):
       origin=(a+b)*.5
       self.box(origin+s*.004*X,(.016,.022,h*.9),STEEL)
       for cluster in (-1,1):
        self.stud(origin+s*.012*X+Z*cluster*h*.225,X*s,.0067)
   elif name.startswith('cap') and not name.startswith('capplates'):
    g=int(name[-2:]);n=int(sum(np.array([h['n'] for h in parts if h['i']==k-1]))//2);idx=0
    for i in range(n):
     for t in [0,1]:
      center,M,dims=self.rail(v[idx:idx+12],GOLD if g%4==0 else AL)
      idx+=12
      if t==0 and g<9 and center[1]>-8.:
       nn=next(q*np.sign(q[2]) for q in M if abs(q[2])>.88)
       hh=sum(abs(nn.dot(q))*r for q,r in zip(M,dims))*.5
       for D in [-.33,0,.33]:
        self.stud(center+M[0]*D*dims[0]+nn*hh,nn,.007)
     if i%3==0:
      self.rolled_bar(v[idx:idx+36],NI);idx+=36
    assert idx==len(v),(k,idx,len(v))
   elif name.startswith('lattice'):
    for i in range(0,len(v),108):
     top,M,d=self.rail(v[i:i+12],AL)
     base,N,e=self.rail(v[i+12:i+24],STEEL)
     self.rolled_bar(v[i+24:i+66],NI)
     self.rolled_bar(v[i+66:i+108],AL)
     if top[0]<-5.5 and -8.5<top[1]:
      m=next(q*np.sign(q[2]) for q in M if abs(q[2])>.80)
      for t in [-.35,-.11,.11,.35]:
       self.stud(top+M[0]*d[0]*t+m*.0205,m,.006)
      # stamped triangular gusset nodes sitting on the near side of each crossing
      pos=.5*(top+base)
      self.shell(pos,-Y,[(-.029,.035),(.028,.035),(.030,.03),(.030,.014)],STEEL,48)
      self.stud(pos-.03*Y,-Y,.014,True)
      for z,rail,mat,ext in [(1,top,AL,d[0]),(-1,base,STEEL,e[0])]:
       v0=rail-M[0]*ext*.5
       self.box(v0,(.130,.069,.061),FIX,M)
       for sign in [-1,1]:self.stud(v0+.031*sign*M[0]-Y*.034,-Y,.012,True)
       if z>0:self.stud(v0+m*.030,m,.011,True)
   elif name.startswith('jack'):self.raw(v,NI)
   elif name.startswith('hydraulic'):self.raw(v,[CU,NI,BLUE][int(name[-1])])
   elif name.startswith('linekeepers'):self.raw(v,FIX)
   elif name.startswith('relays'):self.raw(v,STEEL)
   elif name.startswith('cleats'):self.raw(v,FIX)
   elif name.startswith('capplates'):
    # Original clips have two hex-head fasteners, keep their shape and add a chamfered seat.
    last=None
    for i in range(0,len(v),84):
     top,M,d=self.rail(v[i:i+12],NI)
     self.raw(v[i+12:i+84],STEEL)
     for sx in [-1,1]:
      p=top+sx*.049*X+Z*.0175
      self.shell(p,Z,[(0,.022),(.004,.022),(.006,.019),(.006,.012)],AL,18)
     if int(name[-2:])<5:
      p=top+.018*Z
      if last is not None:
       self.guide(last,p)
       self.box((last+p)*.5-Z*.225,(.079,np.linalg.norm(p-last),.059),STEEL,c=.005)
      self.grip(p)
      last=p
   else:continue
   self.input.append([rec['i'],name,rec['n']])
  v=np.concatenate(self.arrays)
  cross=np.cross(v[:,1,:3]-v[:,0,:3],v[:,2,:3]-v[:,0,:3])
  area=np.linalg.norm(cross,axis=1)
  # Drop pairs collapsed to an axis point in the lathed profiles.
  v=v[area>1e-11].copy()
  bad=np.linalg.norm(v[:,:,3:6],axis=-1)<.8
  normal=unit(cross[area>1e-11])
  v[:,:,3:6][bad]=normal[np.where(bad)[0]]
  return v
if __name__=='__main__':
 mesh=Mesh();arr=mesh.generate()
 print('Mesh',arr.shape,len(mesh.input),'chamfered',mesh.chamfered,'rivets',mesh.hard)
 print('Materials',mesh.materials)
 np.save(ROOT/'detail.npy',arr)
 holes=np.array(mesh.holes)
 gap=abs(holes[:,1,None]+np.arange(1.45,12.21,.85)).min(1)-holes[:,3]
 assert np.min(gap)>.063
 (ROOT/'webs.json').write_text(json.dumps(dict(rolled=mesh.rolled,n=len(holes),holes=holes.tolist(),min_clearance=float(gap.min()))))
 (ROOT/'detail.json').write_text(json.dumps(dict(sources={k:pathsha(R/k) for k in ['mesh.npy','rig.json']},sourced=mesh.input,sourced_faces=sum(s[-1] for s in mesh.input),rendered_triangles=len(arr),bevelled_profiles=mesh.chamfered,bolts=mesh.hard,output=pathsha(ROOT/'detail.npy')),indent=2))


