"""AIM-120C display model and common cosmetic detailing for both AIM variants."""
from kit import *


def blade(name, parent, a, root, tip, face, edge, thickness, stencil=None, wing_code=None):
    """Two faceted cheeks with a narrow polished perimeter, tapered at the tip."""
    tangent = rad(a+pi/2,0,1)
    verts = []
    for (r, front, back), h in [(root,thickness/2),(tip,thickness*.29)]:
        for k,sign in [(0,1),(.16,1),(.87,1),(1,1),(1,-1),(.87,-1),(.16,-1),(0,-1)]:
            offset = sign * (.00065 if k in (0,1) else h)
            verts.append(rad(a,front+(back-front)*k,r)+offset*tangent)
    faces=[(i,(i+1)%8,8+(i+1)%8,8+i) for i in range(8)]
    faces += [list(range(8)),list(range(8,16))]
    ob=mesh(name,verts,faces,face,parent)
    ob.data.materials.append(edge)
    for idx in (0,3,4,7,9):
        ob.data.polygons[idx].material_index=1

    if wing_code:
        # White inspection dot, ghosted panel line and small part ID on the planar facet.
        d=tip[0]-root[0]
        def on_face(t,k,side,height):
            y0=root[1]+k*(root[2]-root[1])
            y1=tip[1]+k*(tip[2]-tip[1])
            return rad(a,y0*(1-t)+y1*t,root[0]+d*t)+side*tangent*(thickness*(.5-.21*t)+height)
        for side in (-1,1):
            w=(tangent*side+rad(a,0,.21*thickness/d)).normalized()
            u=Vector((0,1 if w.x>=0 else -1,0))
            cyl('Pale inspection dot',on_face(.165,.273,side,.0002),.0044,.00055,w,edge,parent,14)
            cyl('Centre mark',on_face(.165,.273,side,.0005),.0015,.00025,w,stencil,parent,10)
            strip=[on_face(t,k,side,.00022) for t,k in [(.05,.836),(.05,.843),(.83,.843),(.83,.836)]]
            prism('Edge witness line',strip,w*.00028,stencil,parent,0)
            data=bpy.data.curves.new('Fin code','FONT')
            data.body=wing_code
            data.align_x='CENTER'
            data.align_y='CENTER'
            data.size=.0115 if d<.2 else .015
            data.resolution_u=2
            text=obj('Fin code',data,on_face(.16,.575,side,.00038),parent,stencil)
            text.rotation_euler=Matrix((u,w.cross(u),w)).transposed().to_euler()

    if stencil and tip[0]<.3:
        # Place the ink on the sloping facets so the markings follow their parent.
        d=(tip[0]-root[0])
        t=1-.015/d
        y=((root[1]+root[2])*(1-t)+(tip[1]+tip[2])*t)/2
        for s in (-1,1):
            w=(tangent*s+rad(a,0,.21*thickness/d)).normalized()
            u=Vector((0,1 if w.x>=0 else -1,0))
            pos=rad(a,y,tip[0]-.015)+s*tangent*(thickness*(.5-.21*t)+.00033)
            data=bpy.data.curves.new('Tip stencil','FONT')
            data.body='NO LIFT'
            data.align_x='CENTER'
            data.align_y='CENTER'
            data.size=.013
            data.resolution_u=2
            text=obj('Tip stencil',data,pos,parent,stencil)
            text.rotation_euler=Matrix((u,w.cross(u),w)).transposed().to_euler()


def placard(parent,r,a,y,code,back,ink):
    # A clipped-corner ID plate rolled to follow the body. Separate trim catches light.
    for margin,m in [(0,ink),(.0014,back)]:
        verts=[]
        for j in range(13):
            h=(j-6)*(.017-margin)/6
            w=.047-margin-max(0,abs(h)-.012+margin)
            for sign in (-1,1):
                verts.append(rad(a+h/r,y+sign*w,r+(.00055 if margin==0 else .00087)))
        faces=[(2*j,2*j+2,2*j+3,2*j+1) for j in range(12)]
        plate=mesh('Enamel placard',verts,faces,m,parent)
        for f in plate.data.polygons:
            f.use_smooth=True
    label('Inventory',code,y,r+.0012,a-copysign(.06,a),.010,ink,parent)
    for j in range(23):
        w=.0022 if j in (0,2,3,7,10,11,14,19,22) else .001
        b=a+copysign(.006/r,a)
        box('Code bar',rad(b,y+(j-11)*.00272,r+.00106),(.007,w,.00022),ink,parent,rot=(0,b,0))
    for sign in (-1,1):
        cyl('ID plate stud',rad(a,y+.040*sign,r+.001),.0018,.00047,rad(a,0,1),ink,parent,10)


