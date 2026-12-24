"""Use the B2 tool finish and 281/274mm crown under the pursuit light field."""
from stations import *
SRC=V04/'phase2/lens'
def vector(x):
 return 'vec3('+','.join(format(float(a),'.11f') for a in x)+')'
def make_glass(body,grade):
 p=load(PUPIL)
 C,N,U,V=[np.array(p[k]) for k in ('centre','normal','U','V')]
 X=unit(.445*U-.895*V);Y=unit(np.cross(N,X))
 pre='\n'.join('const vec3 '+k+'='+vector(v)+';' for k,v in dict(apertureCentre=C,axisN=N,locX=X,locY=Y).items())+'\n'
 gl=(SRC/'phase2-refined-port.glsl').read_text('utf8')
 m=(SRC/'phase2-refined-transport.py').read_text('utf8')
 aid=gl[gl.index('float toolFinish('):gl.index('vec2 slopes(')]
 crown=gl[gl.index('vec3 traversePortal('):gl.index(' // Deep narrow bore;')]
 crown=crown[:crown.index(' optical=')]+crown[crown.index(' if(w.z>'):];crown=crown.replace(',vec2 px,bool eye,out vec4 optical','')
 crown=crown[:crown.index(' float primary=')]+crown[crown.index(' vec3 outer='):]
 bore=gl[gl.index(' // Deep narrow bore;'):gl.index(' if(loss>=0.)')]
 rear=gl[gl.index(' if(loss>=0.)'):gl.index(' vec3 refl=')].replace('return dark*','return reflected+dark*')
 polish=m[m.index("'''   vec3 local_f=")+3:]
 polish=polish[:polish.index('   float alpha=rough*rough')]
 polish=polish.replace('smoothstep(1154.,1176.,portField.w)','1.')
 polish=polish.replace('   float rr=length(local_f.xy);','   float rr=length(local_f.xy);\n   int kind=int(rr>.059 && rr<.1165 && local_f.z>-.004 && local_f.z<.013)*21;')
 refl=(HOME/'sun-glare.glsl').read_text('utf8')
 addon=pre+aid+crown+bore+refl+rear+'''
 float boreVig=smoothstep(.0,6.,-loss);
 float tr=exp(-length(back-front)*.0037);
 vec3 sleeve=vec3(.00027,.00068,.00104)*(.27+boreVig*tr);
 return reflected+sleeve;
}
'''
 intro='''
  if (m.props.w>.91 && m.props.w<.92 && distance(p,apertureCentre)<.0605){
   L+=beta*traversePortal(p,d);break;
  }
'''
 body=body.replace('void main(){',addon+'void main(){').replace('  vec3 from=p+',intro+'  vec3 from=p+')
 body=body.replace('  float alpha=rough*rough,a2=alpha*alpha;',polish+'  float alpha=rough*rough,a2=alpha*alpha;')
 assert 'vec3 traversePortal' in body and 'coat*filmAO' in body and 'vec3 from=p+' in body
 # Cool skylight, neutral enamel. Applied in scene-linear before V04 development.
 grade=grade.replace('z*=stockGain;','z*=stockGain*vec3(1.31,1.02,.823);')
 return body,grade
