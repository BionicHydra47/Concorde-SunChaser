"""GPU impulse test using identical native-resolution 2x2 bright pixels.
Read the halo before colour grading so the result is not contaminated by film grain.
"""
from render4k import *
D=ROOT/'isolation'/'halo'
D.mkdir(exist_ok=True)
w,h=3840,1608
scene=View(w)
c=scene.c
scene.accum.use();scene.accum.clear(0.,0.,0.,0.)
scene.acc.write(np.full((2,2,4),2.41,dtype='f').tobytes(),viewport=(1918,802,2,2))
c.enable_only(0)
for prog,quad,fbo,sources in scene.bleed:
 fbo.use()
 if 'k' in prog:prog['k']=1.
 for i,s in enumerate(sources):s.use(i)
 quad.render(vertices=3)
frame=c.framebuffer([c.texture((w,h),4,dtype='f4')])
frame.use()
def render(src,output):
 s=src.read_text()
 key='result=vec4(col,1.);'
 assert key in s
 s=s.replace(key,'result=vec4('+output+',1.);')
 prog=c.program(vertex_shader=cine.QUAD,fragment_shader=s)
 for name,val in dict(hdr=6,lightBleed=7,res=(w,h),frame=0.,scale=1.).items():
  if name in prog:prog[name]=val
 scene.acc.use(6);scene.halo.use(7)
 c.vertex_array(prog,[]).render(vertices=3)
 width=192
 view=frame.read(viewport=(1919-width//2,803-width//2,width,width),components=1,dtype='f4')
 return np.frombuffer(view,'<f4').reshape(width,width)[::-1].copy()
old=render(ROOT/'grade.glsl','halo/28.')
new=render(ROOT/'finish4k.glsl','halo')
def stats(h):
 # Count distinct islands at one ten-thousandth of the peak, using 8-connectivity.
 on=set(map(tuple,np.argwhere(h>h.max()*.0001)))
 components=[]
 while on:
  q=[on.pop()];count=0
  while q:
   y,x=q.pop();count+=1
   for a in [-1,0,1]:
    for b in [-1,0,1]:
     p=(y+a,x+b)
     if p in on:q.append(p);on.remove(p)
  components.append(count)
 return dict(island_count=len(components),pixels_per_island=sorted(components,reverse=True),peak=float(h.max()),integrated=float(h.sum()))
d={'input':'two by two native pixels, each radiance 2.41, threshold 0.41','before':stats(old),'after':stats(new),'old_sha256':digest(ROOT/'grade.glsl'),'new_sha256':digest(ROOT/'halo4k.glsl')}
np.savez(D/'response.npz',sparse_original=old,dense_current=new)
plate=np.concatenate([old,np.zeros((192,1)),new],axis=1)
out=np.clip(np.log1p(plate*100000)/np.log(1+100000*plate.max()),0,1)
Image.fromarray((255.*out).astype('uint8')).resize((385*3,192*3),Image.Resampling.NEAREST).save(D/'impulse-x3.png')
(D/'metrics.json').write_text(json.dumps(d,indent=1))
print(json.dumps(d))
assert d['before']['island_count']>1 and d['after']['island_count']==1
assert abs(d['after']['integrated']-8.)<.12

