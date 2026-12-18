#version 430
out vec2 U;
void main(){U=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(2.*U-1.,.99,1.);}
