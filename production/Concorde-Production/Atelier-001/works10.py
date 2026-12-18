"""ATELIER 001 | nested aircraft subassemblies and original mechanical research geometry."""
from forge8 import *
def buildwing():
 g=plane(5)[getmat(5,0)]
 p=g[:,:18].reshape(-1,6)
 ys,n=np.unique(p[:,1],return_counts=True);ys=ys[n>250]
 env=[]
 for y in ys:
  q=p[p[:,1]==y];lo,hi=q[:,0].min(),q[:,0].max()
  Xs=np.linspace(lo,hi,101)
  def curve(side):
   v=q[side*q[:,5]>=0];v=v[np.argsort(v[:,0])];return np.interp(Xs,v[:,0],v[:,2])
  env.append((lo,hi,curve(-1),curve(1)))
 return ys,np.array([q[1] for q in env]),env
ys,leading,env=buildwing()
def edge(y):return np.interp(np.abs(y),ys,leading)
def wprofile(y,x):
 i=np.argmin(np.abs(ys-abs(y)));a,b,lo,hi=env[i];xx=np.linspace(a,b,len(lo))
 bot=np.interp(x,xx,lo);top=np.interp(x,xx,hi)
 return (top+bot)*.5,np.maximum(.005,(top-bot)*.42)
def wing(side):
 name='Port' if side==1 else 'Starboard'
 b='Wing/'+name+'/'; s=side
 base=V(-.65,s*5.3,.47)
 g=plane(5 if s==1 else 6)
 # Free the leading edge, then separate each elevon and two skin surfaces.
 q=pts(g)
 g,le=split(g,q[:,:,0]-edge(q[:,:,1])+.82)
 for j,p in enumerate(cuts(le,1,[-8,-3.5] if s<0 else [3.5,8])):
  soffit(b+'droop%d'%j,p,base,V(1.76,s*.83,.14),V(.36,s*.45,.21*j),stagger=j*.24,skin='wing',thick=.018)
 q=pts(g);y=np.abs(q[:,:,1])
 seals,g=split(g,q[:,:,0]+17.44-.044*y)
 for j,p in enumerate(cuts(seals,1,[-10.12,-6.42,-3.43] if s<0 else [3.43,6.42,10.12])):
  soffit(b+'elevon%d'%j,p,base,V(-1.8,s*.12,0),V(-.39*j,s*(j-1.5)*.39,-.23*j),spin=V(0,-13,0),stagger=.23*j,skin="wing",thick=.018)
 # A mid-camber field sampled from the same moving airfoil.
 q=pts(g).reshape(-1,3); ix=np.searchsorted(ys,abs(q[:,1]));ix=np.clip(ix,1,len(ys)-1)
 ix-=((abs(q[:,1])-ys[ix-1])<(ys[ix]-abs(q[:,1]))).astype(int)
 z=np.zeros(len(q),'f')
 for i in np.unique(ix):
  loc=ix==i;z[loc]=wprofile(ys[i],q[loc,0])[0]
 low,top=split(g,(q[:,2]-z).reshape(-1,3))
 for upper,h in [(1,top),(-1,low)]:
  # sparse broad panels rather than a spray of debris
  for j,p in enumerate(cuts(h,1,[-8.25,-4.16] if s<0 else [4.16,8.25])):
   k=j if s==1 else 2-j
   soffit(b+('dorsal' if upper==1 else 'ventral')+str(k),p,base,
    V(0,s*.44,upper*(2.52 if upper>0 else 1.67)),V(.38*(1-k),s*(k-1)*.94,upper*.55*k),spin=X*s*upper*6,stagger=.21*k,skin='wing',thick=.026)
 for j,x in enumerate(np.arange(-16.8,9.31,1.49)):
  ym=np.interp(x+.98,leading[::-1],ys[::-1])-.075
  if ym<1.13:continue
  samples=np.linspace(.97,min(ym,12.35),max(3,int(ym*2.12)))
  web=[];rail=[]
  for i,y in enumerate(samples):
   z,h=wprofile(y,x);h=max(.017,h-.021)
   p=V(x,y*s,z);u=p+Z*h;v=p-Z*h
   if i:
    web.append(tile([[lastu,lastv,v,u]],TI if j%3 else NI))
    for a,d in [(lastu,u),(lastv,v)]:
     rail.append(bar(a,d,.058,.046,AL if j%4 else AU))
    if i%3==1:rail.append(cyl(lastv,u,.026,NI,6))
   lastu,lastv=u,v
  F.add(b+'spar%02d'%j,web,base,O,X*(j%3-1)*.08,stagger=.05*j)
  F.add(b+'cap%02d'%j,rail,base,O,Z*(.24+.038*(j%3)),stagger=.04*j)
 for i,y in enumerate(np.arange(1.45,12.21,.85)):
  rail=[];xmax=min(float(edge(y))-.98,.6);xs=np.linspace(-16.86,xmax,max(3,round((xmax+16.86)/1.17)+1))
  if xs[-1]<-16.51:continue
  for j,x in enumerate(xs):
   z,h=wprofile(y,x);p=V(x,s*y,z);u=p+Z*h*.84;v=p-Z*h*.84
   if j:
    rail.extend([bar(lastu,u,.041,.043,AL),bar(lastv,v,.041,.043,NI),cyl(lastv,u,.024,NI,7),cyl(lastu,v,.021,TI,7)])
   lastu,lastv=u,v
  F.add(b+'lattice%02d'%i,rail,base,O,V(0,s*.1,-.22),stagger=i*.056)
 # Actuator bodies and exposed piston rods on the trailing hinge line.
 for j,y in enumerate([1.53,2.96,6.82,8.55,10.56,11.85]):
  z,h=wprofile(y,-16.62);q=V(-16.55,s*y,z);size=np.clip(h/.125,.245,.86)
  F.add(b+'jack%02d'%j,[cyl(q+X*.62,q-X*.22,.085*size,TI),cyl(q-X*.22,q-X*.61,.038*size,SS),ring(q, X,.105*size,.032*size,.084,AU,16)],base,-X*.82,-Z*.49)
