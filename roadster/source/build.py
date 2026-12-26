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

# Warm white base, fine mica sheen and a smooth dielectric clearcoat.
paint=material('Pearl White',(.925,.908,.868),.105,.32)
bs=paint.node_tree.nodes.get('Principled BSDF')
bs.inputs['Coat Weight'].default_value=.84
bs.inputs['Coat Roughness'].default_value=.145
bs.inputs['Coat IOR'].default_value=1.5
# Keep the base color exportable. Blender adds an angular tint to the
# reflected specular lobe above the white pigment.
nodes=paint.node_tree.nodes
facing=nodes.new('ShaderNodeLayerWeight')
facing.location=(-820,120)
pearl=nodes.new('ShaderNodeValToRGB')
pearl.location=(-590,120)
pearl.label='Pearl | warm face to cool grazing sheen'
pearl.color_ramp.elements[0].color=(1,.958,.86,1)
pearl.color_ramp.elements[1].color=(.76,.88,1,1)
paint.node_tree.links.new(facing.outputs['Facing'],pearl.inputs['Fac'])
paint.node_tree.links.new(pearl.outputs['Color'],bs.inputs['Specular Tint'])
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
(-2.23,.676,.478,.674,.48,.67,.482,.489),
(-2.10,.811,.49,.739,.551,.641,.537,.546),
(-1.84,.965,.548,.812,.675,.586,.645,.657),
(-1.66,1.006,.576,.861,.742,.538,.709,.713),
(-1.50,1.016,.591,.889,.801,.509,.752,.742),
(-1.31,1.019,.605,.862,.804,.674,.804,.817),
(-1.09,.997,.632,.853,.802,.731,.86,.892),
(-.875,.994,.693,.852,.805,.741,.936,.973),
(-.48,.984,.716,.847,.805,.635,1.072,1.109),
(-.13,.983,.757,.842,.845,.573,1.167,1.185),
(.14,.991,.787,.837,.872,.559,1.171,1.191),
(.39,1.004,.81,.829,.90,.547,1.168,1.188),
(.66,1.01,.83,.806,.931,.547,1.147,1.168),
(.9,1.015,.835,.753,.968,.52,1.107,1.136),
(1.04,1.022,.838,.704,1.009,.434,1.08,1.108),
(1.29,1.028,.842,.764,.972,.395,1.043,1.068),
(1.57,1.019,.855,.832,.937,.336,.997,1.02),
(1.739,1.01,.866,.87,.924,.279,.948,.952),
(1.835,1.002,.891,.923,.906,.304,.938,.944),
(2.14,.96,.884,.919,.89,.43,.89,.89)]
def section(y,s):
    w,h,b,z,u,v,c=curve(profile,y)
    if y <= -1.5:
        # Straight bonnet shut lines without a kink at the windshield.
        u=.509+(-1.5-y)*(.67-.509)/.73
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
    z=curve([(-2.23,.273),(-1.8,.253),(-1,.260),(.18,.314),(1.02,.431),(1.78,.51),(2.14,.76)],y)[0]
    if y>1.77:z=.51+(y-1.78)*.25/.36
    rake=.045*max(0.,1-(y+2.23)/.43)**2
    return (s*(w-.015+.056*max(0,1-abs(y+2.23)/.24)**2 if y<1.78 else 1.015-(y-1.78)*.097),y+rake,z)
def roof(y,s,f):
    _,_,(x,_,z),(_,_,c)=section(y,s)
    return (x*f,y,c+(z-c)*f*f)
def strip(n,p,ys,fn,mat,s,t=0,sm=True):
    return grid(n,p,[fn(y) for y in ys],mat,s,t,sm)
