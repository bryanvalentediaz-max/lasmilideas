# Escena 3D de las imágenes de la página. Uso: pip install bpy; python escena3d.py ANCHO ALTO MUESTRAS salida.png hero|fbo|carga|patio
import bpy, math, random, sys
from mathutils import Vector
W,H,SPP,OUT=int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
CAM=sys.argv[5] if len(sys.argv)>5 else 'hero'
random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in(1,3,5)]
    return tuple(x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4 for x in c)+(1,)
def mat(n,col,rough=.4,metal=0,emit=0,coat=0):
    m=bpy.data.materials.new(n);m.use_nodes=True
    b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value=lin(col);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    b.inputs['Coat Weight'].default_value=coat
    if emit:b.inputs['Emission Color'].default_value=lin(col);b.inputs['Emission Strength'].default_value=emit
    return m
white=mat('w','#F1F4F8',.22,coat=.6);glass=mat('g','#07111d',.06);blue=mat('b','#1E4D8C',.3,coat=.4);navy=mat('n','#0F2F55',.45)
orange=mat('o','#E67E22',.42);grey=mat('gr','#C4CED8',.5);dark=mat('d','#15191f',.6);metal=mat('m','#AEB6BF',.25,1);green=mat('v','#155E52',.45)
line=mat('l','#F09A2E',.5,emit=.25);wl=mat('wl','#DCE3EA',.6);wood=mat('wd','#A67B4B',.7);warm=mat('wm','#FFC27A',.5,emit=14);win=mat('win','#FFD9A0',.5,emit=2.2)
steel=mat('st','#5B6B7C',.5,.3);wall=mat('wa','#8FA0B2',.55)
# suelo de concreto mojado
gm=mat('ground','#2b3440',.5);nt=gm.node_tree;b=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED')
tc=nt.nodes.new('ShaderNodeTexCoord');nz=nt.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=.07;nz.inputs['Detail'].default_value=8
cr=nt.nodes.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].position=.42;cr.color_ramp.elements[0].color=(.12,)*3+(1,);cr.color_ramp.elements[1].position=.62;cr.color_ramp.elements[1].color=(.5,)*3+(1,)
br=nt.nodes.new('ShaderNodeTexBrick');br.offset=0;br.inputs['Scale'].default_value=1;br.inputs['Brick Width'].default_value=7.5;br.inputs['Row Height'].default_value=7.5;br.inputs['Mortar Size'].default_value=.05
br.inputs['Color1'].default_value=lin('#36414e');br.inputs['Color2'].default_value=lin('#313b47');br.inputs['Mortar'].default_value=lin('#151b23')
L=nt.links.new;L(tc.outputs['Object'],nz.inputs['Vector']);L(nz.outputs[0],cr.inputs[0]);L(cr.outputs[0],b.inputs['Roughness']);L(tc.outputs['Object'],br.inputs['Vector']);L(br.outputs[0],b.inputs['Base Color'])
def mesh(n,v,f,m,smooth=False,par=None):
    me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);me.materials.append(m);o=bpy.data.objects.new(n,me);S.collection.objects.link(o)
    import bmesh;bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
    if smooth:
        for p in me.polygons:p.use_smooth=len(p.vertices)<=4
    o.parent=par;return o
def box(c,s,m,par=None,bev=0):
    x,y,z=[a/2 for a in s];v=[(c[0]+i*x,c[1]+j*y,c[2]+k*z) for i in(-1,1) for j in(-1,1) for k in(-1,1)]
    o=mesh('box',v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,par=par)
    if bev:
        d=o.modifiers.new('b','BEVEL');d.width=bev;d.segments=3
    return o
def loft(rings,m,par=None,n=40):
    v=[];f=[]
    for x,y,z,ry,rz in rings:
        for i in range(n):a=2*math.pi*i/n;v.append((x,y+ry*math.cos(a),z+rz*math.sin(a)))
    for r in range(len(rings)-1):
        for i in range(n):f.append((r*n+i,r*n+(i+1)%n,(r+1)*n+(i+1)%n,(r+1)*n+i))
    f+= [tuple(range(n)),tuple(range((len(rings)-1)*n,len(rings)*n))]
    return mesh('loft',v,f,m,True,par)
