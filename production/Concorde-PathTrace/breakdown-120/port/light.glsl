// A moving reflection study: two virtual metrology lights illuminate the actual
// convex surface. refl is the outgoing GL reflection vector in the glass frame.
 float passOn=smoothstep(38.,75.,phase)*(1.-smoothstep(151.,181.,phase));
 vec2 along=normalize(vec2(1.,-.25));
 float reflectU=dot(refl.xy,along);
 float reflectV=dot(refl.xy,vec2(-along.y,along.x));
 float key=exp(-pow(abs((reflectU+.095)/.052),2.))*exp(-pow(abs((reflectV-.25)/.51),4.));
 float line=exp(-pow(abs((reflectU+.045)/.009),2.))*exp(-pow(abs((reflectV-.25)/.42),4.));
 float amber=exp(-pow(abs((reflectU+.32)/.017),2.))*exp(-pow(abs((reflectV-.3)/.5),4.));
 float edgeLamp=exp(-pow(abs((reflectU+.657)/.035),2.))*exp(-pow(abs((reflectV-.142)/.237),4.));
 float band=exp(-pow(abs((reflectU+.527)/.011),2.))*exp(-pow(abs((reflectV+.025)/.243),4.));
 float broad=exp(-pow(abs((reflectU+.604)/.145),2.))*exp(-pow(abs((reflectV-.101)/.425),2.));
 vec3 instrument=(vec3(.55,.8,1.)*(.001+.21*key+.49*line+.088*broad+.47*edgeLamp)+vec3(1.,.385,.086)*(.83*amber+.325*band));
 float shell=clamp(length(back-front),2.8,4.1);
 vec3 polar=mix(vec3(.001,.0029,.007),vec3(.016,.047,.069),smoothstep(3.11,3.63,shell));
 mirrored+=passOn*(instrument*(.49+4.*grazing)+polar*(.07+.51*smoothstep(-.32,.295,reflectV)));
 float pos=dot(front.xy,vec2(.967,.254));
 float wave=mix(-66.,66.,smoothstep(111.,166.,phase));
 float wipe=1.-smoothstep(wave-.45,wave+.45,pos);
 float ridge=exp(-pow(abs((pos-wave)/.24),2.));
 float tone=smoothstep(1197.8,1204.,f);
 vec3 observed=energy*trans*wipe+mirrored*(1.-tone);
 observed+=vec3(.97,.35,.05)*ridge*.77;
