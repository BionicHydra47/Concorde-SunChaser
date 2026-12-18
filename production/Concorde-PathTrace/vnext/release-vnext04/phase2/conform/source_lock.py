"""Freeze only the owner-locked Phase2 producers. No output video in this file."""
from common import *
SIZE=[W,H]
VFX=P/'vfx-final'; FILM=P/'film'; LENS=P/'lens'; FLIGHT=P/'flight'
ALL_READY=(VFX/'READY.json',FILM/'manifest.json',FILM/'strip-report.json',FILM/'print-report.json',
           FILM/'ANCHOR-F1205.json',FILM/'input-lock.json',LENS/'READY.json',LENS/'input-lock.json',
           LENS/'seam-F1204-F1205.json',FLIGHT/'READY.json',FLIGHT/'manifest.json',FLIGHT/'QC.json')
baseline=read(REVIEW/'baseline.json')
archive_table=V01/'Decoded-Lossless-RGB24.framehash'
near=R/'vfx'/'phase1'/'optics-hemisphere'/'optics-bead-nearside.comp'
FIXED_DOCS=(C/'common.py',C/'source_lock.py',C/'conform.py',C/'audit.py',OWNER,C/'PHASE2-OWNER.md',REVIEW/'audio.json',archive_table,near,V/'release-vnext03'/'delivery'/'CREDITS.txt')
def status():
 print('Drive D:',round(gb(),2),'GiB free; production encode not requested')
 for st,en,name,d in ENTRIES:
  if st==0:print(f'F{st:04d}–{en-1:04d}:',name,d.is_file())
  else:
   missing=[f for f in range(st,en) if not (d/f'F{f:04d}.png').is_file()]
   print(f'F{st:04d}–{en-1:04d}:',name,en-st-len(missing),'/',en-st,('- next F%04d'%missing[0] if missing else ''))
 print('Still waiting on:',[str(p.relative_to(P)) for p in ALL_READY if not p.exists()])
