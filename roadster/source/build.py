"""Build with blender -b --factory-startup -t 4 -P build.py"""
import os,sys,math,bpy
from mathutils import Vector
from math import sin,cos,pi
base=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,base)
os.chdir(base)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'

def material(name,c,m=0,r=.35,e=0,a=1):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    mat.diffuse_color=(*c,a)
    mat.metallic=m
    mat.roughness=r
    bs=mat.node_tree.nodes.get('Principled BSDF')
    for k,v in [('Base Color',(*c,1)),('Metallic',m),('Roughness',r),('Emission Color',(*c,1)),('Emission Strength',e),('Alpha',a)]:
        bs.inputs[k].default_value=v
    if a<1: mat.surface_render_method='BLENDED'
    return mat

silver=material('Alloy',(.61,.596,.58),.62,.385)
black=material('Basalt',(.012,.014,.021),.45,.31)
rubber=material('Gasket',(.003,.004,.006),0,.53)
graphite=material('Carbon',(.041,.048,.062),.72,.28)
glass=material('Solar glass',(.029,.018,.013),.26,.215,0,.954)
light=material('DRL',(1,.986,.90),.1,.18,1.55)
amber=material('Turn repeater',(1,.235,.026),.15,.24,1)
def empty(n,p=None,loc=(0,0,0)):
    o=bpy.data.objects.new(n,None)
    scene.collection.objects.link(o)
    o.parent=p
    o.location=loc
    o.empty_display_size=.09
    return o
root=empty('Roadster')
body=empty('Coachwork',root)
def mesh(n,p,verts,faces,mat,smooth=False,thick=0):
    me=bpy.data.meshes.new(n)
    me.from_pydata([Vector(v)-p.location for v in verts],[],faces)
    me.update()
    ob=bpy.data.objects.new(n,me)
    scene.collection.objects.link(ob)
    ob.parent=p
    me.materials.append(mat)
    for f in me.polygons:f.use_smooth=smooth
    if thick:
        # Keep the rim from changing the smooth normals of the coachwork.
        mod=ob.modifiers.new('Panel return','SOLIDIFY')
        mod.thickness=thick
        mod.use_rim=False
    return ob
def grid(n,p,rows,mat,s=1,t=0,sm=True):
    w=len(rows[0])
    faces=[]
    for j in range(len(rows)-1):
        for i in range(j*w,(j+1)*w-1):
            faces.append([i,i+1,i+1+w,i+w][::s])
    return mesh(n,p,sum(rows,[]),faces,mat,sm,t)
def line(n,p,path,mat,r=.003):
    vs=[]
    for i,v in enumerate(path):
        d=(Vector(path[min(len(path)-1,i+1)])-Vector(path[max(i-1,0)])).normalized()
        u=d.orthogonal().normalized() if not i else d.cross(b).normalized()
        b=u.cross(d)
        for k in range(8):
            vs.append(Vector(v)+r*(cos(k*pi/4)*u+sin(k*pi/4)*b))
    faces=[]
    for j in range(len(path)-1):
        for k in range(8):
            i=j*8+k
            h=j*8+(k+1)%8
            faces.append([i,i+8,h+8,h])
    return mesh(n,p,vs,faces,mat,True)
def mix(a,b,f):return tuple(Vector(a).lerp(Vector(b),f))
def seq(a,b,n):return [a+(b-a)*i/n for i in range(n+1)]
def curve(tab,y):
    # Piecewise cubic Hermite interpolation along the wheelbase
    k=next((i for i in range(len(tab)-1) if y<=tab[i+1][0]),len(tab)-2)
    a,b,c,d=[tab[i] for i in [max(0,k-1),k,k+1,min(len(tab)-1,k+2)]]
    span=c[0]-b[0]
    f=max(0,min(1,(y-b[0])/span))
    return [(1-f*f*(3-2*f))*B+f*f*(3-2*f)*C+span*f*(1-f)*((1-f)*(C-A)/(c[0]-a[0])-f*(D-B)/(d[0]-b[0])) for A,B,C,D in list(zip(a,b,c,d))[1:]]
