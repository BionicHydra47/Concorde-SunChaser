"""Evaluate final centre encodes against the exact lossless frame interval in their native BT.709 profiles."""
from cuts import *
def score(kind):
 guard(2250,1500)
 argv=meta(Q/f'{kind}-middle.command.json')
 convert=argv[argv.index('-vf')+1]
 log_file=Q/f'{kind}-quality.log'
 graph='[0:v:0]trim=end_frame=75,settb=1/24,setpts=PTS-STARTPTS[v];[1:v:0]'+convert+',settb=1/24,setpts=PTS-STARTPTS[r];[v][r]psnr=stats_file=qa/'+log_file.name+':stats_version=2:shortest=1[result]'
 cmd=FF+['-ss',f'{LEFT/24:.9f}','-i',str(output(kind)),'-threads','2','-i',str(mid('RGB')),'-filter_complex',graph,'-map','[result]','-an','-vsync','0','-frames:v',str(LEN),'-f','null','-']
 log('checking',kind,resources())
 write(Q/f'{kind}-quality.command.json',cmd)
 run(cmd)
 rows=[dict(pair.split(':') for pair in line.split()) for line in read(log_file).splitlines() if line.startswith('n:')]
 assert len(rows)==LEN and [int(q['n']) for q in rows]==list(range(1,LEN+1))
 report={}
 for plane in ['psnr_avg','psnr_y','psnr_u','psnr_v']:
  values=np.array([float(q[plane]) for q in rows])
  report[plane]=dict(min=float(values.min()),median=float(np.median(values)),frame_min=int(values.argmin())+LEFT)
 assert report['psnr_y']['min']>(40. if kind=='UHD' else 33.)
 write(Q/f'{kind}-quality.json',report);log(report)
if __name__=='__main__':
 for s in ['HD','UHD']:score(s)
