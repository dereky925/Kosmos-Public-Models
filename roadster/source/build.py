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

silver=material('Alloy',(.887,.892,.90),.105,.284)
paint=silver.node_tree.nodes.get('Principled BSDF')
paint.inputs['Coat Weight'].default_value=.34
paint.inputs['Coat Roughness'].default_value=.174
black=material('Basalt',(.012,.014,.021),.45,.31)
rubber=material('Gasket',(.003,.004,.006),0,.53)
graphite=material('Carbon',(.041,.048,.062),.72,.28)
glass=material('Solar glass',(.027,.016,.014),.86,.20,0,.987)
light=material('DRL',(1,.986,.90),.1,.18,4.2)
amber=material('Turn repeater',(1,.235,.026),.26,.25,.22)
glass.node_tree.nodes.get('Principled BSDF').inputs['IOR'].default_value=1.26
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
(-2.23,.676,.478,.674,.48,.67,.482,.489),
(-2.10,.811,.49,.739,.551,.641,.537,.546),
(-1.84,.985,.548,.812,.688,.586,.654,.661),
(-1.66,1.041,.576,.861,.752,.538,.712,.715),
(-1.50,1.055,.591,.889,.816,.511,.776,.776),
(-1.31,1.058,.605,.868,.819,.674,.804,.817),
(-1.09,1.039,.632,.891,.817,.731,.86,.892),
(-.875,1.029,.687,.904,.814,.741,.936,.973),
(-.48,1.009,.718,.871,.812,.635,1.072,1.109),
(-.13,.996,.757,.842,.845,.573,1.167,1.185),
(.14,1.004,.787,.837,.872,.559,1.171,1.191),
(.39,1.015,.81,.829,.90,.547,1.168,1.188),
(.66,1.019,.842,.815,.937,.547,1.147,1.168),
(.9,1.021,.852,.761,.974,.52,1.107,1.136),
(1.04,1.025,.860,.704,1.009,.434,1.08,1.108),
(1.29,1.028,.861,.764,.972,.395,1.043,1.068),
(1.57,1.019,.855,.832,.937,.336,.997,1.02),
(1.739,1.01,.866,.87,.924,.279,.974,.978),
(1.835,1.002,.891,.923,.906,.304,.938,.944),
(2.14,.96,.884,.919,.89,.43,.89,.89)]
# Glazing stations (y, height, slope). The screen, rails, removable panels
# and backlight share tangents instead of meeting at independent lofts.
crown=[(-1.50,.776,.348),(-.50,1.114,.303),(-.26,1.173,.158),
       (-.045,1.194,.051),(.19,1.200,0),(.55,1.188,-.071),
       (1.04,1.133,-.159),(1.53,1.032,-.228),(1.739,.978,-.263)]
span=[(-1.325,.864,-.232),(-.26,.590,-.169),(.055,.559,-.036),
      (.53,.553,-.022),(.85,.551,-.025),(1.095,.535,-.153),
      (1.37,.417,-.454),(1.739,.279,-.20)]
def spline(table,y):
    for (a,h,u),(b,k,v) in zip(table,table[1:]):
        if y<=b:
            t=max(0,(y-a)/(b-a))
            return h+(k-h)*t*t*(3-2*t)+(b-a)*t*(1-t)*((1-t)*u-t*v)
    return table[-1][1]
def section(y,s):
    w,h,b,z,u,v,c=curve(profile,y)
    if -1.50<y<=1.739:
        c=spline(crown,y)
        if y>=-.26:
            u=spline(span,y)
            v=c-.016+ .012*max(0,(y-.87)/.869)**2
    if y <= -1.5:
        # Straight bonnet shut lines without a kink at the windshield.
        u=.511+(-1.5-y)*(.67-.511)/.73
    return [(s*w,y,h),(s*b,y,z),(s*u,y,v),(0,y,c)]
