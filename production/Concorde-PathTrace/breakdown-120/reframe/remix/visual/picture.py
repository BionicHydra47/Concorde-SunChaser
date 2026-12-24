"""Full-resolution decoded pixel checks for the revised composite, the movement bars and focus corners."""
from compose import *
from cuts import output
from contextlib import contextmanager
W=3840;H=2160;SIZE=W*H*3
@contextmanager
def interval(src):
 cmd=FF+['-ss',f'{LEFT/24:.9f}','-i',str(src),*NOP,'-frames:v',str(LEN),'-pix_fmt','rgb24','-threads','1','-vsync','0','-f','rawvideo','pipe:1']
 with sp.Popen(cmd,cwd=V,stdout=sp.PIPE) as proc:
  def one(expected):
   raw=proc.stdout.read(SIZE)
   assert len(raw)==SIZE and sig(raw)==expected
   return np.frombuffer(raw,np.uint8).reshape(H,W,3)
  try:
   yield one
   assert proc.stdout.read(1)==b'' and proc.wait()==0
  finally:
   if proc.poll() is None:proc.terminate()
def cursor(img,k,curve):
 fade=min(o.eo((k-LEFT+2)/7),o.ss((RIGHT-k+1)/5))
 dot=np.floor(np.array(o.INK)*(1-fade)+np.array(o.ACC)*fade)
 seen={}
 canvas=Image.new('RGB',(2060,612),o.INK)
 pen=ImageDraw.Draw(canvas)
 for i,tag in enumerate(['Body','Wing','Olympus']):
  x0=o.W-o.X-1030+260
  center=x0+664*float(curve[tag+'_join'])
  yy=o.BX+26+78+77*i
  x=round(center)
  # The orange centre may be covered by the white end-stop at 100%.
  patch=img[yy-3:yy+4,x-10:x+11].astype('i4')
  core=np.flatnonzero(np.max(np.abs(patch[3]-dot),axis=1)<5)
  # The endpoint tick can hide the entire right half of a marker. Recover its
  # centre from the unobscured left edge, then require the entire bar stencil to match.
  if center+8<3653:
   _,column=np.where(np.max(np.abs(patch-dot),axis=2)<5)
   measured=column.mean()+x-10
  else:
   measured=core.min()+x-10+7.5
  yy2=2*(78+77*i)
  value=float(curve[tag+'_join'])
  pen.line([(520,yy2),(1848,yy2)],fill=o.DARK,width=12)
  tip=520.+value*1328.
  pen.line([(520,yy2),(round(tip),yy2)],fill=o.GOLD if value<.99999 else o.WHITE,width=10)
  pen.ellipse((round(tip-16),yy2-16,round(tip+16),yy2+16),fill=o.ACC)
  pen.line([(1850,yy2-24),(1850,yy2+24)],fill=o.WHITE,width=4)
  assert abs(measured-center)<1.45,(k,tag,measured,center)
  seen[tag]={'x':round(float(measured),3),'expected':round(center,3),'error_px':round(float(measured-center),3)}
 patch=canvas.resize((1030,306),Image.Resampling.LANCZOS)
 if fade<1.:patch=Image.blend(Image.new('RGB',patch.size,o.INK),patch,fade)
 portion=img[1759:2065,2950:3760]
 assert np.array_equal(np.asarray(patch)[:,220:],portion),(k,'bar stencil mismatch')
 return seen
def annotation(k,a,im):
 x,y=o.X,o.Y
 actual=im[y:y+o.PH,x:x+o.PW]
 native=a.resize((o.PW,o.PH),Image.Resampling.LANCZOS)
 plain=np.asarray(native)
 dif=np.any(actual!=plain,axis=2)
 if k<300:
  assert not dif.any(),k
  return 0
 assert dif.sum()>20
 p=meta(R/'assembly/pin-check.json')['closed']['window1'][:2]
 u,v=o.pos(*p)
 size=52+42*(1-o.eo((k-300)/10))
 iy,ix=np.where(dif)
 assert np.all(np.maximum(abs(ix-u),abs(iy-v))<size+11)
 assert all(((ix-u)*j>1).any() for j in [1,-1])
 assert all(((iy-v)*j>1).any() for j in [1,-1])
 o.focus(native,p,size,size,o.ss((k-299)/4))
 assert np.array_equal(np.asarray(native),actual)
 return int(dif.sum())