def panel(parent,r,a,y,paint,steel,dark):
    # The cast lozenge-shaped panel and paired fasteners echo the close-up footage.
    for lift,m in [(0,dark),(.0012,paint)]:
        delta=lift*1.4
        pts=[rad(a,y+dy*(1-28*delta),r-.00055+lift)+rad(a+pi/2,0,dz*(1-45*delta))
             for dy,dz in [(-.05,-.009),(-.033,-.018),(.03,-.018),(.05,-.008),
                           (.05,.008),(.03,.018),(-.033,.018),(-.05,.009)]]
        prism('Cast panel',pts,rad(a,0,.0047),m,parent,.00047)
    for offset in (-.032,.032):
        cyl('Panel recess',rad(a,y+offset,r+.003),.0059,.0008,rad(a,0,1),dark,parent,16)
        cyl('Panel stud',rad(a,y+offset,r+.0034),.0042,.00065,rad(a,0,1),steel,parent,12)
        box('Screw slot',rad(a,y+offset,r+.0038),(.0014,.005,.00035),dark,parent,rot=(0,a,0))
    box('Panel inset',rad(a,y,r+.003),(.009,.029,.00055),dark,parent,rot=(0,a,0))


def rivets(parent, r, y, n, color, slot):
    for i in range(n):
        a=(i+.5)*tau/n
        cyl('Flush screw',rad(a,y,r),.0039,.0015,rad(a,0,1),color,parent,12)
        # Cut the screw-head silhouette with a dark slot at varied angles.
        t=.69*i
        u=rad(a+pi/2,0,cos(t))+Vector((0,sin(t),0))
        v=rad(a,0,1).cross(u)
        pts=[rad(a,y,r+.00084)+u*dx+v*dy for dx,dy in
             [(-.0026,-.00063),(.0026,-.00063),(.0026,.00063),(-.0026,.00063)]]
        prism('Slot',pts,rad(a,0,.00024),slot,parent,0)


def lug(root,r,y,steel,grey):
    box('Foot',(0,y,r+.002),(.044,.074,.010),grey,root,.002)
    box('Neck',(0,y,r+.010),(.019,.035,.013),steel,root,.0015)
    box('Shoe',(0,y,r+.020),(.042,.050,.009),steel,root,.0018)


def marks(root,y,r,a,ink):
    """An invented block of painted microtype and a short datum rule."""
    for n,w in enumerate((.077,.051,.084,.073,.034)):
        b=a+copysign(.11-.054*n,a)
        box('Printed rule',rad(b,y+copysign(.044-w*.5,a),r+.0003),
            (.0023,w,.00046),ink,root,rot=(0,b,0))


