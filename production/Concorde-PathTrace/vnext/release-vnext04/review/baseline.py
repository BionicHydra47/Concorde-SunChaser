"""Phase 1 | offline read-only source audit. Write only inside the new review folder."""
import hashlib,json,sys,struct,subprocess as sp
from pathlib import Path
import numpy as np
from PIL import Image
D=Path(__file__).resolve().parent
V=D.parents[1]; R=D.parent
assert D==(Path(__file__).resolve().parents[4] / 'Concorde-PathTrace/vnext/release-vnext04/review')
P=V.parent
OLD=r'LEGACY_PROJECT/Concorde-PathTrace'
V01=V/'edit/screening-vnext01'; V02=V/'edit/screening-vnext02'; V03=V/'release-vnext03'
FFV=V01/'Concorde-VNext01-Lossless-Technical-Candidate.mkv'
AAC=V02/'Concorde-VNext02.mp4'
DST=D/'reference'
FLAGS=['ffmpeg','-nostdin','-hide_banner','-v','error','-xerror','-filter_threads','2']
def remap(x):
 if isinstance(x,dict):return {k:remap(v) for k,v in x.items()}
 if isinstance(x,list):return [remap(t) for t in x]
 if isinstance(x,str) and (x==OLD or x.startswith(OLD+'\\')): return str(P)+x[len(OLD):]
 return x
def read(p): return remap(json.loads(Path(p).read_text('utf-8-sig')))
def save(n,x):
 p=D/n; assert p.resolve().is_relative_to(D)
 p.write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def digest(b): return hashlib.sha256(b).hexdigest()
def ff(*args): return sp.check_output([*FLAGS,*map(str,args),'pipe:1'])
def audio_check(p):
 args=['-i',p,'-map','0:a:0']
 packet=ff(*args,'-c:a','copy','-f','framehash','-hash','sha256').decode().splitlines()
 assert all(t in packet for t in ('#tb 0: 1/48000','#codec_id 0: aac','#channel_layout_name 0: stereo'))
 rows=[r.split(',') for r in packet if not r.startswith('#') and r]
 assert len(rows)==3462 and [int(r[1]) for r in rows]==[int(r[2]) for r in rows]==list(range(-1024,3544000,1024))
 assert [int(r[3]) for r in rows]==[1024]*3461+[944]
 pcm=ff(*args,'-c:a','pcm_f32le','-f','f32le')
 samples=np.frombuffer(pcm,'<f4').reshape(-1,2)
 assert len(samples)==3544064 and np.isfinite(samples).all()
 y=np.abs(samples[:3544000]).reshape(1772,2000,2)
 peaks=y.max(axis=(1,2)); rms=np.sqrt(np.square(y).mean(axis=(1,2)))
 def db(v):return round(float(20*np.log10(v)),5)
 def window(f):
  a=max(0,f-5); b=min(1772,f+6); k=f*2000
  return {'frame':f,'sample':k,'sha256_f32le_pairs':digest(pcm[k*8:(k+2000)*8]),'peak_dbfs':db(peaks[f]),'rms_dbfs':db(rms[f]),'peak_frame_within_5':a+int(np.argmax(peaks[a:b])),'rms_max_frame_within_5':a+int(np.argmax(rms[a:b]))}
 assert int(np.argmax(peaks))==446
 return {'packets':len(rows),'rate':48000,'channel_layout':'stereo','timebase':'1/48000','first_pts':int(rows[0][2]),'last_pts':int(rows[-1][2]),'last_duration':int(rows[-1][3]),
         'sha256_packet_stream':ff(*args,'-c:a','copy','-f','hash','-hash','sha256').decode().strip().split('=')[1],
         'sha256_packets_with_pts_dts_duration_extradata_side_data':digest('\n'.join(t for t in packet if not t.startswith('#software')).encode()),
         'sha256_f32le_pcm':digest(pcm),'decoded_pairs':len(samples),'nominal_video_clock_pairs':3544000,
         'anchors':[window(f) for f in [446,671,1107,1108,1203,1440,1662,1771]],
         'phrase_anchor':{'frame':1107.6925,'sample':2215385,'seconds':2215385/48000,'sha256_pm1000_pairs':digest(pcm[(2215385-1000)*8:(2215385+1000)*8])},
         'source_audio_f671_unchanged_definition':'Compare whole packet stream + headers/timing + decoded samples. F671 is a protected sync cue, not the loudest mixed peak in a +/- 5 frame search.'}
def archive():
 tab=[s.split(',')[-1].strip() for s in (V01/'Decoded-Lossless-RGB24.framehash').read_text('utf-8-sig').splitlines() if s and not s.startswith('#')]
 assert len(tab)==1772
 refs=set(range(635,775))|{445,446,447,581,582,1020,1021,1031,1047,1055,1071,1087,*range(1099,1108)}
 r={}; sz=2560*1072*3
 with sp.Popen([*FLAGS,'-threads','3','-i',str(FFV),'-map','0:v:0','-an','-fps_mode','passthrough','-pix_fmt','rgb24','-threads:v','1','-f','rawvideo','pipe:1'],stdout=sp.PIPE) as proc:
  for f in range(1772):
   b=proc.stdout.read(sz);assert len(b)==sz and digest(b)==tab[f],f
   if f in refs:
    im=Image.frombytes('RGB',(2560,1072),b).resize((1280,536),Image.Resampling.LANCZOS)
    p=DST/f'F{f:04d}.png'
    im.save(p,compress_level=2)
    r[str(f)]=sha(p)
   if f%250==0: print('FFV1 RGB24',f,flush=True)
  assert not proc.stdout.read(1) and proc.wait()==0
 save('reference-hashes.json',{'purpose':'Lanczos reduced V01 read-only baseline copies for Phase 1 contact comparisons only; never a conform source.','sha256':r})
 return tab
