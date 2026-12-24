from pathlib import Path
import subprocess as sp
from PIL import Image,ImageDraw,ImageFont
D=Path(__file__).resolve().parent
V=D.parents[1]/'vnext/release-vnext04/delivery/Concorde-VNext04.mp4'
E=D.parent/'out/Concorde-001-Breakdown-4K.mp4'
def sheet(src,name,indices,ncol,w,h):
 picks=sorted(indices)
 im=Image.new('RGB',(ncol*(w+3),(h+30)*((len(picks)+ncol-1)//ncol)),(18,22,27));d=ImageDraw.Draw(im)
 filt='select='+'+'.join('eq(n\\,%s)'%k for k in picks)+f',scale={w}:{h}:flags=area,format=rgb24'
 f=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf',18)
 with sp.Popen(['ffmpeg','-v','error','-threads','3','-filter_threads','2','-t',str((picks[-1]+2)/24),'-i',str(src),'-an','-vf',filt,'-vsync','0','-c:v','rawvideo','-threads','1','-f','rawvideo','-'],stdout=sp.PIPE) as p:
  for j,k in enumerate(picks):
   pic=Image.frombytes('RGB',(w,h),p.stdout.read(w*h*3))
   x,y=(j%ncol)*(w+3),(j//ncol)*(h+30)
   im.paste(pic,(x,y)); d.text((x+5,y+h+3),f'F{k:04}   {k/24:05.2f}',fill='#ffa765',font=f)
  assert p.wait()==0
 im.save(D/name,quality=94,subsampling=0)
if __name__=='__main__':
 sheet(V,'film.jpg',list(range(0,220,30))+[222,238,254,268,280,290,300,310,320,332,345,360,382,400,420,442,446,520,603,702,800,886,985,1048,1107,1162,1230,1322,1470,1510,1572,1661],4,408,171)