AF=[(0,0),(.03,.35),(.12,.75),(.3,1),(.5,.9),(.75,.5),(1,.03),(.75,-.25),(.5,-.45),(.3,-.55),(.12,-.5),(.03,-.28)]
def wing(a,b,m,par,vert=False):
    # a,b = (x_borde_ataque, y, z, cuerda, espesor)
    v=[]
    for x,y,z,c,t in(a,b):
        for u,w in AF:
            v.append((x-u*c,y+w*t/2,z) if vert else (x-u*c,y,z+w*t/2))
    n=len(AF);f=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(range(n)),tuple(range(n,2*n))]
    o=mesh('wing',v,f,m,True,par);return o
def engine(x,y,z,l,r,par,m=white):
    loft([(x,y,z,r*.86,r*.86),(x-.02*l,y,z,r*.97,r*.97),(x-.12*l,y,z,r,r),(x-.45*l,y,z,r,r),(x-.8*l,y,z,r*.78,r*.78),(x-l,y,z,r*.55,r*.55)],m,par)
    loft([(x+.012*l,y,z,r*.8,r*.8),(x+.005*l,y,z,r*.82,r*.82)],dark,par);loft([(x+.03*l,y,z,.02,.02),(x+.012*l,y,z,r*.26,r*.26)],metal,par)
    bpy.ops.mesh.primitive_torus_add(location=(x-.004*l,y,z),rotation=(0,math.pi/2,0),major_radius=r*.88,minor_radius=r*.075,major_segments=48);o=bpy.context.object;o.data.materials.append(metal);o.parent=par
    for p in o.data.polygons:p.use_smooth=True
def wheel(x,y,r,w,par):
    loft([(-w/2,0,0,r*.8,r*.8),(-w/2+.04,0,0,r,r),(w/2-.04,0,0,r,r),(w/2,0,0,r*.8,r*.8)],dark,par).matrix_local=__import__('mathutils').Matrix.Translation((x,y,r))@__import__('mathutils').Matrix.Rotation(math.pi/2,4,'Z')
def root(loc,rot):
    e=bpy.data.objects.new('r',None);S.collection.objects.link(e);e.location=loc;e.rotation_euler=(0,0,math.radians(rot));return e
def fus_z(L_,R,x):return 0
def jet(loc,rot):
    P=root(loc,rot);z=2.35;R=1.18
    prof=[(10.0,-.42,.03),(9.85,-.41,.17),(9.4,-.36,.38),(8.7,-.27,.62),(7.9,-.13,.86),(7.1,-.04,1.03),(6,0,1.14),(4.5,0,R),(-3.5,0,R),(-5.5,.12,1.08),(-7.4,.34,.82),(-9.2,.58,.48),(-10.4,.72,.18),(-10.7,.74,.05)]
    loft([(x,0,z+d,r,r) for x,d,r in prof],white,P,64)
    # parabrisas y ventanas
    for s in(-1,1):
        v=[];
        for x,zz in((8.15,.36),(8.62,.10),(7.62,.18),(7.3,.55)):pass
        for i in range(7):
            x=4.9-i*1.05
            a=math.radians(20);pts=[]
            for k in range(20):
                t=2*math.pi*k/20;zz=.36+.27*math.sin(t);yy=math.sqrt((R+.012)**2-zz**2);pts.append((x+.19*math.cos(t),s*yy,z+zz))
            mesh('w',pts,[tuple(range(20))],glass,par=P)
        def rad(x):
            for (x0,d0,r0),(x1,d1,r1) in zip(prof,prof[1:]):
                if x1<=x<=x0:t=(x0-x)/(x0-x1);return d0+(d1-d0)*t,r0+(r1-r0)*t
        for x0,x1,x2,x3,a0,a1 in((8.55,8.95-.05,7.95,7.55,math.radians(88),math.radians(48)),(8.45,8.45,7.35,7.2,math.radians(44),math.radians(20))):
            g=[];N=8
            for i in range(N+1):
                for j in range(N+1):
                    u,w=i/N,j/N;a=a0+(a1-a0)*u
                    xf=x0+(x1-x0)*0 -0.25*u;xb=x3 if a0<1 else x2-.45
                    x=xf+(xb-xf)*w;d,r=rad(x);r+=.015
                    g.append((x,s*r*math.cos(a),z+d+r*math.sin(a)))
            mesh('ws',g,[(i*(N+1)+j,i*(N+1)+j+1,(i+1)*(N+1)+j+1,(i+1)*(N+1)+j) for i in range(N) for j in range(N)],glass,True,P)
        wing((2.6,s*.6,z-.85,4.6,.46),(-2.7,s*9.2,z-.35,1.5,.13),white,P);wing((-2.7,s*9.2,z-.35,1.5,.13),(-3.9,s*9.65,z+1.0,.7,.06),blue,P)
        engine(-4.2,s*1.95,z+.55,3.9,.66,P);box((-5.7,s*1.35,z+.5),(1.8,.7,.16),white,P,.05)
        wing((-10.0,0,z+4.05,2.0,.17),(-11.4,s*3.7,z+4.0,1.0,.09),white,P)
        box((-.6,s*1.75,.95),(.16,.16,1.0),metal,P);wheel(-.6,s*1.62,.42,.24,P);wheel(-.6,s*1.92,.42,.24,P)
        loft([(2.7,s*.35,z-.86,.05,.03),(1.8,s*.6,z-.82,.7,.32),(-1.5,s*.6,z-.82,.8,.36),(-3.6,s*.4,z-.8,.05,.03)],white,P)
    wing((-6.9,0,z+.75,3.6,.36),(-9.8,0,z+4.1,2.3,.2),blue,P,True)
    box((7.0,0,.85),(.13,.13,1.0),metal,P);wheel(7.0,-.16,.3,.16,P);wheel(7.0,.16,.3,.16,P)
    # escalerilla desplegada
    for i in range(5):box((6.1,1.35+i*.27,1.42-i*.27),(.72,.28,.05),grey,P)
    # franja
    for s in(-1,1):
        g=[]
        for i in range(60):
            x=8.6-i*(17.2/59)
            for (x0,d0,r0),(x1,d1,r1) in zip(prof,prof[1:]):
                if x1<=x<=x0:t=(x0-x)/(x0-x1);d=d0+(d1-d0)*t;r=r0+(r1-r0)*t+.01;break
            for zz in(-.16,-.02 ):
                q=max(-.95,min(.95,(zz)/max(r,.2)));g.append((x,s*r*math.sqrt(1-q*q),z+d+r*q))
        mesh('st',g,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(59)],blue,True,P)
