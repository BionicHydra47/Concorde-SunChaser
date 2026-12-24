"""Read native VNext04 plates for proof only. No original RGB goes into the new shot."""
from assets import *
import subprocess
frames=[222,243,258,275,293,304,323,345,372,396,406,411,419,431,442]
if __name__=='__main__':
    info={int(r['frame']):r for r in csv.DictReader((DELIVERY/'per-frame.csv').open('r',encoding='utf-8-sig'))}
    movie=DELIVERY/'Concorde-VNext04-Lossless-RGB.mp4'
    command=['ffmpeg','-nostdin','-loglevel','error','-threads','3','-i',str(movie),'-vf','select='+('+'.join(f'eq(n\\,{k})' for k in frames)), '-frames:v',str(len(frames)), '-fps_mode','passthrough','-an','-pix_fmt','rgb24','-threads','1','-f','rawvideo','-']
    sheet=Image.new('RGB',(3*560,5*264),'#07101b');dr=ImageDraw.Draw(sheet)
    logs=[]
    with subprocess.Popen(command,stdout=subprocess.PIPE) as proc:
        for i,k in enumerate(frames):
            raw=proc.stdout.read(2560*1072*3)
            h=hashlib.sha256(raw).hexdigest()
            assert h==info[k]['canonical_rgb24_sha256'],(k,h,info[k])
            im=Image.frombytes('RGB',(2560,1072),raw)
            x,y=i%3*560,i//3*264
            sheet.paste(im.resize((558,234),Image.Resampling.LANCZOS),(x,y))
            cam=source_camera(k-209)
            text=f"V04 F{k:04}   D10 F{k-209:03}    az {cam['yaw']:5.1f}    elev {cam['elevation']:5.1f}    roll {cam['roll']:5.1f}    range {cam['distance']:.1f}"
            dr.text((x+7,y+241),text,fill='#c3def0')
            matched=[]
            for tag,path in [('assembly',SHOW/'assembly/master/reel'/f'f{k:04}.png'),('D10',PROD/'D10-Master/reel'/f'f{k-209:04}.png')]:
                if path.exists():
                    with Image.open(path) as ref:
                        if ref.convert('RGB').tobytes()==raw:matched.append(tag)
            logs.append(dict(frame=k,source=k-209,camera=cam,rgb_sha256=h,exact_matches=matched))
            print(k,cam['yaw'],cam['span'],matched,flush=True)
        assert proc.wait()==0
    plate('reference.jpg',sheet)
    sources=[PROD/p for p in ['cine10.py','motion6.py','layout4.py','D10-rig/mesh.npy','D10-rig/rig.json']]
    locks=json.loads((SHOW/'assembly/bindings.json').read_text(encoding='utf8'))['input_sha256']
    for path in sources:assert sha(path)==locks[str(path.relative_to(PROD.parent)).replace('/','\\')]
    write('source.json',dict(movie=str(movie),verified_against=str(DELIVERY/'per-frame.csv'),frames=logs,
          sources={str(p):sha(p) for p in sources},rig_groups=805,triangles=1126392))
