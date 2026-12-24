"""Projection continuity at the outward cut and the first frame of the macro."""
from anchors import *
def movement():
 knots=np.stack(list(targets().values()))
 a=np.stack([project(matrix(k)[0] if k<59 else view(k-59,3840,1608)[0],knots) for k in range(63)])
 v=np.diff(a,axis=0);acc=np.diff(a,axis=0,n=2)
 cam=[camera(i) for i in np.linspace(0,59,1181)]
 mats=np.stack([x[0] for x in cam])
 d=np.array([x[3] for x in cam]);w=np.array([x[4] for x in cam])
 assert (np.diff(d)<0.).all() and (np.diff(w)<0.).all()
 assert np.max(abs(mats@mats.transpose((0,2,1))-np.eye(3)))<1e-8
 assert np.min(np.linalg.det(mats))>.999999
 # Extent and track of an individual bay. No shrink or zoom reversal.
 polygon=np.stack([project(matrix(i)[0],bay) for i in range(60)])
 s=.5*abs((polygon[:,:,0]*np.roll(polygon[:,:,1],1,axis=1)-polygon[:,:,1]*np.roll(polygon[:,:,0],1,axis=1)).sum(1))
 assert np.all(np.diff(s)>0)
 # Confirm exact centre-of-shutter matrices for the splice, plus an independent image test.
 m,e=matrix(59);ref=read(WING/'final4k/0000.json')
 assert np.array_equal(m,ref['transform'])
 assert np.max(abs(e-ref['eye']))<1e-7
 assert np.max(abs(v[58,4:]-v[59,4:]))<3.
 a0=at_entry(skin)
 a1=project(matrix(0)[0],skin)
 mat0=np.stack([INPUT['right'],INPUT['up'],-np.array(INPUT['fw'])])
 def tilt(M):return math.degrees(np.arctan2(M[1,0],M[0,0]))
 assert 0.<tilt(mat0)<30. and 0.<tilt(LENS)<20.
 qa=dict(input_aim_xy=a0.tolist(),first_aim_xy=a1.tolist(),airframe_X_axis_degrees_F415_F416=[tilt(mat0),tilt(LENS)],
  macro_transform_exact=True,macro_camera_error_m=float(np.max(abs(e-ref['eye']))),
  camera_samples=len(cam),width_monotonically_decreasing=True,distance_monotonically_decreasing=True,
  bay_area_monotonically_growing=True,bay_area_min_max_px=[float(s.min()),float(s.max())],
  end_deltas_per_target={k:np.round(v[56:61,i],4).tolist() for i,k in enumerate(targets())},
  accelerations_in_px={k:{'peak':float(np.max(np.linalg.norm(acc[:,i],axis=1))),'join':float(np.linalg.norm(acc[58,i]))} for i,k in enumerate(targets())})
 if (HERE/'test4k/0059.png').exists():
  a=np.asarray(Image.open(HERE/'test4k/0059.png'),'f')
  b=np.asarray(Image.open(WING/'final4k/0000.png'),'f')
  diff=abs(a-b)
  assert diff.mean()<.02
  qa['virtual_475_RGB_abs_difference']=dict(mean=float(diff.mean()),max=int(diff.max()),p99_99=float(np.percentile(diff,99.99)),
      note='Counterfactual projection at frame 475 with the camera continued. Frame 475 in the edit is the existing wing image.')
 (HERE/'motion-qa.json').write_text(json.dumps(qa,indent=1),'utf8')
 print(qa['accelerations_in_px'])
 print(qa['airframe_X_axis_degrees_F415_F416'])
 print(qa['bay_area_min_max_px'])
if __name__=='__main__':movement()