def edge(y,s):
    w,h,*_=curve(profile,y)
    # Let the belt crease fade continuously around the front wheel.
    if -1.8<y<-1.02:
        q=max(0.,1-((y+1.41)/.39)**2)
        arc=.342+.371*math.sqrt(q)+.012
        blend=max(0.,.088-abs(h-arc))
        h=max(h,arc)+blend*blend/.352+.022*q*q
        w-=.006*q*q
    return (s*w,y,h)
def sill(y,s):
    w=curve(profile,y)[0]
    z=curve([(-2.23,.273),(-1.8,.253),(-1,.265),(.18,.303),(1.02,.416),(1.78,.51),(2.14,.76)],y)[0]
    if y>1.77:z=.51+(y-1.78)*.25/.36
    rake=.045*max(0.,1-(y+2.23)/.43)**2
    return (s*(w-.009+.050*max(0,1-abs(y+2.23)/.24)**2 if y<1.78 else 1.015-(y-1.78)*.097),y+rake,z)
def roof(y,s,f):
    _,_,(x,_,z),(_,_,c)=section(y,s)
    return (x*f,y,c+(z-c)*f*f)
def strip(n,p,ys,fn,mat,s,t=0,sm=True):
    return grid(n,p,[fn(y) for y in ys],mat,s,t,sm)
