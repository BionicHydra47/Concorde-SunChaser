from plates import *
from PIL import Image
def sheet(frames,out,width=768,cols=2):
 h=round(width*9/16)
 dst=Image.new('RGB',(cols*width+8*(cols-1),(h+12)*((len(frames)+cols-1)//cols)-12),(55,55,55))
 for i,info in enumerate(frames):
  k=info if isinstance(info,int) else info[0]
  if isinstance(info,int):im=render(k)
  else:im=frame(k,openim(info[1]))
  dst.paste(im.resize((width,h),Image.Resampling.LANCZOS),(i%cols*(width+8),i//cols*(h+12)))
 dst.save(B/'qa'/out,quality=95,subsampling=0)
def stages():
 sheet([(0,'blueprint/sensorA/0000.png'),(66,'blueprint/sensorA/0066.png'),156,(442,'blueprint/sensorA/0145.png'),(534,'wing/second/native_59.png'),741,1366+75,1723+119,2434+28,2823],'layout.jpg',858,2)
if __name__=='__main__':stages()
