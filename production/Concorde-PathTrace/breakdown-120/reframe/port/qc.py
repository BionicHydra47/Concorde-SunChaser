"""Decode rendered frames, physically register back to CloudA, test motion and grade."""
import hashlib,sys
from PIL import Image,ImageDraw,ImageFont
from track import *
from final import FINAL,SPP,BOUNCES
from evidence import check_rays,compare_drift,old_optic_register
def sheet(keys,cache):
 sw=960;sh=402;gap=10;lh=28;columns=2
 out=Image.new('RGB',(columns*(sw+gap)+gap,((len(keys)+1)//2)*(sh+lh+gap)+gap),(13,18,25))
 d=ImageDraw.Draw(out);font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',16)
 for i,k in enumerate(keys):
  x=gap+(sw+gap)*(i%columns);y=gap+(sh+lh+gap)*(i//columns)
  out.paste(cache[k],(x,y))
  d.text((x+2,y+sh+3),f'F{F0+k:04d}    2ND STATION     {radius(k):5.2f} m     3840 x 1608   /   24 fps',font=font,fill=(207,217,222))
 out.save(HOME/'final4k.jpg',quality=95,subsampling=0)
def audit():
 timeline=load(HOME/'camera-track.json')['frames']
 meta=[load(FINAL/'meta'/f'{i:04}.json') for i in range(N)]
 assert sorted(p.name for p in FINAL.glob('*.png'))==[f'{i:04}.png' for i in range(N)]
 assert sorted(p.name for p in (FINAL/'meta').glob('*.json'))==[f'{i:04}.json' for i in range(N)]
 assert len(timeline)==N==len(meta)
 assert dig(FINAL/'shaders/trace.comp')==meta[0]['raw_hashes']['shader_sha256']
 assert dig(FINAL/'shaders/develop.glsl')==meta[0]['raw_hashes']['develop_sha256']
 digests=[];rgb=[];coords=[];decoded=[];movement=[];extents=[];aims=[];bg=[];wing=[]
 prev=None;tiles={};keys=[0,14,27,39,47,55,64,72,83,90,95,102]
 for i,(rec,t) in enumerate(zip(meta,timeline)):
  p=FINAL/f'{i:04}.png'
  assert dig(p)==rec['png_sha256']
  assert rec['camera']==t['camera']==cam(i)
  assert rec['frame']==i and rec['master']==i+F0
  assert rec['resolution']==[W,H] and rec['spp']==SPP and rec['max_secondary']==BOUNCES
  assert rec['paths']==W*H*SPP and rec['nonfinite']==0 and rec['triangles']==486632
  assert rec['raw_hashes']==meta[0]['raw_hashes']
  assert rec['raw_hashes']['geometry_sha256']==load(FR/'F1000.json')['geometry_sha256']
  assert rec['terrain'][3]==0 and 0<rec['hits'][0]<=W*H*SPP
  assert rec['clipped_channel_pixels']<W*H*.001
  assert rec['camera']['fw']==END['fw'] and rec['camera']['up']==END['up']
  assert rec['camera']['right']==END['right'] and rec['camera']['scale']==END['scale']
  assert abs(np.linalg.norm(np.cross(np.array(rec['camera']['cam'])-C,RAIL)))<1.e-9
  assert abs(rec['axis_m']-radius(i))<1.e-10
  with Image.open(p) as im:
   assert im.mode=='RGB' and im.size==(W,H)
   im.load()
   rgb.append(hashlib.sha256(im.tobytes()).hexdigest())
   a=im.convert('L')
   tiny=np.asarray(im.resize((960,402),Image.Resampling.BOX)).astype('i2')
   if prev is not None:movement.append(float(np.mean(abs(tiny-prev))))
   prev=tiny
   if i in keys:tiles[i]=im.resize((960,402),Image.Resampling.LANCZOS)
   for k,v in t['points'].items():
    if not k.startswith('station') or not v['in_frame']:continue
    x,y=int(v['x']),int(v['y'])
    l=a.getpixel((x,y))
    assert l<95,(i,k,v,l)
    aims.append(dict(frame=i,point=k,luma=l))
   digests.append(rec['png_sha256']+'  final4k/'+p.name)
   if i>=95:
    box=rec['aircraft_extent_px']
    assert box[0]>W*.07 and box[1]>H*.05 and box[2]<W*.94 and box[3]<H*.94
    assert rec['aircraft_luma'][2]-rec['bg_luma'][2]>25
    assert rec['aircraft_luma'][3]-rec['aircraft_luma'][1]>40
    bg.append(rec['aircraft_luma'][2]-rec['bg_luma'][2])
    wing.append(rec['aircraft_luma'][3]-rec['aircraft_luma'][1])
    extents.append(box)
  coords.append(rec['camera']['cam'])
  decoded.append(rec['seconds'])
 assert len(set(rgb))==N and min(movement)>0
 assert len(set(tuple(item) for item in coords))==N
 assert np.min(np.diff([m['axis_m'] for m in meta]))>0
 linear=np.diff([r['camera']['worldPlane'] for r in meta],axis=0)
 assert np.allclose(linear,JET/FPS)
 verify=dict(registration=check_rays(),motion=compare_drift(),original_camera=old_optic_register())
 save('evidence.json',verify)
 rec=dict(frames=N,resolution=(W,H),mode='RGB8',fps=FPS,master=[F0,F0+N-1],
     raw_hashes=meta[0]['raw_hashes'],unique_rgb_images=len(set(rgb)),unique_camera_centres=len(set(tuple(a) for a in coords)),
     register_checks=len(aims),maximum_measured_glass_centre_luma=max(m['luma'] for m in aims),mesh_ray_checks=len(verify['registration']),
     original_lens_reprojections=len(verify['original_camera']['frames']),prior_flight_lens_join=verify['original_camera']['F1107_to_F1108_delta'],
     adjacent_rgb_MAE_960px=dict(max=max(movement),peak_after_frame=int(np.argmax(movement)),min=min(movement),median=float(np.median(movement))),
     max_pixels_with_clipped_channel=max(r['clipped_channel_pixels'] for r in meta),
     primary_paths=sum(r['paths'] for r in meta),spp=SPP,max_secondary=BOUNCES,
     trace_seconds=round(sum(m['trace_seconds'] for m in meta),2),render_save_seconds=round(sum(decoded),2),
     final8_aircraft_background_luma_gap=bg,final8_aircraft_luma_p90_minus_p10=wing,
     final8_aircraft_extents=extents,distance_over_ground_km=float(np.linalg.norm(np.sum(linear,axis=0))),
     max_projection_error_px=verify['original_camera']['peak_error_px'],sample_quality='Every PNG decoded and hashed. Integer luma sampled at each visible projected centre. No masked motion estimates.',
     frame_to_frame_mae=movement,glass_points=aims)
 save('QC.json',rec)
 (HOME/'SHA256.txt').write_text('\n'.join(digests)+'\n',encoding='utf8')
 sheet(keys,tiles)
 print(json.dumps({k:v for k,v in rec.items() if k not in ('frame_to_frame_mae','glass_points')},indent=2))
if __name__=='__main__':audit()
