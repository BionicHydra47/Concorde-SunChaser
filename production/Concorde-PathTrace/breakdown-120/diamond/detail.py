"""Make the 1:1 prints from the native frames, or verify a previous sheet."""
from pathlib import Path
from PIL import Image
import hashlib
home=Path(__file__).resolve().parent
dest=home/'native-detail.png'
sources=[(59,1360,527),(74,550,596),(119,737,544),(119,1409,1004),(121,1122,977),(237,2540,469)]
board=Image.new('RGB',(1690,1230))
for i,(t,x,y) in enumerate(sources):
    with Image.open(home/'final4k'/f'{t:04d}.png') as pic:
        assert pic.size==(3840,1608) and pic.mode=='RGB'
        board.paste(pic.crop((x,y,x+842,y+406)),((i%2)*845,(i//2)*410))
if dest.exists():
    with Image.open(dest) as im:
        assert im.size==board.size and im.tobytes()==board.tobytes()
else:board.save(dest)
print('Verified native crops',hashlib.sha256(dest.read_bytes()).hexdigest())
