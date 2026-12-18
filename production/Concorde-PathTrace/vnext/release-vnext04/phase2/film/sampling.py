"""Raise native film sampling while holding the winning motion/actions unchanged."""
def replace(s,a,b):
 if s.count(a)!=1:raise RuntimeError("bad frozen GLSL source at " + a)
 return s.replace(a,b)
def improve(source,kind):
 is_print=kind=='print'
 if is_print:
  # An exact integer address of the texture at zero projected movement, but
  # inside the actual print material; no older picture/border passes enter.
  source=replace(source,'vec3 raw=textureLod(shot,pos,mip).rgb;', '''
 vec3 raw=tick==0.?texelFetch(shot,ivec2(gl_FragCoord.x,dim.y-gl_FragCoord.y),0).rgb:
                    textureLod(shot,pos,mip).rgb;''')
  return replace(source,''' int bins=(tick>1. && tick<29.)?13:3;
 for(int i=0;i<bins;i++)c+=screen(p,.84*(2.*float(i)/float(bins-1)-1.))/float(bins);''','''
 // The actual in-focus paper can move about 10 px during the shutter's
 // open interval. Integrate across the approved short shutter.
 int bins=(tick>1. && tick<29.)?21:7;
 int nsp=tick==0.?1:4;
 const vec2 grid[4]=vec2[4](vec2(-.28,-.09),vec2(.09,-.28),vec2(.28,.09),vec2(-.09,.28));
 for(int i=0;i<bins;++i){
   float tau=.84*(2.*(float(i)+.5)/float(bins)-1.);
   for(int j=0;j<nsp;++j)c+=screen(p+(nsp<2?vec2(0.):grid[j]/dim.x),tau);
 }
 c/=float(bins*nsp);''')
 return replace(source,''' int bins=tick>23.&&tick<219.?9:3;
 for(int i=0;i<bins;i++)col+=screen(p,2.*float(i)/float(bins-1)-1.)/float(bins);''','''
 // Near-static glass/plate joins retain the full-grade optical quantization;
 // stop re-antialiasing the already Lanczos-filtered physical camera raster.
 bool live=tick>=234.5;
 int bins=tick>23.&&tick<219.?17:7;
 int nsp=live?1:4;
 const vec2 grid[4]=vec2[4](vec2(-.28,-.09),vec2(.09,-.28),vec2(.28,.09),vec2(-.09,.28));
 for(int i=0;i<bins;++i){
   float tau=2.*(float(i)+.5)/float(bins)-1.;
   for(int j=0;j<nsp;++j)col+=screen(p+(nsp<2?vec2(0.):grid[j]/dim.x),tau);
 }
 col/=float(bins*nsp);''')

