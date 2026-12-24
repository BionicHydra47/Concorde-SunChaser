"""Cosmetic surfaces local to the corresponding original D10 parts. Distances are metres.
All original object space and triangle IDs remain traceable. No new optical mechanism.
"""
from science import ROOT,SRC
from forge8 import V,ring,cyl,lathe,box,AL,NI,TI,ST,SS,AU,CU,BK,GL,X,Y,Z
from pathlib import Path
import math,numpy as np,json,hashlib
import bvh
self=ROOT/'detail'
al=(.44,.49,.54,.86,.235,0,.19)
edge=(.68,.725,.75,.94,.155,0,.16)
pewter=(.22,.242,.27,.86,.31,0,.22)
rubber=(.007,.008,.011,.062,.44,0,.01)
seal=(.016,.022,.03,.33,.32,0,.08)
brass=(.62,.307,.082,.88,.26,0,.21)
dark=(.043,.055,.070,.74,.31,0,.10)
root=V(-7.53,-.073,.0)
mag=root+Z*.149
minusY=-Y
def shell(o,axis,r,ri,width,mat,bevel=.0015,n=112):
 h=.5*width;d=min(bevel,.37*width,.32*(r-ri))
 return lathe(o,axis,[(-h,ri),(-h,r-d),(-h+d,r),(h-d,r),(h-.28*d,r-.24*d),(h,r-d),(h,ri+d),(h-d,ri),(-h,ri)],mat,n)
def washer(o,r=.012,depth=.004):
 shape=[shell(o,minusY,r*1.36,r*.73,depth*.68,dark,.0006,24),
        shell(o-minusY*.0003,minusY,r*1.30,r*.77,depth*.76,edge,.0007,24),
        lathe(o,minusY,[(0.,0.),(0.,r*.95),(depth*.83,r*.95),(depth,r*.81),(depth,r*.40),(depth*.6,r*.40),(depth*.6,0.)],al,16),
        cyl(o+minusY*depth*.56,o+minusY*depth*.67,r*.39,seal,6)]
 return shape
def plates():
 out=[]
 # A thin continuous bead on the rim of the existing pallet and its transverse rail.
 for s in [-1,1]:
  y=root+Y*s*.311
  out.append(box(y-Z*.553,(1.308,.087,.017),pewter))
  for u in [-1,1]:
   p=y+X*u*.524-Z*.500
   out+=[shell(p+Z*.021,Z,.03,.021,.006,edge,.0007,28),
         shell(p+Z*.05,Z,.0216,.010,.011,NI,.0015,6),
         cyl(p+Z*.050,p+Z*.052,.0102,seal,6)]
  # Four saddle blocks at actual corners of the cradle.
  for u in [-1,1]:
   p=y+.44*u*X+.68*Z
   out+=[box(p,(.086,.062,.073),pewter),box(p-Y*.0314,(.068,.003,.053),al)]
   out+=washer(p-Y*.033,.013,.009)
   foot=y+.56*u*X-Z*.48
   out+=[box(foot,(.078,.074,.072),dark),box(foot-Y*.037,(.07,.004,.065),pewter)]
   out+=washer(foot-Y*.04,.011,.007)
  out.append(box(y-Y*.024+Z*.694,(.75,.004,.004),edge))
 for s in [-1,1]:
  out.append(box(root+X*.654*s-Z*.515,(.013,.69,.017),NI))
 body=root-Y*.35-Z*.563
 out+=[box(body,(1.308,.012,.038),ST),box(body+.017*Z-Y*.007,(1.29,.006,.003),edge)]
 for v in (-.6,-.3,0,.3,.6):out+=washer(body+X*v-Y*.008,.008,.006)
 return out
def truss(y):
 out=[];p=root+y*Y*.215
 # Central original truss meets its own pallet.
 out+=[box(p-Z*.451,(.068,.063,.060),pewter),box(p-Z*.477,(.124,.088,.009),NI)]
 out+=washer(p-.032*Y-Z*.453,.010,.006)
 h=p+Z*1.101
 out+=[shell(h-.038*Y,-Y,.0858,.076,.009,brass,.0013,72),
       shell(h-.045*Y,-Y,.070,.045,.020,dark,.0020,72),
       shell(h-.057*Y,-Y,.047,.035,.012,al,.0014,64),
       shell(h-.058*Y,-Y,.033,.009,.006,pewter,.0014,48)]
 out+=washer(h-.061*Y,.014,.008)
 for j in range(6):
  t=2*math.pi*j/6
  out+=washer(h-.041*Y+.074*(X*math.cos(t)+Z*math.sin(t)),.0048,.004)
 # Dark and bright inlays on the existing forward upright.
 out+=[box(p-Y*.0208+Z*.312,(.015,.002,.99),dark),
       box(p-Y*.022+Z*.312,(.004,.002,.97),edge)]
 return out
