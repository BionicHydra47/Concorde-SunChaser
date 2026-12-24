"""Position, first- and second-derivative continuity at the original motion and final seat."""
from release import *
def geometry():
    r=cine.Animated10(PROD/'D10-rig')
    m=Retimed(r);m.check(SELECT)
    b=Lens('B')
    records=[]
    for f in FRAMES:
        vp=m.eye.project()[0]
        assert np.array_equal(vp,b.project()[0])
        old=m.t.full(command(f))
        fresh=m.transforms(f,SELECT)
        difference=float(np.max(abs(old-fresh)))
        if f<=271 or f>=300:assert difference==0.,(f,difference)
        if f>=300:assert np.array_equal(fresh,m.t.closed)
        if f in (238,270,271,272,282,283,296,297,298,299,300,301,312):
            p=DEST/f'{f:04}.png'
            older=OLD/'final4k'/p.name
            with Image.open(p) as im,Image.open(older) as ref:
                rgb=np.asarray(im,dtype='i2')
                residual=np.abs(rgb-np.asarray(ref,dtype='i2'))
            same=sha(p)==sha(older)
            assert same==(f not in CHANGED)
            records.append(dict(frame=f,same_as_source=same,original_digest=sha(older),new_digest=sha(p),
                                matrix_max_delta=difference,pixel_mean_absolute_change=round(float(residual.mean()),6)))
    deriv=[]
    for f in (271.,296.,300.):
        eps=.002
        x=controls(f,SELECT)
        backward=controls(f-eps,SELECT)
        ahead=controls(f+eps,SELECT)
        left=(x-backward)/eps;right=(ahead-x)/eps
        d2l=(x-2*backward+controls(f-2*eps,SELECT))/eps**2
        d2r=(x-2*ahead+controls(f+2*eps,SELECT))/eps**2
        delta_v=float(np.max(abs(right-left)))
        delta_a=float(np.max(abs(d2r-d2l)))
        assert delta_v<2.e-6 and delta_a<.001,(f,delta_v,delta_a)
        deriv.append(dict(f=f,step=eps,velocity_error=delta_v,acceleration_error=delta_a))
    json_out('seams.json',dict(camera=b.data,projection_sha256=hashlib.sha256(vp.tobytes()).hexdigest(),
                              parts=len(r.parts),triangles=len(r.mesh),sampled_seams=deriv,frames=records))
    print('same geometry',[(v['frame'],v['pixel_mean_absolute_change']) for v in records if v['matrix_max_delta']==0.])
    print(deriv)
if __name__=='__main__':geometry()
