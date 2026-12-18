"""Step4 on actual decoded outputs. Read-only sources; separate independent sign-off before local promotion."""
from common import *
from source_lock import locked,VFX,FILM,LENS
LUMA=np.array([.2126,.7152,.0722],dtype='f')
SAMPLES=tuple(sorted(set([446,670,671,672,773,774,775,776,839,840,1019,1020,1106,1107,1108,1109,1202,1203,1204,1205,1206,1428,1438,1439,1440,1441,1462,1492,1528,1566,1583,1609,1622,1660,1661,1662,1663,1675,1691,1770,1771])))
def sequence(p):
 z=ff('-i',p,*still('-c:v','copy','-f','framehash','-hash','sha256'),'pipe:1').decode().splitlines()
 must('#tb 0: 1/12288' in z and '#dimensions 0: 2560x1072' in z,'Framehash header '+str(p))
 r=[l.split(',') for l in z if l and not l.startswith('#')]
 must(sorted(int(x[2]) for x in r)==list(range(0,N*512,512)) and all(int(x[3])==512 for x in r),'Wrong video timestamps/durations '+str(p))
 return r,z
def faststart(p):
 # Find the actual top-level atoms; do not mistake an AVC data substring for an atom.
 size=p.stat().st_size
 loc={}
 with p.open('rb') as f:
  offset=0
  while offset+8<=size:
   f.seek(offset);n,tag=struct.unpack('>I4s',f.read(8))
   if n==1:n=struct.unpack('>Q',f.read(8))[0]
   if n==0:n=size-offset
   must(n>=8 and offset+n<=size,(p,offset,tag,n))
   loc.setdefault(tag,offset);offset+=n
 must(b'ftyp' in loc and b'moov' in loc and b'mdat' in loc and loc[b'moov']<loc[b'mdat'],str(p)+' no faststart')
def readdec(p,fmt,indices=SAMPLES):
 static={}; all_hash=[]; nb=RGB_BYTES if fmt=='rgb24' else YUV_BYTES
 cmd=[*FF,'-threads','5','-i',str(p),*still('-pix_fmt',fmt,'-threads:v','1','-f','rawvideo'),'pipe:1']
 with sp.Popen(cmd,stdout=sp.PIPE) as r:
  try:
   for f in range(N):
    stop()
    x=r.stdout.read(nb)
    must(len(x)==nb,f'{p}: incomplete decode at F{f:04d}, {len(x)} bytes')
    if f in indices:static[f]=x
    all_hash.append(h(x))
    yield f,x,static,all_hash
   must(not r.stdout.read(1) and r.wait()==0,'Decode produced wrong frame count or exited nonzero')
  except BaseException:
   r.kill();r.wait();raise
def hash_canonical(p,o,re):
 src={}; table=[]; sums={}
 for f,x,src,table in readdec(p,'rgb24'):
  must(table[-1]==o['frames'][f]['rgb24_sha256'],f'Lossless master/source RGB mismatch at F{f:04d}')
  if f in re:
   cut=re[f];s=hashlib.sha256()
  s.update(x)
  if f==cut['last_inclusive']:sums[cut['name']]=s.hexdigest()
  if f%250==0:toolprint(f'Canonical RGB hash F{f:04d}')
 return src,table,sums
