"""Decode and cross-check finished GPU carriers. No GPU rendering or audio."""
from pathlib import Path
import argparse, math, numpy as np
from PIL import Image,ImageDraw,ImageFont
from render_film import (OUT, P2, CAM, FR, PROOF, W, H, file_sha, raw_sha, info, load, safe,
                         still, verify_final_frame_sequence, json_write, measure, ready_frame)
FONTS=Path('C:/Windows/Fonts')
Y=np.array([.2126,.7152,.0722],dtype='f4')
def rgb(p):return np.asarray(still(p))
def cf(f):return CAM/'frames'/f'F{f:04d}.png'
def ff(f):return FR/f'F{f:04d}.png'
def photo_metrics(a,b):
 assert a.shape==b.shape and a.dtype==b.dtype==np.uint8
 d=a.astype(np.int16)-b.astype(np.int16)
 return dict(rgb_mean_abs=float(np.abs(d).mean()),rgb_peak_abs=int(np.abs(d).max()),
         mean_Y_change=float(((b.astype('f')-a.astype('f'))@Y).mean()),
         changed_pixel_count=int(np.any(d,axis=2).sum()))
def stamp(f):return f'{f//86400:02d}:{f//1440%60:02d}:{f//24%60:02d}:{f%24:02d}'
def board(dst,title,note,frames,boxes):
 # Every patch kept 1:1; only a footer carries the timecode (not on the frame).
 if dst.exists():return info(dst)  # sealed folder, no overwrites
 size=[(r-l,b-t) for l,t,r,b in boxes]
 gap=14;header=88;foot=46;pad=18
 width=sum(x for x,_ in size)+(len(size)-1)*gap+pad*2
 height=header+(max(y for _,y in size)+foot+gap)*len(frames)
 im=Image.new('RGB',(width,height),'#111922')
 d=ImageDraw.Draw(im)
 f0=ImageFont.truetype(str(FONTS/'msyh.ttc'),29)
 f1=ImageFont.truetype(str(FONTS/'msyh.ttc'),19)
 f2=ImageFont.truetype(str(FONTS/'consolab.ttf'),21)
 d.text((pad,12),title,fill='#f7f2e8',font=f0)
 d.text((pad,52),note,fill='#9fb1c2',font=f1)
 for j,(frame,path) in enumerate(frames):
  im0=still(path);x=pad;y=header+(max(q for _,q in size)+foot+gap)*j
  for box,(nx,ny) in zip(boxes,size):
   im.paste(im0.crop(box),(x,y));x+=nx+gap
  d.text((pad,y+max(z for _,z in size)+8),f'F{frame:04d}   /   {stamp(frame)}   /   1:1 SENSOR',fill='#e1bd7c',font=f2)
 safe(dst);tmp=safe(dst.with_suffix('.partial'));im.save(tmp,format='PNG',compress_level=2)
 assert Image.open(tmp).size==im.size
 tmp.replace(dst)
 return info(dst)