# longitudinal stations, outer width, shoulder, lower glass edge x/z, upper glass edge x/z, crown
profile=[
(-2.23,.676,.465,.674,.467,.67,.469,.48),
(-2.10,.84,.49,.732,.556,.634,.523,.536),
(-1.84,.967,.538,.829,.687,.59,.623,.642),
(-1.60,1.012,.573,.876,.766,.555,.694,.716),
(-1.34,1.019,.601,.886,.8,.53,.755,.778),
(-1.09,.994,.632,.876,.79,.725,.848,.872),
(-.875,.973,.659,.856,.78,.839,.92,.944),
(-.48,.955,.706,.842,.799,.733,1.056,1.085),
(-.13,.955,.749,.837,.838,.645,1.141,1.172),
(.14,.963,.777,.834,.865,.621,1.153,1.187),
(.39,.98,.798,.835,.89,.619,1.149,1.181),
(.66,1,.824,.842,.924,.637,1.128,1.156),
(.9,1.015,.846,.853,.965,.686,1.095,1.123),
(1.04,1.022,.857,.861,1.013,.722,1.069,1.10),
(1.29,1.03,.875,.883,.984,.604,1.038,1.059),
(1.57,1.027,.886,.907,.943,.455,.997,1.009),
(1.835,1.002,.891,.923,.906,.43,.946,.946),
(2.14,.96,.884,.919,.89,.43,.89,.89)]
def section(y,s):
    w,h,b,z,u,v,c=curve(profile,y)
    return [(s*w,y,h),(s*b,y,z),(s*u,y,v),(0,y,c)]
def edge(y,s):
    w,h,*_=curve(profile,y)
    d=abs(abs(y)-1.41)
    arch=.36+math.sqrt(max(0,.39**2-d*d)) if d<=.390001 else 0
    return (s*w,y,0.5*(h+arch+.01+math.sqrt((h-arch-.01)**2+.0016)) if -1.8<y<-1.02 else h)
def sill(y,s):
    w=curve(profile,y)[0]
    z=curve([(-2.23,.26),(-1.8,.235),(-1,.232),(.18,.29),(1.02,.414),(1.78,.51),(2.14,.76)],y)[0]
    if y>1.77:z=.51+(y-1.78)*.25/.36
    return (s*(w-.015+.056*max(0,1-abs(y+2.23)/.24)**2 if y<1.78 else 1.015-(y-1.78)*.097),y,z)
def roof(y,s,f):
    _,_,(x,_,z),(_,_,c)=section(y,s)
    return (x*f,y,c+(z-c)*f*f)
def strip(n,p,ys,fn,mat,s,t=0,sm=True):
    return grid(n,p,[fn(y) for y in ys],mat,s,t,sm)
