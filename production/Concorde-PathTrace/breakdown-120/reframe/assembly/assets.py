"""Read-only source locations for the stationary assembly shot."""
from pathlib import Path
import json,sys,hashlib,csv,math
import numpy as np
from PIL import Image,ImageDraw
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
SHOW=ROOT.parents[2]
PROD=SHOW.parent/'Concorde-Production'/'Atelier-001'
DELIVERY=SHOW/'vnext/release-vnext04/delivery'
sys.path.insert(0,str(PROD))
import cine10 as cine
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(path,d):
    path=ROOT/path
    content=json.dumps(d,ensure_ascii=False,indent=2)
    if path.exists():
        assert path.read_text(encoding='utf8')==content,path
    else:
        with path.open('x',encoding='utf8') as f:f.write(content)
def plate(path,image):
    p=ROOT/path
    if p.exists():return
    image.save(p,quality=96,subsampling=0)
def source_camera(frame):
    a,b,c,w,at,d=cine.timeline8(frame)
    basis=cine.basis(a,b,c)
    return dict(yaw=float(a),elevation=float(b),roll=float(c),span=float(w),target=at.tolist(),distance=float(d),
                hfov=math.degrees(2.*math.atan(.5*w/d)),eye=(at+d*basis[2]).tolist())