def freighter(loc,rot):
    P=root(loc,rot);z=5.6;R=2.85
    prof=[(29,-.9,.05),(28.7,-.88,.5),(27.8,-.75,1.15),(26.4,-.5,1.8),(24.4,-.2,2.4),(22,-.04,2.75),(19.5,0,R),(-10,0,R),(-16,.45,2.45),(-22,1.15,1.65),(-26.5,1.75,.85),(-28.6,2.0,.3),(-29,2.05,.05)]
    loft([(x,0,z+d,r,r) for x,d,r in prof],white,P,80)
    def rad(x):
        for (x0,d0,r0),(x1,d1,r1) in zip(prof,prof[1:]):
            if x1<=x<=x0:t=(x0-x)/(x0-x1);return d0+(d1-d0)*t,r0+(r1-r0)*t
    def patch(xa,xb,a0,a1,m,s,off=.02,N=14):
        g=[]
        for i in range(N+1):
            for j in range(N+1):
                x=xa+(xb-xa)*j/N;a=math.radians(a0+(a1-a0)*i/N);d,r=rad(x);r+=off;g.append((x,s*r*math.cos(a),z+d+r*math.sin(a)))
        mesh('p',g,[(i*(N+1)+j,i*(N+1)+j+1,(i+1)*(N+1)+j+1,(i+1)*(N+1)+j) for i in range(N) for j in range(N)],m,True,P)
    for s in(-1,1):
        patch(27.0,25.9,58,86,glass,s);patch(26.7,25.5,36,54,glass,s);patch(26.1,24.9,24,34,glass,s)
        patch(-17,-27,-60,88,blue,s,.03)
        patch(19.4,-9.9,-14,-9,blue,s)
        wing((8.5,s*1.6,z-1.5,12.5,1.5),(-1.5,s*12,z-.6,6.6,.75),white,P);wing((-1.5,s*12,z-.6,6.6,.75),(-10.2,s*27,z+1.2,2.6,.25),white,P)
        wing((-10.2,s*27,z+1.2,2.6,.25),(-12.4,s*27.9,z+3.6,1.2,.1),blue,P)
        engine(7.6,s*9.2,z-2.75,6.2,1.55,P);box((3.6,s*9.2,z-1.15),(4.2,.35,1.0),white,P,.1)
        wing((-22,s*.8,z+1.6,5.6,.5),(-27.2,s*9.6,z+2.3,2.1,.18),white,P)
        for x in(-2.6,-1.0):
            wheel(x,s*3.4,.68,.45,P);wheel(x,s*4.4,.68,.45,P)
        box((-1.8,s*3.9,2.2),(.45,.4,2.8),metal,P)
    wing((-18.6,0,z+2.0,8,.7),(-26.4,0,z+11,3.2,.3),blue,P,True)
    box((21.5,0,1.8),(.35,.35,2.6),metal,P);wheel(21.5,-.45,.55,.35,P);wheel(21.5,.45,.55,.35,P)
    return P,patch,z,R
