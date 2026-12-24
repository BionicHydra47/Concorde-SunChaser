"""Compare all decoded planes, including chroma. Infinite per-channel PSNR iff samples equal."""
from join import *
def compare(kind):
 guard(2450,1400)
 s=SRC[kind];p=output(kind)
 assert profile(s,N,kind)==profile(p,N,kind)
 rgb=kind=='RGB';pix='gbrp' if rgb else 'yuv420p'
 stats=Q/f'{kind}-decoded.log'
 vf=f'[0:v:0]format={pix},settb=1/24[a];[1:v:0]format={pix},settb=1/24[b];[a][b]psnr=stats_file=qa/{stats.name}:stats_version=2[out]'
 cmd=FF+['-i',str(s),'-threads','3','-i',str(p),'-an','-map_metadata','-1','-map_chapters','-1','-filter_complex',vf,'-map','[out]','-vsync','0','-threads','1','-f','null','-']
 log('Decoding pair',kind,resources())
 if not stats.exists():
  write(Q/f'{kind}-decode.command.json',cmd)
  run(cmd)
 records=[dict(z.split(':') for z in ln.split()) for ln in read(stats).splitlines() if ln.startswith('n:')]
 assert len(records)==N and [int(r['n'])-1 for r in records]==list(range(N))
 planes=['psnr_'+q for q in ('rgb' if rgb else 'yuv')]
 changed=[]
 for k,row in enumerate(records):
  same=all(row[key]=='inf' for key in planes)
  assert same==(row['psnr_avg']=='inf')
  if not same:changed.append(k)
 assert changed==list(range(LEFT,RIGHT)),(changed[:12],changed[-12:],len(changed))
 report=dict(kind=kind,pixel_format=pix,planes=planes,frame_count=N,decoded_equal_outside=N-LEN,decoded_changes_outside=0,changed=changed,stats=stats.name,stats_sha256=sha(stats))
 write(Q/f'{kind}-decode.json',report)
 log(kind,len(changed),'changed frames (only 238..312),',N-LEN,'unchanged decodes')
if __name__=='__main__':
 for kind in sys.argv[1:]:compare(kind)