def main():
 assert not sys.flags.optimize
 DST.mkdir(exist_ok=True)
 path=V03/'delivery/qc'
 plan=read(path/'conform.json'); src=read(path/'source-frames.json'); base=read(path/'baseline.json')
 assert sha(path/'conform.json')==src['conform_sha256']
 assert plan['tail_frames']==0 and [(x['start'],x['stop'],x['label']) for x in plan['spans']]==[(0,775,'archive'),(775,840,'approach'),(840,1020,'flank-F'),(1020,1108,'archive'),(1108,1203,'roof'),(1203,1440,'film'),(1440,1662,'Camera03'),(1662,1772,'print')]
 assert all(Path(x['path']).is_relative_to(V) and Path(x['path']).exists() for x in plan['spans'])
 assert Path(plan['spans'][0]['path'])==Path(plan['spans'][3]['path'])==FFV
 v2=read(V02/'QC.json')
 files=[R/'USER-BRIEF-ORIGINAL.md', FFV,AAC,V03/'delivery/Concorde-VNext03.mp4',V02/'QC.json',V03/'story-splices/manifest.json',path/'conform.json',path/'source-frames.json']
 hashes={str(p.relative_to(V)):sha(p) for p in files}
 assert list(hashes.values())[:5]==['d2fc27adab30aee62b7f74c4da71582991e403b09e83c1213c1e0d83f66c46d8',plan['archive_sha256'],plan['reference_sha256'],src['candidate_sha256'],base['VNext02_QC_sha256']]
 a=audio_check(AAC)
 assert a['sha256_packet_stream']==v2['aac_bitstream_sha256'].split('=')[1]
 assert a['sha256_packets_with_pts_dts_duration_extradata_side_data']==base['audio']['packet_sha256_with_pts_duration_extradata_and_side_data']
 assert a['sha256_f32le_pcm']==base['audio']['ffmpeg_pcm_sha256']
 assert a==audio_check(V03/'delivery/Concorde-VNext03.mp4')
 save('audio.json',a)
 print('V02 AAC packet/clock/PCM rechecked against V03',flush=True)
 tab=archive()
 ref=src['RGB24_SHA256']
 assert len(ref)==len(v2['source_frame_sha256'])==1772
 assert ref[:775]==v2['source_frame_sha256'][:775]==tab[:775] and ref[1020:1108]==tab[1020:1108]
 roof=[x for x in read(V03/'story-splices/manifest.json') if x['frame']>=1108]
 assert [x['frame'] for x in roof]==list(range(1108,1203)) and roof[0]['source_camera_frame']==1116
 for row in roof:
  p=Path(row['path']);f=row['frame']
  assert p==V03/f'story-splices/frames/F{f:04d}.png' and sha(p)==row['sha256']
  with Image.open(p) as im:
   assert im.size==(2560,1072) and im.mode=='RGB' and digest(im.tobytes())==row['rgb_sha256']==ref[f]
 assert ref[1771]==digest(bytes(2560*1072*3))
 spans=[(0,638,'V01 lossless archive',0),(638,672,'new approach',1),(672,711,'new release',1),(711,775,'new filament',1),(775,1108,'new unified pursuit',1),(1108,1203,'V03 story-splices/frames ROOF',0),(1203,1440,'new native film',1),(1440,1662,'new Camera03',1),(1662,1772,'new native print',1)]
 assert [i for s,e,n,b in spans for i in range(s,e)]==list(range(1772))
 protected={str(i):ref[i] for s,e,n,b in spans if not b for i in range(s,e)}
 assert len(protected)==733
 save('protected-rgb24.json',protected)
 save('baseline.json',{'stage':'Phase 1: independent audit only; no owner acceptance or production render','source_sha256':hashes,'frame_rate':24,'raster':[2560,1072],'pictures':1772,'V01_sequential_FFV1_RGB24_hash_checks':1772,'V03_confirmed_tail':plan['tail_frames'],'V03_roof_verified_native_PNG_and_RGB24':95,'roof_source_first':1116,'V02_vs_V03_AAC_packet_table_and_pcm_equal':True,'audio':'audio.json','protected':733,'new_native_required':1039,'zero_based_half_open_spans':[{'start':s,'stop':e,'frames':e-s,'source':n,'rerender':bool(b)} for s,e,n,b in spans],'black_frame_1771_rgb24_sha256':ref[1771],'constraint':'F0582..0637 not assigned for replacement; retained. Do not lock F1203/F1204 or reuse old film/print. Never use MP4 visuals as conform source.'})
 print('Source audit PASS (NOT artistic approval)',flush=True)
if __name__=='__main__':main()