G=mesh('g',[(-400,-400,0),(400,-400,0),(400,400,0),(-400,400,0)],[(0,1,2,3)],gm)
J=(4,-2);jet((J[0],J[1],0),-128)
F=(24,42);FP,patch,z,R=freighter((F[0],F[1],0),-152)
# puerta de carga abierta (lado visible) y cargador
side=1
patch(17.5,13.6,-18,42,dark,side,.03);patch(17.2,13.9,-16,40,win,side,.035)
box((15.5,side*(R+.9),z+3.0),(3.9,2.7,.14),white,FP,.04).rotation_euler=(0,0,0)
box((15.5,side*(R+3.0),z-1.05),(3.6,5.6,.3),orange,FP,.04);box((15.5,side*(R+3.0),1.0),(3.0,7.5,.8),orange,FP,.1)
for dx in(-1.2,1.2):
    for t in(-1,1):
        o=box((0,0,0),(.18,5.4,.25),steel,FP);o.location=(15.5+dx,side*(R+3.0),2.75);o.rotation_euler=(t*math.radians(34),0,0)
for w in(-2.6,2.6):
    for q in(-1.3,1.3):wheel(15.5+q,side*(R+3+w),.45,.3,FP)
def pallet(x,y,zz,par,s=1.0,m=grey):
    box((x,y,zz+.08),(2.5*s,2.3*s,.16),metal,par);box((x,y,zz+.16+.85*s),(2.35*s,2.15*s,1.7*s),m,par,.09)
pallet(15.5,side*(R+2.0),z-.9,FP,m=grey);pallet(15.5,side*(R+4.5),z-.9,FP,m=blue)
for i in range(4):
    y=side*(R+10.2+i*3.6);box((15.5,y,.55),(2.7,3.0,.2),steel,FP,.03);pallet(15.5,y,.65,FP,.92,[grey,wood,grey,blue][i])
    for a in(-.9,.9):
        for c in(-.95,.95):wheel(15.5+a,y+c,.22,.16,FP)
box((15.5,side*(R+25),.95),(1.6,2.8,1.0),orange,FP,.12);box((15.5,side*(R+25.3),1.85),(1.35,1.2,1.0),glass,FP,.1)
for a in(-.7,.7):
    for c in(-.9,.9):wheel(15.5+a,side*(R+25)+c,.36,.26,FP)
# contenedores
cont={}
def container(loc,rot,m,L_=12.2):
    P=root(loc,rot);key=(m.name,L_)
    if key not in cont:
        v=[];f=[];h=2.55;w=2.4;n=int(L_/.28)
        pts=[]
        for i in range(n):
            x=-L_/2+.12+i*(L_-.24)/n;q=(L_-.24)/n
            pts+=[(x,0),(x+q*.35,0),(x+q*.5,.05),(x+q*.85,.05)]
        pts.append((L_/2-.12,0))
        for s in(-1,1):
            b0=len(v)
            for x,d in pts:v+=[(x,s*(w/2-.03-d),.15),(x,s*(w/2-.03-d),h-.12)]
            f+=[(b0+2*i,b0+2*i+2,b0+2*i+3,b0+2*i+1) for i in range(len(pts)-1)]
        b0=len(v)
        for x,d in pts:v+=[(x,-w/2+.03,h-.03-d*.6),(x,w/2-.03,h-.03-d*.6)]
        f+=[(b0+2*i,b0+2*i+2,b0+2*i+3,b0+2*i+1) for i in range(len(pts)-1)]
        for cx,cy,cz,sx,sy,sz in [(0,s*(w/2-.05),zz,L_,.1,.16) for s in(-1,1) for zz in(.08,h-.07)]+[(t*(L_/2-.06),s*(w/2-.06),h/2,.14,.14,h) for s in(-1,1) for t in(-1,1)]+[(t*(L_/2-.06),0,zz,.12,w,.16) for t in(-1,1) for zz in(.08,h-.07)]+[(t*(L_/2-.1),0,h/2,.05,w-.1,h-.1) for t in(-1,1)]+[(L_/2-.03,yy,h/2,.05,.06,h-.2) for yy in(-.75,-.3,.3,.75)]:
            b0=len(v);v+=[(cx+i*sx/2,cy+j*sy/2,cz+k*sz/2) for i in(-1,1) for j in(-1,1) for k in(-1,1)];f+=[tuple(b0+q for q in t) for t in[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]]
        o=mesh('c',v,f,m,par=P);cont[key]=o.data
    else:
        o=bpy.data.objects.new('c',cont[key]);S.collection.objects.link(o);o.parent=P
