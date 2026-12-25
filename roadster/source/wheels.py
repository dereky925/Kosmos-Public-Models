"""Roadster running gear. Build from millimetre sections, emit metre-local meshes."""
import bpy
from math import cos, sin, tau, pi, asin


def link(name, parent, data=None, pos=(0, 0, 0)):
    ob = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(ob)
    ob.parent = parent
    ob.location = pos
    if data is None:
        ob.empty_display_type = 'PLAIN_AXES'
        ob.empty_display_size = .095
    return ob


def paints():
    result = {}
    for key, color, metallic, rough in [
        ('Tire', (.012,.013,.017), 0, .52),
        ('Relief', (.062,.064,.067), .10, .39),
        ('Letter', (.148,.148,.15), .12, .34),
        ('Slot', (.008,.009,.012), .45, .20),
        ('Edge', (.26,.27,.29), .74, .28),
        ('Liner', (.004,.005,.007), .1, .62),
        ('Black chrome', (.027,.032,.043), .74, .20),
        ('Dark alloy', (.087,.098,.115), .77, .30),
        ('Satin', (.295,.29,.292), .65, .35),
        ('Diamond cut', (.68,.72,.77), .86, .20),
        ('Rotor', (.122,.107,.085), .8, .35),
        ('Titanium', (.21,.145,.093), .72, .29)
    ]:
        mat = bpy.data.materials.new('Wheels | ' + key)
        mat.use_nodes = True
        mat.diffuse_color = (*color,1)
        mat.metallic = metallic
        mat.roughness = rough
        bs = mat.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value = mat.diffuse_color
        bs.inputs['Metallic'].default_value = metallic
        bs.inputs['Roughness'].default_value = rough
        result[key] = mat
    return result


def polar(x,r,a):
    return (x, r*cos(a), r*sin(a))


class Part:
    def __init__(self, side):
        self.side = side
        self.v, self.f, self.meta = [], [], []

    def row(self, points):
        start = len(self.v)
        self.v.extend((self.side*x*.001, y*.001, z*.001) for x,y,z in points)
        return list(range(start,len(self.v)))

    def face(self, indices, paint, smooth=False):
        self.f.append(indices if self.side > 0 else indices[::-1])
        self.meta.append((paint,smooth))

    def seam(self,a,b,paint,closed=True,smooth=True):
        for j in range(len(a) if closed else len(a)-1):
            k=(j+1)%len(a)
            self.face([a[j],a[k],b[k],b[j]], paint if isinstance(paint,str) else paint[j], smooth)

    def lathe(self, profile, paint, count=96, center=(0,0), smooth=True, caps=False):
        # x increases along wheel axle towards the viewer.
        rows = [self.row((x,center[0]+r*cos(i*tau/count),center[1]+r*sin(i*tau/count))
                         for i in range(count)) for x,r in profile]
        for i in range(len(rows) - int(caps)):
            self.seam(rows[i],rows[(i+1)%len(rows)],paint if isinstance(paint,str) else paint[i],smooth=smooth)
        if caps:
            self.face(rows[0][::-1],paint if isinstance(paint,str) else paint[0])
            self.face(rows[-1],paint if isinstance(paint,str) else paint[-1])

    def publish(self, name, parent, palette):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.v,[],self.f)
        used = {}
        for poly,(key,smooth) in zip(mesh.polygons,self.meta):
            if key not in used:
                used[key]=len(used)
                mesh.materials.append(palette[key])
            poly.material_index = used[key]
            poly.use_smooth = smooth
        mesh.update()
        return link(name, parent, mesh)


