"""Closed-GOP stream copy on each side. Re-encode only the 75-frame centre."""
from base import *
def mid(kind):return BIN/(kind+'-middle'+EXT[kind])
def end(kind,d):return BIN/(kind+'-'+d+EXT[kind])
def output(kind):return V/(kind+EXT[kind])
def clip(cmd,path):
 assert pathok(path).suffix in ('.mp4','.mov') and str(path)==cmd[-1]
 guard(1300,900)
 cmdfile=Q/(path.stem+'.command.json')
 if path.exists():
  assert meta(cmdfile)==cmd
  return
 write(cmdfile,cmd)
 log('generating',path.name,resources())
 run(cmd)
 log('saved',path.name,path.stat().st_size)
def sides(kind):
 assert kind in EXT
 for side,seek,count in [('start',[],LEFT),('end',['-ss',f'{RIGHT/FPS:.9f}'],N-RIGHT)]:
  p=end(kind,side)
  cmd=FF+seek+['-i',str(SRC[kind]),*NOP,'-c:v','copy','-frames:v',str(count),*TS,'-movflags','+write_colr',str(p)]
  clip(cmd,p)
def code(kind):
 assert kind in ('UHD','HD')
 guard(3000 if kind=='UHD' else 2300,1800)
 assert sha(mid('RGB'))==meta(Q/'stage.json')['sha256']
 keys={'UHD':'4k-b','HD':'hd-b'}
 old=meta(WORK/'revision'/(keys[kind]+'.command.json'))
 opts=old[old.index('-vf'):-1]
 assert opts[opts.index('-c:v')+1]==('libx264' if kind=='UHD' else 'h264_nvenc')
 assert opts[opts.index('-force_key_frames')+1]=='0.000000000'
 p=mid(kind)
 cmd=FF+['-i',str(mid('RGB')),*NOP,*opts,str(p)]
 clip(cmd,p)
if __name__=='__main__':
 for task in sys.argv[1:]:
  op,kind=task.split('-')
  if op=='sides':sides(kind)
  elif op=='code':code(kind)
  else:raise ValueError(task)