def fin():
 b='Fin/';base=V(-4.33,0,3.55)
 g=plane(4);p=pts(g)
 rud,g=split(g,p[:,:,0]+25.58-.143*p[:,:,2])
 for i,r in enumerate(cuts(rud,2,[4.28])):
  F.add(b+'rudder%d'%i,r,base,-X*2.1,V(-.36,0,.8*(i-.5)),spin=V(0,0,12*(1-2*i)),source=True)
 for j,g0 in enumerate(split(g,pts(g)[:,:,1])):
  s=2*j-1
  soffit(b+'skin%d'%s,g0,base,Y*s*1.85,V(s*.57,s*.54,0),spin=Z*3*s,skin='fin',thick=.027)
 # Structural grille: tapered fin box under the two removable faces.
 n=13
 for j,z in enumerate(np.linspace(1.48,7.48,n)):
  x1=-25.10+.143*z;x2=np.interp(z,[1.48,2,2.5,3,4,5,6,7.48],[-14.71,-16.57,-17.62,-18.56,-19.84,-20.84,-21.88,-23.01])
  mesh=[bar((x1,0,z),(x2,0,z),.036,.093,NI)]
  if j:
   for a,x in enumerate(np.linspace(x1,x2,4)):
    mesh.append(bar((x,0,z),(np.interp(a/3,[0,1],[prev1,prev2]),0,pz),.038,.077,TI if a%3 else AL))
   mesh.append(bar((x1,0,z),(.68*prev1+.32*prev2,0,pz),.028,.048,AU))
  prev1,prev2,pz=x1,x2,z
  F.add(b+'fin_web%02d'%j,mesh,base,O,Z*(j-6)*.092)