def tire(t,w):
    # Two continuous channels either side of the centre rib. Each shoulder
    # is made of separate tread blocks with a recessed bed and cut returns.
    wall=[(w-15,284),(w-5,292),(w-3,297),(w-2,299),(w-2,303),(w,309),
          (w,320),(w-1,328),(w-3,335),(w-7,342)]
    half=wall+[(w-12,344),(w-22,349),(w-40,352),(w*.33+5,353),
               (w*.33-4,353),(w*.33-6,359),(w*.33-8,360),(10,360),(8,357)]
    t.lathe([(-x,r) for x,r in half]+half[::-1], 'Tire', 144)
    for rad,x in [(299,w-2),(303,w-2),(324,w-.35),(327,w-.65),(330,w-1.5)]:
        t.lathe([(x-.6,rad+.8),(x+.6,rad),(x-.6,rad-.8)], 'Tire')
    for sign in (1,-1):
        for i in range(54):
            last=None
            for x,r,skew,d in [(w-7,342,0,.001),(w-12,348,.006,.005),
                                (w-19,353,.014,.007),(w-30,357,.022,.007),
                                (w-42,359,.031,.006),(w*.33+13,360,.063,.005),
                                (w*.33+6,359,.078,.003)]:
                a=(i+.5*(sign<0))*tau/54+skew*sign
                step=tau/54
                row=t.row(polar(sign*x,r-h,a+sign*u) for u,h in [
                    (d,6),(d,1.4),(d+.002,.25),(step*.50,0),
                    (step-d-.002,.25),(step-d,1.4),(step-d,6)])
                if last is not None:
                    t.seam(last,row,['Liner','Tire','Tire','Tire','Tire','Liner','Tire'],smooth=False)
                else: t.face(row[::-1],'Tire')
                last=row
            t.face(last,'Tire')
    # Raised micro-ribs moulded into two arcs on the tyre shoulders.
    for i in range(180):
        a=i*tau/180
        if abs(cos(a-2.81))>.96: continue
        t.face(t.row(polar(w+.29,r,a+d) for r,d in [(309,.001),(322,.013),(322,.018),(309,.006)]),'Relief')
    # Inspection dots and triangular wear-index marks between the legends.
    for j in range(6):
        a=j*tau/6+.25
        t.face(t.row(polar(w+.64,r,a+d) for r,d in [(310,-.014),(310,.014),(320,0)]),'Relief')
        t.lathe([(w,1.85),(w+.78,1.64)],'Relief',10,polar(0,314,a+.027)[1:],True,True)
    # Moulded sidewall markings, laid on a cylindrical strip in the direction of reading.
    strokes = {
        'T': [(0,1,1,1),(.5,1,.5,0)],
        'R': [(0,0,0,1),(0,1,.9,1),(.9,1,.9,.53),(.9,.53,0,.53),(.45,.53,1,0)],
        'O': [(0,.05,0,.95),(0,1,1,1),(1,.95,1,.05),(1,0,0,0)],
        'F': [(0,0,0,1),(0,1,1,1),(0,.5,.8,.5)],
        'E': [(0,0,0,1),(0,1,1,1),(0,.5,.8,.5),(0,0,1,0)],
        'P': [(0,0,0,1),(0,1,.9,1),(.9,1,.9,.53),(.9,.53,0,.53)],
        'Z': [(0,1,1,1),(1,1,0,0),(0,0,1,0)],
        ' ': []
    }
    for word,phase in [('TROFEO',2.81),('P ZERO',2.81+pi)]:
        for k,letter in enumerate(word):
            for n,(u,v,f,g) in enumerate(strokes[letter]):
                length=((f-u)**2+(g-v)**2)**.5
                points=[]
                for along,across in [(-.07,-.103),(length+.07,-.103),(length+.07,.103),(-.07,.103)]:
                    y=v+(along*(g-v)+across*(f-u))/length
                    x=u+(along*(f-u)-across*(g-v))/length+.21*y
                    a=phase-t.side*(k*17+x*12-50)/315
                    points.append(polar(w+1.02+n*.04,307+y*13,a))
                points=points[::t.side]
                ids=t.row(points)
                t.face(ids,'Letter')
                base=t.row((w-2,y,z) for x,y,z in points)
                t.seam(base,ids,'Tire',smooth=False)
        for i in range(4):
            a=phase-t.side*(.19+i*.018)
            t.face(t.row(polar(w+.51,r,a+offset) for r,offset in
                         [(308,.006),(308,-.006),(317-i*1.8,-.013),(317-i*1.8,-.001)]),'Relief')