def bodywork(s):
    side='R' if s==1 else 'L'
    door=empty('Door_'+side,root,(s*.878,-.875,.659))
    # door cuts have a forward rake at the hinge and a swept trailing edge
    def doorrow(f):
        y=-.875+1.205*f
        b=-.78+.96*f
        return [section(y,s)[1],edge(y,s),sill(b,s)]
    for p,lo,hi,start,end in [(body,-1.02,-.875,-1.02,-.78),(door,-.875,.33,-.78,.18),(body,.33,1.02,.18,1.02)]:
        rows=[]
        for f in seq(0,1,32):
            y=lo+(hi-lo)*f
            rows.append([section(y,s)[1],edge(y,s),sill(start+(end-start)*f,s)])
        for k in (0,1):
            grid('Shoulder' if k==0 else 'Flank',p,[row[k:k+2] for row in rows],silver,s,.006)
        grid('Hem',p,[[r[-1],(s*.805,r[-1][1],r[-1][2])] for r in rows],black,s)
    for f in (0,1):
        line('Shut line',door,doorrow(f),rubber,.0035)
        q=doorrow(f)
        grid('Jamb',door,[q,[(s*.81,y,z) for x,y,z in q]],black,s if f else -s)
    for f in (0,1):
        q=doorrow(f)
        line('Door seal',body,[(s*.806,y,z) for x,y,z in q],rubber,.012)
    grid('Door card',door,[[(s*.811,y,z) for x,y,z in doorrow(f)] for f in (0,1)],black,-s,.012)
    line('Door inlay',door,[(s*.804,-.805,.564),(s*.79,-.45,.643),(s*.79,.269,.704)],graphite,.018)
    def handle(y):
        _,b=section(y,s)[:2]
        return [(x+s*.002,y,z) for x,_,z in [mix(edge(y,s),b,t) for t in (.09,.36)]]
    strip('Flush handle',door,seq(.247,.312,6),handle,graphite,s)
    # wheel openings
    for cy in (-1.41,1.41):
        arc=[]
        for a in seq(-pi/2,pi/2,72):
            y=cy+.39*sin(a)
            x=curve(profile,y)[0]
            arc.append((s*(x-.005),y,.36+.39*cos(a)))
        for i in (0,-1):
            v=sill(arc[i][1],s)
            if v[2]>.36:
                while arc[i][2]<v[2]:arc.pop(i)
            if i==0:arc.insert(0,v)
            else:arc.append(v)
        grid('Wheelhouse',body,[[v,(s*.621,v[1],v[2]-.029)] for v in arc],rubber,s)
        line('Rolled lip',body,arc,graphite,.006)
        rows=[]
        for v in arc:
            y=v[1]
            rows.append([section(y,s)[1],edge(y,s),v])
        for i in (0,1):grid('Haunch',body,[r[i:i+2] for r in rows],silver,s,.004)
        grid('Inner tub',body,[[(s*.622,y,.142),(s*.622,y,z-.029)] for x,y,z in arc],rubber,s)
    for lo,hi in [(-2.23,-1.8),(1.8,2.14)]:
        ys=seq(lo,hi,24)
        for i in (0,1):
            strip('Valance',body,ys,lambda y:[section(y,s)[1],edge(y,s),sill(y,s)][i:i+2],silver,s,.005)
    for lo,hi in [(-2.23,-1.8),(-1.02,1.02)]:
        def rocker(y):
            x,_,z=sill(y,s)
            w=abs(x)
            return [(x,y,z),(s*(w-.017),y,z-.02),(s*(w-.04),y,.145),(s*(w+.006),y,.126),(s*(w+.001),y,.096),(s*.59,y,.105)]
        strip('Rocker',body,seq(lo,hi,36),rocker,black,s,0,False)
        line('Sill blade',body,[rocker(y)[3] for y in seq(lo,hi,26)],graphite,.009)
    # front hood, blade ridges, lamps
    ys=seq(-2.23,-1.34,40)
    if s==1:strip('Bonnet',body,ys,lambda y:[roof(y,1,f) for f in seq(-1,1,36)],silver,1,.004)
    strip('Blade',body,ys,lambda y:section(y,s)[2:0:-1],silver,s,.004)
    line('Hood shut',body,[section(y,s)[2] for y in ys],graphite,.0027)
    line('Service cover',body,[roof(-1.59,s,f) for f in seq(0,1,10)],graphite,.002)
    lens=material("Optics "+side,(.58,.57,.55),.44,.29)
    strip('Matrix',body,seq(-2.213,-2.025,8),lambda y:[(x,y,z+.004) for x,y,z in section(y,s)[2:0:-1]],lens,s)
    line('Lens',body,[(x,y,z+.005) for x,y,z in section(-2.025,s)[2:0:-1]],black,.003)
    # wrap-around windshield corners
    ys=seq(-1.34,-.875,20)
    def corner(y):
        a,b,u,c=section(y,s)
        m=mix(u,b,((y+1.34)/.465)**1.2)
        return u,m,b
    strip('Cowl',body,ys,lambda y:list(corner(y)[1:]),silver,s)
    strip('Windshield corner',body,ys,lambda y:list(corner(y)[:2]),glass,s)
    line('Frit',body,[corner(y)[1] for y in ys],black,.005)
    # dark glazed roof, doors wrap over the spine
    for lo,hi,p in [(-1.34,-.875,body),(-.875,-.26,body),(-.26,.528,door),(.528,1.04,body),(1.04,1.654,body),(1.654,2.14,body)]:
        ys=seq(lo,hi,24)
        for a,b,q in [(0,.39,body),(.39,1,p)]:
            strip('Canopy' if hi<1.8 else 'Deck',q,ys,lambda y:[roof(y,s,f) for f in seq(a,b,12)],glass if hi<1.8 else silver,s)
        if p==door:line('Spine',body,[roof(y,s,.39) for y in ys],black,.017)
        if lo>=1.04:
            strip('Buttress',body,ys,lambda y:section(y,s)[2:0:-1],silver,s,.006)
            line('Sail edge',body,[section(y,s)[2] for y in ys],silver,.004)
    for y in (-1.34,-.26,.528,1.654):
        line('Header',body,[roof(y,s,f) for f in seq(0,1,25)],black,.008)
    for p,lo,hi,a,b in [(door,-.875,.33,-.26,.528),(body,.33,1.04,.528,1.04)]:
        rows=[]
        for f in seq(0,1,36):
            y=lo+(hi-lo)*f
            t=a+(b-a)*f
            top=section(t,s)[2]
            bot=section(y,s)[1]
            rows.append([top,bot])
        grid('Quarter glass',p,rows,glass,s)
        line('Window seal',p,[r[1] for r in rows],rubber,.006)
        line('Pillar',p,rows[0],black,.012)
        line('Roof rail',p,[r[0] for r in rows],silver,.018)
    ys=seq(-.875,-.26,28)
    grid('A pillar',body,[[section(y,s)[2],mix(section(-.875,s)[1],section(-.26,s)[2],i/28)] for i,y in enumerate(ys)],glass,s)
    line('A rail',body,[section(y,s)[2] for y in ys],silver,.014)
    grid('Lower fairing',body,[[(s*x,y,z),(s*(x-.15),y,h),(s*.48,y,h)] for y,x,z,h in [(1.78,.945,.359,.128),(1.89,.936,.388,.149),(2.091,.934,.422,.237)]],black,s,0,False)
    grid('Door roof trim',door,[[roof(y,s,f) for f in (.39,.425)] for y in seq(-.26,.528,22)],black,s,.016)
    for y in [-.26,.528]:
        line('Roof frame',door,[roof(y,s,f) for f in seq(.39,1,12)],black,.011)
    line('Quarter trim',body,section(1.04,s)[2:0:-1],silver,.009)
    line('Wing cut',body,section(1.835,s)[2::-1]+[sill(1.835,s)],graphite,.003)
    def marker(y,f):
        x,y,z=edge(y,s)
        return (x+s*.004,y,z-f)
    grid('Camera pod',body,[[marker(-1.138,.004),marker(-1.086,.038)],[marker(-.891,.004),marker(-.885,.045)]],black,s,.004)
    line('Repeater',body,[marker(y,.018) for y in seq(-1.078,-.995,8)],amber,.006)