pal=[blue,navy,grey,blue,navy,orange,grey,blue,green]
for col in range(3):
    for row in range(7):
        for lev in range([3,3,4,3,4,2,3][row]-(1 if col==0 and row%3==0 else 0)):
            container((44+col*12.9,2+row*2.62-4,lev*2.6),0,random.choice(pal))
for col in range(3):
    for row in range(5):
        for lev in range([2,3,3,4,3][row]):
            container((47+col*12.9,-34+row*2.62,lev*2.6),0,random.choice(pal))
def truck(loc,rot,m,cab=white):
    P=root(loc,rot);container((-3.6,0,1.25),0,m);bpy.data.objects[-1] if 0 else None
    S.collection.objects[-1].parent.parent=P
    box((-2.6,0,1.1),(14.5,1.0,.25),dark,P);box((5.5,0,1.95),(2.3,2.45,2.5),cab,P,.18);box((5.0,0,3.35),(1.5,2.2,.6),cab,P,.2)
    box((6.63,0,2.45),(.08,2.1,.95),glass,P,.03);box((6.66,0,1.2),(.1,1.7,.7),dark,P,.03)
    for s in(-1,1):
        box((5.9,s*1.225,2.4),(1.0,.04,.8),glass,P);box((6.72,s*.95,1.05),(.06,.35,.2),warm,P)
        for x in(5.7,2.6,1.4,-6.2,-7.4,-8.6):wheel(x,s*1.05,.5,.36,P)
truck((31,-14,0),162,blue);truck((60,-17.5,0),180,grey,orange)
# hangar y bodega al fondo
def shed(x,y,w,d,h,rot,n):
    P=root((x,y,0),rot);box((0,0,h/2),(w,d,h),wall,P);box((0,0,h+.35),(w+.8,d+.8,.7),navy,P)
    for i in range(n):
        xx=-w/2+(i+.5)*w/n;box((xx,-d/2-.05,3),(w/n*.68,.15,5.6),win if i%3 else grey,P);box((xx,-d/2-.7,6.4),(w/n*.8,1.4,.2),navy,P)
shed(4,118,150,30,13,-3,16);shed(-125,105,80,34,15,14,5);shed(118,70,60,60,12,-30,8)
# marcas
def strip(pts,w,m,zz=.012):
    v=[]
    for i,p in enumerate(pts):
        a=Vector(pts[max(0,i-1)]);c=Vector(pts[min(len(pts)-1,i+1)]);t=(c-a).normalized();n=Vector((-t.y,t.x))*w/2;q=Vector(p);v+=[(*(q+n),zz),(*(q-n),zz)]
    mesh('strip',v,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(pts)-1)],m)
def bez(a,b,c,d,n=60):
    r=[];
    for i in range(n+1):
        t=i/n;r.append(tuple((1-t)**3*a[k]+3*(1-t)**2*t*b[k]+3*(1-t)*t*t*c[k]+t**3*d[k] for k in(0,1)))
    return r
h=math.radians(-128);dx,dy=math.cos(h),math.sin(h);n=(J[0]+dx*13,J[1]+dy*13);tl=(J[0]-dx*16,J[1]-dy*16)
cur=bez((-120,8),(-70,12),(tl[0]-24,tl[1]+14),tl);strip(cur+[n],.32,line);strip([(n[0]-dy*2.2,n[1]+dx*2.2),(n[0]+dy*2.2,n[1]-dx*2.2)],.32,line)
strip(bez((-120,8),(-60,13),(-20,30),(30,24))+[(90,21)],.32,line)
strip([(-150,-23.5),(95,-23.5)],.22,wl);strip([(38,-21),(38,20)],.18,wl)
for i in range(9):
    x=-60+i*14
