from ignition import *
def review(sub,requested,cell=(425,178),cols=4):
 srcs=[]
 for root in sub.split(','):
  for f in (D/root).glob('*.png'):
   if f.stem.isdecimal():srcs.append(f)
 lookup={int(p.stem):p for p in srcs};ns=[i for i in requested if i in lookup]
 assert ns
 w,h=cell
 grid=Image.new('RGB',(w*cols,(h+20)*math.ceil(len(ns)/cols)),(9,14,19))
 d=ImageDraw.Draw(grid)
 for j,i in enumerate(ns):
  im=Image.open(lookup[i]);x=j%cols*w;y=j//cols*(h+20)
  grid.paste(im.resize(cell,Image.Resampling.LANCZOS),(x,y))
  d.text((x+4,y+h+2),f'F{i:03}    {i/24:.3f}s',fill=(255,236,210))
 grid.save(D/f'{sub.split(",")[0]}-contact.jpg',quality=95,subsampling=0)
def detail(sub,ids):
 pieces=[]
 for n in ids:
  q=D/sub/f'{n:04}.png'
  if not q.exists():continue
  im=Image.open(q)
  pieces.append(im.crop((1100,241,1810,656)))
 sheet=Image.new('RGB',(1420,415*math.ceil(len(pieces)/2)))
 for i,im in enumerate(pieces):sheet.paste(im,((i%2)*710,(i//2)*415))
 sheet.save(D/f'{sub}-detail.jpg',quality=97,subsampling=0)
if __name__=='__main__':
 sub=sys.argv[1]
 review(sub,list(range(178)))
 if len(sys.argv)>2:detail(sub.split(',')[0],list(map(int,sys.argv[2].split(','))))