def check():
 guard(2300,1450)
 old=meta(SOURCE/'exposures.json')
 rec=meta(Q/'stage.json')
 assert rec['note']==LINE and all(sha(P/n)==v for n,v in rec['inputs'].items())
 tab=stock_csv('remix/airframe/travel.csv')
 assert len(tab)==224
 switch()
 expected=rec['images']
 images=[];bars=[];corners=[];delta=[];curve=[];before=None
 critical=[237,238,242,270,271,282,283,289,295,296,297,298,299,300,301,304,309,312,313]
 review=Image.new('RGB',(1760,300*5),'#101820')
 zoom=Image.new('RGB',(1596,300*5),'#101820')
 with interval(SRC['RGB']) as prior,interval(output('RGB')) as final:
  for k in range(LEFT,RIGHT):
   alive()
   a=prior(old[k]['rgb']);b=final(expected[k-LEFT]['rgb'])
   assert np.array_equal(a[:o.Y],b[:o.Y])
   assert np.array_equal(a[o.Y:o.BX,:o.X],b[o.Y:o.BX,:o.X])
   assert np.array_equal(a[o.Y:o.BX,o.X+o.PW:],b[o.Y:o.BX,o.X+o.PW:])
   if not np.array_equal(a[o.Y:o.BX],b[o.Y:o.BX]):images.append(k)
   # Only the caption line and the active portion of the progress bars may differ in the border.
   bottom=np.any(a[o.BX:]!=b[o.BX:],axis=2)
   line=bottom[1910-o.BX:2018-o.BX,320:1650]
   assert line.any()
   line[:]=False
   for center in [1837,1914,1991]:
    row=bottom[center-14-o.BX:center+14-o.BX,2970:3670]
    if row.any() and k not in bars:bars.append(k)
    row[:]=False
   assert not bottom.any(),(k,np.where(bottom)[0].min()+o.BX)
   with Image.open(AIR/'final4k'/f'{k:04}.png') as source:n=annotation(k,source,b)
   if n:corners.append(k)
   now=b[250:1680:3,160:3680:3]
   if before is not None:
    diff=np.abs(now.astype('i2')-before)
    delta.append(dict(k=k,mae=float(diff.mean()),pixels_gt8=int((diff.max(2)>8).sum())))
   before=now.copy()
   row=tab[k]
   pin=cursor(b,k,row)
   curve.append(dict(frame=k,Body=float(row['Body_join']),Wing=float(row['Wing_join']),Gear=float(row['Gear_join']),Olympus=float(row['Olympus_join']),bars=pin,corner_pixels=n))
   if k in [247,272,282,286,292,296,298,300,304,311]:
    nidx=[247,272,282,286,292,296,298,300,304,311].index(k)
    crop=Image.fromarray(b[1770:2065,2810:3690])
    review.paste(crop,(880*(nidx%2),300*(nidx//2)))
    crop=Image.fromarray(b[748:1043,1024:1820])
    zoom.paste(crop,(798*(nidx%2),300*(nidx//2)))
   if k%15==0:log(k,'screening')
   del a,b,now
 assert images==list(range(271,301)),images
 assert corners==list(range(300,313))
 assert bars and min(bars)>=271 and max(bars)<=300
 for key,last in [('Body',298),('Wing',299),('Gear',300),('Olympus',300)]:
  nums=np.array([v[key] for v in curve])
  assert nums[0]==0 and np.min(np.diff(nums))>=0 and np.all(nums<=1)
  assert int(np.where(nums==1)[0][0])+LEFT==last
  assert np.all(np.diff(nums[282-LEFT:297-LEFT])>0)
  if key in ('Wing','Gear'):
   assert np.argmax(np.diff(nums))+1+LEFT==298
   assert np.all(np.diff(nums[282-LEFT:297-LEFT],n=2)<0)
  if key in ('Body','Wing','Olympus'):
   assert np.max([abs(r['bars'][key]['error_px']) for r in curve])<1.45
 motion=[r for r in delta if 283<=r['k']<=296]
 assert len(motion)==14 and min(r['pixels_gt8'] for r in motion)>0
 assert max((r for r in delta if 282<=r['k']<=300),key=lambda d:d['mae'])['k']==298
 review.save(LOOK/'bar-motion.png',compress_level=2)
 zoom.save(LOOK/'frame-and-wing.png',compress_level=2)
 report=dict(text=LINE,unchanged_title=o.TEXT[3].title,decoded_RGB_matches_for_both_sources=LEN,
  title_caption_changed_frames=list(range(LEFT,RIGHT)),other_border_differences=0,main_plate_changed=images,
  chart_changed=bars,focus_frames=corners,stroke_points_verified=3*LEN,frame_samples=curve,central_motion=delta)
 write(Q/'picture.json',report)
 log('verified caption, plate, chart, focus',len(images),len(bars),len(corners))
if __name__=='__main__':check()
