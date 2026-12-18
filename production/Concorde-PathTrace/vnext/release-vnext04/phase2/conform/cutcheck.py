"""F0774/F0775: compare with locked P1.5 upward→downward cut, not same-shot equality."""
from common import *
def run(attempt):
 # Additional isolated QA record. No edits to inputs or encoded streams.
 run=scope(attempt)
 must(run.parent==C and run.name.startswith('attempt-'),'Not a production attempt')
 ready=scope(run/'ready')
 must(ready.is_dir() and not DELIVERY.exists(),'No candidate path')
 source=[
    ('approved',['phase1p5/filament/frames/F0774.png','flight/frames/F0775.png'],(1280,536)),
    ('production',['phase2/flight/frames/F0774.png','phase2/flight/frames/F0775.png'],(2560,1072))]
 out={};im=[]
 G=np.array([.2126,.7152,.0722])
 il=read(C/'input-lock.json')
 for name,names,d in source:
  xx=[]
  for f,rel in zip((774,775),names):
   path=R/rel
   ph,b=rgbpng(path,d)
   if name=='production':must(il['frames'][f]['png_sha256']==ph and h(b)==il['frames'][f]['rgb24_sha256'],'Wrong production path')
   a=Image.frombytes('RGB',d,b).resize((1280,536),Image.Resampling.LANCZOS)
   im.append(a)
   q=np.asarray(a,dtype=np.float32)@G;xx.append(q)
   out[f'{name}_{f}']={'frame':f,'timecode':tc(f),'source':str(path),'png_sha256':ph,'mean_luma_code':float(q.mean()),
      'luma_p50_90_95_99':np.percentile(q,[50,90,95,99]).tolist()}
  ma=float(np.abs(xx[1]-xx[0]).mean())
  out[name]={'mean_jump_8bit_code':float(xx[1].mean()-xx[0].mean()),'spatial_mean_absolute_difference_8bit':ma}
 a=out['approved']['mean_jump_8bit_code'];b=out['production']['mean_jump_8bit_code']
 out.update(method='Decoded native RGB. Both compared at 1280x536 via Lanczos (production only); 709 display luma weighting on unlinearized code values, not exposure EV. No depth or appearance parity assumed across this deliberate cut.',
            conclusion='Intentional cut from upward eclipse filament to downward terrain. Not a direct blend or same-perspective cut.',
            production_jump_minus_approved_code=b-a)
 must(abs(b-a)<.1,'Potential brightness drift from selected edit')
 dump(ready/'F0775-approved-exposure-reference.json',out)
 d=Image.new('RGB',(1340,430),(13,19,27));dr=ImageDraw.Draw(d);y=90
 ft=lambda n:ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
 white=(238,242,249)
 dr.text((14,16),'F0774→F0775 · 沿用已选切镜',font=ft(31),fill=white)
 dr.text((14,63),'不是同视角的接缝：先仰看弯月、再俯看沙漠。以下比较本轮是否新增加亮度跳变。',font=ft(17),fill=(170,191,199))
 for j,(pic,n,f) in enumerate(zip(im,['获批 P1.5','获批 P1 追影','正式 Phase 2','正式 Phase 2'],[774,775,774,775])):
  x=13+330*j;d.paste(pic.resize((320,134),Image.Resampling.LANCZOS),(x,y))
  dr.text((x,y+142),f'{n} · F{f:04d}',font=ft(19),fill=white)
  dr.text((x,y+173),tc(f),font=ft(17),fill=(137,208,222))
 dr.line((674,98,674,289),fill=(86,105,116),width=2)
 dr.text((14,311),f'获批亮度跳变 +{a:.3f}/255',font=ft(24),fill=white)
 dr.text((674,311),f'正式亮度跳变 +{b:.3f}/255',font=ft(24),fill=white)
 dr.text((14,363),f'差值 {b-a:+.3f}/255 · 全帧亮度均值；切镜前后构图不同是有意设计。',font=ft(19),fill=(174,187,196))
 dr.text((14,397),'所有参考帧均来自签定分支，未将低采样画面用于正式合版。',font=ft(16),fill=(148,165,177))
 d.save(ready/'F0775-approved-exposure-reference.png',compress_level=2)
 print('Approved cut evidence written. Luma drift',b-a,flush=True)
if __name__=='__main__':run(Path(sys.argv[1]))
