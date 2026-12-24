"""CPU camera, sampling and envelope checks for the blueprint shot."""
from check_path import *
from clear import clearance,test_distance
from PIL import Image,ImageDraw
def stats(f):
 vp,eye,M,fo=camera(f)
 tr=transforms(rig,f)
 a=np.einsum('nij,nj->ni',tr[ids,:3,:3],vtx)+tr[ids,:3,3]
 q=np.einsum('ij,nj->ni',vp[:,:3],a)+vp[:,3]
 xy=q[:,:2]/np.maximum(1.e-4,q[:,3:])
 return xy,q[:,3],a
def smear(f):
 exp=shutter(f)
 a,d,p=stats(f-exp/2);b,z,s=stats(f+exp/2)
 keep=((abs(a)<1).all(1))&((abs(b)<1).all(1))&(d>.035)&(z>.035)
 pix=(b-a)[keep]*np.array([1920,804])
 speed=np.linalg.norm(pix,axis=1)
 crop=np.max(np.abs(a[keep]),axis=1)<.76
 dist=np.minimum(d[keep],z[keep]).min()
 return dict(frame=f,samples=taps(f),shutter=exp,smear_p99=float(np.quantile(speed,.99)),smear_centre_p99=float(np.quantile(speed[crop],.99)),near=float(dist))
def rough():
 idx=[0,7,17,30,49,64,82,99,110,114,117,118,119,123,129,135,140,147,153,159,165,171,177,119]
 w=492;h=206
 sheet=Image.new('RGB',(4*w,6*(h+17)),'#141c23')
 dr=ImageDraw.Draw(sheet)
 for j,k in enumerate(idx):
  xy,d,p=stats(k)
  keep=(np.max(abs(xy),axis=1)<1)&(d>.04)
  a=np.zeros((h,w,3),'u1')
  x,y=np.clip(xy[keep]*[w*.5,-h*.5]+[w*.5,h*.5],[0,0],[w-1,h-1]).astype(int).T
  val=np.minimum(1,5./(d[keep]+2))[:,None] if k>118 else 1.
  a[y,x,:]=np.maximum(a[y,x,:],(colors[keep]*val).astype('u1'))
  u,jy=(j%4*w,j//4*(h+17));sheet.paste(Image.fromarray(a),(u,jy));dr.text((u+5,jy+h),str(k))
 sheet.save('camera.jpg',quality=93)
if __name__=='__main__':
 test_distance()
 ids=rig.vertex[::3,0,13].astype(int);vtx=rig.vertex[::3,0,:3]
 colors=np.where(np.array([z.startswith(('Olympus/','Science/')) for z in rig.names])[ids,None],[[255,128,36]],[[203,226,251]])
 rough()
 sampleidx=np.arange(119,177.05,.25)
 clear=clearance(rig,sampleidx)
 minimum=min(clear,key=lambda z:z['clearance_capped_2m'])
 print('nearest',minimum)
 assert minimum['clearance_capped_2m']>.17
 log=[extents(k/2) for k in range(237)]
 lim=max(max(map(abs,z)) for z in log)
 print('projected extents NDC',lim)
 assert lim<.965
 assert np.array_equal(camera(118)[0],match.camera(-1)[0])
 ids=ids[::17];vtx=vtx[::17]
 motion=[smear(f) for f in range(178)]
 for i,j in [(0,59),(59,119),(119,178)]:
  clip=motion[i:j]
  print((i,j),max(clip,key=lambda z:z['smear_p99']),max(clip,key=lambda z:z['smear_centre_p99']))
 (ROOT/'path-qc.json').write_text(json.dumps(dict(source='D10-rig',animated_parts=805,triangles=len(rig.mesh),final_gate=[3840,1608],orbit_camera_minus_one=True,upper_envelope=lim,nearest=minimum,clearances=clear,sampling=motion),indent=1),encoding='utf-8')