def brakes(rotor,cal,w,front):
    # Rotor belongs to Spin. Caliper is fixed relative to the knuckle.
    x=w-89
    r=208 if front else 194
    rotor.lathe([(x-36,132),(x-36,r-2),(x-34,r),(x-2,r),(x,r-2),(x,132)],'Rotor',80,smooth=False)
    rotor.lathe([(x-54,117),(x-38,138),(x+1,138),(x+3,134),(x+4,90),(x+19,77)],
                'Dark alloy',64,caps=True)
    for i in range(24):
        a=i*tau/24
        for j in range(3):
            c=polar(0,r-13-j*15,a+.039*j)[1:]
            rotor.lathe([(x-.5,3.6),(x+.25,3.6)],'Liner',7,c,False,True)
        if i%2==0:
            rotor.lathe([(x,6),(x+5,5)],'Titanium',8,polar(0,119,a)[1:],False,True)
    prev=None
    for i in range(17):
        a=(i-8)*.064 + (0 if front else pi)
        d=max(0,abs(i-8)-6)
        row=cal.row(polar(x+dx,r+dr,a) for dx,dr in [
            (-56,-48+d*7),(-56,12-d*4),(-47,23-d*5),(21,23-d*5),
            (31-d*4,12-d*5),(31-d*4,-40+d*8),(21,-50+d*8),(9,-50+d*8),
            (9,4),(-40,4),(-40,-48+d*7)])
        if prev:
            cal.seam(row,prev,'Titanium',smooth=False)
        else:
            cal.face(row,'Titanium')
        prev=row
    cal.face(prev[::-1],'Titanium')
    # Cast ribs, piston bosses and fastening bolts visible through the aero slots.
    for a in (-.397,-.242,0,.242,.397):
        c=polar(0,r-14,a+(0 if front else pi))[1:]
        radius=11 if abs(a)>.3 else 19
        cal.lathe([(x+24,radius),(x+33,radius),(x+36,radius-4)],'Titanium',16,c,True,True)
        cal.lathe([(x+35,6),(x+38,5)],'Dark alloy',6,c,False,True)
    for a in (-.29,.29):
        c=polar(0,r+10,a+(0 if front else pi))[1:]
        cal.lathe([(x+24,6),(x+33,6)],'Diamond cut',8,c,False,True)


def blade(m,w,angle):
    # Face boundaries are equidistant from the adjacent radial slots.
    # Section sweep along radius, upper surface goes from +theta to -theta.
    prev=None
    for r,x,slot in [(51,w-21,14),(71,w-16,24),(95,w-12,26),(180,w-7,30),(252,w-6,32),(287,w-6,34)]:
        h=pi/6-asin(slot/r)
        b=min(.36*h,5/r)
        row=m.row(polar(x+dx,r,angle+da) for dx,da in [
            (-4,h),(0,h-b),(.5,0),(0,-h+b),(-4,-h),(-24,-h),(-29,0),(-24,h)])
        if prev:
            m.seam(prev,row,['Edge','Black chrome','Black chrome','Edge']+['Slot']*4,smooth=False)
        else:
            m.face(row[::-1],'Black chrome')
        prev=row
    m.face(prev,'Black chrome')

    # Geometric bevel and radiused outer lip, mirrored on each spoke.
    prev=None
    for r,dx,slot in [(101,-9,49),(110,-7,48),(141,-4,46),(199,-2,44),(247,-2,42),
                      (248,-2,42),(275,-6,39),(283,-7,38),(284,-9,37),(285,-12,37)]:
        h=pi/6-asin(slot/r)
        row=m.row(polar(w+dx+(1-(j/10-1)**2)*min(3,(r-104)*.05),
                        r,angle+h*(1-j/10)) for j in range(21))
        ends=m.row([polar(w+dx-6,r,angle+h),polar(w+dx-6,r,angle-h)])
        if prev:
            m.seam(prev,row,'Satin' if r < 284 else 'Diamond cut',False)
            for k in (0,-1):
                if k==0:
                    m.face([prev[k],row[k],ends[k],old[k]],'Dark alloy')
                else:
                    m.face([old[k],ends[k],row[k],prev[k]],'Dark alloy')
        else:
            m.face(row[::-1]+ends,'Dark alloy')
        prev=row
        old=ends
    m.face(row+ends[::-1],'Dark alloy')