for s in [-1,1]:bodywork(s)
# Nose, recessed cooling slot and lower splitter.
def nose(f):
    y=-2.23
    return [(x*f,y+dy,z+.011*(1-f*f)) for x,dy,z in [
        (.67,0,.469),(.677,-.002,.454),(.699,.023,.322),(.698,.046,.308),(.705,.106,.295),(.712,.103,.173),(.716,.043,.154),(.722,-.016,.127),(.72,.012,.096)]]
rows=[nose(f) for f in seq(-1,1,48)]
for k,mat in enumerate([light,graphite,black,black,rubber,black,graphite,black]):
    grid('Air dam',body,[r[k:k+2] for r in rows],mat,-1)
for s in [-1,1]:
    a=nose(s)
    grid('Nose bevel',body,[[a[0],a[1],a[2],a[3]],[(s*.676,-2.235,.465),(s*.68,-2.235,.446),(s*.709,-2.235,.322),(s*.72,-2.235,.26)]],silver,s)
    grid('Bumper cap',body,[a,[(s*.676,-2.23,.466),(s*.675,-2.23,.445),(s*.707,-2.23,.326),(s*.71,-2.23,.309),(s*.717,-2.23,.26),(s*.641,-2.23,.177),(s*.621,-2.23,.145),(s*.667,-2.23,.126),(s*.662,-2.23,.096)]],black,s)
    grid('Corner duct',body,[[ (s*x,y,z) for x,y,z in [( .661,-2.23,.26),(.667,-2.23,.126),(.662,-2.23,.096)]],[(s*.72,-2.213,.258),a[7],a[8]]],black,s)
    for f in [.18,.59,.94]:
        line('Fin',body,[(s*f*.7,-2.155,.163),(s*f*.68,-2.18,.323)],graphite,.009)
grid('Flat floor',body,[[(x,y,.105) for x in (-.65,.65)] for y in (-2.16,1.95)],rubber,1,.014)
for s in [-1,1]:
    grid('Sill liner',body,[[(s*.621,y,.106),(s*.818,y,.153),(s*.818,y,sill(y,s)[2])] for y in seq(-1.02,1.02,20)],black,s)
import wheels,rear,interior
for m in [wheels,rear,interior]:m.build(root)
# Label from the driver's perspective, looking down -Y
rename=[]
for ob in list(scene.objects):
    if ob.name.endswith(('_L','_R','_FL','_FR','_RL','_RR')):
        rename.append((ob,ob.name[:-1]+('L' if ob.name[-1]=='R' else 'R')))
        ob.name='swap_'+ob.name
for ob,n in rename:ob.name=n
bpy.context.view_layer.update()
bpy.ops.export_scene.gltf(filepath=os.path.join(os.path.dirname(base),'roadster.glb'),export_apply=True,export_extras=True)
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        a.spaces.active.region_3d.view_distance=6
        a.spaces.active.region_3d.view_location=(0,0,.6)
        a.spaces.active.overlay.show_extras=False
        a.spaces.active.shading.color_type='MATERIAL'
scene.render.engine='CYCLES'
scene.cycles.use_denoising=False
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(base,'roadster.blend'),compress=True)
if os.getenv('VIEWS'):
    exec(open('studio.py').read())
