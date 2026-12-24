"""A 2.60x fixed off-axis glass. Full 3D, no plate crop or scene rotation."""
from board import *
class Tele(Gate):
    def __init__(self,width):
        super().__init__(width)
        self.cameras['T']=Lens('K')
        self.cameras['T'].data['name']='T'
        self.opacity=.34
        self.first=3*self.scene.parts[335]['start']
        self.count=3*(self.scene.parts[374]['start']-self.scene.parts[335]['start'])
        # Only expose physical underlying surfaces inside the true science silhouette.
        # Normal samples keep the unchanged full-frame occlusion. Exposed samples
        # see the next triangles through interfering foreground frames/stringers.
        src=stella.G.replace('void main(){',"""uniform sampler2D science;
uniform bool exposed;
layout(std430,binding=7) readonly buffer Detail { int groupID[]; };
void main(){
 int cat=groupID[oid];
 if(exposed&&(cat==1||cat==2)&&texelFetch(science,ivec2(gl_FragCoord.xy),0).r>.5)discard;
 gl_FragDepth=(1./gl_FragCoord.w-.035)/(328.-.035);
""")
        c=self.c
        self.geom=c.program(vertex_shader=stella.VRT,fragment_shader=src)
        self.geom['science']=5
        self.vao=c.vertex_array(self.geom,[(self.buff,'3f 3f 3f 4f 1f','P','N','color','attr','obj')])
    def prepass(self,f,j,n,vp):
        transmit=int(j<round((1.-self.opacity)*n))
        self.geom['exposed']=transmit
        if transmit:
            self.insbuf.use()
            self.insbuf.clear(0,0,0,0,depth=1)
            self.c.enable_only(gl.DEPTH_TEST)
            cine.matrix(self.visible,'VP',vp)
            self.fullids.render(first=self.first,vertices=self.count)
            self.insids.use(5)
if __name__=='__main__':
    directory=ROOT/'tele-choice';directory.mkdir(exist_ok=False)
    scene=Tele(1920)
    for key in 'IKJ':
        scene.cameras[key]=Lens(key)
        for f in (90,107,119,148):
            im=scene.draw_pose(f,key,32)
            im.save(directory/f'{key}-{f}.png',compress_level=2)
    contact=Image.new('RGB',(3*664,4*305),'#09121c')
    draw=ImageDraw.Draw(contact)
    for i,frame in enumerate((90,119,148,149)):
        for j,name in enumerate('IKJ'):
            p=(directory/f'{name}-{frame}.png') if frame!=149 else ROOT.parent/'science/key/149.png'
            with Image.open(p) as im:
                contact.paste(im.resize((662,277),Image.Resampling.LANCZOS),(j*664,i*305))
            text=f'{name}    F{frame}   /   same eye, 2.60x'
            if frame==149:text='F149   /   adjacent shot proof'
            draw.text((j*664+6,i*305+281),text,fill='#c6d8ed')
    plate(directory/'compare.jpg',contact)
