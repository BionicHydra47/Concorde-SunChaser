"""Audit timestamps, IDR joins and exact compressed picture payloads. Does not decode or modify media."""
from join import *
def probe_packets(path):
 args=[PROBE,'-v','error','-select_streams','v:0','-show_packets','-show_entries','packet=pts,dts,duration,flags,size,pos','-of','json',path]
 ps=json.loads(call(args))['packets']
 assert len(ps)==N and sorted(q['pts'] for q in ps)==[k*1000 for k in range(N)]
 assert all(q['duration']==1000 and q['dts']==ps[0]['dts']+k*1000 for k,q in enumerate(ps))
 for j in [0,LEFT,RIGHT]:
  assert ps[j]['pts']==j*1000 and 'K' in ps[j]['flags']
 assert all(j*1000<=q['pts']<(j+n)*1000 for j,n in [(0,LEFT),(LEFT,LEN),(RIGHT,N-RIGHT)] for q in ps[j:j+n])
 return ps
def payload(f,q):
 f.seek(int(q['pos']))
 buf=f.read(int(q['size']))
 assert len(buf)==int(q['size'])
 return buf
def nals(b):
 offset=0;tags=[]
 while offset<len(b):
  n=int.from_bytes(b[offset:offset+4],'big')
  assert n>0 and offset+4+n<=len(b)
  tags.append(b[offset+4]&31);offset+=4+n
 return tags
def packets(kind):
 guard(1400,1100)
 src=SRC[kind];dst=output(kind)
 meta1=profile(src,N,kind);meta2=profile(dst,N,kind)
 assert meta1==meta2
 a=probe_packets(src);b=probe_packets(dst)
 assert a[0]['dts']==b[0]['dts']
 cuts={};changed=[]
 log('checking compressed samples',kind,resources())
 signed=hashlib.sha256()
 with src.open('rb') as sf,dst.open('rb') as df:
  for k,(a0,b0) in enumerate(zip(a,b)):
   if k%150==0:alive()
   x=payload(sf,a0);y=payload(df,b0)
   if k in (0,LEFT,RIGHT):
    before,after=nals(x),nals(y)
    assert 5 in before and 5 in after
    cuts[k]=dict(before=before,after=after)
   if k<LEFT or k>=RIGHT:
    assert x==y and all(a0[q]==b0[q] for q in ('pts','dts','duration','flags','size')),(k,a0,b0)
    signed.update(y)
   elif x!=y:changed.append(k)
 assert len(changed)==LEN
 sourcehash=sha(src)
 assert sourcehash==baseline()[src.name]
 note=dict(baseline=str(src),baseline_sha256=sourcehash,track=str(dst),sha256=sha(dst),size=dst.stat().st_size,
  frames=N,metadata=meta2,pts=[0,2919000],dts=[b[0]['dts'],b[-1]['dts']],idr_nal_types=cuts,
  original_samples_retained=N-LEN,unchanged_packet_bytes_outside=True,unchanged_pts_dts_outside=True,
  unchanged_sample_sha256=signed.hexdigest(),changed_sample_indices_decode_order=changed)
 write(Q/f'{kind}-packets.json',note)
 log('payload, IDR, source SHA, timestamps OK',kind,note['sha256'])
if __name__=='__main__':
 for kind in sys.argv[1:]:packets(kind)
