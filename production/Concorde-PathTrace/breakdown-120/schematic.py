"""CPU silhouettes from the primary 3D meshes, plus measured upper-camera tracks.
No image assets are read. Rendered outlines are only used for the small legends.
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageChops,ImageFilter
import numpy as np
import json,sys,ast,hashlib
from timeline import B
ASSET=B.parent.parent/'Concorde-Production/Atelier-001/D10-rig'
DEST=B/'edit'/'drawings'
DEST.mkdir(exist_ok=True)
def stamp(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def masks():
 src=ASSET/'mesh.npy';meta=ASSET/'rig.json'
 data=np.load(src,mmap_mode='r')
 items=json.loads(meta.read_text('utf8'))['parts']
 assert len(items)==805 and data.shape==(1126392,25)
 info={'mesh_sha256':stamp(src),'rig_sha256':stamp(meta),'groups':{},'triangles':len(data)}
 groups=['Body','Wing','Fin','Olympus','Gear','Science']
 for g in groups:info['groups'][g]=sum(r['name'].startswith(g+'/') for r in items)
 assert sum(info['groups'].values())==805
 for mode in ['top','side']:
  W,H=(4500,2150) if mode=='top' else (4500,900)
  coverage=Image.new('L',(W,H))
  for group in groups:
   mask=Image.new('L',(W,H))
   d=ImageDraw.Draw(mask)
   for item in items:
    if not item['name'].startswith(group+'/'):continue
    z=data[item['start']:item['start']+item['n'],:18].reshape(-1,3,6)
    u=np.stack([z[:,:,0],z[:,:,1 if mode=='top' else 2]],axis=-1)
    u*=[78.,-78.];u+=[W*.5,H*.5 if mode=='top' else 655.]
    # tiny faces collapse to one line at the working scale, still stamp their real locations.
    for tri in np.rint(u).astype('int32').reshape(-1,6).tolist():d.polygon(tri,fill=255)
   mask.save(DEST/(mode+'-'+group+'.png'))
   coverage=ImageChops.lighter(coverage,mask)
  coverage.save(DEST/(mode+'.png'))
  outline=ImageChops.subtract(coverage.filter(ImageFilter.MaxFilter(5)),coverage.filter(ImageFilter.MinFilter(5)))
  outline.save(DEST/(mode+'-ink.png'))
 (DEST/'assembly.json').write_text(json.dumps(info,indent=2))
 print(info)
def tracks():
 # Only pure interpolation functions and literal key arrays from our two new cameras.
 out={}
 for module,keys,name in [('orbit/path.py','EYES','orbit'),('chase/camera.py','PATH','chase')]:
  f=B/module
  parsed=ast.parse(f.read_text('utf8'))
  tag='curve' if name=='orbit' else 'spline'
  calc=next(n for n in parsed.body if isinstance(n,ast.FunctionDef) and n.name==tag)
  rhs=next(n.value for n in parsed.body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id',None)==keys)
  values=ast.literal_eval(rhs if name=='orbit' else rhs.args[0])
  scope={'np':np}
  exec(compile(ast.Module(body=[calc],type_ignores=[]),str(f),'exec'),scope)
  fn=(lambda t:scope[tag](values,t)) if name=='orbit' else scope[tag](np.array(values,float))
  a=np.array([fn(t) for t in range(297)])[:,:3]
  out[name]={'coordinates':a.round(5).tolist(),'camera_source':str(module),'camera_code':stamp(f)}
  print(name, a.min(0), a.max(0))
 (DEST/'camera.json').write_text(json.dumps(out))
if __name__=='__main__':
 tracks();masks()