def verify():
 out=OUT/'READY.json'
 if out.exists():
  seal=load(out)
  assert seal['manifest']['sha256']==file_sha(OUT/'manifest.json')
  assert seal['qc']['sha256']==file_sha(OUT/'QC.json')
  print('Already sealed:',info(out));return
 rows=load(OUT/'manifest.json');verify_final_frame_sequence(rows)
 p=load(OUT/'strip-report.json')
 q=load(OUT/'print-report.json')
 ready=load(CAM/'READY.json')
 assert [r['frame'] for r in p['frames']]==list(range(1205,1440))
 assert [r['frame'] for r in q['frames']]==list(range(1662,1772))
 assert p['frames']+q['frames']==rows
 locked=load(OUT/'input-lock.json')
 assert all(file_sha(Path(x['path']))==x['sha256'] for x in locked.values())
 assert p['inputs']['incoming']['path']==str(cf(1440))
 assert p['inputs']['incoming']['sha256']==file_sha(cf(1440))==ready_frame(ready,1440)['png_sha256']
 assert p['inputs']['wide']['path']==str(CAM/'reference'/'F1440-clean-wide.png')
 assert p['inputs']['wide']['sha256']==ready['wide']['png_sha256']
 assert q['inputs']['incoming']['path']==str(cf(1661))
 assert q['inputs']['incoming']['sha256']==file_sha(cf(1661))==ready_frame(ready,1661)['png_sha256']
 assert q['source_frame']==1661
 anchor=load(OUT/'ANCHOR-F1205.json')
 assert anchor['sha256']==file_sha(ff(1205))==rows[0]['sha256']

 # Measure decoded RGB at production size rather than reusing a CPU
 # projection or the 1280 artwork. Relative fit starts with no known shift.
 after=rgb(cf(1440));before=rgb(ff(1439));nominal=p['geometry']['incoming']
 align=measure.relative_limb(before,after,nominal)
 print('Film exit measured',align,flush=True)
 assert align['distance_px']<.5 and abs(align['radius_delta_px'])<.5,align
 left=[]
 for n in range(1428,1441):
  x=rgb(ff(n) if n<1440 else cf(n))
  col=np.median(measure.lum(x[:,:640]),axis=0)
  # 6 pixel separation = same spatial test as the old 3 px / 1280 threshold.
  d=np.abs(col[6:]-col[:-6])
  left.append(dict(frame=n,max_column_edge_6px=float(d.max()),column=int(d.argmax()),darkest_column=float(col.min())))
 assert max(v['max_column_edge_6px'] for v in left)<4.5,left
 margins=np.min([r['margin_x_y_perfs_px'] for r in p['geometry']['rows']],axis=0)
 assert min(margins)>2.

 # Complete silhouette checks computed from the 5K camera's actual
 # projected aircraft extent and the print surface's 3 shutter coordinates.
 pre,post=rgb(cf(1661)),rgb(ff(1662))
 exact=photo_metrics(pre,post)
 assert not exact['changed_pixel_count'],exact
 clear=np.array(q['geometry']['min_margin_px'])
 assert min(clear)>1.,clear
 black=rgb(ff(1771));assert int(black.max())==0
 assert np.any(rgb(ff(1770)))
 join=photo_metrics(rgb(ff(1219)),rgb(ff(1220)))
 early_motion=photo_metrics(rgb(ff(1205)),rgb(ff(1206)))
 print('Shared emulsion -> carrier',join,flush=True)
 assert join['rgb_mean_abs']<11.,join
 qa=safe(OUT/'qa');qa.mkdir(exist_ok=True)
 crops=[
  board(qa/'F1439-F1440-1x.png','胶片穿出仰拍  ·  F1439 → F1440',
    '左右分别为左侧无胶片框检测区与日食区域。原始 2560 × 1072，裁图未缩放。',
    [(1439,ff(1439)),(1440,cf(1440))],[(0,24,396,882),(1230,22,2160,880)]),
  board(qa/'F1661-F1662-1x.png','片尾相纸定格  ·  F1661 → F1662',
    '首张 Camera03 原帧、第二张相纸曝光逐像素一致；第三张拉出后，翼尖及黑月保留。',
    [(1661,cf(1661)),(1662,ff(1662)),(1691,ff(1691))],[(92,46,2274,949)])
 ]
 report=dict(phase=2, dimensions=[W,H],fps=24, native_frames=len(rows),strip_count=235,
    paper_count=110, verified_png_and_raw_rgb24=True, source_B2_heads=[p['inputs']['incoming'],p['inputs']['wide'],q['inputs']['incoming']],
    anchor=info(OUT/'ANCHOR-F1205.json'), no_lowres_inputs=True,
    terminal_proof=dict(analytic=p['geometry']['rows'], actual_alignment_px=align,
         left_column_stats=left,minimum_gate_clearance_px=margins),
    freeze=exact,photo_geom_margin_sensor_px=clear,F1771_rgb_max=int(black.max()),
    F1219_to_F1220_join=join,F1205_to_F1206=early_motion, crops=crops)
 json_write(OUT/'QC.json',report)
 status=dict(phase=2,status='verified',branch='B2-film-and-photo',dimensions=[W,H],fps=24, frames_actual=len(rows),
             frames_range=[[1205,1439],[1662,1771]],manifest=info(OUT/'manifest.json'),qc=info(OUT/'QC.json'),
             inputs=info(OUT/'input-lock.json'),strip=info(OUT/'strip-report.json'),print=info(OUT/'print-report.json'),
             lens_input_anchor=info(OUT/'ANCHOR-F1205.json'))
 json_write(out,status)
 print('FILM READY',info(out),flush=True)
def lens_seam(p):
 # This is a cross-branch proof only; the lens and its inputs remain untouched.
 p=Path(p).resolve()
 assert p.is_relative_to(P2) and p.name=='F1204.png' and not p.is_relative_to(OUT)
 pre=rgb(p);post=rgb(ff(1205))
 s=load(OUT/'ANCHOR-F1205.json')
 rc=s['registration'];nominal=[*rc['moonXY'],rc['radius']]
 alignment=measure.relative_limb(pre,post,nominal)
 a=photo_metrics(pre,post)
 result=dict(lens=info(p),film=info(ff(1205)),loop_excerpt='F1204 -> F1205 / 24fps',metrics=a,
             annular_registration=alignment,note='Independent RGB registration, centered at the developed F1205 limb; tolerances and cinematic review belong to the lens/assembly task.')
 qa=OUT/'qa'
 result['crops']=[board(qa/'F1204-F1205-1x.png','镜口穿瞳 → 原生胶片  ·  F1204 → F1205',
    '两侧均为本轮正式 2560 上传承接帧。相同位置 1:1，未将预览像素混入成片。'.replace('上传','分辨率'),
    [(1204,p),(1205,ff(1205))],[(690,25,1870,1044)])]
 json_write(qa/'F1204-F1205-QC.json',result)
 print(result,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--lens')
 a=p.parse_args()
 if a.lens:lens_seam(a.lens)
 else:verify()