def barrel():
 out=[]
 for z,r0,ri,h,mat,d in [
   (.674,.143,.128,.023,pewter,.002),(.695,.137,.129,.008,al,.001),
   (.737,.136,.128,.012,dark,.001),(.752,.148,.128,.008,brass,.0014),
   (.778,.1478,.145,.030,brass,.0009),(.808,.148,.129,.008,edge,.0012),
   (.821,.135,.128,.009,seal,.0012),(.852,.136,.129,.006,NI,.001),
   (.982,.134,.128,.004,NI,.0006),(.992,.135,.128,.008,dark,.001),
   (1.052,.136,.129,.006,edge,.0012),(1.089,.136,.129,.01,rubber,.0008),
   (1.112,.147,.138,.009,pewter,.001),(1.137,.135,.129,.007,AL,.0012),
   (1.155,.141,.129,.009,seal,.0014),(1.173,.143,.139,.009,brass,.0014),
   (1.215,.142,.125,.009,pewter,.001),(1.231,.142,.119,.009,edge,.001),
   (1.237,.137,.119,.006,seal,.001)]:
  out.append(shell(root+Z*z,Z,r0,ri,h,mat,d,96))
 # Narrow knurling on the brass lock ring, and actual lens collar fasteners.
 for j in range(80):
  t=j*2*math.pi/80;v=X*math.cos(t)+Y*math.sin(t)
  out.append(cyl(root+v*.1476+Z*.764,root+v*.1476+Z*.792,.00095,pewter,6))
 for j in range(6):
  t=j*math.pi/3
  p=root+.131*(X*math.cos(t)+Y*math.sin(t))+Z*1.239
  out+=[cyl(p,p+Z*.002,.0038,al,12)]
 return out
def reel(s):
 out=[]
 p=mag+s*.272*X
 # Folded lips follow the diameter of the existing can. Keep the hub at its original location.
 for d,r0,ri,h,mat,b in [
   (.127,.201,.195,.034,dark,.0018),
   (.144,.2058,.197,.010,edge,.0018),
   (.146,.1973,.19,.009,dark,.0015),
   (.137,.1916,.182,.013,pewter,.002),
   (.135,.182,.174,.010,brass,.0015),
   (.132,.174,.072,.005,dark,.001),
   (.135,.167,.162,.005,ST,.001),
   (.135,.145,.142,.005,NI,.0006),
   (.135,.142,.139,.005,pewter,.0006),
   (.137,.115,.086,.008,pewter,.0015),
   (.139,.087,.077,.012,dark,.0015),
   (.143,.078,.063,.009,AL,.0015),
   (.141,.0629,.046,.016,pewter,.0017),
   (.159,.0477,.037,.012,brass,.0016),
   (.163,.037,.026,.008,edge,.001),
   (.164,.026,.009,.010,ST,.001)]:
  out.append(shell(p+minusY*d,minusY,r0,ri,h,mat,b,112))
 out+=washer(p+minusY*.168,.011,.007)
 for j in range(10):
  t=(j+.5)*math.pi/5
  q=p+.153*(X*math.cos(t)+Z*math.sin(t))
  if (q[0]-root[0])*s>.233:
   out+=washer(q+minusY*.135,.0063,.004)
 for y in [.078,-.009,-.050]:
  out+=[shell(p+minusY*y,minusY,.200,.196,.006,pewter,.001,112)]
 return out
def housing():
 p=root+Z*.331
 out=[]
 for z,h,mat in [(.599,.020,NI),(.585,.008,ST),(.070,.024,pewter),(.085,.006,al)]:
  out.append(box(root+Z*z,(.439,.343,h),mat))
 for s in (-1,1):
  x=.207*s
  out+=[box(p+X*x-Y*.171,(.022,.013,.50),pewter),box(p+X*(x+s*.008)-Y*.177,(.003,.006,.493),edge)]
  for z in [.108,.329,.562]:
   out+=washer(root+X*x+Z*z-Y*.179,.006,.005)
 # Pressed front cover and turned rim over the existing front centre.
 out+=[box(p-Y*.170,(.360,.010,.438),TI),
       box(p-Y*.176,(.346,.005,.421),BK),
       shell(p-Y*.203,-Y,.083,.073,.012,NI,.0015,64),
       shell(p-Y*.21,-Y,.071,.059,.009,ST,.0015,64)]
 for s in (-1,1):
  for z in [.14,.522]:out+=washer(root+X*s*.146+Z*z-Y*.181,.008,.005)
 return out
def main(truss_builder=truss):
 original=SRC/'D10-rig'
 obj=json.loads((original/'rig.json').read_bytes())
 mesh=np.load(original/'mesh.npy',mmap_mode='r')
 addons={347:plates(),348:truss_builder(-1),349:truss_builder(1),350:barrel(),351:housing(),352:reel(-1),353:reel(1)}
 result=[];start=0;receipts=[]
 for i,p in enumerate(obj['parts']):
  q=mesh[p['start']:p['start']+p['n']]
  result.append(q)
  p['start']=start
  if i in addons:
   v=np.concatenate(addons[i])
   # Remove coincident cap triangles at revolution axes in the added trim.
   abc=v[:,:18].reshape(-1,3,6)[:,:,:3]
   v=v[np.linalg.norm(np.cross(abc[:,1]-abc[:,0],abc[:,2]-abc[:,0]),axis=1)>1.e-12]
   l=v[:,:18].reshape(-1,3,6)[:,:,:3]
   b=[np.minimum(p['bounds'][0],l.min((0,1))).tolist(),np.maximum(p['bounds'][1],l.max((0,1))).tolist()]
   receipts.append(dict(id=i,name=p['name'],base=p['n'],trim=len(v),new_bounds=b))
   p['n']+=len(v);p['bounds']=b
   result.append(v)
  start+=p['n']
 final=np.ascontiguousarray(np.concatenate(result),dtype='<f4')
 assert np.isfinite(final).all()
 obj['n']=len(final)
 self.mkdir(exist_ok=True)
 np.save(self/'mesh.npy',final)
 (self/'rig.json').write_text(json.dumps(obj,ensure_ascii=False),encoding='utf8')
 (self/'trim.json').write_text(json.dumps(dict(faces=len(final),groups=receipts),indent=1))
 class Scene:pass
 r=Scene();r.parts=obj['parts'];r.mesh=final
 bvh.forest(r,self/'bvh')
 print(receipts)
if __name__=='__main__':main()

