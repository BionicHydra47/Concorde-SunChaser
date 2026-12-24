"""Implement the screening note at frames 313..415 only. Leave earlier media intact.
Both ends of the correction are verified IDR frames. Preserve sound and decoded pictures
outside this span; verify all other underlying exposures are identical to the approved cut.
"""
from finish_cut import *
import opening as o
from qc_cut import framehashes
from soundtrack import pcm
FIRST=WORK/'act';PASS=WORK/'show';BIN=WORK/'revision'
BIN.mkdir(exist_ok=True)
LEFT=313;RIGHT=416;SPAN=RIGHT-LEFT
def prepare(hd):
 n=name(hd)
 orig=FIRST/f'head-{n}.mp4'
 fmt=profile(orig,CUT,hd)
 for side,opt,cap in [('a',[],LEFT),('z',['-ss','%.9f'%(RIGHT/FPS)],CUT-RIGHT)]:
  dst=BIN/f'{n}-{side}.mp4'
  execute(dst,FF+opt+['-i',str(orig),'-map','0:v:0','-map_metadata','-1','-map_chapters','-1','-an','-c:v','copy','-frames:v',str(cap),*TS,'-movflags','+write_colr',str(dst)])
  assert profile(dst,cap,hd)==fmt
 line('Reused compressed sections verified: '+n)
def interval():
 parts=[v for v in (ACT/'input.ffconcat').read_text('utf8').splitlines() if v.startswith("file '")]
 lines=['ffconcat version 1.0']
 seen=[]
 for row in parts:
  p=Path(row[6:-1])
  j=read(p.with_suffix('.json'))
  if j['start']<LEFT or j['start']>=RIGHT:continue
  assert stamp(p)==j['sha256']
  seen.extend(range(j['start'],j['stop']))
  lines.extend([row,'duration %.9f'%((j['stop']-j['start'])/FPS)])
 assert seen==list(range(LEFT,RIGHT))
 inp=BIN/'roof.ffconcat'
 data='\n'.join(lines)+'\n'
 if not inp.exists():inp.write_text(data,'utf8')
 assert inp.read_text('utf8')==data
 return inp
def encode(hd):
 verify_lock()
 n=name(hd)
 orig=FIRST/f'head-{n}.mp4'
 fmt=profile(orig,CUT,hd)
 p=BIN/f'{n}-b.mp4'
 old=read(orig.with_suffix('.command.json'))
 assert old.count('-force_key_frames')==1 and old.count('-vf')==1
 opts=old[old.index('-vf'):-1]
 assert opts[1]==filt(hd,'sws' if hd else 'zscale')
 opts[opts.index('-force_key_frames')+1]='0.000000000'
 guard(3700,2000,10)
 execute(p,FF+paths(interval())+['-map','0:v:0','-an','-map_metadata','-1','-map_chapters','-1',*opts,str(p)])
 assert profile(p,SPAN,hd)==fmt
 lines=['ffconcat version 1.0']
 for key,cap in [('a',LEFT),('b',SPAN),('z',CUT-RIGHT)]:
  f=BIN/f'{n}-{key}.mp4'
  assert profile(f,cap,hd)==fmt
  lines+=["file '"+f.as_posix()+"'",'duration %.9f'%(cap/FPS)]
 inp=BIN/(n+'.ffconcat');data='\n'.join(lines)+'\n'
 if not inp.exists():inp.write_text(data,'utf8')
 assert inp.read_text('utf8')==data
 dest=head(hd)
 execute(dest,FF+paths(inp)+['-map','0:v:0','-map_metadata','-1','-map_chapters','-1','-an','-c:v','copy',*TS,'-movflags','+write_colr',str(dest)])
 assert profile(dest,CUT,hd)==fmt
 write_json(dest.with_suffix('.profile.json'),dict(first=fmt,continuation=profile(tail(hd),N-CUT,hd)))
 join(hd)
 if hd:teaser()
