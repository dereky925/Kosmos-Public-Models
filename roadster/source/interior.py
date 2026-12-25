"""Lofted cockpit for the 2-seat Roadster. Coordinates in metres, nose -Y."""
import bpy, bmesh, math
from mathutils import Vector, Matrix

def build(root):
    def mat(name,col,metal=0,rough=.38,light=0):
        m=bpy.data.materials.new("Cabin • "+name)
        m.diffuse_color=(*col,1)
        m.use_nodes=True
        bs=m.node_tree.nodes.get("Principled BSDF")
        bs.inputs['Base Color'].default_value=(*col,1)
        bs.inputs['Metallic'].default_value=metal
        bs.inputs['Roughness'].default_value=rough
        if light:
            bs.inputs['Emission Color'].default_value=(*col,1)
            bs.inputs['Emission Strength'].default_value=light
        return m
    pearl=mat('Ceramic hide',(.81,.79,.76),0,.41)
    alca=mat('Alcantara',(.127,.134,.15),0,.72)
    noir=mat('Graphite',(.018,.022,.033),.08,.48)
    carbon=mat('Carbon',(.008,.011,.016),.45,.26)
    steel=mat('Machined',(.41,.45,.53),.9,.24)
    black=mat('Recess',(.003,.004,.006),0,.71)
    oled=mat('Display',(.005,.008,.012),.35,.13)
    signal=mat('Signal',(.73,.011,.006),0,.33,1.1)
    white=mat('Instrument',(.48,.64,.8),.25,.23,.7)
    dim=mat('Instrument shadow',(.095,.128,.175),.25,.25,.6)
    def obj(name,par,pos=(0,0,0),data=None):
        o=bpy.data.objects.new(name,data)
        bpy.context.collection.objects.link(o)
        o.parent=par
        o.location=pos
        if data is None:
            o.empty_display_type='PLAIN_AXES'
            o.empty_display_size=.054
        return o
    def surface(name,par,v,faces,materials,ids=None,bevel=0,sub=0):
        m=bpy.data.meshes.new(name)
        m.from_pydata(v,[],faces)
        if not isinstance(materials,list): materials=[materials]
        for mat in materials:m.materials.append(mat)
        if ids:
            for f,i in zip(m.polygons,ids):f.material_index=i
        bm=bmesh.new()
        bm.from_mesh(m)
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
        bm.to_mesh(m)
        bm.free()
        m.update()
        o=obj(name,par,data=m)
        if bevel:
            b=o.modifiers.new('Fillet','BEVEL')
            b.width=bevel
            b.segments=3
            b.harden_normals=True
            for p in m.polygons:p.use_smooth=True
            for edge in m.edges:edge.use_edge_sharp=True
            o.modifiers.new('Faces','WEIGHTED_NORMAL')
        if sub:
            sm=o.modifiers.new('Tailoring','SUBSURF')
            sm.levels=sm.render_levels=sub
            for p in m.polygons:p.use_smooth=True
        return o
    def loft(name,par,rings,materials,colors=None,bevel=0,sub=0,loop=False):
        n=len(rings[0]); l=len(rings)
        faces=[];ids=[]
        for j in range(l if loop else l-1):
            a=j*n;b=((j+1)%l)*n
            for i in range(n):
                k=(i+1)%n
                faces.append((a+i,a+k,b+k,b+i))
                ids.append(colors[i] if colors else 0)
        if not loop:
            faces.extend((tuple(range(n))[::-1],tuple(range(n*(l-1),n*l))))
            ids.extend([0,0])
        return surface(name,par,sum(rings,[]),faces,materials,ids,bevel,sub)
    def box(name,par,p,d,ma,r=.002,rx=0):
        x,y,z=[a*.5 for a in d]
        rot=Matrix.Rotation(rx,3,'X')
        rings=[[tuple(rot@Vector((i*x,j*y,k*z))+Vector(p)) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))] for k in (-1,1)]
        return loft(name,par,rings,ma,bevel=r)
    def plate(name,par,path,y,t,ma,r=.001):
        return loft(name,par,[[(x,v,z) for x,z in path] for v in (y-t/2,y+t/2)],ma,bevel=r)
    cockpit=obj('Cockpit',root)
    box('Footwell',cockpit,(0,-.035,.161),(1.61,1.83,.022),black,.006)
    box('Bulkhead',cockpit,(0,.847,.485),(1.59,.06,.655),noir,.023)
    box('Firewall',cockpit,(0,-.875,.4),(1.587,.065,.469),black,.019)
    for s,letter in [(-1,'L'),(1,'R')]:
        x=.408*s
        box('Guide',cockpit,(x,.19,.195),(.391,.62,.06),carbon,.017)
        seat=obj('Seat_'+letter,cockpit,(x,.27,.23))
        seat['slide_axis']='local Y (metres)'
        # Centre cushion, recessed suede channel, ceramic side bolster and shell.
        def section(y,z,w,h,back=False):
            half=[(0,.002),(.26,.002),(.315,.002),(.327,-.006),(.34,-.007),(.37,-.013),(.58,-.007),(.614,.002),(.655,h*.82),(.76,h),(.9,h+.004),(.992,h*.78),(1,.002),(.985,-.022),(.952,-.029),(.85,-.055),(.48,-.061)]
            coords=half+[(-a,b) for a,b in half[1:][::-1]]
            if back:return [(a*w,y-b,z) for a,b in coords]
            return [(a*w,y,z+b) for a,b in coords]
        colors=[0,0,0,3,1,1,1,0,0,0,0,0,0,2,2,2]+[2,2]+[2,2,2,0,0,0,0,0,0,1,1,1,3,0,0,0]
        mats=[pearl,alca,carbon,noir]
        pad=[(-.439,.072,.225,.033),(-.424,.113,.276,.043),(-.391,.119,.29,.054),(-.33,.113,.297,.065),(-.17,.082,.305,.091),(.06,.06,.293,.115),(.14,.065,.263,.09),(.175,.093,.244,.047)]
        loft('Cushion_'+letter,seat,[section(*a) for a in pad],mats,colors,sub=2)
        spine=[(.125,.055,.252,.067),(.11,.075,.273,.095),(.086,.12,.288,.116),(.1,.229,.283,.145),(.145,.354,.275,.116),(.178,.475,.296,.092),(.2,.565,.286,.066),(.215,.615,.246,.048),(.219,.663,.17,.029),(.211,.731,.142,.008),(.205,.78,.129,.005),(.219,.8,.109,.002),(.25,.808,.076,.001)]
        loft('Bucket_'+letter,seat,[section(*a,back=True) for a in spine],mats,colors,sub=2)
        box('BeltLatch',seat,(-s*.295,-.031,.12),(.038,.064,.091),noir,.009,.22)
        box('Release',seat,(-s*.295,-.041,.165),(.032,.045,.01),signal,.003,.22)
        box('Sill',cockpit,(s*.761,.012,.226),(.088,1.51,.124),noir,.021)
        box('SillInlay',cockpit,(s*.761,.012,.289),(.045,.903,.004),steel,.001)
        box('Carpet',cockpit,(x,-.412,.176),(.56,.762,.014),noir,.006)
    for x,w,h in [(.447,.085,.073),(.318,.058,.118)]:
        box('Pedal',cockpit,(x,-.712,.258),(w,.018,h),steel,.005,.46)
        for j in (-1,0,1):box('Grip',cockpit,(x+j*.015,-.702,.263),(.007,.008,h*.77),black,.002,.46)
    # Console profiles run along the tunnel.
    def tunnel(name,profiles,ma):
        rings=[]
        for y,w,b,t in profiles:
            rings.append([(u*w,y,z) for u,z in [(-.82,b),(.82,b),(1,b+.023),(1,t-.026),(.83,t),(0,t+.009),(-.83,t),(-1,t-.026),(-1,b+.023)]])
        loft(name,cockpit,rings,ma,sub=2)
    tunnel('Tunnel',[(-.85,.11,.159,.5),(-.61,.109,.159,.428),(-.405,.094,.158,.288),(.29,.095,.155,.335),(.81,.15,.16,.53)],noir)
    tunnel('Armrest',[(-.195,.082,.287,.355),(-.17,.085,.284,.376),(.05,.09,.28,.391),(.52,.095,.294,.416),(.796,.146,.355,.59),(.834,.144,.36,.598)],pearl)
    box('ChargingTray',cockpit,(0,-.492,.383),(.139,.216,.02),carbon,.008,-.52)
    box('ChargingInset',cockpit,(0,-.486,.394),(.122,.193,.006),black,.002,-.52)
    # Continuous face across a softly curved instrument shelf.
    def dashboard(name,profile,ma,b=.004):
        rings=[]
        for u in [-1,-.956,-.75,-.5,-.25,0,.25,.5,.75,.956,1]:
            rings.append([(u*.809,y+.048*u*u,z-.024*(u**4)) for y,z in profile])
        loft(name,cockpit,rings,ma,bevel=b)
    dashboard('Dash',[(-.921,.398),(-.639,.398),(-.541,.47),(-.514,.583),(-.486,.622),(-.49,.658),(-.735,.684),(-.921,.669)],noir,.013)
    dashboard('DashPad',[(-.902,.654),(-.51,.629),(-.493,.666),(-.583,.689),(-.793,.701),(-.902,.669)],alca,.009)
    dashboard('Slot',[(-.52,.571),(-.499,.571),(-.482,.622),(-.525,.622)],black)
    dashboard('DashSpar',[(-.51,.598),(-.48,.598),(-.48,.603),(-.51,.603)],steel,.001)
    dashboard('Lip',[(-.51,.616),(-.48,.616),(-.48,.621),(-.51,.621)],carbon,.001)
    # The steering mount is pitched. Yoke rotates around the shaft in local Y.
    mount=obj('SteeringColumn',cockpit,(.408,-.282,.626))
    mount.rotation_euler.x=math.radians(14)
    box('Column',mount,(0,-.151,0),(.143,.269,.106),carbon,.034)
    for side in (-1,1):
        box('ShaftInlay',mount,(side*.071,-.145,.011),(.007,.175,.017),steel,.003)
    yoke=obj('Yoke',mount)
    yoke['rotation_axis']='local Y'
    half=[(0,.053),(.062,.069),(.124,.083),(.147,.08),(.16,.055),(.16,-.05),(.153,-.072),(.128,-.077),(.071,-.074),(0,-.048)]
    outline=half+[(-a,b) for a,b in half[-2:0:-1]]
    rings=[]
    for i,(x,z) in enumerate(outline):
        a=Vector(outline[i-1]);b=Vector(outline[(i+1)%len(outline)])
        u=(b-a).normalized();u=Vector((-u.y,u.x))
        r=.025 if abs(x)>.12 else .016
        rings.append([(x+r*d*u.x,t,z+r*d*u.y) for d,t in [(1,-.017),(1,.005),(.99,.015),(.87,.019),(.7,.024),(-.73,.024),(-1,.017),(-1,-.016),(-.8,-.024),(.72,-.024)]])
    loft('YokeRim',yoke,rings,[pearl,noir,carbon],[0,0,0,1,1,1,1,2,2,0],sub=2,loop=True)
    for s in [-1,1]:
        plate('Spoke',yoke,[(x*s,z) for x,z in [(.039,.039),(.153,.034),(.156,-.006),(.049,-.018)]],0,.044,carbon,.007)
        plate('Switch',yoke,[(x*s,z) for x,z in [(.063,.026),(.119,.021),(.128,-.005),(.067,-.012)]],.024,.009,noir,.003)
        box('Roller',yoke,(s*.096,.031,.009),(.024,.01,.011),steel,.004)
        box('Indicator',yoke,(s*.096,.031,-.004),(.011,.0015,.0015),white,.0005)
        box('Paddle',yoke,(s*.102,-.039,0),(.032,.009,.089),steel,.004,-.18)
    hub=[(-.04,.065),(.04,.065),(.076,.044),(.055,-.054),(.038,-.062),(-.038,-.062),(-.055,-.054),(-.076,.044)]
    plate('Airbag',yoke,hub,.028,.084,noir,.017)
    plate('Mark',yoke,[(-.016,.014),(.016,.014),(.012,.009),(.003,.011),(0,-.014),(-.003,.011),(-.012,.009)],.0705,.001,steel,.0002)
    box('Support',cockpit,(0,-.465,.572),(.075,.128,.068),noir,.01)
    panel=obj('Monitor',cockpit,(0,-.398,.614))
    panel.rotation_euler.x=.125
    box('Bezel',panel,(0,0,0),(.339,.014,.218),steel,.006)
    box('Glass',panel,(0,.005,0),(.337,.009,.216),oled,.004)
    screen_v=[];screen_f=[];screen_m=[];screen_ids=[]
    def hud(path,ma,layer=0):
        n=len(path);a=len(screen_v)
        y=.0099+.00031*layer
        screen_v.extend((x,t,z) for t in [y-.00014,y+.00014] for x,z in path)
        screen_f.extend([tuple(range(a,a+n)),tuple(range(a+n,a+n*2))[::-1]])
        for i in range(n):
            b=a+(i+1)%n
            screen_f.append((a+i,b,b+n,a+i+n))
        if ma not in screen_m:screen_m.append(ma)
        screen_ids.extend([screen_m.index(ma)]*(n+2))
    def bar(x,z,w,h,ma=dim):
        hud([(x,z),(x+w,z),(x+w,z+h),(x,z+h)],ma)
    hud([(-.116,-.019),(-.118,.001),(-.067,.014),(-.021,.033),(.042,.033),(.114,.013),(.119,-.01),(.093,-.019)],dim)
    hud([(-.116,.001),(-.067,.014),(-.021,.033),(.042,.033),(.114,.013),(.045,.022),(-.039,.007)],white,1)
    hud([(-.059,.014),(-.021,.03),(.032,.03),(.061,.024)],oled,2)
    for x in [-.074,.074]:
        for layer,r,m in [(2,.022,oled),(3,.016,white),(4,.013,noir)]:
            hud([(x+r*math.sin(a*math.pi/12),-.013+r*math.cos(a*math.pi/12)) for a in range(24)],m,layer)
    for i in range(7):
        bar(-.149+i*.046,-.086,.019,.004,signal if i==1 else dim)
    bar(-.149,.082,.054,.004,signal)
    bar(.12,.082,.021,.005,white)
    bar(-.15,-.063,.3,.0014)
    bar(-.056,-.049,.112,.002,signal)
    surface('HUD',panel,screen_v,screen_f,screen_m,screen_ids)
    return cockpit
