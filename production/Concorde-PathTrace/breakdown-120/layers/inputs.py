"""Reproduce the exact ground and aircraft input list without GPU work."""
from pursuit import *
def inputs():
    root=ROOT.parent
    files=[hw.asset.A/'world/adrar.bin', hw.asset.A/'world/sahel.aer',
         hw.asset.A/'airframe/plane.bin', Path(hw.__file__),Path(hw.asset.__file__),
         SRC/'shaders/pursuit.comp',PREV/'relief.glsl',D/'combine.glsl',
         ROOT/'pursuit/cowl-r2/addon.npy',ROOT/'vnext/direction/longlens.py',ROOT/'vnext/direction/sampling.py',
         tb.R/'C02-source/land.glsl', tb.R/'C02-source/film.glsl',tb.R/'Render-C02.py',
         Path(tb.__file__),T/'resolve.glsl',T/'dem.glsl',T/'transport.glsl',T/'ice.comp',tb.orig.E/'settings23/quad.glsl']
    files+=sorted((ROOT/'flight/mesh-cache').glob('0e9e1c8c4bf9a12892d3-51e35a004aa6b7d4.*'))
    records={str(p.relative_to(root)):sha(p) for p in files}
    cameras={str(i):vals(pose(float(i))) for i in range(178)}
    poses={str(i):htext(json.dumps(meta(i)['camera'],sort_keys=True)) for i in range(775,972)}
    payload=dict(assets=records,flight_metadata_SHA256=poses,geometry=hw.PLANE_GEO,shaders=[htext(s) for s in source()],
       technical=vals(dict(freq_m=[25,100,200],grid_pitch_km=[.5,2.])),camera=cameras)
    js(D/'inputs.json',payload)
    print('verified',len(records),'assets +',len(poses),'source camera keys',flush=True)
if __name__=='__main__':inputs()
