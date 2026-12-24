"""Round-robin the queue between main camera, aperture opening, and macro approach."""
from pathlib import Path
import subprocess,sys
here=Path(__file__).resolve().parent
for a,b in [(0,24),(24,40),(40,59)]:
 if (here/'STOP').exists() or (here.parent/'STOP').exists():sys.exit(37)
 subprocess.run([sys.executable,'-B','../gpu.py',sys.executable,'-B','closeup.py','--production','--start',str(a),'--stop',str(b)],cwd=here,check=True)
if (here/'STOP').exists() or (here.parent/'STOP').exists():sys.exit(37)
print('All render chunks complete',flush=True)