def bodywork(s):
    side='R' if s==1 else 'L'
    door=empty('Door_'+side,root,(s*.891,-.875,.693))
    # door cuts have a forward rake at the hinge and a swept trailing edge
    # The upper ends of the two door seams rake aft from the belt crease.
    def upper(y):
        return y+.096*max(0,1-abs(y+.875)/.145)+.035*max(0,1-abs(y-.33)/.69)
    def doorrow(f):
        y=-.875+1.205*f
        b=-.80+.98*f
        return [section(upper(y),s)[1],edge(y,s),sill(b,s)]
    for p,lo,hi,start,end in [(body,-1.02,-.875,-1.02,-.80),(door,-.875,.33,-.80,.18),(body,.33,1.02,.18,1.02)]:
        rows=[]
        for f in seq(0,1,32):
            y=lo+(hi-lo)*f
            rows.append([section(upper(y),s)[1],edge(y,s),sill(start+(end-start)*f,s)])
        for k in (0,1):
            if k==0 and lo==-1.02:continue
            grid('Shoulder' if k==0 else 'Flank',p,[row[k:k+2] for row in rows],silver,s,.006)
        grid('Hem',p,[[r[-1],(s*.805,r[-1][1],r[-1][2])] for r in rows],black,s)
    for f in (0,1):
        line('Shut line',door,doorrow(f),rubber,.00165)
        q=doorrow(f)
        grid('Jamb',door,[q,[(s*.81,y,z) for x,y,z in q]],black,s if f else -s)
    for f in (0,1):
        q=doorrow(f)
        line('Door seal',body,[(s*.806,y,z) for x,y,z in q],rubber,.012)
    grid('Door card',door,[[(s*.79,y,z) for x,y,z in doorrow(f)] for f in (0,1)],black,-s,.012)
    line('Door inlay',door,[(s*.804,-.805,.564),(s*.79,-.45,.643),(s*.79,.269,.704)],graphite,.018)
    def handle(y):
        _,b=section(upper(y),s)[:2]
        return [(x+s*.002,t,z) for x,t,z in [mix(edge(y,s),b,t) for t in (.09,.30)]]
    inset=[handle(y) for y in seq(.348,.394,7)]
    grid('Flush handle',body,inset,silver,-s)
    line('Handle recess',body,[inset[0][0]]+[r[1] for r in inset]+[inset[-1][0]],graphite,.00125)
    # wheel openings
    for cy in (-1.41,1.41):
        arc=[]
        for a in seq(-pi/2,pi/2,112):
            y=cy+(.377 if cy<0 else .39)*sin(a)
            x=curve(profile,y)[0]
            rz=.364 if cy<0 else .393
            inset=.003 if cy<0 else .005
            arc.append((s*(x-inset),y,(.342 if cy<0 else .36)+rz*cos(a)))
        if cy<0:
            arc.insert(0, (s*(curve(profile,-1.80)[0]-.006),-1.80,.304))
            arc.append((s*(curve(profile,-1.02)[0]-.006),-1.02,.304))
        for i in (0,-1):
            v=sill(arc[i][1],s)
            if v[2]>.36:
                while arc[i][2]<v[2]:arc.pop(i)
            if i==0:arc.insert(0,v)
            else:arc.append(v)
        if cy<0:
            for y,r in [(-1.8,-1),(-1.02,1)]:
                x,_,h=sill(y,s)
                grid('Arch return',body,[[(x,y,h),(x,y,.123)],[(x-s*.09,y-r*.030,h),(x-s*.09,y-r*.030,.122)]],black,s*r)
        grid('Wheelhouse',body,[[v,(s*.621,v[1],v[2]-.010)] for v in arc],rubber,s)
        line('Rolled lip',body,arc,graphite,.0037)
        rows=[]
        for v in arc:
            y=v[1]
            rows.append([section(y,s)[1],edge(y,s),v])
        # A rounded shoulder rolls into the front arch at its crown,
        # tapering back to a sharp crease at the adjoining side panels.
        shoulder=[]
        # Continuous crown through the tangent points of the front opening.
        shoulder_y=sorted(set(v[1] for v in arc))
        if cy<0:
            shoulder_y=seq(-2.23,-1.8,24)[:-1]+shoulder_y+seq(-1.02,-.875,32)[1:]
        for station in shoulder_y:
            a,b=section(upper(station),s)[1],edge(station,s)
            q=max(0.,1-((b[1]+1.41)/.39)**2)
            shoulder.append([(x+s*.012*q*q*4*t*(1-t),y,z+.007*q*q*4*t*(1-t))
                 for t in seq(0,1,10) for x,y,z in [mix(a,b,t)]])
        grid('Haunch',body,shoulder,silver,s,.004)
        # Roll the return into a narrow highlight along the opening.
        if cy<0:
            def flange(b,c):
                span=Vector(b)-Vector(c)
                length=span.length
                return [b,mix(c,b,min(.45,.018/length)),mix(c,b,min(.25,.006/length)),
                        (c[0]-s*.001,c[1],c[2]+.002),c]
            grid('Arch flange',body,[flange(b,c) for a,b,c in rows],silver,s,.003)
        else:
            grid('Arch flange',body,[r[1:] for r in rows],silver,s,.004)
        grid('Inner tub',body,[[(s*.622,y,.142),(s*.622,y,z-.010)] for x,y,z in arc],rubber,s)
    for lo,hi in [(-2.23,-1.8),(1.8,2.14)]:
        ys=seq(lo,hi,24)
        for i in (0,1):
            if lo<0 and i==0:continue
            strip('Valance',body,ys,lambda y:[section(y,s)[1],edge(y,s),sill(y,s)][i:i+2],silver,s,.005)
    for lo,hi in [(-2.23,-1.8),(-1.02,1.02)]:
        def rocker(y):
            x,u,z=sill(y,s)
            w=abs(x)
            lift=.025 if y<-1.8+1e-6 else 0.
            return [(x,u,z),(s*(w-.017),u,z-.02),(s*(w-.04),u,.145+lift),(s*(w+.006),u,.126+lift),(s*(w+.001),u,.096+lift),(s*.59,u,.105)]
        strip('Rocker',body,seq(lo,hi,36),rocker,black,s,0,False)
        line('Sill blade',body,[rocker(y)[3] for y in seq(lo,hi,26)],graphite,.006)
    # front hood, blade ridges, lamps
    ys=seq(-2.23,-1.50,40)
    if s==1:strip('Bonnet',body,ys,lambda y:[roof(y,1,f) for f in seq(-1,1,36)],silver,1,.004)
    strip('Blade',body,ys,lambda y:section(y,s)[2:0:-1],silver,s,.004)
    line('Hood shut',body,[section(y,s)[2] for y in ys],graphite,.00165)
    line('Service cover',body,[roof(-1.66,s,f) for f in seq(0,1,10)],graphite,.00125)
    # Clear aperture, eight individual reflector wells and an illuminated brow.
    def cell(y,t,h=0):
        v=mix(*section(y,s)[2:0:-1],t)
        return v[0],v[1],v[2]+h
    def lamina(n,lo,hi,a,b,h,mat):
        strip(n,body,seq(lo,hi,10),lambda y:[cell(y,t,h) for t in (a,b)],mat,s)
    lamina('Headlight gasket',-2.218,-1.926,0,1,.0012,black)
    lamina('Matrix',-2.207,-1.932,.012,.984,.0023,optic)
    lamina('Brow',-1.962,-1.941,.034,.965,.0045,phosphor)
    for i in range(8):
        a=.034+i*.117
        b=a+.109
        grid('Prismatic reflector',body,[[cell(y,t,.003+d) for t,d in
            [(a,0),((a+b)/2,.0017),(b,0)]] for y in seq(-2.147,-1.965,8)],prism,s)
        lamina('Projector',-1.991,-1.966,a+.007,b-.007,.005,light)
    line('Lens',body,[cell(-1.929,t,.003) for t in (0,1)],graphite,.0016)
    import glazing
    glazing.build(s,door,body,seq,section,roof,mix,strip,grid,line,glass,black,silver,rubber)
    grid('Lower fairing',body,[[(s*x,y,z),(s*(x-.15),y,h),(s*.48,y,h)] for y,x,z,h in [(1.78,.945,.359,.128),(1.89,.936,.388,.149),(2.091,.934,.422,.237)]],black,s,0,False)
    line('Wing cut',body,section(1.835,s)[2::-1]+[sill(1.835,s)],graphite,.003)
    def marker(y,f):
        x,y,z=edge(y,s)
        return (x+s*.004,y,z-f)
    grid('Camera pod',body,[[marker(-1.138,.004),marker(-1.086,.038)],[marker(-.891,.004),marker(-.885,.045)]],black,s,.004)
    line('Repeater',body,[marker(y,.018) for y in seq(-1.06,-1.002,8)],amber,.003)
    # Side camera, concentric bezel and tinted pupil.
    def ring(r,step):
        return [(s*(abs(edge(-.935,s)[0])+.009+step),-.935+r*cos(a),edge(-.935,s)[2]-.026+r*sin(a))
                for a in seq(0,2*pi,24)]
    grid('Camera trim',body,[ring(.013,0),ring(.011,.002),ring(.008,.002)],graphite,s)
    grid('Side camera',body,[ring(.008,.002),ring(.0001,.0024)],optic,s)
optic=material('Optical bed',(.13,.14,.16),.75,.23)
prism=material('Cut crystal',(.39,.422,.45),.7,.225)
phosphor=material('Lamp phosphor',(.79,.875,1),.2,.17,2.4)
for s in [-1,1]:bodywork(s)
import intake
intake.build(body,grid,line,seq,material,black,graphite,rubber,light,silver)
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
# Match the hub spacing in the stage profile while retaining the nose and tail.
# Move wheelhouses rigidly at the axles and blend into the adjacent panels.
for ob in body.children:
    if ob.type != 'MESH': continue
    for v in ob.data.vertices:
        y=v.co.y
        a=abs(y)
        weight=max(0.,min(1.,(a-.89)/.18,(1.845-a)/.09))
        v.co.y+=math.copysign(.018*weight,y)
    ob.data.update()
bpy.context.view_layer.update()
import finishes, surfacing
surfacing.apply(scene)
finishes.apply(scene)
bpy.ops.export_scene.gltf(filepath=os.path.join(os.path.dirname(base),'roadster.glb'),export_apply=True,export_extras=True)
finishes.film()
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
