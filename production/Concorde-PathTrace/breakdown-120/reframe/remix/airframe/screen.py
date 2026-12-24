"""Encode clean real-time review media and inspect the decoded result."""
from release import *
def source(size):
    for f in FRAMES:
        assert verify(f)
        with Image.open(DEST/f'{f:04}.png') as im:
            yield im.resize(size,Image.Resampling.LANCZOS)
def screen():
    size=(2560,1072)
    video=BASE/'preview.mp4'
    assert encode(video,source(size),*size,24,12)==75
    command=['ffmpeg','-v','error','-nostdin','-threads','2','-i',str(video),
             '-an','-filter_threads','1','-vf','scale=800:335:flags=area:in_color_matrix=bt709',
             '-pix_fmt','rgb24','-threads','1','-f','rawvideo','-']
    count=800*335*3;last=None;rows=[]
    with subprocess.Popen(command,stdout=subprocess.PIPE) as fp:
        for f in FRAMES:
            block=fp.stdout.read(count)
            assert len(block)==count,f
            frame=np.frombuffer(block,dtype='u1').reshape(335,800,3).astype('i2')
            delta=abs(frame-last) if last is not None else np.zeros_like(frame)
            rows.append(dict(frame=f,rgb_diff=round(float(delta.mean()),5),moving_px=int((delta.max(2)>8).sum())))
            last=frame
        assert fp.stdout.read(1)==b'' and fp.wait()==0
    slow=[q for q in rows if 283<=q['frame']<=296]
    snap=[q for q in rows if 297<=q['frame']<=300]
    end=[q for q in rows if q['frame']>=301]
    assert min(q['moving_px'] for q in slow)>2500
    assert min(q['rgb_diff'] for q in slow)>.5
    assert max(snap,key=lambda q:q['rgb_diff'])['frame']==298
    assert max(q['rgb_diff'] for q in end)<.5
    stream=dict(file=video.name,sha256=sha(video),decoded=len(rows),fps=24,dimensions=size,
                slow=slow,snap=snap,tail=end)
    json_out('playback.json',stream)
    print(video,len(rows),slow[0],slow[-1],snap)
if __name__=='__main__':screen()