def compat_stats(ref,p):
 # First input is decoded canonical RGB24; colour-convert ONCE with exact same filter.
 graph=(f'[0:v]{TO709},settb=1/24,setpts=N,split=2[y1][s1];'
        '[1:v]showinfo=checksum=0,settb=1/24,setpts=N,split=2[y2][s2];'
        '[y2][y1]psnr=stats_file=-:shortest=1,nullsink;[s2][s1]ssim=stats_file=-:shortest=1[out]')
 cmd=[*FF,'-loglevel','info','-nostats','-threads','4','-i',str(ref),'-threads','4','-i',str(p),
       '-filter_complex_threads','4','-filter_complex',graph,'-map','[out]','-an','-fps_mode','passthrough','-threads:v','1','-f','null','pipe:1']
 proc=sp.run(cmd,stdout=sp.PIPE,stderr=sp.PIPE)
 l=proc.stderr.decode(errors='replace')
 must(proc.returncode==0,l[-1800:])
 must(all(v in l for v in ('h264 (High)','2560x1072','time_base: 1/12288','aac (LC)','48000 Hz, stereo','Duration: 00:01:13.83')),l[:2000])
 n=re.findall(r'\bn:\s*(\d+)\s+pts:\s*(\d+)[^\n]*?\bduration:\s*(\d+)',l)
 must([(int(i),int(t),int(d)) for i,t,d in n]==[(i,i*512,512) for i in range(N)],'Wrong decoded output order/PTS')
 must(l.count('fmt:yuv420p sar:1/1 s:2560x1072 i:P')==N,'Broken raster/color format metadata')
 must(l.count('color_range:tv color_space:bt709 color_primaries:bt709 color_trc:bt709')==N,'BT.709 metadata mismatch')
 psnr={};ssim={}
 for ln in proc.stdout.decode().splitlines():
  m={k:float(v) for k,v in re.findall(r'([a-zA-Z_]+):([\d.+\-e]+|inf)',ln)}
  if 'psnr_y' in m:psnr[int(m['n'])-1]=m
  if 'All' in m:ssim[int(m['n'])-1]=m
 must(len(psnr)==len(ssim)==N and set(psnr)==set(ssim)==set(range(N)),'Incomplete full-film metrics')
 return psnr,ssim
def db(v):return round(10*math.log10(255.**2/max(float(v),1e-10)),5)
def quality(o,ps,ss):
 parts=[('full',0,N)]+[(r['name'],r['start'],r['stop_exclusive']) for r in o['segments']]
 l={}
 for name,a,b in parts:
  y=np.array([ps[f]['mse_y'] for f in range(a,b)])
  yu=np.array([ps[f]['mse_avg'] for f in range(a,b)])
  sy=np.array([ss[f]['Y'] for f in range(a,b)])
  s=np.array([ss[f]['All'] for f in range(a,b)])
  l[name]=dict(window_inclusive=[a,b-1],count=b-a,PSNR_Y_dB=db(y.mean()),PSNR_YUV_dB=db(yu.mean()),
       PSNR_Y_worst_dB=db(y.max()),PSNR_Y_worst_frame=int(a+y.argmax()),SSIM_Y_mean=float(sy.mean()),
       SSIM_mean=float(s.mean()),SSIM_Y_worst=float(sy.min()),SSIM_Y_worst_frame=int(a+sy.argmin()))
 q=l['full'];v=l['Camera03-B2-Nearside']
 must(q['PSNR_Y_dB']>43 and q['SSIM_mean']>.975 and v['PSNR_Y_dB']>45,'V03-grade minimum quality gate failed')
 return dict(parts=l,V03_grade_targets_met=q['PSNR_Y_dB']>=48 and q['SSIM_mean']>=.99 and v['PSNR_Y_dB']>=50,
             guide='Matching V03 recipe; thresholds are technical quality floors, not aesthetic scores. Inspect true decoded crops.')
def select(p,filter_,pix):
 select='select='+r'+'.join('eq(n\\,'+str(f)+')' for f in SAMPLES)
 out=ff('-threads','5','-i',p,*still('-vf',select+','+filter_,'-pix_fmt',pix,'-threads:v','1','-f','rawvideo'),'pipe:1')
 b=RGB_BYTES if pix=='rgb24' else YUV_BYTES
 must(len(out)==len(SAMPLES)*b,('Missing decoded samples',len(out),len(SAMPLES)*b))
 base=memoryview(out)
 return {f:base[i*b:(i+1)*b] for i,f in enumerate(SAMPLES)}
def approx(im,guess):
 # On the full-resolution raw raster, fit the largest positive inner limb gradients.
 luma=im@LUMA; x,y,r=map(float,guess)
 theta=np.linspace(0,2*math.pi,360,endpoint=False)
 c=np.cos(theta);s=np.sin(theta)
 rr=r+np.arange(-4.,4.001,.05)
 x=x+rr[None,:]*c[:,None]-.5
 y=y+rr[None,:]*s[:,None]-.5
 ix=np.floor(x).astype(int);iy=np.floor(y).astype(int)
 must(ix.min()>=0 and ix.max()<W-1 and iy.min()>=0 and iy.max()<H-1,'Disk fit expected inside raster')
 a=x-ix;b=y-iy
 vals=(1-b)*((1-a)*luma[iy,ix]+a*luma[iy,ix+1])+b*((1-a)*luma[iy+1,ix]+a*luma[iy+1,ix+1])
 d=vals[:,8:]-vals[:,:-8];rbest=rr[d.argmax(axis=1)]+.2
 A=np.c_[c,s,np.ones(360)]
 use=d.max(axis=1)>6; coeff=np.linalg.lstsq(A[use],rbest[use]-r,rcond=None)[0]
 for i in range(4):
  err=abs(A@coeff-rbest+r);use=(d.max(axis=1)>6)&(err<max(.5,3.5*np.median(err)))
  coeff=np.linalg.lstsq(A[use],rbest[use]-r,rcond=None)[0]
 must(sum(use)>=225,'Too few usable arcs to fit')
 return (np.array(guess)+coeff).tolist()
