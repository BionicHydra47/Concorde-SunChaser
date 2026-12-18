"""Control variate for the existing procedural physical sky. No raster input.
Irradiance is a cosine hemispherical integral. Geometry, Fresnel, specular,
solar and multibounce residuals are handled stochastically in aircraft.comp.
"""
import numpy as np
from math import pi
def irradiance(a,w=192,h=96):
    zen=np.array([np.dot(a['zenith'],a[k]) for k in ('east','south','sun')])
    gx,gw=np.polynomial.legendre.leggauss(16)
    z=[];wt=[]
    ends=(-1.,-.26,-.08,-.029,.04,.09,.72,.94,1.)
    for aa,bb in zip(ends[:-1],ends[1:]):
        z.extend((aa+bb)*.5+(bb-aa)*.5*gx);wt.extend((bb-aa)*.5*gw)
    z=np.array(z);wt=np.array(wt)
    axis=np.cross([0.,1.,0.],zen);axis/=np.linalg.norm(axis)
    other=np.cross(zen,axis)
    m=64;phi=(np.arange(m)+.5)*2.*pi/m
    d=(z[:,None,None]*zen+np.sqrt(1.-z**2)[:,None,None]*(np.cos(phi)[None,:,None]*axis+np.sin(phi)[None,:,None]*other)).reshape(-1,3)
    elev=(d@zen)[:,None];az=.5+.5*(d@np.array([-.89,.455,0.]))[:,None]
    t=np.clip((elev+.26)/.34,0.,1.);t=t*t*(3.-2.*t)
    low=np.array([.00328,.00432,.00629])*(.55+.83*az**2)
    sky=np.array([.0056,.0093,.0154])*(1.-.51*np.maximum(0.,elev))
    band=np.array([.137,.147,.161])*np.exp(-abs(elev+.029)*23.)*(.22+1.12*az**3)
    env=np.exp2(.67)*(1.43*((1.-t)*low+t*sky)+1.51*band+
                      np.array([.032,.038,.045])*np.maximum(0.,d[:,2:3])**29)
    weighted=(env*np.repeat(wt*2./m,m)[:,None]).astype('f')
    py,px=np.mgrid[:h,:w]
    phi=(px.ravel()+.5)*2.*pi/w-pi;theta=(py.ravel()+.5)*pi/h
    normals=np.stack([np.cos(phi)*np.sin(theta),np.sin(phi)*np.sin(theta),np.cos(theta)],axis=1).astype('f')
    directions=np.ascontiguousarray(d.T,dtype='f')
    table=np.empty((len(normals),3),'f')
    for i in range(0,len(normals),384):
        cosines=normals[i:i+384]@directions
        np.maximum(cosines,0.,out=cosines)
        table[i:i+384]=cosines@weighted
    assert (table>0.).all() and np.isfinite(table).all()
    return table.reshape(h,w,3)
