"""Active aerodynamic surfaces and thruster pods. Model coordinates in metres."""
import bpy, bmesh
from mathutils import Vector
from math import sin, cos, pi

def material(name, rgb, metal, rough, glow=None):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*rgb,1)
    m.use_nodes=True
    sh=m.node_tree.nodes.get("Principled BSDF").inputs
    sh['Base Color'].default_value=(*rgb,1)
    sh['Metallic'].default_value=metal
    sh['Roughness'].default_value=rough
    if glow:
        sh['Emission Color'].default_value=(*glow,1)
        sh['Emission Strength'].default_value=1.2
    return m

def joint(name,parent,center):
    node=bpy.data.objects.new(name,None)
    bpy.context.collection.objects.link(node)
    node.parent=parent
    node.location=Vector(center)-origin(parent)
    node.empty_display_size=.05
    return node

def origin(parent):
    return Vector(parent.location)+origin(parent.parent) if parent else Vector((0,0,0))

def mesh(name,parent,mat,verts,faces,b=.0,smooth=False):
    data=bpy.data.meshes.new(name)
    pos=origin(parent)
    data.from_pydata([Vector(v)-pos for v in verts],[],faces)
    data.materials.append(mat)
    bm=bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if smooth:
        for f in bm.faces: f.smooth=True
        for e in bm.edges: e.smooth=e.calc_face_angle(0)<.5
    bm.to_mesh(data)
    bm.free()
    obj=bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    obj.parent=parent
    if b:
        bev=obj.modifiers.new("Radiused edges","BEVEL")
        bev.width=b
        bev.segments=2
        bev.harden_normals=True
        bev.limit_method='ANGLE'
        bev.angle_limit=.18
    return obj

def skins(name,p,m,shells,b=.0,smooth=False):
    verts=[]; faces=[]
    for rows in shells:
        start=len(verts)
        n=len(rows[0])
        faces.append(tuple(range(start,start+n)))
        for j,row in enumerate(rows):
            a=len(verts)
            verts.extend(row)
            if j:
                for k in range(n):
                    u=a+k; v=a+(k+1)%n
                    faces.append((u-n,v-n,v,u))
        faces.append(tuple(reversed(range(a,a+n))))
    return mesh(name,p,m,verts,faces,b,smooth)

def loft(name,p,m,rows,b=.0,smooth=False):
    return skins(name,p,m,[rows],b,smooth)

def slab(name,p,m,xz,y1,y2,b=.0):
    return loft(name,p,m,[[(x,y,z) for x,z in xz] for y in (y1,y2)],b)

def bar(name,p,m,x,y,z,w,d,h,b=.0):
    return slab(name,p,m,[(x-w/2,z-h/2),(x+w/2,z-h/2),(x+w/2,z+h/2),(x-w/2,z+h/2)],y-d/2,y+d/2,b)

def lathe(name,p,m,c,profile,down=False,n=36):
    # Sections are axial distance and outer radius, including inner return if hollow
    x,y,z=c
    rows=[]
    for t,r in profile:
        rows.append([(x+r*cos(a),y+r*sin(a),z-t) if down else (x+r*cos(a),y+t,z+r*sin(a)) for a in [2*pi*j/n for j in range(n)]])
    if name in ('Bell jacket','Polished tip','Reinforcing rib'):
        faces=[]
        for j in range(len(rows)):
            for i in range(n):
                f=j*n; g=(j+1)%len(rows)*n; k=(i+1)%n
                faces.append((f+i,g+i,g+k,f+k))
        return mesh(name,p,m,[v for row in rows for v in row],faces,0,True)
    return loft(name,p,m,rows,0,True)