def img(b):return np.frombuffer(b,np.uint8).reshape(H,W,3)
def yplane(b):return np.frombuffer(b,np.uint8,count=W*H).reshape(H,W)
def pixels(ref,compatible_rgb):
 z={}
 for f in SEAMS:
  a=img(ref[f-1]);b=img(ref[f]);y0=img(compatible_rgb[f-1]);y1=img(compatible_rgb[f])
  d=lambda u,v:float(np.abs(u.astype('f')-v).mean())
  z[str(f)]={'frames':[f-1,f],'timecode':tc(f),'source_RGB_MAE_8bit':d(a,b),'decoded_MP4_RGB_MAE_8bit':d(y0,y1),
         'source_Y_before_after':[float((r@LUMA).mean()) for r in (a,b)],
         'decoded_Y_before_after':[float((r@LUMA).mean()) for r in (y0,y1)]}
 window=read(LENS/'seam-F1204-F1205.json');g=window['second']
 h0=read(VFX/'frames'/'F1440.json')['camera']
 for a,guess in [(1205,[*g['center_px_top'],g['radius_px']]),(1440,[*h0['moonXY'],h0['radius']])]:
  z2={}
  for k,v in [('canonical',ref),('compatible',compatible_rgb)]:
   r=[approx(img(v[f]),guess) for f in (a-1,a)]
   z2[k]={'xyR_each':r,'delta_center_px':float(np.linalg.norm(np.subtract(*r)[:2])),'delta_radius_px':abs(r[0][2]-r[1][2])}
  must(z2['canonical']['delta_center_px']<.5 and z2['canonical']['delta_radius_px']<.5,('Native seam disk mismatch',a,z2))
  z[str(a)]['fitted_disk']=z2
 must(ref[1661]==ref[1662] and not any(ref[1771]),'Freeze or black failed')
 must(int(img(compatible_rgb[1771]).max())==0,'Compatibility stream final RGB not black')
 return z
def optical_scores(a,b):
 z={}
 for f in (1440,1492,1566,1583,1622,1661):
  aa=yplane(a[f]);bb=yplane(b[f])
  c=read(VFX/f'frames/F{f:04d}.json')['camera']; x,y=map(float,c['moonXY']);r=c['radius']
  xx=np.arange(W)[None,:]+.5;yy=np.arange(H)[:,None]+.5
  d=np.hypot(xx-x,yy-y)
  zones={'outer_silk':(d>1.07*r)&(d<2.1*r)&(aa>24), 'inner_detail':(d>.97*r)&(d<1.07*r),
        'dark_sky':(d>1.7*r)&(aa<=35),'moon_dark':(d<.85*r)&(aa<=40)}
  e=bb.astype('i2')-aa
  z[str(f)]={}
  for k,mask in zones.items():
   v=e[mask].astype('f')
   must(len(v)>1024,(f,k))
   z[str(f)][k]={'n':int(len(v)),'luma_mae':float(abs(v).mean()),'luma_error_p99':float(np.percentile(abs(v),99)),
       'luma_PSNR_dB':db((v*v).mean()),'luma_signed_bias':float(v.mean())}
  must(z[str(f)]['dark_sky']['luma_mae']<1.3 and z[str(f)]['outer_silk']['luma_mae']<2.1,('Dark/corona codec degradation',f,z[str(f)]))
 return z
