"""Original miniature sets for the VideoFlow catalogue. Blender 4.3 / Cycles."""
import bpy as b, sys, random, math, os
from math import sin, cos, pi, radians as rad
from mathutils import Vector
from pathlib import Path
root=Path(__file__).resolve().parents[1]
ops=b.ops
args=sys.argv[sys.argv.index('--')+1:]
def color(code):
    return tuple((int(code[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
def mat(code,metal=0,rough=.32,bump=0,trans=0):
    m=b.data.materials.new(code); m.use_nodes=True
    n=m.node_tree.nodes; p=n.get('Principled BSDF'); link=m.node_tree.links.new
    for k,v in [('Base Color',color(code)),('Metallic',metal),('Roughness',rough),('Transmission Weight',trans)]: p.inputs[k].default_value=v
    if bump:
        q=n.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=85; q.inputs['Detail'].default_value=3
        bo=n.new('ShaderNodeBump'); bo.inputs['Strength'].default_value=bump; bo.inputs['Distance'].default_value=.015
        link(q.outputs['Fac'],bo.inputs['Height']);link(bo.outputs['Normal'],p.inputs['Normal'])
    return m
def finish(m,bev=0,smooth=True):
    ob=b.context.object
    ob.data.materials.append(m)
    if bev:
        md=ob.modifiers.new('soft edge','BEVEL'); md.width=bev;md.segments=7
        ob.modifiers.new('weighted','WEIGHTED_NORMAL')
    if smooth:
        for p in ob.data.polygons:p.use_smooth=True
    return ob
def box(loc,d,m,bev=.04,rot=(0,0,0)):
    ops.mesh.primitive_cube_add(size=1,location=loc)
    o=b.context.object;o.dimensions=d
    ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.rotation_euler=rot
    return finish(m,bev)
def cyl(z,r,h,m,bev=.02,x=0,y=0,rot=(0,0,0),verts=128):
    ops.mesh.primitive_cylinder_add(radius=r,depth=h,vertices=verts,location=(x,y,z),rotation=rot)
    return finish(m,bev)
def ball(loc,size,m):
    ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=loc)
    o=finish(m);o.scale=size;return o
def ring(z,r,th,m,x=0,y=0,rot=(0,0,0)):
    ops.mesh.primitive_torus_add(major_radius=r,minor_radius=th,major_segments=96,minor_segments=16,location=(x,y,z),rotation=rot)
    return finish(m)
def lathe(profile,m):
    verts=[];faces=[];N=160
    for j,(r,z) in enumerate(profile):
        for i in range(N):
            a=i*pi*2/N;verts.append((r*sin(a),-r*cos(a),z))
            k=i+N*j;k2=(i+1)%N+N*j
            if j:faces.append((k-N,k2-N,k2,k))
    mesh=b.data.meshes.new('turned'); mesh.from_pydata(verts,[],faces)
    o=b.data.objects.new('turned',mesh);b.context.collection.objects.link(o);o.data.materials.append(m)
    for p in mesh.polygons:p.use_smooth=True
    return o
def label(s,x,y,z,size,m,font='arialbd',tilt=0):
    ops.object.text_add(location=(x,y,z), rotation=(pi/2,rad(tilt),0))
    o=b.context.object; data=o.data; data.body=s;data.size=size;data.align_x='CENTER';data.align_y='CENTER'
    data.font=b.data.fonts.load('C:/Windows/Fonts/'+font+'.ttf',check_existing=True)
    data.extrude=.0015;data.materials.append(m);return o
def wrap(s,z,r,size,m,font='arialbd',tilt=0):
    o=label(s,0,0,0,size,m,font,tilt)
    ops.object.convert(target='MESH')
    ops.object.transform_apply(location=False,rotation=True,scale=False)
    ops.object.mode_set(mode='EDIT');ops.mesh.select_all(action='SELECT');ops.mesh.subdivide(number_cuts=3);ops.object.mode_set(mode='OBJECT')
    for v in o.data.vertices:
        xx,yy,zz=v.co; a=xx/r;v.co=((r-yy)*sin(a),-(r-yy)*cos(a),z+zz)
def point(obj,look):obj.rotation_euler=(Vector(look)-obj.location).to_track_quat('-Z','Y').to_euler()
def light(loc,power,size,look=(0,0,1),tint='FFFFFF'):
    ops.object.light_add(type='AREA',location=loc);o=b.context.object
    o.data.energy=power;o.data.color=color(tint)[:3]
    o.data.shape='RECTANGLE';o.data.size=size[0];o.data.size_y=size[1];point(o,look)
front=(pi/2,0,0)
def studio(i):
    global silver,gold,ink,ivory,black,white
    ops.wm.read_factory_settings(use_empty=True);random.seed(i)
    sc=b.context.scene; sc.render.engine='CYCLES'
    prefs=b.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type='OPTIX';prefs.get_devices()
        for d in prefs.devices:d.use=d.type=='OPTIX'
        if any(d.use for d in prefs.devices):sc.cycles.device='GPU'
    except Exception:pass
    sc.cycles.samples=5 if 'draft' in args else 22;sc.cycles.use_denoising=True;sc.cycles.max_bounces=7
    sc.render.resolution_x=1296;sc.render.resolution_y=2304;sc.render.resolution_percentage=33 if 'draft' in args else 100
    sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=97
    sc.view_settings.look='AgX - Medium High Contrast'
    w=b.data.worlds.new('studio');sc.world=w;w.use_nodes=True;w.node_tree.nodes.get('Background').inputs[1].default_value=.24
    silver=mat('DFE1E4',.93,.2,.08);gold=mat('F8B56B',.88,.21,.05);ink=mat('1A2830');black=mat('111621',.3);white=mat('FFFFFF');ivory=mat('FFF1CF')
    base,wall=['FE671F F8994F','AC6948 F8CA99','65B5DF ABE1FB','83A184 D7D8BA','253040 465D76','64B9D5 9EDEFF','DE793C F8A250','809745 C4D388','9181C5 CEB3E4','964E41 F59E67'][i-1].split()
    box((0,0,-.2),(100,100,.4),mat(base,rough=.42,bump=.21))
    box((0,4,5),(80,.2,20),mat(wall,rough=.65,bump=.2))
    # Slatted gobo, out of frame, casts diagonal shafts of light
    for a in range(3):
        o=box((-4,-.3,2+a*1.05),(.1,6.4,.44),ink,0,(-.33,0,0));o.visible_camera=False;o.visible_glossy=False
    light((-6,-3.8,7.8),1550,(1,1),(0,0,0),'FFF3E4')
    light((-2.8,-4,4.7),210,(1.5,4))
    light((3,1.7,4.8),720,(.9,4.2))
    light((2,-5,2.1),70,(3,4))
    return sc
def shoot(i,h,width,angle=8,elev=9):
    sc=b.context.scene;ops.object.camera_add();c=b.context.object;sc.camera=c;c.data.lens=64
    for j in range(1 if 'draft' in args else 2):
        a=rad(angle if j==0 else angle-34); el=rad(elev if j==0 else elev+15);r=width*64*16/(36*9)*(1 if j==0 else .71)
        focus=(0,0,h*.5); c.location=(r*sin(a)*cos(el),-r*cos(a)*cos(el),h*.5+r*sin(el));point(c,focus)
        sc.render.filepath=str(root/('qa' if 'draft' in args else 'samples')/('VF%02d'%i+('-detail' if j else '')+'.jpg'))
        ops.render.render(write_still=True)
def citrus(center,rot,scale):
    ops.object.empty_add(location=center);parent=b.context.object
    def add(o):o.parent=parent
    add(cyl(0,.79,.21,mat('FF8416',bump=1),.05))
    add(cyl(0,.746,.213,mat('FFE5A7',bump=.7),.04))
    pith=mat('FFDB9C',bump=1);pulp=mat('FF6217',rough=.19,bump=.94,trans=.1)
    n=pulp.node_tree.nodes; link=pulp.node_tree.links.new
    q=n.new('ShaderNodeTexVoronoi');q.inputs['Scale'].default_value=32
    ramp=n.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color=color('EF4B07');ramp.color_ramp.elements[1].color=color('FFDE78')
    link(q.outputs['Distance'],ramp.inputs['Fac']);link(ramp.outputs[0],n.get('Principled BSDF').inputs['Base Color'])
    link(q.outputs['Distance'],next(o for o in n if o.type=='BUMP').inputs['Height'])
    add(cyl(0,.689,.216,pulp))
    for j in range(11):
        a=j*2*pi/11
        add(box((.34*sin(a),-.34*cos(a),.108),(.015,.69,.012),pith,.005,(0,0,a)))
    add(cyl(0,.073,.22,pith))
    parent.rotation_euler=rot;parent.scale=(scale,)*3
def soda():
    orange=mat('FF560B',.22,.3,.045);deep=mat('C82F10');cream=mat('FFEFBA')
    lathe([(.01,.04),(.62,.04),(.69,.09),(.762,.22),(.767,.28),(.767,2.96),(.762,3.04),(.67,3.18),(.665,3.24)],orange)
    for z in [.054,3.245]:ring(z,.651,.044,silver)
    cyl(3.221,.64,.04,silver);ring(3.25,.54,.012,silver);ring(3.275,.12,.045,silver,0,.1).scale.y=1.5
    wrap('S U N D A',2.76,.77,.133,cream)
    wrap('Zest',1.99,.77,.993,cream,'georgiaz',-12)
    wrap('BLOOD  ORANGE',1.34,.77,.128,ink)
    wrap('S P A R K L I N G',1.175,.77,.083,ink)
    wrap('330 ml     /     CITRUS SODA',.434,.77,.079,cream)
    for j in range(13):
        a=j*pi*2/13
        ball((.772*sin(a),-.772*cos(a),.813),(.016,.016,.046),cream)
    glass=mat('FFF5E3',rough=.075,trans=1)
    for _ in range(400):
        a=random.uniform(-1.7,1.7);z=random.uniform(.28,3.04);sz=random.uniform(.008,.045)**1.07
        if abs(a)<.94 and (1.05<z<2.34 or 2.64<z<2.87):continue
        ball((.765*sin(a),-.765*cos(a),z),(sz,sz,sz*1.2),glass)
    citrus((-.91,-.6,.236),(.02,-.115,.7),1.15)
    citrus((.83,.51,.62),(1.15,.2,-.33),.81)
    leaf=mat('43601A',rough=.25,bump=.42)
    for a in [-.4,.51]:
        o=ball((1.23,-.43,.134),(.72,.225,.068),leaf);o.rotation_euler=(.24,-.13,a)
    shoot(1,3.3,3.67,3,12)
if __name__=='__main__' and '1' in args:
    studio(1);soda()


def flutes(z,r,h,m,count=88,t=.012):
    for j in range(count):
        a=j*pi*2/count
        cyl(z,t,h,m,.003,r*sin(a),-r*cos(a),verts=10)
def perfume():
    amber=mat('C06320',rough=.09,trans=.85); ebony=mat('291714',.2,.19)
    box((0,0,1.23),(2.22,1.1,2.44),amber,.27)
    box((0,0,1.27),(2,.97,2.04),mat('A95317',rough=.14,trans=.77),.19)
    for z,m,r,h in [(2.43,gold,.39,.1),(2.54,gold,.27,.19),(2.9,ebony,.541,.63),(2.61,gold,.548,.045)]:cyl(z,r,h,m,.025)
    flutes(2.91,.536,.52,ebony,92,.015)
    box((0,-.56,1.29),(1.56,.019,1.38),mat('FFEDCE',bump=.61),.008)
    for s,z,f in [('N °   0 4',1.77,.11),('Ambre',1.39,.38),('M A I S O N   R U E',1.09,.095),('EAU DE PARFUM      50 ML',.81,.066)]:label(s,0,-.572,z,f,ink,'georgia')
    for _ in range(3):
        o=ball((random.uniform(-1.9,-1.2),-.55,-.08),(.54,.381,.29),mat('9E6445',rough=.85,bump=.77))
        md=o.modifiers.new('rock','DISPLACE');md.texture=b.data.textures.new('stone','VORONOI');md.strength=.13
    shoot(2,3.26,3.87,19,8)
def camera():
    cream=mat('FFE6C8',.1,.38,.21);coral=mat('FF451C',.25,.29);navy=mat('123960',.28,.4,.4)
    box((0,0,1.1),(3.53,1.14,2.18),cream,.29)
    box((0,-.03,.88),(3.55,1.16,1.46),navy,.21)
    box((-1.43,-.57,.86),(.41,.33,1.38),navy,.15)
    for y,r,h,m in [(-.65,.87,.2,ink),(-.78,.821,.13,silver),(-.97,.79,.32,ink),(-1.14,.75,.04,silver),(-1.19,.699,.13,black),(-1.26,.46,.04,ink)]:
        cyl(.986,r,h,m,.024,.12,y,front)
    for j in range(6):ring(.986,.716,.016,black,.12,-.865-j*.047,front)
    ball((.12,-1.28,.986),(.386,.111,.386),mat('0D2A4D',.7,.08))
    for r in [.411,.44,.467,.503,.628]:ring(.986,r,.012,navy,.12,-1.26,front)
    label('VELA    /    35 mm',.12,-1.271,1.53,.071,ivory)
    label('VELA',-1.09,-.575,1.85,.23,navy)
    box((.96,-.573,1.868),(.95,.074,.434),ink,.033)
    box((1.13,-.62,1.87),(.41,.04,.282),mat('415775',.81,.12),.012)
    box((.67,-.62,1.87),(.22,.04,.224),silver,.012)
    cyl(2.21,.33,.14,silver,x=-1.1);cyl(2.31,.24,.11,coral,x=-1.1)
    cyl(2.22,.36,.13,ink,x=.96);cyl(2.311,.3,.07,silver,x=.96)
    cyl(1.29,.117,.091,coral,x=1.24,y=-.65,rot=front)
    label('mini',1.24,-.62,.44,.17,ivory,'georgiai')
    shoot(3,2.44,4.75,21,15)
def lamp():
    moss=mat('52764E',.21,.28,.14);china=mat('FFF0C6',.05,.27)
    lathe([(.01,0),(.89,.01),(.94,.065),(.94,.126),(.88,.18),(.36,.34),(.26,.46),(.19,2.4)],moss)
    cyl(2.2,.31,.15,gold)
    lathe([(.06,3.32),(.26,3.31),(.55,3.25),(.87,3.11),(1.13,2.88),(1.34,2.61),(1.41,2.336),(1.414,2.25),(1.39,2.20),(1.35,2.19),(.22,2.20)],moss)
    ring(2.205,1.365,.026,gold);cyl(3.34,.13,.06,gold)
    glow=mat('FFF7DA');p=glow.node_tree.nodes.get('Principled BSDF');p.inputs['Emission Color'].default_value=color('FFCA6D');p.inputs['Emission Strength'].default_value=3.5
    ball((0,0,2.234),(.72,.72,.45),glow)
    ops.object.light_add(type='POINT',location=(0,-.3,1.48));o=b.context.object;o.data.energy=36;o.data.color=color('FCB653')[:3]
    for j in range(2):box((1.75,1,.133+j*.248),(1.8,1.3,.24),[china,ink][j],.05,(0,0,(-.2+j*.49)))
    shoot(4,3.36,4.07,-12,6)
def speaker():
    shell=mat('183045',.26,.35,.65);gold2=mat('EE9840',.9,.29)
    box((0,0,1.18),(3.63,1.51,2.3),shell,.295)
    box((0,-.74,1.18),(3.33,.062,1.99),gold2,.031)
    box((0,-.788,1.18),(3.28,.062,1.94),ink,.03)
    # woven acoustic grille
    for j in range(97):
        box((-1.595+j*.0332,-.823,1.18),(.014,.013,1.865),shell,.005)
    for j in range(54):
        box((0,-.829,.29+j*.0337),(3.23,.012,.016),shell,.006)
    for x in [-1.09,-.645,-.2,.784]:
        r=.163 if x<0 else .33
        cyl(2.38,r,.16,gold2,x=x)
        cyl(2.47,r-.035,.04,black,x=x)
        box((x,0,2.5),(.016,r,.01),ivory)
    label('TONAL',0,-.853,1.23,.412,gold2,'arialbd')
    label('A C O U S T I C S',0,-.853,.91,.103,gold2)
    for x in [-1.4,1.4]:cyl(.082,.13,.144,black,x=x)
    shoot(5,2.42,4.91,-21,16)
def serum():
    blue=mat('1441AE',.23,.178);ice=mat('B7FFFF',rough=.13,trans=.82,bump=.22)
    cyl(1.16,.762,2.31,blue,.195)
    cyl(2.33,.425,.19,blue)
    cyl(2.62,.486,.48,silver)
    ring(2.441,.479,.019,ivory)
    cyl(3.128,.274,.748,white,.199)
    wrap('Nº 3',1.77,.766,.18,ivory,'georgiai')
    wrap('LUNEA',1.361,.766,.415,white)
    wrap('HYDRA   /   SERUM',.942,.766,.117,ivory)
    wrap('30 ml   ·   1 fl oz',.472,.766,.107,white)
    for x,y,a in [(-1.08,.02,.3),(-1.51,.3,.83),(1.22,-.6,.2),(1.12,.66,.71)]:
        box((x,y,.41),(.811,)*3,ice,.077,(.04,.03,a))
    shoot(6,3.5,3.8,6,11)
def cup():
    clay=mat('FFC354',rough=.32,bump=.48)
    lathe([(.01,.03),(.72,.03),(.876,.11),(.972,.43),(1.08,1.86),(1.08,1.92),(1.04,1.97),(.996,1.96),(.977,1.88),(.93,.35),(.81,.17),(.01,.168)],clay)
    ring(1.09,.622,.146,clay,1.058,0,front)
    cyl(1.811,.978,.021,mat('351708',rough=.112))
    ring(1.82,.96,.011,mat('FFCA7A'))
    wrap('Mello',1.1,1.031,.428,ink,'georgiab',-9)
    for j in range(20):
        x=random.choice([-1,1])*random.uniform(.7,1.66);y=random.uniform(-1.391,-.97)
        o=ball((x,y,.083),(.148,.092,.074),mat('512413',rough=.47,bump=.87));o.rotation_euler.z=j
    shoot(7,1.93,4.15,19,22)
def matcha():
    tea=mat('305736',.13,.34,.37);lime=mat('D7FA80')
    cyl(1.47,1.025,2.931,tea,.048);cyl(2.792,1.045,.36,lime,.028)
    for z in [.044,2.634,2.964]:ring(z,1.026,.024,lime)
    wrap('A  O  M  I',2.212,1.032,.218,lime)
    wrap('Matcha',1.49,1.034,.562,ivory,'georgiai',-7)
    wrap('S T O N E    M I L L E D',.931,1.034,.103,lime)
    wrap('UJI    /    80 g',.464,1.034,.141,ivory)
    bamboo=mat('F3BE79',bump=.43)
    o=cyl(.29,.282,.5,bamboo,.03,-1.23,-.68);ring(.438,.284,.032,ink,-1.23,-.68)
    for j in range(36):
        a=j*pi/18
        cyl(.91,.012,.79,bamboo,.005,-1.23+.313*sin(a),-.68-.313*cos(a),(.177*cos(a),.177*sin(a),0),10)
    shoot(8,2.93,3.917,9,14)
def clock():
    lilac=mat('9781C2',.2,.27); blush=mat('FF4A25')
    cyl(1.55,1.471,1.044,lilac,.14,0,0,front)
    ring(1.55,1.288,.083,ivory,0,-.521,front)
    cyl(1.55,1.239,.033,ivory,.01,0,-.532,front)
    for j in range(60):
        a=j*pi/30;big=j%5==0
        box((1.08*sin(a),-.565,1.55+1.08*cos(a)),(.046 if big else .013,.023,.17 if big else .061),ink,.005,(0,a,0))
    for a,ll,wd,m,y in [(-1.059,.68,.101,ink,-.61),(.993,.898,.071,ink,-.65),(2.861,1.171,.024,blush,-.71)]:
        box((ll*.37*sin(a),y,1.55+ll*.37*cos(a)),(wd,.04,ll),m,.017,(0,a,0))
    cyl(1.55,.084,.24,blush,.015,0,-.66,front)
    for x in [-.65,.65]:ball((x,0,.171),(.224,)*3,lilac)
    label('T I C K',0,-.571,2.07,.158,ink)
    cyl(3.045,.344,.14,blush)
    shoot(9,3.1,4.012,-19,11)
def candle():
    smoke=mat('831F08',.18,.197,trans=.41);wax=mat('F6CDA1')
    cyl(1.044,1.118,2.073,smoke,.067);cyl(2.084,1.058,.056,wax);ring(2.115,1.09,.045,smoke)
    cyl(2.211,.032,.217,black)
    flame=mat('FFDD94');p=flame.node_tree.nodes.get('Principled BSDF');p.inputs['Emission Color'].default_value=color('FFBF58');p.inputs['Emission Strength'].default_value=12
    lathe([(.012,2.216),(.074,2.26),(.111,2.372),(.069,2.554),(.001,2.767)],flame)
    ops.object.light_add(type='POINT',location=(0,0,2.55));b.context.object.data.energy=18;b.context.object.data.color=(1,.35,.09)
    wrap('F E U',1.395,1.124,.469,ivory,'georgia')
    wrap('Bois de Cèdre',.924,1.123,.231,ivory,'georgiai')
    wrap('SCENTED  CANDLE    220 G',.44,1.122,.102,ivory)
    cyl(.118,1.12,.212,gold,x=1.34,y=.566)
    shoot(10,2.8,3.76,8,17)
for idx,fn in enumerate([perfume,camera,lamp,speaker,serum,cup,matcha,clock,candle],2):
    if str(idx) in args:studio(idx);fn()