def build(root):
    silver=bpy.data.materials['Alloy']
    dark=material('Diffuser | graphite',(.033,.04,.051),.48,.3)
    trim=material('Aero | forged carbon',(.014,.018,.025),.28,.29)
    glass=material('Tail | smoked glass',(.009,.007,.012),.23,.13)
    void=material('Aero | cavity',(.002,.002,.003),0,.57)
    gray=material('Rotor | titanium',(.145,.155,.18),.75,.35)
    heat=material('Bell | Inconel',(.32,.275,.23),.8,.26)
    lip=material('Bell | machined rim',(.55,.56,.58),.79,.22)
    ruby=material('Tail | garnet',(.27,.002,.006),.35,.19)
    led=material('Tail | running light',(.84,.005,.008),.1,.23,(1,.001,.004))
    p=joint("RearAssembly",root,(0,2,.5))
    # Tapered sill and corner fairings around the rear tyre
    for side in (-1,1):
        s=side
        sections=[]
        for y,z,x in [(1.77,.513,1.015),(1.797,.531,1.012),(1.807,.537,1.011),(1.9,.602,1.002),(2.03,.693,.989),(2.14,.765,.98)]:
            lo=.368 if y<=1.807 else .396+(y-1.9)*.29
            sections.append([(s*(x-.012),y,z),(s*x,y,z-.017),(s*(x-.018),y,lo+.018),(s*(x-.039),y,lo),(s*.59,y,lo),(s*.59,y,z)])
        # follow arch around trailing edge
        sections[0]=[(s*1.003,1.77,.513),(s*1.015,1.778,.497),(s*1.0,1.787,.467),(s*.975,1.79,.46),(s*.59,1.79,.46),(s*.59,1.77,.513)]
        loft("Bumper return",p,dark,sections,.006)
        loft("Quarter marker",p,ruby,[[(s*(x+.004),y,z-.001),(s*(x+.004),y,z-.016),(s*(x-.005),y,z-.026),(s*(x-.005),y,z)] for y,z,x in [(1.824,.55,1.009),(1.98,.659,.994)]],.002)
        loft("Rear spats",p,trim,[[(s*x,y,z) for y,z in [(1.8,.394),(2.11,.478),(2.068,.368),(1.78,.351)]] for x in (.637,.94)],.008)
        bar("Rear marker",p,ruby,s*.823,2.148,.531,.18,.007,.011,.002)
    def strip(name,m,width,y,zc,h,depth,curve=.018,b=.002):
        rows=[]
        for i in range(-10,11):
            t=i/10; x=width*t; yy=y-curve*t*t; z=zc-.009+.010*t*t
            rows.append([(x,yy,z-h/2),(x,yy,z+h/2),(x,yy-depth,z+h/2),(x,yy-depth,z-h/2)])
        loft(name,p,m,rows,b)
    strip("Rear optical panel",glass,.960,2.164,.830,.122,.072)
    strip("Glass lens",ruby,.940,2.168,.832,.056,.009)
    strip("Full width tail",led,.927,2.173,.832,.023,.007)
    strip("Upper lens reveal",gray,.94,2.167,.869,.003,.005,b=0)
    strip("Lower lens reveal",gray,.94,2.167,.80,.004,.005,b=0)
    strip("Tail undercut",silver,.958,2.162,.759,.043,.071)
    slab("Valance",p,dark,[(-.954,.748),(.954,.748),(.936,.496),(.71,.478),(.625,.415),(-.625,.415),(-.71,.478),(-.936,.496)],1.98,2.143,.011)
    loft("Boot relief",p,silver,[[(x,y,.746),(x,y-.013,h),(x,2.08,h),(x,2.08,.746)] for x,h,y in [(-.947,.713,2.141),(-.71,.712,2.155),(-.633,.703,2.16),(-.565,.634,2.164),(-.421,.588,2.169),(-.2,.58,2.176),(.2,.58,2.176),(.421,.588,2.169),(.565,.634,2.164),(.633,.703,2.16),(.71,.712,2.155),(.947,.713,2.141)]],.007)
    bar("Reverse camera",p,glass,0,2.179,.724,.061,.02,.022,.005)
    bar("Plate surround",p,lip,0,2.184,.615,.35,.028,.18,.009)
    bar("Plate",p,trim,0,2.198,.615,.335,.013,.17,.005)
    for side in (-1,1):
        for height in (.551,.679):
            lathe("Plate rivet",p,lip,(side*.150,2.205,height),[(0,.004),(.0018,.0038)],n=12)
    txt=bpy.data.curves.new("Stamp",'FONT')
    txt.body="RDSTR"; txt.align_x='CENTER'; txt.align_y='CENTER'
    txt.size=.113; txt.space_character=1.06; txt.extrude=.0025; txt.bevel_depth=.0005
    txt.materials.append(silver)
    obj=bpy.data.objects.new("Embossed RDSTR",txt)
    bpy.context.collection.objects.link(obj)
    obj.parent=p; obj.location=Vector((0,2.206,.615))-origin(p)
    obj.rotation_euler=(pi/2,0,pi); obj.scale.x=.61
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    stamp=bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    t=bpy.data.objects.new("RDSTR",stamp)
    bpy.context.collection.objects.link(t)
    t.parent=p; t.matrix_basis=obj.matrix_basis.copy()
    bpy.data.objects.remove(obj,do_unlink=True)
    # Diffuser and stepped upper arch
    bar("Plenum",p,void,0,1.965,.354,1.282,.224,.366,.025)
    bar("Shelf",p,dark,0,2.103,.378,1.294,.195,.013,.005)
    arch=[(-.66,.37),(-.651,.452),(-.627,.472),(-.517,.532),(-.473,.54),(.473,.54),(.517,.532),(.627,.472),(.651,.452),(.66,.37)]
    loft("Augmentor cowl",p,dark,[[(x,2.204,z),(x,2.204,z-.017),(x,2.062,z-.017),(x,2.062,z)] for x,z in arch],.005)
    loft("Venturi tray",p,dark,[[(x,2.128,.212),(x,2.143,z+.018),(x,1.965,z-.029),(x,1.84,.144)] for x,z in [(-.655,.196),(-.533,.20),(-.388,.21),(.388,.21),(.533,.20),(.655,.196)]],.008)
    for i in range(-2,3):
        x=i*.317; r=.009 if abs(i)<2 else .029
        loft("Separator",p,dark,[[(v,y,z) for y,z in [(1.863,.155),(1.97,.405),(2.19,.409),(2.21,.389),(2.165,.169 if abs(i)==2 else .226),(2.121,.14 if abs(i)==2 else .212)]] for v in [x-r,x+r]],.005)
    for i in range(4):
        # Top row, vectorable bell with folded lip and dark throat.
        c=(.264*(i-1.5),2.111,.436)
        x,y,z=c
        lathe("Jet cradle",p,gray,c,[(-.047,.044),(.019,.053),(.027,.036),(.03,.025)])
        q=joint("Nozzle_"+str(i+1),p,c)
        q['limit_degrees']=9.
        lathe("Bell",q,heat,c,[(0,.018),(.034,.023),(.042,.032),(.064,.04),(.104,.044),(.106,.041),(.072,.038),(.05,.031),(.034,.018),(.028,.016)],n=48)
        lathe("Throat",q,void,c,[(.028,.016),(.036,.016)])
        lathe("Reinforcing rib",q,lip,c,[(.088,.043),(.088,.045),(.094,.045),(.094,.0435),(.0939,.042),(.0882,.042)])
        lathe("Polished tip",q,lip,c,[(.101,.044),(.102,.045),(.107,.045),(.107,.041),(.103,.0405),(.101,.041)],n=48)
        # Fluted heat shield, rolled lip, and a dark inner throat.
        lathe("Bell jacket",q,trim,c,[(.047,.035),(.051,.038),(.078,.043),(.082,.043),(.082,.041),(.047,.033)],n=48)
        for t,r in [(.055,.0395),(.065,.0415),(.075,.043)]:
            lathe("Reinforcing rib",q,heat,c,[(t,r-.002),(t,r),(t+.002,r),(t+.002,r-.002)],n=48)
        # Shadowed liner ring inside the bell. Attached to the gimbal.
        lathe("Reinforcing rib",q,void,c,[(.047,.029),(.053,.030),(.053,.028),(.047,.027)],n=48)
        # Lower row, counter-rotating fans. Swept blades are a single mesh per fan.
        c=(.311*(i-1.5),2.082,.288)
        x,y,z=c
        q=joint("Fan_"+str(i+1),p,c)
        q['direction']=1 if i%2 else -1
        # One fixed bellmouth around each rotor, with a rolled leading edge.
        lathe("Reinforcing rib",p,dark,c,[(.006,.118),(.038,.118),(.045,.116),(.046,.112),(.039,.111),(.006,.112)],n=56)
        lathe("Reinforcing rib",p,gray,c,[(.044,.116),(.046,.1155),(.046,.114),(.045,.114)],n=56)
        lathe("Drive",q,gray,c,[(-.044,.074),(.004,.073),(.03,.063),(.046,.05),(.058,.032),(.062,.02)])
        lathe("Hub",q,trim,c,[(.059,.023),(.064,.018)])
        lathe("Hub bezel",q,gray,c,[(.065,.015),(.069,.013)])
        for k in range(6):
            a=k*pi/3
            lathe("Hub bolt",q,lip,(x+.041*cos(a),y+.052,z+.041*sin(a)),[(-.003,.0035),(.002,.003)],n=6)
        blades=[]
        for k in range(12):
            sections=[]
            for r,f,t,h in [(.056,0,.011,.193),(.084,.043,.014,.18),(.095,.138,.019,.152),(.111,.257,.023,.137)]:
                row=[]
                for da,dy in [(-h,-t),(-h,.006-t),(h,t),(h,-.005+t)]:
                    a=2*pi*k/12+(f+da)*q['direction']
                    row.append((x+r*cos(a),y+dy,z+r*sin(a)))
                sections.append(row)
            blades.append(sections)
        skins("Fan blades",q,gray,blades,.0009,True)
    # Vertical jets, two behind each axle.
    for s,lr in [(-1,'L'),(1,'R')]:
        for end,x,y,z in [('F',.845,-.80,.195),('R',.82,1.921,.39)]:
            c=(s*x,y,z)
            q=joint("LiftJet_"+end+lr,root,c)
            q['travel_m']=.09
            lathe("Jet mount",p,dark,c,[(-.059,.057),(.015,.057),(.024,.045)],True)
            lathe("Ram",q,gray,c,[(-.111,.033),(.036,.033)],True)
            lathe("Coupler",q,lip,c,[(.022,.04),(.026,.043),(.035,.043),(.037,.033)],True)
            lathe("Lift bell",q,heat,c,[(.035,.026),(.05,.021),(.09,.032),(.092,.029),(.05,.016)],True)
            lathe("Jet core",q,void,c,[(.051,.016),(.055,.016)],True)
    # Wing moves aft as it rises, before pitch adjustment.
    center=(0,2.031,.914)
    lift=joint("WingLift",root,center)
    wing=joint("WingTilt",lift,center)
    lift['travel_up']=.165
    lift['travel_aft']=.12
    wing['limit_degrees']=15.
    for s in [-1,1]:
        x=s*.46
        bar("Link recess",p,trim,x,2.014,.890,.055,.143,.029,.008)
        loft("Wing link",lift,dark,[[(u,y,z) for y,z in [(1.806,.674),(1.81,.752),(1.913,.836),(2.009,.910),(2.049,.91),(2.011,.849),(1.929,.742),(1.888,.674)]] for u in (x-.012,x+.012)],.006)
        bar("Wing pivot",lift,gray,x,2.03,.898,.069,.032,.032,.01)
    sections=[]
    for k in [-1,-.67,-.38,0,.38,.67,1]:
        x=.963*k
        d=.005*(1-k*k)-.003*k**6
        sections.append([(x,y,z+d-.020*k**6*max(0,(2.15-y)/.32)) for y,z in [(1.829,.937),(1.836,.944),(1.873,.942),(2.088,.915),(2.155,.906),(2.161,.895),(2.1,.89),(1.88,.925)]])
    loft("Active rear foil",wing,silver,sections,.002)
    for s in [-1,1]:
        loft("Wing endplate",wing,silver,[[(s*x,y,z) for x,y,z in [( .959,1.83,.924),(.966,2.158,.885),(.987,2.146,.755),(1.004,1.942,.630)]] ,[(s*x,y,z) for x,y,z in [( .946,1.83,.924),(.953,2.158,.885),(.974,2.146,.755),(.991,1.942,.630)]]],.004)
