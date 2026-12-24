"""Assemble the handoff manifest and an independent, decoded UHD contact sheet."""
from cuts import *
def selected():
 guard(1850,1250)
 frames=[237,238,239,254,287,296,298,300,307,311,312,313]
 # Accurate seek to the source cut with a short pre-roll.
 graph="select='"+'+'.join(f'eq(n\\,{n-237})' for n in frames)+"',scale=832:468:flags=lanczos:in_color_matrix=bt709,format=rgb24"
 data=call(FF+['-ss',f'{237/24:.9f}','-i',output('UHD'),*NOP,'-vf',graph,'-vsync','0','-frames:v',str(len(frames)),'-threads','1','-f','rawvideo','pipe:1'])
 arr=np.frombuffer(data,dtype='u1').reshape(len(frames),468,832,3)
 img=Image.new('RGB',(1664,6*490),'#0b1116')
 d=ImageDraw.Draw(img)
 for j,(n,a) in enumerate(zip(frames,arr)):
  h=j//2*490;x=j%2*832
  img.paste(Image.fromarray(a),(x,h))
  d.text((x+12,h+470),f'F{n}',fill=(255,160,87))
 img.save(LOOK/'joins.jpg',quality=97,subsampling=0)
def certify():
 selected()
 summary={}
 for kind in ('UHD','HD','RGB'):
  a=meta(Q/f'{kind}-packets.json');b=meta(Q/f'{kind}-decode.json')
  seq=list(range(LEFT,RIGHT))
  assert a['changed_sample_indices_decode_order']==b['changed']==seq
  assert a['size']==output(kind).stat().st_size and a['unchanged_packet_bytes_outside'] and a['unchanged_pts_dts_outside']
  assert b['decoded_changes_outside']==0 and b['decoded_equal_outside']==N-LEN
  assert sha(Q/b['stats'])==b['stats_sha256']
  summary[kind]=dict(path=str(output(kind)),sha256=a['sha256'],size=a['size'],source_sha256=a['baseline_sha256'],fps=24,frames=N,silent=True,chapters=0,
   outside_decoded_equal=N-LEN,outside_packet_equal=N-LEN,outside_timestamp_equal=N-LEN,changed_frames_inclusive=[LEFT,RIGHT-1],encoding=a['metadata'],
   quality=meta(Q/f'{kind}-quality.json') if kind!='RGB' else 'lossless, all 75 decoded frames match SHA-256 of the input composites')
 q=meta(Q/'picture.json')
 assert len(q['main_plate_changed'])==30
 record=dict(ready=True,outputs=summary,text=q['text'],changed_plates=q['main_plate_changed'],focus=q['focus_frames'],bar_changed=q['chart_changed'],
  progress_markers_checked=q['stroke_points_verified'],other_border_differences=q['other_border_differences'],
  drive_free_GiB=resources()[0])
 write(V/'ready.json',record)
 (V/'SHA256.txt').write_text(''.join(v['sha256']+'  '+Path(v['path']).name+'\n' for v in summary.values()),'ascii')
 log('Ready',resources())
if __name__=='__main__':certify()
