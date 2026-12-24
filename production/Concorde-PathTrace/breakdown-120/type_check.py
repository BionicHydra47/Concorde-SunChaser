"""Exercise every drawn string in the plate and catch an actual missing glyph.
Also test dynamic negative/positive distance counters and the marker labels.
"""
from plates import *
import plates
from collections import defaultdict
from functools import lru_cache
@lru_cache(None)
def face(f,c):
 p=f.getmask(c)
 return p.size,bytes(p)
def missing(f,c):
 return (not c.isspace()) and (face(f,c)==face(f,'\u0378') or len(face(f,c)[1])==0)
def check_text(out):
 assert missing(font(110,530,'en'),'−'), 'Regression fixture must represent the old unsupported minus.'
 assert not missing(font(110,530,'mono'),'−')
 original=plates.txt
 bank=defaultdict(set)
 def review(d,x,y,s,n,c=WHITE,wt=550,f='cn',track=0,align='L',wd=100):
  if isinstance(d,DetailDraw):
   return review(d.pen,x*MAG,y*MAG,s,n*MAG,c,wt,f,track*MAG,align,wd)/MAG
  bank[(f,n,wt,wd)].update(s)
  return original(d,x,y,s,n,c,wt,f,track,align,wd)
 plates.txt=review
 bg.cache_clear();caption.cache_clear()
 for i,item in enumerate(NOTES[:-1]):
  caption(i)
  k=item.start+4
  smallpanel(k,item,4,NOTES[i+1].start-item.start)
 for a,b in [(1210,1299),(1723,1871)]:
  for k in range(a,b):smallpanel(k,note(k)[1],k-a,b-a)
 canvas=Image.new('RGB',(SW,SH),INK)
 frame(1575,canvas)
 bg();end(2810)
 bank[('cn',135,610,100)].update('发动机起落架斜撑螺栓三联管夹高压轴低压轴')
 bank[('mono',49,400,100)].update('0123456789:')
 errors=[];count=0
 for (f,n,wt,wd),chars in sorted(bank.items()):
  for c in sorted(chars):
   count+=1
   if missing(font(n,wt,f,wd),c):errors.append(f'{f} {n} {c} U+{ord(c):04X}')
 log=dict(glyph_tests=count,fonts=sorted(set(row[0] for row in bank)),characters=''.join(sorted(set.union(*bank.values()))),errors=errors)
 (B/'qa'/out).write_text(json.dumps(log,ensure_ascii=False,indent=1),'utf8')
 print(count,'glyph tests, missing',errors)
 assert not errors,errors
if __name__=='__main__':check_text(sys.argv[1] if len(sys.argv)>1 else 'type-check.json')