def boards(out,a,b):
 gray=(170,186,200);white=(237,242,247);acc=(130,207,221)
 ft=lambda n:ImageFont.truetype('C:/Windows/Fonts/seguisb.ttf',n)
 cn=lambda n:ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
 def cap(d,x,y,t):d.text((x,y),t,font=ft(22),fill=acc)
 def paste(o,t,f,x,y,size):
  im=Image.frombytes('RGB',(W,H),t[f])
  o.paste(im.resize(size,Image.Resampling.LANCZOS),(x,y))
 w=400;h=168;dx=414;dy=231
 board=Image.new('RGB',(1669,82+dy*len(SEAMS)),(13,20,29));d=ImageDraw.Draw(board)
 d.text((14,17),'协和逐日 · 终稿接点 / 真实解码',font=cn(30),fill=white)
 d.text((14,56),'每行：左两格无损母版，右两格为兼容 MP4。帧号及 24fps 原片绝对时码。',font=cn(17),fill=gray)
 for i,f in enumerate(SEAMS):
  sy=82+i*dy
  for j,(m,k) in enumerate([(a,f-1),(a,f),(b,f-1),(b,f)]):
   x=14+j*dx;paste(board,m,k,x,sy,(w,h));cap(d,x,sy+h+6,f'{"RGB" if j<2 else "709"}   F{k:04d}   {tc(k)}')
 board.save(out/'cuts-native-vs-delivery.png',compress_level=2)
 s=[(1440,'corona-ray'),(1566,'nose-bead'),(1622,'tail-rebound'),(1661,'golden-frame')]
 slab=Image.new('RGB',(1118,79+294*len(s)),(13,20,29));dd=ImageDraw.Draw(slab)
 dd.text((14,16),'Camera03 · 未放大的 1:1 比较',font=cn(28),fill=white)
 dd.text((14,56),'左无损 RGB，右普通播放 MP4。用于检查暗部、日冕细丝和光学边缘。',font=cn(17),fill=gray)
 for i,(f,l) in enumerate(s):
  k=read(VFX/f'frames/F{f:04d}.json');mx,my=k['camera']['moonXY'];bx,by=k['bead']['bead_x'],k['bead']['bead_y']
  xx,yy=(bx-275,by-128) if l in ('nose-bead','tail-rebound') else ((mx-125,my+10) if l=='golden-frame' else (mx-525,my-40))
  x=int(np.clip(xx,0,W-538));y=int(np.clip(yy,0,H-250));box=(x,y,x+538,y+250)
  sy=82+i*294
  for j,z in enumerate([a,b]):
   x0=14+j*552
   slab.paste(Image.frombytes('RGB',(W,H),z[f]).crop(box),(x0,sy))
   cap(dd,x0,sy+253,f'{"RGB" if j==0 else "709"}   F{f:04d}   {tc(f)}   {l}')
 slab.save(out/'camera-dark-detail-1to1.png',compress_level=2)
