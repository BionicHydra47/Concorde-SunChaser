"""Optional compositing anchors on the two shafts, checked against the frontmost ID buffer."""
from cpu import *
import csv

def track(scene,k):
    m=scene.calc(k)
    vp,eye=view(shot(k))
    _,_,buf=photo(scene,shot(k),k,960)
    ret=[k]
    # axis centerline markers; no graphics or motion applied to the pictures
    for piece,x in [('hp_tube',-12.29),('compressor_shaft',-12.49)]:
        j=scene.names.index(piece)
        clip=vp@m[j]@V(x,0,0,1)
        x,y=clip[:2]/clip[3]
        px,py=1280*(1.+x),536*(1.-y)
        sx,sy=int(px*buf.shape[1]/2560),int(py*buf.shape[0]/1072)
        assert 0<=sx<buf.shape[1] and 0<=sy<buf.shape[0]
        assert int(buf[sy,sx])==j+1,(k,piece,scene.names[int(buf[sy,sx])-1])
        ret += [round(float(px),2),round(float(py),2)]
    return ret
if __name__=='__main__':
    rig=Machine()
    out=[track(rig,f) for f in range(119,178)]
    with (HERE/'axis_xy.csv').open('w',encoding='utf-8',newline='') as file:
        w=csv.writer(file);w.writerow(['frame','hp_x','hp_y','lp_x','lp_y']);w.writerows(out)
    print(out[0],out[29],out[-1])

    with (HERE/'axis_xy_3840.csv').open('w',encoding='utf-8',newline='') as file:
        w=csv.writer(file);w.writerow(['frame','hp_x','hp_y','lp_x','lp_y'])
        w.writerows([[r[0],*[round(x*1.5,3) for x in r[1:]]] for r in out])
