"""Regression for the print aperture; compare both GLSL variants on the new same 4K exposure."""
from check import *
def probe():
 p=params('print');images,_,sources=bind_images('print',p)
 ctx=moderngl.create_standalone_context(require=430)
 fb=ctx.simple_framebuffer((W,H),components=4)
 source=np.asarray(images['shot']);result={}
 for label,src in [('before',(DATA/'before-corner.glsl').read_text('utf8')),('after',shader('print'))]:
  pg=ctx.program(vertex_shader=sh.VERTEX.read_text('utf-8-sig'),fragment_shader=src)
  vao=ctx.vertex_array(pg,[])
  tex=[]
  for i,(key,img) in enumerate(images.items()):
   if key in pg:tex.append(upload(ctx,img,i,key=='grain'));pg[key].value=i
  pg['tick'].value=0.;pg['dim'].value=(W,H)
  for j,k in enumerate(('view','detail')):
   pg[k].write(np.asarray([geo.print_path(0.,p)[j]]*3,dtype='f4').tobytes())
  fb.use();vao.render(vertices=3)
  x=np.frombuffer(fb.read(components=4,alignment=1),dtype='u1').reshape(H,W,4)[::-1,:,:3].copy()
  a=compare(source,x);d=np.any(x!=source,axis=2)
  a['coordinates_xy']=np.argwhere(d)[:16,::-1]
  a['noncorner_count']=int(d.sum()-d[0,0]-d[0,-1]-d[-1,0]-d[-1,-1])
  a['shader_sha256']=hashlib.sha256(src.encode()).hexdigest()
  result[label]=a
  for item in [vao,pg,*tex]:item.release()
 print(result)
 fb.release();ctx.release()
 record(DATA/'corner.json',dict(input=sources,measured=result))
 assert result['after']['different_pixels']==0
if __name__=='__main__':probe()