def build():
    root=empty('AIM120C')
    ivory=mat('Porcelain','F5F1E6',.02,.28)
    skin=mat('Cloud grey','B5BCC2',.16,.42)
    skin_b=mat('Ash paint','A4ADB4',.17,.5)
    skin_c=mat('Eggshell paint','C5C9CB',.14,.48)
    steel=mat('Satin steel','858684',.76,.35)
    face=mat('Titanium','797A77',.57,.36)
    edge=mat('Buffed edge','B7B4AB',.72,.29)
    dark=mat('Dark anodizing','41484D',.61,.35)
    ink=mat('Slate stencil','2A3034',.04,.57)
    blue=mat('Exercise blue','236CA2',.08,.4)
    soot=mat('Charcoal','1F1E1D',.08,.83)
    r=.089
    lathe('Tip pin',[(-1.83,.001),(-1.828,.004),(-1.822,.0055),(-1.817,.006)],steel,root,32)
    lathe('Ceramic nose',[(-1.82+.478*t,.006+r*.93*(2*t-t*t)) for t in [i/24 for i in range(25)]],ivory,root)
    for y,z,m in [(-1.342,-.89,skin_b),(-.89,-.287,skin),(-.287,.425,skin_b),(.425,1.446,skin),(1.446,1.78,skin_c)]:
        band('Casing',.5*(y+z),z-y,r,m,root)
        band('Gasket',y,.003,r+.0003,dark,root)
        band('Lip',y+.009,.012,r+.00025,m,root)
        rivets(root,r,y+.017,18,edge,dark)
    for y in (-.122,.486,1.255):
        band('Paint stripe',y,.049,r+.00032,blue,root)
    lathe('Tail rim',[(1.774,r+.0003),(1.794,.087),(1.806,.083),(1.811,.079),
                      (1.811,.073),(1.803,.068),(1.796,.067)],steel,root)
    band('Rear shadow',1.798,.009,.0672,soot,root)
    band('Tail seam',1.760,.005,r+.0003,dark,root)
    for a in (pi/2,-pi/2):
        # Adapt the stencil cluster and quartered disk from the training footage.
        label('Stencil','CATM-120C',.882,r+.00065,a-copysign(.105,a),.031,ink,root)
        label('Serial','SERNO  K037',.882,r+.00065,a+copysign(.135,a),.021,ink,root)
        for k,txt in enumerate(('KOSMOS  037  /  INERT','CAPTIVE TRAINING')):
            label('Data',txt,.882,r+.00045,a+copysign(.305+.105*k,a),.010,ink,root)
        for y in (.092,1.375):
            label('Lift stencil','LIFT HERE',y,r+.00045,a,.016,ink,root)
        label('Datum','C/G',.317,r+.00046,a-copysign(.255,a),.019,ink,root)
        for k in (0,2):
            points=[rad(a,.317,r+.0005)]+[rad(a+.16*cos(t*pi/2),.317+.014*sin(t*pi/2),r+.0005)
                     for t in (k+j/8 for j in range(9))]
            mesh('Quartered roundel',points,[(0,i,i+1) for i in range(1,9)],ink,root)
        ring=[]
        for j in range(40):
            t=tau*j/40
            for width in (.0141,.0152):
                ring.append(rad(a+width*cos(t)/r,.317+width*sin(t),r+.00067))
        faces=[(i,(i+1)%80,(i+3)%80,(i+2)%80) for i in range(0,80,2)]
        mesh('Painted datum ring',ring,faces,ink,root)
        placard(root,r,a,-1.041,'K-120  037',skin_c,ink)
        panel(root,r,a-copysign(.43,a),.61,skin_b,steel,dark)
        for sign in (-1,1):
            b=a+sign*.129
            cyl('Inspection ring',rad(b,.61,r+.0003),.005,.001,rad(b,0,1),steel,root,16)
            cyl('Inner recess',rad(b,.61,r+.00084),.0027,.0004,rad(b,0,1),dark,root,12)
    # The rail on the exposed underside is rolled toward the camera in wingtip views.
    fin('Belly fairing',[(-.347,r-.009),(-.304,r+.016),(-.254,r+.018),
                         (1.528,r+.018),(1.579,r+.013),(1.604,r-.009)],
        pi,.067,skin_c,root,.003)
    for sign in (-1,1):
        for k in range(11):
            cyl('Fairing screw',(sign*.023,-.252+k*.172,-r-.018),.0033,.0012,(0,0,-1),steel,root,10)
    for y in (-.20,.32,.68):
        lug(root,r,y,steel,skin_b)
    for i in range(4):
        a=(i+.5)*pi/2
        direction=rad(a,0,1)
        foot=[(.087,r-.004),(.120,r+.009),(.265,r+.009),(.286,r-.004)]
        fin('Wing saddle',foot,a,.048,skin_c,root,.002)
        for p in (.144,.227):
            for side in (-1,1):
                cyl('Saddle screw',rad(a,p,r+.009)+rad(a+pi/2,0,.016*side),.004,.0012,direction,dark,root,10)
        blade('Fixed clipped wing',root,a,(r+.001,-.042,.329),(.225,.184,.392),face,edge,.013,ink,'W-0'+str(i+1))
        y=1.626
        node=hinge('Tail_'+str(i+1),rad(a,y,r+.006),direction,root,travel=14)
        cyl('Tail socket',rad(a,y,r-.001),.030,.012,direction,dark,root,24)
        cyl('Pivot cap',rad(a,y,r+.007),.023,.006,direction,steel,node,24)
        blade('Clipped tail',node,a,(r+.009,1.475,1.739),(.225,1.622,1.83),face,edge,.011,ink,'T-0'+str(i+1))
    return root
