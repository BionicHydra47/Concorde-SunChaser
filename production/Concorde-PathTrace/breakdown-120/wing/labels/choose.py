from track import *
from PIL import Image,ImageDraw
P=vertices()
keys=['capplates02.5','lattice03.4']
def annot(k,positions):
 a=Image.open(ROOT/'final4k'/f'{k:04d}.png').convert('RGB')
 pen=ImageDraw.Draw(a)
 for j,p in enumerate(positions):
  x,y=p
  c=['#ff9528','#6affef'][j]
  pen.ellipse((x-60,y-60,x+60,y+60),outline=c,width=4)
  pen.ellipse((x-3,y-3,x+3,y+3),fill=c)
  s=1-2*j
  pen.line((x+43*s,y-43,x+230*s,y-230,x+576*s,y-230),fill=c,width=4)
 return a
def preview():
 marks=Image.new('RGB',(1180,8*200),'#0a151c')
 anchors=np.array([P[q] for q in keys])
 coords,_=projector(anchors)
 times=[50,59,65,76,87,99,108,118]
 for row,k in enumerate(times):
  im=annot(k,coords[k])
  if k==90 or k==87:im.resize((1920,804),Image.Resampling.LANCZOS).save(DIR/'view.jpg',quality=96)
  for c,p in enumerate(coords[k]):
   x,y=p.round().astype(int)
   marks.paste(im.crop((x-285,y-96,x+285,y+96)),(c*580,row*200))
   ImageDraw.Draw(marks).text((6+c*580,6+row*200),str(k))
 marks.save(DIR/'details.png',compress_level=2)
if __name__=='__main__':preview()
