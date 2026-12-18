"""Analytic carrier/print transforms in 2560x1072 pixel-centre coordinates.
The same samples are uploaded to GLSL and used in the aperture proofs.
"""
from __future__ import annotations
import math
import numpy as np
W,H=2560.,1072.
MID=np.array([W*.5,H*.5])
SHUTTER=(-.147,0.,.147)
def ease(a,b,x):
    t=min(1.,max(0.,(x-a)/(b-a)));return t*t*(3.-2.*t)
def soft(a,b,x):
    t=min(1.,max(0.,(x-a)/(b-a)));return t*t*t*(10.+t*(6.*t-15.))
def rot(a):
    c=math.cos(a);s=math.sin(a);return np.array([[c,-s],[s,c]])
def tri(camera):
    a=camera['camera']
    return np.array([*a['moonXY'],a['radius']],float)
def frame_motion(a,b,entry):
    moon=tri(a);step=tri(b)-moon
    # Respect native motion; cap displacement ONLY if the incoming step itself
    # exceeds the explicit absolute (<0.5 sensor pixel) match-cut tolerance.
    dv=step.copy();dv[:2]*=min(1.,.342/max(1e-9,np.linalg.norm(step[:2])))
    dv[2]=np.clip(dv[2],-.24,.24)
    target=moon[:2]/W
    # Reserve a projected 0.074 carrier units on each side. Keep the last lunar
    # centre a little to the right instead of marching the gate through x=12.0.
    anchor=(moon[:2]-MID)/W*np.array([.646,.50])
    wf=min(.813,(.4835-.074+anchor[0])/target[0],(.4835-.074-anchor[0])/(1.-target[0]),
           (.292-.060+anchor[1])/target[1],(.292-.060-anchor[1])/(H/W-target[1]))
    assert .53 < wf < .95
    return dict(moon=moon,step=step,dv=dv,wf=wf,anchor=anchor,entry=np.asarray(entry))
def strip_path(t,p):
    moon=p['moon'];dv=p['dv'];entry=p['entry']
    dt=(t-237.)*soft(203.,227.,t)
    aim=moon[:2]+dt*dv[:2]
    wf=p['wf']*moon[2]/(moon[2]+dt*dv[2])
    end=np.array([12.5,.444])+p['anchor']+(MID-aim)*wf/W
    opened=ease(11,61,t);take=ease(121,184,t)
    # No old tail x=12.317,width=1.0 or post hoc border wipe.
    width=.722+3.894*opened-2.05*take-(2.566-wf)*soft(167,236,t)
    x=.5+.501*ease(10,71,t)+.297*ease(69,101,t)+1.40*ease(77,134,t)+8.53*ease(101,197,t)+(end[0]-11.228)*soft(147,227,t)
    y=.444-.466*opened+.457*ease(117,174,t)+(end[1]-.435)*soft(163,227,t)
    engage=soft(197,224,t)
    center=np.array([12.5,.444])+p['anchor']+(MID-aim)*width/W
    x,y=np.array([x,y])*(1.-engage)+center*engage
    x,y=np.array([x,y])-(entry[:2]-MID)*.722/W*(1.-ease(6,20,t))
    fade=soft(170,224,t)
    ang=-.048*opened+.097*ease(69,167,t)-.049*fade
    tilt=.29*(opened-fade)
    tight=1.-ease(10,28,t)+soft(175,224,t)
    return [x,y,width,ang],[tilt,tight,t,0.]
def strip_proof(p):
    rows=[]
    corners=np.array([[-.5,-H/2/W],[.5,-H/2/W],[.5,H/2/W],[-.5,H/2/W]])
    for f in range(1428,1440):
        limits=[];samples=[]
        for delta in SHUTTER:
            a,b=strip_path(f-1203+delta,p)
            x,y,w,ang=a;tilt,tight,t,_=b
            assert abs(ang)<1e-8 and abs(tilt)<1e-8 and abs(tight-1.)<1e-8
            local=np.array([x-12.5,y-.444])
            fp=local+corners*w
            # Strictly inside the rounded rectangle's inner, unrounded core.
            margin=(np.array([.4835,.292])-.011-np.abs(fp)).min(axis=0)*W/w
            holes=(.350-.0202-np.abs(fp[:,1])).min()*W/w
            clear=[*margin,holes]
            limits.append(clear)
            disk=[*(MID+(p['anchor']-local)*W/w),p['moon'][2]*p['wf']/w]
            samples.append(disk)
        minmargin=np.min(limits,axis=0)
        assert min(minmargin)>2.1,(f,minmargin)
        center=np.mean(samples,axis=0)
        rows.append(dict(frame=f,moonXY=center[:2],radius=center[2],margin_x_y_perfs_px=minmargin,
                         shutter_discs=samples,pose=strip_path(f-1203,p)[0]))
    err=np.abs(np.array([*rows[-1]['moonXY'],rows[-1]['radius']])-p['moon'])
    assert np.linalg.norm(err[:2])<.5 and err[2]<.5
    return dict(sensor=[2560,1072],entry_ring=p['entry'],incoming=p['moon'],incoming_step=p['step'],
                inherited_step=p['dv'],terminal_gate_width=p['wf'],anchor=p['anchor'],rows=rows,
                cut_center_px=np.linalg.norm(err[:2]),cut_radius_px=err[2])
