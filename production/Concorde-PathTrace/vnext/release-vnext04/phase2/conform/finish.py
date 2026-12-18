"""Attach frozen source and independent proofs before an atomic, local-only move."""
from audit import promote
from common import *
def run(r,tech,i,ih):
 r=scope(r);i=scope(i,P/'independent')
 ready=scope(r/'ready')
 must(not DELIVERY.exists() and r.parent==C and r.name.startswith('attempt-') and ready.exists(),'Cannot deliver (clash or no ready dir)')
 tq=read(ready/'QC.json');enc=read(r/'ENCODED.json');pi=read(i)
 must(sha(ready/'QC.json')==tech and sha(i)==ih,'QA signatures changed')
 must(sha(C/'input-lock.json')==tq['input_lock_sha256']==enc['source_lock_sha256'],'Wrong input lock')
 for k in(CANON,COMPAT):
  must(file(ready/k)==enc['mp4s'][k],'Candidate not identical to verified output')
  # Independent proof must bind the SHA of both exact candidates.
  must(enc['mp4s'][k]['sha256'] in json.dumps(pi,ensure_ascii=False),'Independent proof does not bind '+k)
 for src,name in ((C/'input-lock.json','input-lock.json'),(i,'independent-QC.json')):
  dst=scope(ready/name)
  if dst.exists():diffwhere(sha(dst),sha(src),'Old docs differ')
  else:
   with src.open('rb') as a,dst.open('xb') as b:shutil.copyfileobj(a,b)
   diffwhere(sha(dst),sha(src),'Copied report altered')
 md=ready/'README.md';m=md.read_text('utf-8-sig')
 if '[冻结源清单]' not in m:
  m+='\n[冻结源清单](input-lock.json) · [独立验收](independent-QC.json) · [F0774→F0775 与获批切镜亮度对照](F0775-approved-exposure-reference.png)\n'
  m=m.replace('B-Refined 冷白穿瞳到原生胶片。','B-Refined 穿瞳到原生胶片，胶片色调在切点延续。')
  m+='F0774→F0775 是保留的仰日切俯地。获批小样亮度均值跃迁 +24.395/255，正式 +24.411/255，新增差 +0.016/255。\n'
  tmp=ready/'README.before-delivery.tmp'
  with tmp.open('x',encoding='utf-8-sig',newline='\n') as f:f.write(m)
  os.replace(tmp,md)
 promote(r,tech,i,ih)
 diffwhere(sha(DELIVERY/'input-lock.json'),tq['input_lock_sha256'],'Destination input lock')
 diffwhere(sha(DELIVERY/'independent-QC.json'),ih,'Destination independent report')
 diffwhere(sha(DELIVERY/'QC.json'),tech,'Destination technical report')
 for q in [COMPAT,CANON]:
  toolprint(json.dumps(file(DELIVERY/q),ensure_ascii=False))
if __name__=='__main__':
 must(not sys.flags.optimize and len(sys.argv)==5,'root conditional go plus both proof SHA values required')
 run(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]),sys.argv[4])