def rotor(x,y,z,r,seq,hp=False,turb=False):
 # Axisymmetric disk and individually twisted aerofoil vanes.
 p=V(x,y,z);count=31+seq%3*3 if not hp else 39+seq%3*3
 if turb:count=36
 h=r*(.42+.044*seq if not hp else .598+.031*seq)
 if turb:h=.245
 disk=[lathe(p,X,[(-.046,.083),(-.046,h*.76),(-.027,h),(.027,h),(.046,h*.76),(.046,.083),(-.046,.083)],NI if not hp else TI,40),
       ring(p,X,h*.79,.018,.095,ST,36)]
 a=(np.arange(count)*2*pi/count+seq*.091)[:,None,None]
 b=np.array([0,.29,.67,1],float)[None,:,None]
 rr=h+(r-h)*b
 aa=a+.048*b**1.85
 t=np.array([-.5,-.22,.23,.5,.21,-.25,-.5])[None,None,:]
 lift=np.array([0,.20,.161,0,.012,.048,0])[None,None,:]
 chord=.082 if not turb else .137
 twist=(.54+b*.47)*(1 if hp else -1)
 cx=chord*(t*np.cos(twist)-lift*np.sin(twist))
 cy=chord*(t*np.sin(twist)+lift*np.cos(twist))
 xp=x+cx+.026*b**2;yp=y+rr*np.cos(aa)-cy*np.sin(aa);zp=z+rr*np.sin(aa)+cy*np.cos(aa)
 q=np.stack(np.broadcast_arrays(xp,yp,zp),-1)
 blades=np.stack([q[:,:-1,:-1],q[:,1:,:-1],q[:,1:,1:],q[:,:-1,1:]],-2)
 disk.append(tile(blades,SS if seq%2 else AL))
 return disk
