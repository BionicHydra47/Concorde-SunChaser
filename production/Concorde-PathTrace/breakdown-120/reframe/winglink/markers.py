"""Contact sheets over the actual plates for the finishing compositor."""
from anchors import *
GOOD='#71ffe9'
GOLD='#ffac48'
def ring(d,x,y,r=26,color=GOLD):
 d.ellipse((x-r,y-r,x+r,y+r),outline=color,width=4)
 d.ellipse((x-3,y-3,x+3,y+3),fill=color)
def corner(d,box):
 l,t,r,b=box
 for x,s in [(l,1),(r,-1)]:
  for y,q in [(t,1),(b,-1)]:
   d.line([(x+36*s,y),(x,y),(x,y+36*q)],fill=GOLD,width=4)
def sample():
 rows=list(csv.DictReader((HERE/'tracking.csv').open(encoding='utf8')))
 assert len(rows)==59
 ordinals=[0,13,19,22,29,37,48,58]
 out=Image.new('RGB',(1920,417*4),'#071722')
 marks=Image.new('RGB',(1410,215*8),'#071722')
 for j,k in enumerate(ordinals):
  path=HERE/'final4k'/f'{k:04}.png'
  if not path.exists():continue
  a=Image.open(path)
  d=ImageDraw.Draw(a)
  row=rows[k]
  def pt(n):return tuple(float(row[n+'_'+t]) for t in ['x','y'])
  if row['nozzle_visible']=='1':
   box=[float(row['nozzle_'+n]) for n in ['left','top','right','bottom']]
   corner(d,[box[0]-18,box[1]-18,box[2]+18,box[3]+18])
   ring(d,*pt('inner_exit'))
   ring(d,*pt('outer_exit'))
  if k<26:
   corners=project(matrix(k)[0],bay)
   d.line(list(map(tuple,corners[[0,1,2,3,0]])),fill=GOOD,width=4)
  if row['skin_visible']=='1':ring(d,*pt('skin'),color=GOOD)
  if row['rivet_visible']=='1':ring(d,*pt('rivet'),39,GOLD)
  for col,n in enumerate(['inner_exit','outer_exit','skin','rivet']):
   x,y=np.rint(pt(n)).astype(int)
   if n in ('inner_exit','outer_exit') and row['nozzle_visible']!='1':continue
   if n in ('skin','rivet') and row[n+'_visible']!='1':continue
   marks.paste(a.crop((x-174,y-103,x+174,y+103)),(col*352,j*215))
  xx=j%2*960;yy=j//2*417
  out.paste(a.resize((960,402),Image.Resampling.LANCZOS),(xx,yy))
  ImageDraw.Draw(out).text((xx+10,yy+402),f'F{416+k} / {k:04d}',fill='#d6f6f9')
  ImageDraw.Draw(marks).text((5,j*215+4),f'F{416+k}',fill='#d6f6f9')
 out.save(HERE/'markers.jpg',quality=97,subsampling=0)
 marks.save(HERE/'markers-1x.png',compress_level=2)
if __name__=='__main__':sample()