def manifests(docs):
 def jd(p):
  must(p.is_file(),f'Missing producer seal: {p}')
  docs.add(p)
  return read(p)
 def pathrole(v,path):
  must(v.get('path')==str(path) and v['sha256']==sha(path),(v,path))
  docs.add(path)
 def dimension(a):
  for key in ('dim','dims','dimensions','image_dimensions','native','film_dimensions','size'):
   if isinstance(a.get(key),list) and len(a[key])==2:return list(a[key])
  return None
 v=jd(VFX/'READY.json');must(v['status']=='verified' and v['branch']=='B2' and v['shader_sha256']==sha(near),'Wrong VFX branch')
 must({int(k) for k in v['frames']}==set(range(1440,1662)),'Need all 222 official Camera03 frames')
 wide=VFX/'reference/F1440-clean-wide.png'
 wd=jd(wide.with_suffix('.json'));diffwhere(wd,v['wide'],'wide seal')
 must(wd['phase2'] and not wd['phase1'] and wd['branch']=='B2-nearside' and wd['print_grain']==0 and wd['nonfinite']==0,wide)
 must(wd['render_dimensions']==[5120,5120] and wd['aircraft_spp']==512 and wd['solar_integral_samples']==320 and wd['solar_shutter_strata']==16,'Wide rendering not official')
 pw,wr=rgbpng(wide,(W,W));must(wd['png_sha256']==pw and wd['raw_sha256']==h(wr),'Wide input hash')
 diffwhere(wd['exposure_EV'],v['frames']['1440']['exposure_EV'],'wide exposure')
 docs.add(wide)
 for f,d in [('1440',v['frames']['1440']),('1661',v['frames']['1661']),('1440-clean-wide',wd)]:
  p=VFX/f'masters5k/F{f}.png';n=5120 if 'wide' in f else 2144
  must(p==Path(d['master']) and p.resolve().is_relative_to(VFX),'5K owner')
  must(rgbpng(p,(5120,n),16,False)['png_sha256']==d['master_sha256'],'5K RGB48 plate changed '+str(p))
  docs.add(p)
 fr=jd(FLIGHT/'READY.json')
 must(fr['phase']==2 and fr['complete'] and fr['dimensions']==SIZE and fr['fps']==24 and fr['count']==470 and fr['range']==[638,1107] and fr['spp']==256 and fr['step']==3,'Flight not sealed')
 pl=FLIGHT/'manifest.json';must(fr['sha256']==sha(pl),'Flight manifest fingerprint')
 flight=jd(pl);jd(FLIGHT/'QC.json')
 must([r['frame'] for r in flight]==list(range(638,1108)),'Flight order')
 ls=jd(LENS/'READY.json')
 must(ls['phase']==2 and ls['count']==97 and ls['dimensions']==SIZE and ls['spp']==256 and ls['frame_ids']==[1108,1204],'Lens not sealed')
 must(sorted(map(int,ls['frames']))==list(range(1108,1205)),'Lens order')
 se=jd(LENS/'seam-F1204-F1205.json')
 diffwhere(se,ls['seam'],'Lens seam record')
 must(se['centroid_delta_px']<.5 and se['radius_delta_px']<.5 and se['mean_abs_rgb_delta']<2.1,'B-Refined F1204/F1205 seam')
 if 'average_code_values' in se:must(abs(se['average_code_values'][1]-se['average_code_values'][0])<.6,'B-Refined F1204/F1205 brightness')
 il=jd(LENS/'input-lock.json')
 must(sha(LENS/'input-lock.json')==ls['input_lock_sha256'] and il['phase']==2,'Lens lock hash')
 must(ls['step1_ready_sha256']==sha(VFX/'READY.json') and ls['native_film_anchor_sha256']==sha(FILM/'ANCHOR-F1205.json'),'Stale lens source seal')
 must(set(il['input_roles'])=={'B2Wide','B2Head','emulsion1205'},'Lens input mapping')
 for key,p,d in [('B2Head',VFX/'frames/F1440.png',SIZE),('B2Wide',wide,[W,W]),('emulsion1205',FILM/'frames/F1205.png',SIZE)]:
  a=il['input_roles'][key];ph,pr=rgbpng(p,tuple(d))
  must(str(p)==a['path'] and a['dimensions']==d and a['sha256']==ph and a['raw_rgb24_sha256']==h(pr),'Lens texture != production board '+key)
 film=jd(FILM/'manifest.json')
 must([r['frame'] for r in film]==list(range(1205,1440))+list(range(1662,1772)),'Film order')
 anchor=jd(FILM/'ANCHOR-F1205.json')
 must(anchor['sha256']==film[0]['sha256'] and anchor['raw_rgb24']==film[0]['raw_rgb24'],'F1205 landing != sealed set')
 film_lock=jd(FILM/'input-lock.json')
 if (FILM/'READY.json').exists():jd(FILM/'READY.json')
 if (FILM/'QC.json').exists():jd(FILM/'QC.json')
 for part,a,b,masterf in [('strip',1205,1439,1440),('print',1662,1771,1661)]:
  z=jd(FILM/f'{part}-report.json')
  must(z['phase']==2 and z['fps']==24 and z['full_surface'] and not z['trial'] and not z['preview_1280_inputs'] and z['film_dimensions']==SIZE,part+' not native')
  must(z['frame_range']==[a,b] and z['frames']==[r for r in film if a<=r['frame']<=b],part+' manifest')
  zp=z['inputs']
  pathrole(zp['incoming'],VFX/f'frames/F{masterf:04d}.png')
  pathrole(zp['motherplate_seal'],VFX/'READY.json')
  if part=='strip':
   pathrole(zp['wide'],wide)
   pathrole(zp['next_picture'],VFX/'frames/F1441.png')
  else:must(z['source_frame']==1661,'Wrong frozen photograph')
 meta={}
 def row(f,png,rgb,proof,branch):
  must(re.fullmatch('[a-f0-9]{64}',png) and re.fullmatch('[a-f0-9]{64}',rgb),(f,'missing PNG/RGB hash'))
  meta[f]=(png,rgb,proof,branch)
 for m in flight:
  f=m['frame'];shot='flyby' if f<672 else ('release' if f<711 else ('filament-P1.5' if f<775 else 'pursuit'))
  pr=Path(m['proof']);p=FLIGHT/f'frames/F{f:04d}.png'
  must(m['shot']==shot and p==Path(m['path']) and m['dimensions']==SIZE and m['spp']==256 and pr.resolve().is_relative_to(FLIGHT),'Wrong production flight frame')
  must(sha(pr)==m['proof_sha256'],pr)
  row(f,m['sha256'],m['rgb_sha256'],pr,shot)
 for key,m in ls['frames'].items():
  f=int(key);p=LENS/f'frames/meta/F{f:04d}.json';proof=read(p)
  mode='early' if f<1147 else 'refined'
  must(proof['frame']==f and m['source_mode']==proof['source_mode']==mode and proof['nonfinite']==0 and proof['spp']==256
       and proof['phase']==2 and proof['production_quality'] and proof['dims']==SIZE and proof['sha256']==m['sha256'],p)
  for a,k in [('b2_head','B2Head'),('b2_wide','B2Wide'),('first_negative_sha256','emulsion1205')]:
   diffwhere(proof[a],il['input_roles'][k]['sha256'],str(p)+' stale texture')
  row(f,m['sha256'],m['rgb24_sha256'],p,'B-portal' if f<1147 else 'B-Refined')
 for m in film:
  f=m['frame'];p=FILM/f'frames/F{f:04d}.png';pr=p.with_suffix('.json');x=read(pr)
  must(Path(m['path'])==p and dimension(m)==SIZE and x['sha256']==m['sha256'] and x['raw_rgb24']==m['raw_rgb24'] and m['phase']==2 and not m['phase1_preview_used'] and m['pts_24000']==f*1000,p)
  row(f,m['sha256'],m['raw_rgb24'],pr,'Film-native-strip' if f<1440 else 'ReturnC-native-paper')
 for k,m in v['frames'].items():
  f=int(k);p=VFX/f'frames/F{f:04d}.json';x=read(p)
  must(m==x and m['phase2'] and not m['phase1'] and m['frame']==f and m['branch']=='B2-nearside' and m['nonfinite']==0,p)
  must(m['dimensions']==SIZE and m['render_dimensions']==[5120,2144] and 'Lanczos3 2:1' in m['downsample'] and m['aircraft_spp']==512 and m['solar_shutter_strata']==16 and m['solar_integral_samples']==320,p)
  row(f,m['png_sha256'],m['raw_sha256'],p,'B2-nearside-5K')
 must(sorted(meta)==list(range(638,N)),'Producer frame coverage')
 must(meta[1661][1]==meta[1662][1],'F1662 not exact F1661 exposure')
 must(meta[1771][1]==h(bytes(RGB_BYTES)),'F1771 not complete black')
 return meta