def engine(side):
 s=side;name='Port' if s==1 else 'Starboard'
 pre='Olympus/'+name+'/'
 pod=V(-1.55,s*2.14,-5.04)
 g=plane(7 if s==1 else 8)
 # Projected planes at intake lip, bay and exhaust. Do not assign entire cross-panel triangles to a single side.
 div=4.927
 for raw,h in enumerate(split(g,s*pts(g)[:,:,1]-div)):
  sign=raw*2-1
  y=s*(div+sign*.716);z=-1.54
  base=pod+V(.62*sign,s*.52*sign,-.71*sign)
  b=pre+str(raw)+'/'
  drift=V(.53*sign,s*.94*sign,-.68*sign)
  exhaust,back,casing,scoop=cuts(h,0,[-18.102,-16.94,-10.14])
  F.add(b+'secondary',exhaust,base,drift-X*3.35,-X*1.65,source=True)
  F.add(b+'primary',back,base,drift-X*2.83,-X*.48,source=True)
  F.add(b+'inlet',scoop,base,drift+X*3.32,X*1.84,source=True)
  for k,q in enumerate(split(casing,pts(casing)[:,:,2]+1.52)):
   e=2*k-1
   soffit(b+'fairing%d'%k,q,base,drift+Z*e*1.1,V(0,s*e*.43,e*.35),spin=X*e*13,skin='casing',thick=.024)
  F.add(b+'compressor_shaft',cyl((-16.24,y,z),(-10.82,y,z),.079,SS,20),base,drift)
  # 593B: two compressor spools of seven stages each, then two turbine wheels.
  for i in range(14):
   hp=i>=7
   r=.586-i*.0115;x=-10.96-i*.166
   off=(6.5-i)*.221+.46
   if not hp:off+=.5
   F.add(b+'compressor%02d'%i,rotor(x,y,z,r,i%7,hp),base,drift+X*(.8 if hp else 1.3),X*(off-(.8 if hp else 1.3)),spin=X*(i*5.74),stagger=i*.063)
  for part,x in enumerate([-10.61,-11.996,-13.274]):
   p=V(x,y,z);r=.61-.076*part
   mesh=[ring(p,X,r,.056,.135,NI),ring(p+.035*X,X,r+.018,.023,.026,SS),ring(p,X,.203,.062,.152,TI)]
   if part==0:mesh.append(lathe(p,X,[(.03,.173),(.24,.159),(.41,.115),(.47,.04),(.48,0)],ST,48))
   for j in range(12):
    a=2*pi*j/12;v=V(0,sin(a),cos(a));mesh.append(bar(p+.18*v,p+r*v,.057,.031,AL))
   F.add(b+'carrier%d'%part,mesh,base,drift+X*(1.66-part*.99),X*(1.37-part*.85))
  # Upper/lower modular compressor casing with separated flanges.
  for k in range(2):
   x=-11.38-k*1.217;r=.617-k*.079
   for j in range(2):
    q=2*j-1
    mesh=[lathe(V(x,y,z),X,[(-.552,r-.042),(-.551,r),(-.498,r+.021),(-.475,r),(.407,r+.012),(.455,r+.047),(.504,r+.047),(.504,r-.022)],TI if k else NI,32,(j*pi,(j+1)*pi))]
    for a in [-.464,.095,.402]:
     mesh.append(ring(V(x+a,y,z),X,r+.044,.042,.032,AU if a==.095 else SS,32,(j*pi,(j+1)*pi)))
    F.add(b+'spool_shell%d.%d'%(k,j),mesh,base,drift+X*(1.4-k*.98),V(.85-k*.8,-q*1.21,0))
  for j in range(10):
   a=j*2*pi/10;v=V(0,cos(a),sin(a));o=V(-13.977,y,z)+v*.314
   mesh=[lathe(o,X,[(-.487,.06),(-.38,.119),(.19,.124),(.32,.115),(.441,.074)],CU if j%2 else NI,18),
         ring(o-.21*X,X,.133,.012,.066,TI,18),ring(o+.19*X,X,.132,.011,.021,AU,18)]
   F.add(b+'combustion%d'%j,mesh,base,drift-X*.95,-.27*X+v*.33,stagger=j*.08)
  for i in range(2):
   x=-14.789-i*.344
   F.add(b+'turbine%d'%i,rotor(x,y,z,.531+i*.022,i,True,True),base,drift-X*1.25,-X*(.57+.33*i),spin=X*(-14+i*8))
  p=V(-16.114,y,z)
  mesh=[lathe(p,X,[(-.81,.544),(-.751,.595),(-.635,.613),(.62,.591),(.67,.568),(.75,.56),(.75,.527),(-.72,.563)],TI,52)]
  for j in range(8):mesh.append(ring(p+X*(-.68+j*.189),X,.621,.031,.034,NI if j not in [1,6] else AU,44))
  for j in range(12):
   v=V(0,sin(j*pi/6),cos(j*pi/6))
   mesh.append(cyl(p+v*.629-X*.58,p+v*.629+X*.59,.014,SS,7))
  F.add(b+'reheat',mesh,base,drift-X*2.18,-X*.57)
  # Separate formed end plate closes the gap from the rectangular nacelle to a circular jet pipe.
  # An open bore continues back through the reheat liner. Retaining collars, not a solid end-cap.
  ends=[]
  t=np.linspace(0,2*pi,65)
  for depth,outer in [(-17.74,.701),(-17.667,.699)]:
   yz=np.stack([np.cos(t),np.sin(t)],axis=1)
   scale=1/np.sum(np.abs(yz/np.array([outer,.761]))**11,axis=1)**(1/11)
   outerring=np.column_stack([np.full(len(t),depth),np.array([y,z+.045])+yz*scale[:,None]])
   innerring=np.column_stack([np.full(len(t),depth),np.array([y,z])+yz*.487])
   ends.append((outerring,innerring))
  plate=[net(np.stack(ends[0]),ST),net(np.stack(ends[1]),TI),net(np.stack((ends[0][0],ends[1][0])),ST),
    net(np.stack((ends[0][1],ends[1][1])),TI),ring(V(-17.752,y,z),X,.693,.05,.065,TI,64),
    ring(V(-17.769,y,z),X,.663,.023,.069,NI,64),ring(V(-17.765,y,z),X,.535,.034,.079,ST,64),
    lathe(V(-17.305,y,z),X,[(-.452,.482),(-.448,.514),(.47,.589),(.48,.527),(-.452,.482)],ST,56)]
  for j in range(24):
   v=V(0,cos(j*pi/12),sin(j*pi/12))
   p=V(-17.783,y,z)+v*.673
   plate.append(cyl(p-X*.025,p+X*.018,.016,AL,6))
  F.add(b+'rear_frame',plate,base,drift-X*2.73,-X*.413)
  # The earlier cut showed turbine wheels through the gap BEHIND the dark throat.
  # Bridge the two existing lip sections with a complete, open-ended transition liner.
  bridge=lathe(V(-18.6,y,z+.011),X,[(-.841,.474),(-.839,.536),(-.648,.572),(-.405,.60),
        (.314,.628),(.818,.634),(.865,.631),(.865,.462),(-.841,.474)],ST,68)
  liner=[bridge]
  for j in range(4):
   liner.append(ring(V(-19.27+.437*j,y,z+.011),X,.593+j*.023,.027,.038,TI if j!=2 else NI,52))
  lip=V(-17.637,s*(4.927+sign*.021),-1.524)
  liner.append(box(lip,(.128,.053,1.51),ST))
  liner.append(box(V(-17.592,y+sign*s*(-.598),-2.233),(.127,.237,.123),ST))
  F.add(b+'transition_liner',liner,base,drift-X*2.83,-X*.48)
  # Bolt circles and accessory lines travel with the correct casing, not with a floating debris layer.
  for shell in range(2):
   xp=-11.38-shell*1.217;r=.617-shell*.079
   for j in range(2):
    q=2*j-1;anchor=V(xp,y,z)
    fast=[]
    for l in range(16):
     a=(j+(l+.5)/16)*pi
     vec=V(0,-sin(a),cos(a));p=anchor+vec*(r+.027)+X*.495
     fast += [cyl(p-X*.023,p+X*.024,.0162,ST,6),cyl(p+X*.024,p+X*.038,.0124,SS,6)]
    F.add(b+'fastener_ring%d.%d'%(shell,j),fast,base,drift+X*(1.4-shell*.98),V(.85-shell*.8,-q*1.21,0)+X*.19)
  for j in range(3):
   start=V(-11.26,y-.377-.051*j,z-.42+j*.045)
   way=[start,start-X*.26-Z*.079,start-X*1.61-Z*.035,start-X*1.8+Z*.08,start-X*2.64+Z*.021,start-X*2.85+Z*.147]
   line=[]
   for l,(v0,v1) in enumerate(zip(way[:-1],way[1:])):
    line.append(cyl(v0,v1,.017 if j<2 else .021,[CU,SS,ST][j],10))
    if l in [0,2,4]:line.append(ring(v0,norm(v1-v0),.033,.013,.051,NI,10))
   F.add(b+'service_line%d'%j,line,base,drift-Z*.378,V(-.08*j,-.332-.115*j,-.582))
