"""Silent full-length remux. Do not let the concat demuxer rewrite compressed AVC samples."""
from cuts import *
keys=('codec_name','codec_tag_string','profile','level','width','height','pix_fmt','has_b_frames','color_space','color_primaries','color_transfer','color_range','field_order','r_frame_rate','avg_frame_rate','time_base','extradata_hash')
def profile(p,n,kind):
 s=json.loads(call([PROBE,'-v','error','-show_streams','-show_chapters','-show_data_hash','sha256','-of','json',p]))
 if n!=N or p!=SRC[kind]:assert len(s['streams'])==1 and not s.get('chapters')
 v=s['streams'][0]
 assert v['codec_type']=='video' and v['codec_name']=='h264' and v['codec_tag_string']=='avc1'
 assert v['start_pts']==0 and int(v['nb_frames'])==n and int(v['duration_ts'])==1000*n
 assert v['time_base']=='1/24000' and v['r_frame_rate']==v['avg_frame_rate']=='24/1'
 assert (v['width'],v['height'])==((1920,1080) if kind=='HD' else (3840,2160))
 assert v['pix_fmt']==('gbrp' if kind=='RGB' else 'yuv420p') and v['color_range']==('pc' if kind=='RGB' else 'tv')
 assert v['color_space']==('gbr' if kind=='RGB' else 'bt709') and v['color_transfer']==v['color_primaries']=='bt709'
 return {k:v.get(k) for k in keys}
def runjoin(kind):
 guard()
 target=output(kind)
 ps=[(end(kind,'start'),LEFT),(mid(kind),LEN),(end(kind,'end'),N-RIGHT)]
 data=['ffconcat version 1.0']
 fmt=profile(SRC[kind],N,kind)
 for path,n in ps:
  assert profile(path,n,kind)==fmt,(path,fmt)
  data.extend(["file '"+path.as_posix()+"'",f'duration {n/FPS:.9f}'])
 manifest=BIN/f'{kind}.ffconcat'
 manifest.write_text('\n'.join(data)+'\n','utf8')
 cmd=FF+['-f','concat','-safe','0','-auto_convert','0','-i',str(manifest),*NOP,'-c:v','copy',*TS,'-movflags','+write_colr',str(target)]
 clip(cmd,target)
 assert profile(target,N,kind)==fmt
 write(Q/f'{kind}.profile.json',dict(format=fmt,count=N,track=str(target)))
 log('Ready for remux',kind,target)
if __name__=='__main__':
 for kind in sys.argv[1:]:runjoin(kind)
