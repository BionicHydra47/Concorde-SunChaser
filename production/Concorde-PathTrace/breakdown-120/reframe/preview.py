"""Review board. For in-progress checks only, optionally allow the camera pilots."""
from opening import *
def plate(k,permit=False):
 p=path(k)
 if not p.is_file() and permit:
  if 90<=k<149:p=R/'assembly/tele-choice'/f'K-{k}.png'
  elif 149<=k<238:p=R/'science/proof'/f'{k-149:02d}.png'
  elif 416<=k<475:p=R/'winglink/test4k'/f'{k-416:04d}.png'
 with Image.open(p) as src:return frame(k,src.convert('RGB'),rough=permit)
def sheet(keys,target,columns=3,w=750,pilot=False):
 h=round(w*9/16);a=Image.new('RGB',(columns*(w+8)-8,(h+8)*((len(keys)+columns-1)//columns)-8),(48,55,63))
 for i,k in enumerate(keys):
  im=plate(k,pilot)
  a.paste(im.resize((w,h),Image.Resampling.LANCZOS),((w+8)*(i%columns),(h+8)*(i//columns)))
 a.save(Q/target,quality=96,subsampling=0)
if __name__=='__main__':
 sheet([0,15,45,75,119,149,185,213,238,268,282,300,323,365,409,420,434,458,495,550],'blocking.jpg',3,730,True)
