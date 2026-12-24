"""Close the visible station 1 truss ends against the existing pallet crossrails."""
import trim
from trim import root,X,Y,Z,box,washer,pewter,al,edge,dark,NI,ST
from forge8 import bar
import numpy as np
VARIANT='mounted'
def tied(sign):
 q=root+X*.302+Y*(sign*.215)+Z*.596 # original diagonal end, works10.py:277
 r=root+X*.302+Y*(sign*.311)+Z*.680 # original pallet rail, works10.py:270
 # Folded clamp surrounding the original diagonal, directly tied to the existing rail underneath.
 h=q-Z*.004
 body=[box(h,(.068,.061,.060),pewter),
       box(h-Y*.032,(.052,.005,.049),al)]
 body+=washer(h-Y*.036,.012,.007)
 t=r-Z*.025
 body+=[bar(h,t,.048,.036,pewter),
        box(t,(.068,.060,.064),pewter),
        box(r-Y*.025,(.072,.007,.049),al)]
 body+=washer(r-Y*.029,.009,.006)
 # A thin satin shoulder following the original diagonal.
 v=root+Y*(sign*.215)+Z*1.082
 d=(v-q)/np.linalg.norm(v-q)
 body+=[bar(q+d*.043-Y*.014,v-d*.084-Y*.014,.006,.004,edge)]
 # Both original endpoints fall inside their respective clamps. The bridge spans their centres.
 assert np.all(np.abs(h-q)<np.array((.068,.061,.060))*.5)
 assert np.all(np.abs(t-r)<np.array((.068,.060,.064))*.5)
 return trim.truss(sign)+body
if __name__=='__main__':
 trim.self=trim.ROOT/VARIANT
 trim.main(truss_builder=tied)
 from proof_read import checks
 checks(VARIANT)