def face(m,w):
    m.lathe([(-w+9,279),(-w+8,291),(-w+13,295),(w-10,295),
             (w-6,294),(w-5,291),(w-5,289),(w-8,285),(w-30,278),
             (w-42,268),(-w+25,268)],'Black chrome')
    # Recessed dark dust shield behind the brake rotor.
    m.lathe([(w-156,158),(w-156,243),(w-153,244),(w-153,158)],'Slot',64,smooth=False)
    m.lathe([(w-6,291),(w-4,290),(w-5,288)],'Dark alloy')
    for j in range(6):
        a=j*tau/6
        blade(m,w,a)
        # Radial bridges across air slots at the rim.
        prev=None
        for r,d,h in [(199,48,35),(245,35,35),(249,24,35),(281,14,36),(289,12,36)]:
            row=m.row(polar(w-d+dx,r,a+pi/6+sign*h/r) for dx,sign in [(0,1),(0,-1),(-16,-1),(-16,1)])
            if prev: m.seam(prev,row,'Dark alloy' if r > 245 else 'Slot',smooth=False)
            else: m.face(row[::-1],'Black chrome')
            prev=row
        m.face(row,'Black chrome')
    m.lathe([(w-80,62),(w-54,76),(w-29,71),(w-19,51),(w-16,45),(w-15,34)],'Black chrome',60,caps=True)
    for j in range(6):
        a=(j+.5)*tau/6
        prev=None
        for r,d,h in [(40,16,19),(54,16,22),(78,19,24),(86,22,22),(91,24,20)]:
            row=m.row(polar(w-d+dx,r,a+k*h/r) for dx,k in [(-5,1),(0,.82),(0,-.82),(-5,-1),(-16,-1),(-16,1)])
            if prev: m.seam(prev,row,['Black chrome','Black chrome','Black chrome','Slot','Slot','Slot'],smooth=False)
            else: m.face(row[::-1],'Slot')
            prev=row
        m.face(row,'Slot')
    m.lathe([(w-24,37),(w-15,37),(w-12,34),(w-12,30)],'Slot',48,caps=True)
    m.lathe([(w-13,31),(w-10,30),(w-9,27)],'Dark alloy',48,caps=True)
    m.lathe([(w-12,29),(w-9,29),(w-9,28)],'Edge',64)
    for j in range(6):
        c=polar(0,44,j*pi/3+pi/6)[1:]
        m.lathe([(w-19,6),(w-14,6),(w-13,5)],'Edge',12,c,True,True)
        m.lathe([(w-14,3.6),(w-12.9,3.6)],'Slot',6,c,False,True)
    # Flush service valve, offset into the relieved part of a spoke.
    c=polar(0,267,pi/6+.052)[1:]
    m.lathe([(w-26,6),(w-12,5),(w-8,4)],'Slot',16,c,True,True)
    m.lathe([(w-10,4.6),(w-8,4.5)],'Edge',12,c,True,True)
    m.lathe([(w-8,4.1),(w-5,3.9)],'Tire',10,c,False,True)
    # Emblem in the axle cap.
    for profile in [[(0,-21),(3,9),(13,7),(17,11),(5,13),(0,9),(-5,13),(-17,11),(-13,7),(-3,9)],
                    [(-19,12),(-10,14),(0,15),(10,14),(19,12),(20,15),(10,17),(0,18),(-10,17),(-20,15)]]:
        m.face(m.row((w-8,y,z) for y,z in profile),'Diamond cut')


def build(root):
    palette=paints()
    for corner in ('FL','FR','RL','RR'):
        front = corner[0]=='F'
        side = -1 if corner[1]=='L' else 1
        halfwidth=132.5 if front else 147.5
        radius=.342 if front else .36
        mount=link('Suspension_'+corner,root,pos=(.865*side, -1.428 if front else 1.428, radius))
        mount['axis']='Z'
        carrier=link('Steer_'+corner,mount)
        carrier['axis']='Z'
        hub=link('Spin_'+corner,carrier)
        hub['axis']='X'
        hub['radius_m']=radius
        tyre,rim,disc,pad=[Part(side) for _ in range(4)]
        tire(tyre,halfwidth)
        face(rim,halfwidth)
        brakes(disc,pad,halfwidth,front)
        for name,part in [('Tire',tyre),('Aero',rim),('Disc',disc),('Caliper',pad)]:
            obj=part.publish(name+'_'+corner,carrier if part is pad else hub,palette)
            if front:
                for v in obj.data.vertices:
                    v.co.y *= radius/.36
                    v.co.z *= radius/.36
                obj.data.update()