def report(out,o,summary):
 doc=summary['compatibility']; q=summary['quality']['parts']['full']; c=summary['quality']['parts']['Camera03-B2-Nearside']
 se=summary['seams'];a=read(REVIEW/'audio.json')
 lines=['# 协和逐日 · VNext04','','[普通播放器版](Concorde-VNext04.mp4) · [无损 RGB 母版](Concorde-VNext04-Lossless-RGB.mp4) · [技术 QC](QC.json)','',
        f'2560×1072，24 fps，1,772 帧，1:13.833。兼容版 {doc["bytes"]/1e6:.2f} MB，H.264 High / BT.709 / AAC 立体声。',
        '逐像素无损的是 RGB 母版，不是会做 BT.709 4:2:0 转码的兼容版。RGB 母版可能需要软件解码。两份均使用 VNext02 原始 AAC。',
        '', '## 看这几处','',
        '- F0774→0775（00:00:32:07）：机身完整越过偏食细丝后切到追影；不是溶接。',
        '- F1107→1108（00:00:46:04）：追影末段贴住 ROOF8 尺寸和方向，进入机背观测窗。',
        '- F1204→1205（00:00:50:05）：B-Refined 冷白穿瞳到原生胶片。',
        '- F1439→1440（00:01:00:00）：胶片黑框与齿孔退尽，进入 Camera03 B2。',
        '- F1661→1662（00:01:09:06）：黄金同框以原生 RGB 定格到相纸。F1771 全黑。',
        '', '[无损元帧和兼容版接点对照](cuts-native-vs-delivery.png) · [暗部与日冕 1:1 对照](camera-dark-detail-1to1.png)',
        '', '## 验证','',
        '- RGB 母版 1772 张全部解码并与原生输入 SHA-256 逐帧一致。F0000–0637 与 VNext01 无损归档逐像素一致。',
        f'- 两份 AAC 均原包直封：{a["packets"]:,} 包，压缩包、时戳、附加参数和完整 PCM 一致。F0446 点火峰与 F0671 飞越时码不变。',
        f'- 兼容版逐帧解码与相同 BT.709 变换的源画面比较，亮度 PSNR {q["PSNR_Y_dB"]:.2f} dB、SSIM {q["SSIM_mean"]:.5f}；Camera03 亮度 PSNR {c["PSNR_Y_dB"]:.2f} dB。',
        f'- F1204→1205 源帧月心／半径差 {se["1205"]["fitted_disk"]["canonical"]["delta_center_px"]:.3f} / {se["1205"]["fitted_disk"]["canonical"]["delta_radius_px"]:.3f} px；F1439→1440 {se["1440"]["fitted_disk"]["canonical"]["delta_center_px"]:.3f} / {se["1440"]["fitted_disk"]["canonical"]["delta_radius_px"]:.3f} px。',
        '- 5K RGB48 关键母帧和扩展视场保留在 Phase 2 vfx-final/masters5k，影院交片不是全片 5K。',
        '- 本机逐帧解码、像素/时间轴与关键接点抽样检查，未进行正常速度的整片同步视听。仅供本机私人审片。',
        '', '[逐帧归档](source-frames.json) · [逐帧编码比较](per-frame.csv) · [来源和署名](CREDITS.txt)']
 (out/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf-8-sig')
 old=(V/'release-vnext03'/'delivery'/'CREDITS.txt').read_text('utf-8-sig')
 text=('CONCORDE 001 | VNext04 | Private local copy, not for distribution.\n\n'
  'Camera03 #15: art-directed CGI B2. Its procedural corona, covering aircraft, lens, diffusion, and wake are rendered locally, not historical footage. '
  '#14 native film uses matching F1440 air-wide/5K source; #16 native photograph freezes F1661. Legacy eclipse plate used in initial observation look or reference: '
  'ESO/P. Horálek, La Silla 2019-07-02, eso1912m, CC BY 4.0, https://creativecommons.org/licenses/by/4.0/ ; '
  'https://www.eso.org/public/images/eso1912m/ . Reframed/graded/composited with CGI. Not an astronomical ephemeris.\n\n')
 (out/'CREDITS.txt').write_text(text+old[old.index('Selected 05:'):],encoding='utf8')
def run(ver):
 ver=scope(ver)
 must(ver.parent==C and ver.name.startswith('attempt-'),'Not a conform attempt')
 enc=read(ver/'ENCODED.json');ready=ver/'ready';qf=ready/'QC.json'
 must(not qf.exists() and not DELIVERY.exists(),'QC or delivery already exists')
 sha_lock=enc['source_lock_sha256'];o=locked(sha_lock)
 q=ready/CANON;p=ready/COMPAT
 for j in (q,p):
  diffwhere(file(j),enc['mp4s'][j.name],'Encoded file changed')
  faststart(j);sequence(j)
  diffwhere(audio_check(j),o['source_audio'],j.name+' AAC differs')
 start=time.perf_counter()
 sample,sums,by=hash_canonical(q,o,{r['start']:r for r in o['segments']})
 diffwhere(by,enc['raw_rgb24_stream_sha256_by_segment'],'Segment RGB24 concat hashes')
 ps,ss=compat_stats(q,p)
 Q=quality(o,ps,ss);toolprint(Q['parts']['full'])
 pdec={};pt=[]
 for f,x,pdec,pt in readdec(p,'yuv420p'):
  if f%250==0:toolprint(f'Compatible YUV hash F{f:04d}')
 yy=np.frombuffer(pdec[1771],dtype=np.uint8);must(np.all(yy[:W*H]==16) and np.all(yy[W*H:]==128),'Final BT.709 black')
 compat_rgb=select(p,TORGB,'rgb24')
 sr=select(q,TO709,'yuv420p')
 z=pixels(sample,compat_rgb)
 opt=optical_scores(sr,pdec)
 boards(ready,sample,compat_rgb)
 summary=dict(picture_count=N,fps=24,dimensions=[W,H],audio_exact=True,video_timescale=12288,first_PTS=0,last_PTS=(N-1)*512,step_and_duration_ticks=512,seconds=N/24,
    canonical={**file(q),'path':str(DELIVERY/CANON),'verified_candidate_path':str(q),'lossless_RGB24':True,'decoded_exact_count':N,'protected_archive_exact_frames':638},
    compatibility={**file(p),'path':str(DELIVERY/COMPAT),'verified_candidate_path':str(p),'BT709_limited':True,'AVC_High':True,'video_profile':enc['profile'],'lossless_RGB24':False,'decoded_count':N},
    audio=o['source_audio'],quality=Q,seams=z,camera03_regions=opt,segments=o['segments'],rgb24_concat_sha256_by_segment=by,
    input_lock_sha256=sha_lock,end_black=True,freeze_photo_RGB_exact=True,test='No normal-speed synchronized playback was performed.',
    qc_wall_seconds=time.perf_counter()-start)
 for z in (q,p):diffwhere(file(z),enc['mp4s'][z.name],'Encoded file changed while auditing')
 diffwhere(sha(C/'input-lock.json'),sha_lock,'Input lock changed while auditing')
 rows=[]
 for f,r in enumerate(o['frames']):
  rr=r.copy();rr.update(decode_canonical_rgb24_sha256=sums[f],decode_compatible_yuv420p_sha256=pt[f]);rows.append(rr)
 dump(ready/'source-frames.json',dict(count=N,dimensions=[W,H],fps=24,segments=o['segments'],frames=rows))
 with (ready/'per-frame.csv').open('x',encoding='utf-8-sig',newline='') as fd:
  wr=csv.writer(fd);wr.writerow(['frame','tc','pts_12288','PSNR_Y','PSNR_YUV','SSIM_Y','SSIM','canonical_rgb24_sha256','compatible_yuv420p_sha256'])
  for f in range(N):wr.writerow([f,tc(f),f*512,ps[f]['psnr_y'],ps[f]['psnr_avg'],ss[f]['Y'],ss[f]['All'],sums[f],pt[f]])
 report(ready,o,summary)
 dump(qf,summary)
 toolprint('TECHNICAL QC '+sha(qf)+' ready for independent inspection, not promoted: '+str(ready))
def promote(run,tech,ind,indsha):
 # Root must give distinct approval to promote these sealed files after independent QC.
 r=scope(run)
 must(r.resolve().parent==C and r.name.startswith('attempt-') and r.resolve().is_relative_to(C) and not DELIVERY.exists(),r)
 rd=r/'ready'; p=scope(ind,P/'independent')
 must(sha(p)==indsha and sha(rd/'QC.json')==tech,'Approval fingerprints differ')
 j=read(rd/'QC.json');m=read(r/'ENCODED.json')
 must(j['picture_count']==N and j['audio_exact'] and j['freeze_photo_RGB_exact'] and j['end_black'], 'Incomplete QC')
 must(all(file(rd/k)==m['mp4s'][k] for k in (CANON,COMPAT)), 'MP4 changed')
 diffwhere(sha(C/'input-lock.json'),j['input_lock_sha256'],'Conform lock altered')
 dump(rd/'promotion.json',dict(technical_QC_sha256=tech,independent_proof=file(p),promoted_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
       files={k:{**file(rd/k),'path':str(DELIVERY/k)} for k in (CANON,COMPAT)},delivery_directory=str(DELIVERY)))
 # Same-volume atomic move, never replace an existing delivery.
 must(rd.resolve().is_relative_to(C) and DELIVERY.resolve().parent==R and not DELIVERY.exists(),'Unsafe promotion path')
 os.rename(rd,DELIVERY)
 for k in (CANON,COMPAT):diffwhere(sha(DELIVERY/k),m['mp4s'][k]['sha256'],'Final local artifact '+k)
 toolprint('LOCAL DELIVERY '+str(DELIVERY))
if __name__=='__main__':
 must(not sys.flags.optimize,'Do not disable validations')
 if len(sys.argv)==3 and sys.argv[1]=='--verify':run(Path(sys.argv[2]))
 elif len(sys.argv)==6 and sys.argv[1]=='--promote-local-with-go':
  promote(Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4]),sys.argv[5])
 else:print('Use --verify <absolute attempt path> or after all QC and root go --promote-local-with-go <attempt> <QC SHA> <independent proof path> <proof SHA>')
