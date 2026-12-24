"""Check that the first Orbit image continues the last exploded plate."""
from render import ROOT,digest,camera,match
from PIL import Image,ImageDraw
import numpy as np,json,sys
def check(folder):
 out=Image.new('RGB',(1599,3*250),'#0b141f')
 d=ImageDraw.Draw(out)
 refs=[folder/'0118.png']+[ROOT.parent/'orbit'/'final4k'/f'{i:04}.png' for i in range(8)]
 previous=None;steps=[]
 for i,p in enumerate(refs):
  receipt=json.loads((p.parent/'receipts'/(p.stem+'.json')).read_text())
  assert receipt['png']==digest(p)
  with Image.open(p) as im:
   assert im.size==(3840,1608)
   a=im.resize((533,223),Image.Resampling.LANCZOS)
   x=i%3*533;y=i//3*250
   out.paste(a,(x,y))
   d.text((x+6,y+229),f'{p.parent.parent.name}    F{p.stem}',fill='white')
   rgb=np.asarray(a,dtype=np.float32)
   row=dict(frame=i+118,mean=round(float(rgb.mean()),3),rgb_sha256=receipt['rgb'])
   if i: row['step']=round(float(abs(rgb-previous).mean()),3)
   steps.append(row)
   previous=rgb
 matching=ROOT.parent/'orbit'
 for x,y in [('studio.glsl','rig.glsl'),('grade.glsl','finish4k.glsl'),('halo.glsl','halo4k.glsl')]:
  assert digest(ROOT/x)==digest(matching/y)==json.loads((matching/'final4k/version.json').read_text())['versions'][y],x
 assert np.array_equal(camera(118)[0],match.camera(-1)[0])
 assert abs(steps[0]['mean']-steps[1]['mean'])<3.0
 ratio=steps[1]['step']/steps[2]['step']
 assert .35<ratio<2
 prefix='join' if folder.name=='final4k' else folder.name+'-join'
 out.save(prefix+'.jpg',subsampling=0,quality=96)
 result=dict(mean_step_ratio=round(ratio,5),same_grade=True,geometry_reference='D10',sequence=steps)
 (ROOT/(prefix+'.json')).write_text(json.dumps(result,indent=1))
 print('Step ratio',ratio,'step levels',[(d['mean'],d.get('step')) for d in steps])
if __name__=='__main__':check(ROOT/(sys.argv[1] if len(sys.argv)>1 else 'final4k'))
