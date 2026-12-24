"""Lossy silent playback copy from the new native RGB frames. Software only."""
from pathlib import Path
import subprocess,sys,json,hashlib
D=Path(__file__).resolve().parent
src=D/'final4k'
n=int(sys.argv[1])
assert 1<=n<=297
name=f'Chase4k-{n:03d}f-silent'
out=D/(name+'.mp4')
assert not out.exists(),out
def sha(path):
    with path.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
for i in range(n):
    p=src/f'{i:04d}.png'
    assert sha(p)==json.loads(p.with_suffix('.json').read_text('utf8'))['sha256'],i
args=['ffmpeg','-hide_banner','-nostdin','-loglevel','error','-n','-hwaccel','none','-threads','2','-framerate','24','-start_number','0','-i',str(src/'%04d.png'),'-frames:v',str(n),'-an','-filter_threads','2','-vf','scale=in_range=full:out_range=limited:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p','-c:v','libx264','-threads','4','-preset','fast','-crf','12','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart',str(out)]
subprocess.run(args,check=True)
proof=subprocess.check_output(['ffmpeg','-hide_banner','-nostdin','-loglevel','error','-hwaccel','none','-threads','2','-i',str(out),'-map','0:v:0','-f','framehash','-hash','sha256','-'],text=True)
rows=[l for l in proof.splitlines() if not l.startswith('#')]
assert '3840x1608' in proof and '1/24' in proof
assert len(rows)==n and len({row.split(',')[-1] for row in rows})==n
assert [int(row.split(',')[2]) for row in rows]==list(range(n))
(D/(name+'.hashes.txt')).write_text(proof,encoding='utf8')
print(out.name, len(rows), out.stat().st_size, sha(out))