def gear():
 # In closed position these compact packs lie within the lower fuselage; exploded pose is illustrative.
 for k,(x,y,z,length,r) in enumerate([(14.7,0,-.91,3.11,.394),(-9.58,-.513,-.619,3.17,.493),(-9.58,.513,-.619,3.17,.493),(-21.7,0,-.21,1.59,.219)]):
  b='Gear/%02d/'%k;main=k in [1,2];h=1 if k==0 else -1;ls=.58 if k==3 else 1
  pivot=V(x,y,z);xax=-X*h
  roll=V(0,-h*88,0)
  s=np.sign(y)
  base=V(4.29 if k==0 else (-4.8 if k==3 else 0),s*2.472,-3.82 if k==0 else -3.26)
  def add(n,mesh,d=O,e=O):
   F.add(b+n,mesh,base,d,e,spin=roll,pivot=pivot,stagger=k*.18)
  tip=pivot+xax*length
  add('trunnion',[cyl(pivot-Y*.35*ls,pivot+Y*.35*ls,.114*ls,ST),cyl(pivot,tip-xax*length*.38,.114*ls,NI)])
  add('oleo',[cyl(tip-xax*length*.42,tip,.083*ls,SS),ring(tip-xax*length*.36,X,.162*ls,.072*ls,.117*ls,AU,24)],-Z*.52)
  for u in [-1,1]:
   q=pivot+Y*u*.26*ls+Z*.15*ls
   add('drag%d'%u,[cyl(q,pivot+xax*length*.49,.036*ls,AL,9),cyl(pivot+Y*u*.138,pivot+xax*length*.72+Y*u*.108,.025*ls,TI,8)],Y*u*.39*ls,-Z*.28)
  for j,xx in enumerate([-.567,.567] if main else [0]):
   q=tip+X*xx
   add('axle%d'%j,cyl(q-Y*.31*ls,q+Y*.31*ls,.085*ls,NI),V(0,0,-.98),V(0,xx,0))
   for u in [-1,1]:
    p=q+Y*u*.211*ls;pr=b+'wheel%d.%d'%(j,u);m=V(0,u*.455*ls,-1.18)
    profile=[(-.38,.66),(-.37,.765),(-.31,.925),(-.22,.986),(-.152,1.),(.152,1.),(.22,.986),(.31,.925),(.37,.765),(.38,.66),(.36,.574),(-.36,.574),(-.38,.66)]
    mesh=[lathe(p,Y,np.array(profile)*r,BK,36)]
    for jj in [-1,0,1]:mesh.append(ring(p+Y*r*jj*.125,Y,r*1.006,.017*r,.023*r,ST,36))
    add('tyre%d.%d'%(j,u),mesh,m,V(0,xx+u*.22,-.15))
    add('hub%d.%d'%(j,u),[ring(p,Y,r*.61,.16*r,.674*r,AL,30),cyl(p-.28*r*Y,p+.28*r*Y,.46*r,TI,28),cyl(p-.367*r*Y,p+.367*r*Y,.206*r,NI,28)],m,V(0,xx-u*.237,-.15))
