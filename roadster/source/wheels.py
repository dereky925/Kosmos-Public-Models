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
        ('Tire', (.014,.016,.019), 0, .53),
        ('Liner', (.004,.005,.007), .1, .62),
        ('Black chrome', (.027,.032,.043), .74, .20),
        ('Dark alloy', (.087,.098,.115), .77, .30),
        ('Satin', (.295,.29,.292), .65, .35),
        ('Diamond cut', (.68,.72,.77), .86, .20),
        ('Rotor', (.25,.24,.22), .73, .38),
        ('Titanium', (.32,.236,.144), .71, .29)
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
    # Two circumferential channels and a sparse outboard shoulder cut, per the suspension closeup.
    half=[(w-15,284),(w-5,292),(w-3,297),(w-2,299),(w-2,303),(w,309),
          (w,320),(w-1,328),(w-3,335),(w-7,342),(w-12,348),(w-19,353),(w-30,357),
          (w-42,359),(w*.33+5,360),(w*.33+3,353),(w*.33-3,353),(w*.33-5,360)]
    t.lathe([(-x,r) for x,r in half]+half[::-1], 'Tire', 96)
    for rad,x in [(303,w-2),(324,w-.35),(327,w-.65)]:
        t.lathe([(x-.6,rad+.8),(x+.6,rad),(x-.6,rad-.8)], 'Tire')
    for sign in (1,-1):
        for i in range(48):
            prev = None
            for x,r in [(w-12,348),(w-19,353),(w-30,357),(w-42,359),(w*.33+15,359.9)]:
                a = (i+(sign<0)*.5)*tau/48+.00036*(w-x)
                row = t.row(polar(sign*x,r+.32,a+sign*d) for d in (.004,-.004))
                if prev: t.seam(prev,row,'Liner',False)
                prev = row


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


def blade(m,w,angle):
    # Face boundaries are equidistant from the adjacent radial slots.
    # Section sweep along radius, upper surface goes from +theta to -theta.
    prev=None
    for r,x,slot in [(48,w-28,19),(87,w-18,23),(180,w-9,26),(252,w-6,29),(287,w-6,32)]:
        h=pi/6-asin(slot/r)
        b=min(.36*h,4/r)
        row=m.row(polar(x+dx,r,angle+da) for dx,da in [
            (-4,h),(0,h-b),(.5,0),(0,-h+b),(-4,-h),(-24,-h),(-29,0),(-24,h)])
        if prev:
            m.seam(prev,row,['Dark alloy','Black chrome','Black chrome','Dark alloy']+['Black chrome']*4,smooth=False)
        else:
            m.face(row[::-1],'Black chrome')
        prev=row
    m.face(prev,'Black chrome')

    # Geometric bevel and radiused outer lip, mirrored on each spoke.
    prev=None
    for r,dx,slot in [(89,-15,39),(97,-13,39),(141,-8,38),(207,-4,38),(251,-3,38),
                      (272,-4,38),(282,-6,38),(284,-8,37),(284,-11,36)]:
        h=pi/6-asin(slot/r)
        row=m.row(polar(w+dx+(1-(j/10-1)**2)*min(4,(r-89)*.05),
                        r,angle+h*(1-j/10)) for j in range(21))
        ends=m.row([polar(w+dx-6,r,angle+h),polar(w+dx-6,r,angle-h)])
        if prev:
            m.seam(prev,row,'Satin'  if r < 284 else 'Diamond cut',False)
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
    m.lathe([(w-6,291),(w-4,290),(w-5,288)],'Dark alloy')
    for j in range(6):
        a=j*tau/6
        blade(m,w,a)
        # Radial bridges across air slots at the rim.
        prev=None
        for r,d,h in [(243,37,31),(252,32,32),(281,19,34),(289,15,34)]:
            row=m.row(polar(w-d+dx,r,a+pi/6+sign*h/r) for dx,sign in [(0,1),(0,-1),(-16,-1),(-16,1)])
            if prev: m.seam(prev,row,'Dark alloy',smooth=False)
            else: m.face(row[::-1],'Black chrome')
            prev=row
        m.face(row,'Black chrome')
    m.lathe([(w-80,62),(w-54,79),(w-36,79),(w-25,56),(w-23,35)],'Black chrome',60,caps=True)
    for j in range(6):
        c=polar(0,52,(j+.5)*tau/6)[1:]
        m.lathe([(w-29,10),(w-22,10)],'Liner',12,c,False,True)
        m.lathe([(w-23,7),(w-20,6)],'Dark alloy',6,c,False,True)
    m.lathe([(w-26,35),(w-19,35),(w-18,34),(w-17,31)],'Dark alloy',48,caps=True)
    m.lathe([(w-18,30),(w-16,30)],'Black chrome',48,caps=True)
    # Emblem in the axle cap.
    for profile in [[(0,-21),(3,9),(13,7),(17,11),(5,13),(0,9),(-5,13),(-17,11),(-13,7),(-3,9)],
                    [(-19,12),(-10,14),(0,15),(10,14),(19,12),(20,15),(10,17),(0,18),(-10,17),(-20,15)]]:
        m.face(m.row((w-15,y,z) for y,z in profile),'Diamond cut')


def build(root):
    palette=paints()
    for corner in ('FL','FR','RL','RR'):
        front = corner[0]=='F'
        side = -1 if corner[1]=='L' else 1
        halfwidth=132.5 if front else 147.5
        mount=link('Suspension_'+corner,root,pos=(.865*side, -1.41 if front else 1.41, .36))
        mount['axis']='Z'
        carrier=link('Steer_'+corner,mount)
        carrier['axis']='Z'
        hub=link('Spin_'+corner,carrier)
        hub['axis']='X'
        hub['radius_m']=.36
        tyre,rim,disc,pad=[Part(side) for _ in range(4)]
        tire(tyre,halfwidth)
        face(rim,halfwidth)
        brakes(disc,pad,halfwidth,front)
        for name,part in [('Tire',tyre),('Aero',rim),('Disc',disc),('Caliper',pad)]:
            part.publish(name+'_'+corner,carrier if part is pad else hub,palette)
