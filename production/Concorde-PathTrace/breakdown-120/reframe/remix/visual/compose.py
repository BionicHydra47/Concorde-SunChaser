"""Use the original shot formatter with only its input, return line and CSV changed in memory."""
from base import *
import types,dataclasses
sys.path.insert(0,str(P))
sys.path.insert(0,str(R))
from timeline import smpte,Note
# opening.py is imported with only its read-only prerequisites. This avoids studio.py
# and conform.py's normal output directory setup. The original formatter is unmodified.
stub=types.ModuleType('studio')
stub.__dict__.update(R=R,P=P,N=N,CUT=594,csv=csv,read=meta,np=np,Image=Image,ImageDraw=ImageDraw,Note=Note,smpte=smpte)
sys.modules['studio']=stub
import opening as o
LINE='机身先合拢，机翼与起落架减速靠近，随重拍锁定。'
assert sha(R/'opening.py')==meta(SOURCE/'lock.json')['reframe/opening.py']
assert o.TEXT[3].title=='整机归位' and o.TEXT[3].line=='机翼悬停 14 帧，随吉他的重音扣合。'
assert o.SHOTS[3].start==LEFT and o.SHOTS[3].stop==RIGHT
stock_csv=o.csv_data
def changed_csv(name,*args):
 assert name=='assembly/travel.csv'
 return stock_csv('remix/airframe/travel.csv',*args)
def switch():
 o.TEXT[3]=dataclasses.replace(o.TEXT[3],line=LINE)
 o.SHOTS[3]=dataclasses.replace(o.SHOTS[3],folder='remix/airframe')
 o.title.cache_clear();o.csv_data=changed_csv
def draw(k):
 assert LEFT<=k<RIGHT
 p=AIR/'final4k'/f'{k:04}.png'
 assert o.path(k)==p and o.TEXT[3].line==LINE and o.csv_data is changed_csv
 im=o.render(k)
 assert im.size==(3840,2160) and im.mode=='RGB'
 return im
def samples():
 switch();board=Image.new('RGB',(1920,3*542),'#121920')
 for j,k in enumerate([247,272,283,295,298,304]):
  im=draw(k)
  if k in [283,295,304]:im.save(LOOK/f'{k:04}.png',compress_level=2)
  board.paste(im.resize((960,540),Image.Resampling.LANCZOS),(960*(j%2),542*(j//2)))
 board.save(LOOK/'six.jpg',quality=97,subsampling=0)
 x=Image.open(LOOK/'0283.png').crop((226,1788,1800,2030))
 x.save(LOOK/'line.png')
 print('review',LOOK)
if __name__=='__main__':samples()
