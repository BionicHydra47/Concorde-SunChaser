"""Validate native ingress, exit, absolute shot continuity and text exposure."""
from film import *
from PIL import ImageDraw,ImageFont
import csv
DATA=HOME/'audit'
def rgb(p):return np.asarray(read_rgb(p,(W,H)))
def pic(kind,i):return OUT[kind]/('%04d.png'%i)
def record_of(f):return json.loads((f.parent/'info'/f.with_suffix('.json').name).read_text('utf8'))
def scalar(a):return float(np.mean(a))
def mini(im):return np.asarray(im.resize((480,201),Image.Resampling.BOX),dtype='i2')
def compare(a,b):
 d=abs(a.astype('i2')-b.astype('i2'))
 return {'avg_abs_rgb':scalar(d),'peak_abs':int(d.max()),'different_pixels':int(np.any(d,axis=2).sum())}
def align_limb(im0,im1,nom):
 result=measure.relative_limb(im0,im1,np.asarray(nom))
 for k in ('center_delta_px','distance_px','radius_delta_px'):
  result[k]*=SCALE
 return result
def validate(kind):
 dest=OUT[kind]
 count={'strip':235,'print':91}[kind]
 files=list(sorted(dest.glob('*.png')))
 assert files==[pic(kind,j) for j in range(count)]
 with (DATA/(kind+'-frames.csv')).open('w',encoding='utf8',newline='') as out:
  writer=csv.writer(out);writer.writerow(['frame','luma','stddev','delta','rgb_sha256','file_sha256'])
  rows=[];deltas=[];lums=[];small=None;ids=set()
  for idx,p in enumerate(files):
   im=read_rgb(p,(W,H));row=record_of(p)
   assert row['idx']==idx and row['kind']==kind
   assert row['size']==[W,H] and row['shader']==hashlib.sha256(shader(kind).encode()).hexdigest()
   assert row['stock']==digest(HOME/'stock.py')
   assert row['sha256']==digest(p) and row['rgb_sha256']==hashlib.sha256(im.tobytes()).hexdigest(),p
   assert row['rgb_sha256'] not in ids,('duplicate',p);ids.add(row['rgb_sha256'])
   arr=mini(im)
   delta=0. if small is None else scalar(abs(arr-small))
   small=arr;lum=measure.lum(arr);value=scalar(lum);sigma=float(lum.std())
   assert value>3 and sigma>6,(idx,value,sigma)
   if idx and kind=='print' and idx>31:assert delta<9,(idx,delta)
   if idx and kind=='strip' and idx>222:assert delta<8,(idx,delta)
   if rows:assert row['inputs']==rows[0]['inputs']
   rows.append(row);deltas.append(delta);lums.append(value)
   writer.writerow([idx,round(value,4),round(sigma,4),round(delta,5),row['rgb_sha256'],row['sha256']])
  for x,sha in rows[0]['inputs'].items():assert digest(HOME.parent/x)==sha
 check=dict(size=[W,H],fps=24,count=count,independent_rgb_sha256=len(ids),bytes=sum(p.stat().st_size for p in files),min_brightness=min(lums),max_brightness=max(lums),max_delta=max(deltas),peak_changes={int(i):deltas[i] for i in np.argsort(deltas)[-7:][::-1]},source_sha256=rows[0]['inputs'],glsl=rows[0]['shader'],stock=rows[0]['stock'],gpu=rows[0]['gpu'])
 if kind=='strip':
  a=rgb(files[0]); b=rgb(files[-1]); c=rgb(CLEAN/'F1440.png')
  fit=measure.disk(a,[*entry[:2],368.],16.)
  check['entry_limb_px']=fit['center_radius']*SCALE
  check['lens_delta_before_17']=compare(rgb(files[14]),rgb(files[15]))
  assert check['lens_delta_before_17']['avg_abs_rgb']<11
  proof=geo.strip_proof(params('strip'))
  check['extents_px']=np.min([r['margin_x_y_perfs_px'] for r in proof['rows']],axis=0)*SCALE
  assert min(check['extents_px'])>3.15
  check['against_clean']=align_limb(b,c,head)
  assert check['against_clean']['distance_px']<.75 and abs(check['against_clean']['radius_delta_px'])<.75
  columns=[]
  for p in files[-12:]:
   left=np.median(measure.lum(rgb(p)[:,:960]),axis=0)
   columns.append(float(np.max(abs(left[9:]-left[:-9]))))
  check['left_gate_max_delta_9px']=max(columns)
  assert max(columns)<4.5
 else:
  a=rgb(files[0]);b=rgb(SUN/'final4k/0263.png')
  check['entry']=compare(a,b)
  assert check['entry']['different_pixels']==0
  check['corner_guards_px']=np.min([np.r_[x['plane_margin_ink_screen_tape_px'],x['moon_margin_ink_screen_tape_px']] for x in geo.print_proof(params('print'))['rows'][:91]],axis=0)*SCALE
  assert min(check['corner_guards_px'])>1
  assert lums[-1]>=.93*lums[-30] and lums[-1]>55
 record(DATA/(kind+'-QC.json'),check)
 print('PASS',kind,max(deltas),min(lums),check.get('against_clean'),flush=True)
 return check
