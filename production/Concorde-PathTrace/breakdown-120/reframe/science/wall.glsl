uniform float reveal;
uniform vec2 sliceX;
bool removed(int id,vec3 p) {
 // Isolate the fuselage. Preserve the entire observing system, even when the cover is absent.
 if(id>=393)return true;
 if(reveal<.0001||id>=335&&id<374)return false;
 float edge=1.66-2.30*reveal;
 return p.x>=sliceX.x&&p.x<=sliceX.y&&p.y<-.389&&p.z>edge;
}
float cutBorder(int id,vec3 p) {
 if(reveal<.001||id>=335)return 0.;
 float edge=1.66-2.30*reveal;
 float d=min(-.389-p.y,min(p.x-sliceX.x,min(sliceX.y-p.x,p.z-edge)));
 return 1.-smoothstep(.000,.008,abs(d));
}
