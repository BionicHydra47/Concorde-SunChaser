// The B2 optical shell is the reflective object. Two distant soft lights
 // supply the off-axis catchlight, not an inserted image of an eclipse.
 vec3 R=transpose(local)*reflect(w,n1);
 vec3 R2=transpose(local)*refract(reflect(w1,n2),-n1,1.48);
 vec3 key=normalize(vec3(.302,.52,.855));
 vec3 u=normalize(cross(key,vec3(.60,-.77,.13))),v=normalize(cross(key,u));
 vec3 shifted=R-key;
 float x=dot(shifted,u),y=dot(shifted,v);
 float x2=dot(R2-key,u),y2=dot(R2-key,v);
 float arc=exp(-pow(abs(x)/.081,2.)-pow(abs(y)/.287,4.));
 float core=exp(-pow(abs(x-.019)/.009,2.)-pow(abs(y)/.19,4.));
 float secondary=exp(-pow(abs(x2-.019)/.009,2.)-pow(abs(y2)/.19,4.));
 float warm=exp(-pow(abs(x+.364)/.027,2.)-pow(abs(y+.081)/.231,4.));
 float fr=.0034+.079*pow(1.-ca,5.);
 float fr2=.0019+.041*pow(1.-clamp(abs(dot(n2,w1)),0.,1.),5.);
 vec3 reflected=ambientField(R,.014)*(fr+fr2)*2.55;
 reflected+=(fr*(8.18*arc+28.*core)+fr2*20.*secondary)*vec3(.625,.846,1.);
 reflected+=fr*10.*warm*vec3(1.,.678,.346);
 reflected+=vec3(.00045,.00104,.0013)*(.36+smoothstep(.05,.66,R.y));