def bodywork(s):
    side='R' if s==1 else 'L'
    door=empty('Door_'+side,root,(s*.891,-.875,.693))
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
            grid('Shoulder' if k==0 else 'Flank',p,[row[k:k+2] for row in rows],paint,s,.006)
        grid('Hem',p,[[r[-1],(s*.805,r[-1][1],r[-1][2])] for r in rows],black,s)
    for f in (0,1):
        line('Shut line',door,doorrow(f),rubber,.0022)
        q=doorrow(f)
        grid('Jamb',door,[q,[(s*.81,y,z) for x,y,z in q]],black,s if f else -s)
    for f in (0,1):
        q=doorrow(f)
        line('Door seal',body,[(s*.806,y,z) for x,y,z in q],rubber,.012)
    grid('Door card',door,[[(s*.79,y,z) for x,y,z in doorrow(f)] for f in (0,1)],black,-s,.012)
    line('Door inlay',door,[(s*.804,-.805,.564),(s*.79,-.45,.643),(s*.79,.269,.704)],graphite,.018)
    def handle(y):
        _,b=section(y,s)[:2]
        return [(x+s*.002,y,z) for x,_,z in [mix(edge(y,s),b,t) for t in (.09,.30)]]
    strip('Flush handle',door,seq(.255,.309,6),handle,paint,-s)
    # wheel openings
    for cy in (-1.41,1.41):
        arc=[]
        for a in seq(-pi/2,pi/2,112):
            y=cy+(.377 if cy<0 else .39)*sin(a)
            x=curve(profile,y)[0]
            rz=.369 if cy<0 else .403
            inset=.011 if cy<0 else .005
            arc.append((s*(x-inset),y,(.342 if cy<0 else .36)+rz*cos(a)))
        if cy<0:
            arc.insert(0, (s*(curve(profile,-1.80)[0]-.011),-1.80,.304))
            arc.append((s*(curve(profile,-1.02)[0]-.011),-1.02,.304))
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
        for a,b,c in rows:
            q=max(0.,1-((b[1]+1.41)/.39)**2)
            shoulder.append([(x+s*.018*q*4*t*(1-t),y,z+.012*q*4*t*(1-t))
                 for t in seq(0,1,10) for x,y,z in [mix(a,b,t)]])
        grid('Haunch',body,shoulder,paint,s,.004)
        grid('Arch flange',body,[r[1:] for r in rows],paint,s,.004)
        grid('Inner tub',body,[[(s*.622,y,.142),(s*.622,y,z-.010)] for x,y,z in arc],rubber,s)
    for lo,hi in [(-2.23,-1.8),(1.8,2.14)]:
        ys=seq(lo,hi,24)
        for i in (0,1):
            strip('Valance',body,ys,lambda y:[section(y,s)[1],edge(y,s),sill(y,s)][i:i+2],paint,s,.005)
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
    if s==1:strip('Bonnet',body,ys,lambda y:[roof(y,1,f) for f in seq(-1,1,36)],paint,1,.004)
    strip('Blade',body,ys,lambda y:section(y,s)[2:0:-1],paint,s,.004)
    line('Hood shut',body,[section(y,s)[2] for y in ys],graphite,.0027)
    line('Service cover',body,[roof(-1.66,s,f) for f in seq(0,1,10)],graphite,.002)
    # Triangular recesses either side of the scuttle panel.
    def recess(y):
        x,_,z=section(y,s)[2]
        depth=(y+1.66)/.16
        return [(x-s*.004,y,z+.003),(x-s*(.005+.041*depth),y,z+.003)]
    strip('Cowl inlet',body,seq(-1.66,-1.50,12),recess,rubber,s)
    line('Cowl lip',body,[recess(y)[0] for y in seq(-1.66,-1.50,12)],paint,.004)
    lens=material("Optics "+side,(.58,.57,.55),.44,.29)
    strip('Matrix',body,seq(-2.213,-1.93,8),lambda y:[(x,y,z+.004) for x,y,z in section(y,s)[2:0:-1]],lens,s)
    line('Lens',body,[(x,y,z+.005) for x,y,z in section(-1.93,s)[2:0:-1]],black,.003)
    import glazing
    glazing.build(s,door,body,seq,section,roof,mix,strip,grid,line,glass,black,paint,rubber)
    grid('Lower fairing',body,[[(s*x,y,z),(s*(x-.15),y,h),(s*.48,y,h)] for y,x,z,h in [(1.78,.945,.359,.128),(1.89,.936,.388,.149),(2.091,.934,.422,.237)]],black,s,0,False)
    line('Wing cut',body,section(1.835,s)[2::-1]+[sill(1.835,s)],graphite,.003)
    def marker(y,f):
        x,y,z=edge(y,s)
        return (x+s*.004,y,z-f)
    grid('Camera pod',body,[[marker(-1.138,.004),marker(-1.086,.038)],[marker(-.891,.004),marker(-.885,.045)]],black,s,.004)
    line('Repeater',body,[marker(y,.018) for y in seq(-1.078,-.995,8)],amber,.006)
for s in [-1,1]:bodywork(s)
import intake
intake.build(body,grid,line,seq,material,black,graphite,rubber,light,paint)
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