def seams():
 report={}
 for front,back,nom,key in [(PORT,pic('strip',0),[*entry[:2],368.],'port'),(pic('strip',234),SUN/'final4k/0000.png',head,'sun')]:
  if not(front.exists() and back.exists()):continue
  a,b=rgb(front),rgb(back)
  align=align_limb(a,b,nom)
  report[key]={'from':str(front.relative_to(HOME.parent)),'to':str(back.relative_to(HOME.parent)),'input_sha256':digest(front),'output_sha256':digest(back),'comparison':compare(a,b),'limb':align}
  print(key,report[key])
 record(DATA/'seams.json',report)
 return report
def board(kind,samples=None):
 if not samples:samples=([0,4,8,12,16,22,29,37,47,56,69,82,98,115,137,157,170,182,195,204,215,221,228,234] if kind=='strip' else [0,5,9,12,15,18,22,25,29,39,62,90])
 files=[n for n in samples if pic(kind,n).exists()]
 count=3;w=578;h=242
 sheet=Image.new('RGB',(count*w,((len(files)+count-1)//count)*(h+23)),(13,22,34))
 draw=ImageDraw.Draw(sheet)
 f1=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',16)
 for j,i in enumerate(files):
  x=j%count*w;y=j//count*(h+23)
  im=read_rgb(pic(kind,i),(W,H))
  sheet.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y))
  draw.text((x+6,y+h+3),'%04d     %05.2f s'%(i,i/24),fill='#f3f3e2',font=f1)
 sheet.save(DATA/(kind+'-contact.jpg'),quality=95,subsampling=0)
def crops(kind):
 spots=([(0,1080,415),(52,190,140),(85,1240,252),(103,1710,740),(161,910,560),(234,1760,410)] if kind=='strip' else [(17,2200,380),(51,1850,460),(83,1890,937),(86,456,635)])
 w,h=1152,530
 im=Image.new('RGB',(w,h*len(spots)))
 for j,(f,x,y) in enumerate(spots):
  a=read_rgb(pic(kind,f),(W,H))
  im.paste(a.crop((x,y,x+w,y+h)),(0,h*j))
 im.save(DATA/(kind+'-detail.png'),compress_level=3)
if __name__=='__main__':
 DATA.mkdir(exist_ok=True)
 for task in sys.argv[1:]:
  if task=='seams':seams()
  elif task=='first':
   board('strip',[int(p.stem) for p in OUT['strip'].glob('*.png') if p.stem.isdigit()])
  else:
   validate(task);board(task);crops(task)