# conos
for a in((6.5,-13),(-7.5,-2),(13,-3)):
    loft([(0,0,0,.2,.2),(.55,0,0,.04,.04)],orange,None,16).matrix_world=__import__('mathutils').Matrix.Translation((a[0],a[1],.03))@__import__('mathutils').Matrix.Rotation(-math.pi/2,4,'Y');box((a[0],a[1],.03),(.5,.5,.05),dark)
# postes de luz
for x,y in((-38,66),(-2,74),(62,46),(92,8),(40,72),(-80,70)):
    box((x,y,10),(.35,.35,20),steel);box((x,y,20),(3.4,.5,.6),dark);box((x,y-.3,19.65),(3.0,.4,.1),warm)
    l=bpy.data.lights.new('s','SPOT');l.energy=26000;l.color=(1,.66,.36);l.spot_size=math.radians(125);l.spot_blend=.9;l.shadow_soft_size=1;o=bpy.data.objects.new('s',l);o.location=(x,y-1,19.3);o.rotation_euler=(math.radians(-22),0,0);S.collection.objects.link(o)
# colinas
for k,(yy,hh,c) in enumerate(((300,34,'#1b3a52'),(370,58,'#28496a'))):
    v=[]
    N=160
    for i in range(N+1):
        x=-520+i*1040/N;q=hh*(.55+.3*math.sin(x*.011+k*2)+.17*math.sin(x*.031+k)+.05*math.sin(x*.09));v+=[(x,yy,-5),(x,yy,q)]
    mesh('h',v,[(2*i,2*i+2,2*i+3,2*i+1) for i in range(N)],mat('h%d'%k,c,1,emit=.10))
# cielo azul de atardecer
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;nt=w.node_tree;bg=next(x for x in nt.nodes if x.type=='BACKGROUND')
tc=nt.nodes.new('ShaderNodeTexCoord');sp=nt.nodes.new('ShaderNodeSeparateXYZ');cr=nt.nodes.new('ShaderNodeValToRGB');e=cr.color_ramp.elements
e[0].position=0;e[0].color=lin('#F0A264');e[1].position=1;e[1].color=lin('#0B2A4C')
for p,c in((.05,'#D9946F'),(.11,'#7F86A0'),(.22,'#3F6794'),(.45,'#1B4470')):x=e.new(p);x.color=lin(c)
nt.links.new(tc.outputs['Generated'],sp.inputs[0]);nt.links.new(sp.outputs[2],cr.inputs[0]);nt.links.new(cr.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.95
l=bpy.data.lights.new('sun','SUN');l.energy=1.7;l.color=(1,.72,.48);l.angle=math.radians(3);o=bpy.data.objects.new('sun',l);o.rotation_euler=(math.radians(62),0,math.radians(-52));S.collection.objects.link(o)
l=bpy.data.lights.new('k','AREA');l.energy=9000;l.color=(.72,.85,1);l.size=30;o=bpy.data.objects.new('k',l);o.location=(-30,-50,34);o.rotation_euler=(Vector((6,5,0))-o.location).to_track_quat('-Z','Y').to_euler();S.collection.objects.link(o)
cams={'hero':((-20,-37,7.5),(-8.5,14,4.9),32),'fbo':((-15,-19,2.6),(1,-1,2.9),34),'carga':((3,8,4.2),(14.5,30,4.6),30),'patio':((17,-48,8),(40,-10,3.6),30)}
c=bpy.data.cameras.new('c');loc,tgt,f=cams[CAM];c.lens=f;c.clip_end=2000;o=bpy.data.objects.new('c',c);o.location=loc;o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler();S.collection.objects.link(o);S.camera=o
S.render.engine='CYCLES';S.cycles.samples=SPP;S.cycles.use_denoising=True;S.cycles.max_bounces=5;S.render.resolution_x=W;S.render.resolution_y=H;S.render.threads_mode='AUTO'
S.view_settings.view_transform='AgX';S.view_settings.exposure=.35
try:S.view_settings.look='AgX - Medium High Contrast'
except Exception as ex:print(ex)
S.render.image_settings.file_format='PNG';S.render.filepath=OUT;bpy.ops.render.render(write_still=True)