def match():
 verify_lock()
 original=read(PASS/'exposures.json')
 output=read(SHOW/'exposures.json')
 def changes(a,b):
  assert len(a)==len(b)==N
  return [k for k in range(N) if a[k]!=b[k]]
 def base(m):return {k:v for k,v in m.items() if k!='rgb'}
 assert not changes(list(map(base,original)),list(map(base,output)))
 rgbdiff=changes(original,output)
 assert rgbdiff==list(range(LEFT,RIGHT)),rgbdiff
 assert stamp(A/'EDL.csv')==stamp(Q/'first-pass/EDL.csv')
 def caps(p):return [z for z in csv.reader(p.open(encoding='utf-8-sig'))]
 a,b=caps(Q/'first-pass/captions.csv'),caps(A/'captions.csv')
 assert len(a)==len(b)
 target=[(q,t) for q,t in zip(a,b) if q!=t]
 assert len(target)==1 and target[0][1][0]==smpte(LEFT)
 assert b[5][2]==o.TEXT[4].line
 assert '拉远' in o.TEXT[4].line and '右下角' in o.TEXT[4].line and '推向日冕' in o.TEXT[4].line
 for n in ['Mix.wav','FX.wav']:assert stamp(A/n)==read(PASS/'lock.json')[(A/n).relative_to(P).as_posix()]
 assert np.array_equal(pcm(PASS/MOVIE),pcm(SHOW/MOVIE))
 assert np.array_equal(pcm(PASS/MOBILE),pcm(SHOW/MOBILE))
 assert np.array_equal(pcm(FIRST/EXCERPT),pcm(ACT/EXCERPT))
 check={}
 for fn,w,h in [('mobile.frames',1920,1080),('software.frames',3840,2160)]:
  dif=changes(framehashes(PASS/fn,N,w,h),framehashes(SHOW/fn,N,w,h))
  assert all(LEFT<=j<RIGHT for j in dif) and 338 in dif and 405 in dif,(len(dif),dif[:2],dif[-2:])
  check[fn]=dict(changed=len(dif),first=dif[0],last=dif[-1],out_of_scope=0)
 # Compare the two editorial composites as pixels, not just the code revision.
 # Visible changes must be confined to the new lower caption or the short marker.
 from picture_check import sample
 x=0;affected_top=[]
 p0=PASS/MOV;p1=SHOW/MOV
 def window(p):
  cmd=FF+['-ss','%.9f'%(LEFT/FPS),'-i',str(p),'-frames:v',str(SPAN),'-map','0:v:0','-an','-pix_fmt','rgb24','-threads','1','-vsync','0','-f','rawvideo','pipe:1']
  return sp.Popen(cmd,stdout=sp.PIPE)
 with window(p0) as u,window(p1) as v:
  for k in range(LEFT,RIGHT):
   def rgb(proc,verify):
    b=proc.stdout.read(3840*2160*3)
    assert sig(b)==verify
    return np.frombuffer(b,dtype='u1').reshape(2160,3840,3)
   t=rgb(u,original[k]['rgb']);s=rgb(v,output[k]['rgb'])
   assert np.array_equal(t[:o.Y],s[:o.Y])
   assert np.array_equal(t[o.BX:,:304],s[o.BX:,:304])
   assert np.array_equal(t[o.BX:,2540:],s[o.BX:,2540:])
   assert not np.array_equal(t[o.BX:],s[o.BX:])
   if not np.array_equal(t[o.Y:o.BX],s[o.Y:o.BX]):
    affected_top.append(k)
    xy,w,h=o.nozzle_marks()[k];cx,cy=o.pos(*xy)
    x0=round(o.X+cx-w-12);x1=round(o.X+cx+w+12)
    y0=round(o.Y+cy-h-12);y1=round(o.Y+cy+h+12)
    assert np.array_equal(t[o.Y:y0],s[o.Y:y0]) and np.array_equal(t[y1:o.BX],s[y1:o.BX])
    assert np.array_equal(t[y0:y1,:x0],s[y0:y1,:x0]) and np.array_equal(t[y0:y1,x1:],s[y0:y1,x1:])
   x+=1
  assert u.wait()==v.wait()==0
 assert x==SPAN and affected_top==list(range(398,411)),affected_top
 note=dict(screened=stamp(PASS/MOVIE),final=stamp(SHOW/MOVIE),frame_count=N,unchanged_underlying_exposures=True,unchanged_edit=True,
           new_caption=o.TEXT[4].line,old_caption=target[0][0][2],caption_range=[LEFT,RIGHT-1],marker_first_frame=[398,408],
           actual_in_picture_changes=affected_top,pixels_outside_caption_and_marker_changed=0,decoded_audio_unchanged=True,
           compared_output=check,unchanged_rgb_frames=N-SPAN)
 write_json(SHOW/'revision.json',note)
 print(note)
if __name__=='__main__':
 ops={'prepare':lambda:[prepare(h) for h in [True,False]],'hd':lambda:encode(True),'uhd':lambda:encode(False),'match':match}
 assert len(sys.argv)>1 and all(k in ops for k in sys.argv[1:])
 for k in sys.argv[1:]:ops[k]()
