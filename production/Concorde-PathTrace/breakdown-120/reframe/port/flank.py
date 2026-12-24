from angles import *
from glazing import make_glass
def flankcam(d,angle=15.,xc=.445,yc=.365,source=SOURCE):
 # F1000 from the other side of the aircraft. Preserve its altitude angle
 # and pinhole gate. All coordinates, including markings, remain in 3D.
 a=load(FR/f'F{source:04}.json')['camera']
 fw=np.array(a['fw']);fw[1]=abs(fw[1])
 t=math.radians(angle)
 r0=unit(np.array([1.,0.,0.])-fw*fw[0]);u0=np.cross(r0,fw)
 rt=r0*np.cos(t)-u0*np.sin(t);up=r0*np.sin(t)+u0*np.cos(t)
 shift=-fw+(1.-2*xc)*a['scale']*rt+(2*yc-1.)*a['scale']*(1608/3840)*up
 c=np.array(load(PUPIL)['centre'])
 a.update(fw=fw.tolist(),right=rt.tolist(),up=up.tolist(),cam=(c+shift*d).tolist())
 assert np.allclose(project(a,c),[xc*3840,yc*1608,d])
 return a
def choice(names,fun):
 g=load(HOME/'stations.json')
 p=np.array([s['primary']['center_m'] for s in g['stations']]);p[1]=g['hero_exact']['centre']
 return {k:dict(camera=fun(d),depth_m=d,centres_4k_px_z_m=project(fun(d),p)) for k,d in names.items()}
if __name__=='__main__':
 out=HOME/'flank';out.mkdir(exist_ok=True)
 scenes=choice(dict(A_glass=1.,B_four=10.5,C_spine=21.,D_airframe=76.),flankcam)
 save(out/'cameras.json',scenes)
 run(out,scenes,(1920,804),160,2.05,lens=make_glass)
 sheet(out,scenes)