def roof():
 g=plane(1)
 for j,p in enumerate(cuts(g,0,[-9.11,-6.51,-4.18])):
  x=windows[j];b='Science/station%d/'%j
  base=X*(-1.4 if j<1 else 0)
  glaze=np.where((p[:,24]>.90),1,np.where(p[:,21]>.44,2,0))
  for k,part in by(p,glaze):
   F.add(b+'roof%d'%k,part,base,Z*(4.1+.18*(j%2)),Z*[1.03,2.27,1.661][k],source=True,stagger=j*.14)
  # Body stations, nose to tail: London/QMC, Paris, CNRS, Los Alamos.
  # Their optical architectures differ. These are original cutaway miniatures.
  v=V(x,-.073,0)
  support=[box(v-Z*.566,(1.33,.696,.091),AL),box(v-Z*.502,(1.21,.612,.047),ST)]
  for sign in [-1,1]:
   a=v+Y*sign*.311
   support += [bar(a-Z*.558-X*.573,a+Z*.68-X*.441,.047,.048,AL),
               bar(a-Z*.558+X*.575,a+Z*.68+X*.441,.047,.048,AL),
               bar(a+Z*.68-X*.48,a+Z*.68+X*.48,.04,.048,NI)]
   for u in [-1,1]:
    c=a+X*.524*u-Z*.501
    support += [ring(c,Z,.039,.015,.034,ST,12),cyl(c,c+.05*Z,.021,SS,6)]
  F.add(b+'pallet',support,base,-Z*.238,-Z*.225)
  for sign in (-1,1):
   p=v+Y*sign*.215
   F.add(b+'truss%d'%sign,[bar(p-Z*.44,p+Z*1.094,.036,.04,AL),bar(p+Z*.596+X*.302,p+Z*1.082,.027,.036,NI),
       ring(p+Z*1.101,Y,.085,.033,.073,AU,24),cyl(p+Z*1.101-Y*.057,p+Z*1.101+Y*.057,.048,SS,24)],base,Y*.049*sign,Y*.082*sign)
  if j==1:
   # A film-based photographic system with a cylindrical lens collar and a twin-can magazine.
   F.add(b+'photographic_barrel',[cyl(v+Z*.64,v+Z*1.204,.131,ST,52),
      ring(v+Z*1.196,Z,.141,.018,.069,NI,52),ring(v+Z*.78,Z,.147,.042,.052,AU,52),
      ring(v+Z*1.113,Z,.146,.033,.017,SS,48),cyl(v+Z*1.17,v+Z*1.19,.119,GL,52)],base,O,Z*.39)
   h=v+Z*.331
   F.add(b+'photographic_body',[box(h,(.437,.338,.559),BK),box(h+Z*.298,(.355,.31,.047),NI),
     cyl(h+X*.209,h+X*.26,.111,TI,32),cyl(h-Y*.178,h-Y*.207,.079,AL,28)],base,O,Z*.086)
   for side in (-1,1):
    p=h+X*.272*side-Z*.182
    F.add(b+'magazine%d'%side,[cyl(p-Y*.13,p+Y*.13,.198,ST,48),ring(p-Y*.122,Y,.205,.014,.045,AL,48),
      cyl(p-Y*.12,p-Y*.16,.047,NI,24)],base,X*.099*side,X*.14*side)
   continue
  r=[.102,.128,.152,.173][j];p=v+Z*1.10
  axis=norm(V(-1,0,1));mirror=[cyl(p,p+axis*.015,r,SS,48),ring(p,axis,r+.017,.018,.044,AU,48),cyl(p-Y*.232,p+Y*.232,.017,NI,20)]
  F.add(b+'tracker',mirror,base,O,Z*.28)
  if j==0:
   # 8 cm first lens, optical fold down the Los Alamos rail.
   h=p-X*.375;d=h-Z*.852
   F.add(b+'objective_80mm',[cyl(p-X*.163,p-X*.177,.04,GL,48),ring(p-X*.164,X,.061,.021,.046,NI,48),
     cyl(h,h+norm(V(1,0,-1))*.017,.082,SS,38),ring(h,norm(V(1,0,-1)),.098,.016,.028,ST,38)],base,O,-X*.136)
   F.add(b+'vertical_rail',[bar(h+Y*.105-Z*.01,d+Y*.105,.039,.043,AL),
      cyl(d+Z*.027,h-Z*.095,.078,TI,36),ring(h-Z*.147,Z,.088,.014,.044,NI,36),ring(d+Z*.072,Z,.095,.016,.038,AU,36),
      box(d-Z*.158,(.326,.324,.308),ST),box(d-Z*.424,(.344,.345,.17),AL)],base,-X*.173,-X*.11)
  elif j==2:
   h=p-X*.61
   F.add(b+'optical_tube',[cyl(h,h+X*.381,.102,ST,32),ring(h+X*.376,X,.115,.023,.075,AU,32),cyl(h+X*.408,h+X*.42,.096,GL,32)],base,-X*.13,-X*.128)
   F.add(b+'receiver',[box(v-X*.377-Z*.346,(1.14,.58,.148),TI),box(v-X*.52+Z*.138,(.511,.515,.67),BL),
     cyl(v-X*.565+Z*.477,h,.121,NI,28),ring(h-Z*.216,Z,.133,.021,.034,ST,26)],base,-X*.124,-Z*.168)
  else:
   # QMC interferometer, as seen in Lesurf's Toulouse test photographs.
   h=v+Z*.196
   mesh=[box(h,(.783,.494,.678),TI),box(h+Z*.351,(.924,.558,.075),AL),box(h-Z*.38,(.911,.563,.107),ST)]
   for e in (-1,1):
    for k in (-1,1):mesh.append(bar(h+V(.396*e,.259*k,-.40),h+V(.396*e,.259*k,.39),.036,.046,NI))
   for k in range(6):
    a=h+V((k-2.5)*.108,-.25,.111);mesh.extend([cyl(a,a-Y*.049,.028,BK,14),cyl(a-Y*.05,a-Y*.055,.012,SS,12)])
   F.add(b+'interferometer',mesh,base,O,Z*.074)
   h=p-X*.402
   F.add(b+'folding_head',[box(h+V(0,0,-.207),(.266,.29,.535),ST),cyl(h,h+X*.211,.131,AL),
    ring(h+X*.226,X,.141,.023,.032,AU),cyl(h+.22*X,h+.23*X,.11,GL,28)],base,-X*.113,-X*.139)
   for a in (-1,1):
    u=v+Y*.327*a
    F.add(b+'harness%d'%a,[cyl(u+Z*.675,u-Z*.347,.018,ST,8),cyl(u-Z*.347,v-X*.266-Z*.441,.017,ST,8)],base,O,Y*a*.1)
def allparts(folder):
 hull();roof();fin()
 for s in [1,-1]:wing(s);engine(s)
 gear()
 F.save(R/folder)
if __name__=='__main__':allparts(sys.argv[1])