def print_motion(a):
    moon=tri(a);bb=np.asarray(a['plane_bbox'],float)
    lo=np.minimum(bb[:2],moon[:2]-moon[2]);hi=np.maximum(bb[2:],moon[:2]+moon[2])
    assert min(lo)>0 and hi[0]<W and hi[1]<H
    # Set the overlap from the ENTIRE aircraft silhouette, not just nose/tail.
    # Keep the entire vertical field. Limit paper height below the signature.
    cropW=max(1800.,min(W,(hi[0]-lo[0])*1.246))
    cx=np.clip(.93*(lo[0]+hi[0])*.5+.07*W*.5,cropW*.5,W-cropW*.5)
    extent=.43*W/cropW
    return dict(moon=moon,bbox=bb,lo=lo,hi=hi,cropW=cropW,cx=cx,extent=extent)
def print_path(t,p):
    pull=ease(0,29,t);slow=ease(7,141,t)
    # The projected image develops onto the stock. The camera and the optical
    # enlargement move together, preventing a second zoom/reversal in the photo.
    extent=.430+(p['extent']-.430)*pull
    center=.5+(p['cx']/W-.5)*pull
    z=extent*(1.+(.993/p['extent']-1.)*pull)+.056*slow
    c0=np.array([-.213,-.001])+rot(-.082)@np.array([0.,-.012])
    pan,dip=c0*(1.-pull)+np.array([-.003,.001])*pull+np.array([.0093,.003])*slow
    bank=-.082+.111*pull-.039*slow
    return [pan,dip,z,bank],[pull,extent,center,ease(0,15,t)]
def print_proof(p):
    bb=p['bbox'];m=p['moon'];a=np.linspace(0.,2.*np.pi,361)
    box=np.array([[u,v] for u in (bb[0],bb[2]) for v in (bb[1],bb[3])])
    ring=m[:2]+np.column_stack((np.cos(a),np.sin(a)))*m[2]
    rows=[]
    for f in range(1662,1772):
        limits=[];tape=[];bounds=[]
        for dt in SHUTTER:
            t=max(0.,f-1662+dt) if f>1662 else 0.
            (x,y,z,bank),(pull,extent,center,develop)=print_path(t,p)
            half=np.array([.215,extent*H/W*.5])
            vals=[]
            for points in (box,ring):
                uv=(points-np.array([center*W,H*.5]))*extent/W
                local=uv+np.array([0.,-.012])
                crop_margin=(half-np.abs(uv)).min()*W/extent
                # Exactly invert returnC's paper curvature and oblique projection.
                raw=local.copy()
                for _ in range(9):
                    c=raw[:,0];b=raw[:,1]
                    corners=np.array([ease(.148,.231,abs(u))*ease(.048,.177,abs(v)) for u,v in raw])
                    raw[:,1]=local[:,1]-pull*(.0013*np.cos(26.*c+.8*b)-.0048*corners)
                q=raw@rot(-.082).T+np.array([-.213,-.001])
                local_t=(q-np.array([-.427,-.111]))@rot(.136).T
                dist=(np.abs(local_t)-np.array([.029,.059])).max(axis=1).min()*W/extent
                view=((q-np.array([x,y]))/np.array([1.,1.+.014*pull])/z)@rot(-bank).T
                pix=MID+W*view/(1.-np.sum(view*np.array([-.036,.187])*pull,axis=1)[:,None])
                screen_margin=np.minimum(pix,2*MID-pix).min()
                vals.extend([crop_margin,screen_margin,dist])
            limits.append(vals)
        v=np.min(limits,axis=0)
        assert min(v)>1.,(f,v)
        c,boxp=print_path(f-1662,p)
        rows.append(dict(frame=f,view=c,projection=boxp,crop_width_px=.430/boxp[1]*W,
                plane_margin_ink_screen_tape_px=v[:3],moon_margin_ink_screen_tape_px=v[3:]))
    return dict(sensor=[2560,1072],source=1661,parameters=p,rows=rows,min_margin_px=np.min([np.r_[i['plane_margin_ink_screen_tape_px'],i['moon_margin_ink_screen_tape_px']] for i in rows],axis=0))

