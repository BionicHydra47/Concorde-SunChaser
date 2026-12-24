from choose import *
import csv
first,last=45,104
frames=np.arange(first,last+1)
query={}
for j,k in enumerate(keys):
 center=P[k]
 # Follow the visible cap rivet and the mouth of the hex socket, not a hidden geometric centroid.
 axes=[X,Y] if j==0 else [X,Z]
 for radius in [0,.002,.004]:
  for i in range(1 if not radius else 8):
   a=math.tau*i/8
   query[(j,radius,i)]=center+radius*(math.cos(a)*axes[0]+math.sin(a)*axes[1])
   if j==0:
    # wing_mesh.stud is a 14-sided tapered rivet. Follow its real crown surface.
    f=math.cos(a%(math.tau/14)-math.pi/14)/math.cos(math.pi/14)
    query[(j,radius,i)]-=Z*(.02*radius*f/.68)
times=np.array([f+d for f in frames for d in [-.03375,0,.03375]])
c,offset,hit,actual=check(query,times)
coords=c[1::3][:,[0,17]]
print('selected',coords[[0,30,-1]])
assert np.isfinite(c).all() and np.min(hit)>=0
results={}
for j in range(2):
 for radius in [0,.002,.004]:
  select=np.array([k[0]==j and k[1]==radius for k in query])
  e=offset[:,select];ids=actual[hit[:,select],0,6].astype('i')
  print((j,radius),e.min(),e.max(),np.unique(ids))
  results[f'{j}/{radius}']=dict(distances_mm=[float(e.min()*1000),float(e.max()*1000)],materials=np.unique(ids).tolist())
  if j==0:
   assert abs(e).max()<.0026
   assert (ids==3).all()
  else:
   assert abs(e).max()<.0071
   assert np.isin(ids,[10,5]).all()
   if radius==0:assert (ids==5).all()
assert np.min(coords[:,0,0]-coords[:,1,0])>530
report=dict(clip='三联管夹',joint='斜撑连接螺栓',dimensions=[W,H],origin='first pixel centre at (0,0), +x right, +y down',frame_bounds_inclusive=[first,last],geometry_sha256=pathsha(ROOT/'detail.npy'),rays=int(hit.size),surfaces=results,
    source={k:[float(x) for x in P[k]] for k in keys},sample='frame 75',cue='clip upper-right, joint upper-left')
(DIR/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
with (DIR/'tracks.csv').open('w',newline='',encoding='utf8') as f:
 w=csv.writer(f)
 w.writerow('frame,clip_x,clip_y,joint_x,joint_y'.split(','))
 for k,row in zip(frames,coords):
  w.writerow([k,*[f'{q:.3f}' for q in row.flatten()]])
for k in [45,75,104]:
 a=annot(k,coords[k-first])
 if k==75:
  a.save(DIR/'marked.png',compress_level=2)
  a.resize((1920,804),Image.Resampling.LANCZOS).save(DIR/'marked.jpg',quality=98,subsampling=0)
 if k==45:out=Image.new('RGB',(1320,3*560))
 out.paste(a.resize((1320,553),Image.Resampling.LANCZOS),(0,((k-first+1)//30)*560))
out.save(DIR/'range.jpg',quality=94)