def freeze():
 run=C/'input-lock.json'
 must(not run.exists(),'Input lock already exists; do not alter it')
 must(not DELIVERY.exists(),'Delivery exists')
 stop()
 must(gb()>24,'Require >24 GiB before dual deliverables, current %.2f GiB'%gb())
 diffwhere(sha(OWNER),OWN_SHA,'Owner brief')
 diffwhere(sha(C/'PHASE2-OWNER.md'),OWN_SHA,'Snapshot of owner wording')
 docs=set(FIXED_DOCS)|set(ALL_READY)
 before={k:sha(V/k) for k in baseline['source_sha256']}
 diffwhere(before,baseline['source_sha256'],'Prior production baselines')
 ac=audio_check(A);diffwhere(ac,read(REVIEW/'audio.json'),'V02 AAC timeline / data')
 native=manifests(docs)
 archive=rows(archive_table);must(len(archive)==N,'V01 decoded RGB table')
 must(all(int(r.split(',')[2])==f for f,r in enumerate(archive)),'V01 RGB table not corresponding to frame index')
 frames=[];spans=[]
 for a,b,n,p in ENTRIES:
  cut=dict(start=a,stop_exclusive=b,first=a,last_inclusive=b-1,frames=b-a,name=n,source_root=str(p))
  if not a:
   for i,r in enumerate(archive[:b]):
    frames.append(dict(frame=i,source=str(p),png_sha256=None,rgb24_sha256=r.split(',')[-1].strip(),branch=n,archive_frame=i,tc=tc(i)))
  else:
   for f in range(a,b):
    stop()
    source=p/f'F{f:04d}.png';must(source.resolve().is_relative_to(P) and not source.is_symlink(),source)
    ph,rgb=rgbpng(source);rh=h(rgb)
    m,k,proof,label=native[f];must(ph==m and rh==k,source)
    frames.append(dict(frame=f,source=str(source),png_sha256=ph,rgb24_sha256=rh,branch=label,proof=str(proof),proof_sha256=sha(proof),tc=tc(f)))
  cut['ordered_rgb24_frame_hash_chain_sha256']=h(b''.join(bytes.fromhex(r['rgb24_sha256']) for r in frames[a:b]))
  spans.append(cut)
  toolprint(f'{n} verified {b-a}')
 doc=[file(p) for p in sorted(docs)]
 must([d['frame'] for d in frames]==list(range(N)),'Nonsequential timeline')
 dump(run,dict(version='VNext04',phase=2,count=N,dimensions=SIZE,fps=FPS,zero_based=True,segments=spans,frames=frames,
          proof_documents=doc,baseline_sha256=before,source_audio=ac,free_GiB=gb()))
 toolprint('FROZEN AS '+sha(run))
def locked(locksha):
 stop()
 p=C/'input-lock.json'
 must(sha(p)==locksha,'Explicit lock SHA required')
 o=read(p)
 must(o['count']==N and o['dimensions']==[W,H] and o['fps']==FPS and o['phase']==2,'Wrong production lock')
 for d in o['proof_documents']:diffwhere(file(Path(d['path'])),d,'Locked proof')
 for p,h0 in o['baseline_sha256'].items():diffwhere(sha(V/p),h0,'Old baseline '+p)
 for d in o['frames'][638:]:
  diffwhere(sha(d['proof']),d['proof_sha256'],'Locked metadata F%04d'%d['frame'])
 return o
if __name__=='__main__':
 must(not sys.flags.optimize,'Do not disable validation')
 if sys.argv[1:]==['--freeze-after-upstream-go']:freeze()
 else:status()
