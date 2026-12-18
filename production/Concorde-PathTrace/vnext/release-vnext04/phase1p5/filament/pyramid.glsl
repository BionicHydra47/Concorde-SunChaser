#version 430
uniform sampler2D line;
uniform vec2 step1;
in vec2 U;out float outY;
void main(){
 // Gaussian sigma=1.30. Unclipped radiant flux, 11 taps, no box-mip alias.
 float y=0.,w=0.;
 for(int i=-5;i<=5;i++){
  float k=exp(-.5*float(i*i)/(1.30*1.30));
  y+=k*textureLod(line,U+float(i)*step1,0.).r;w+=k;
 }
 outY=y/w;
}