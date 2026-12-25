"""AIM-120C display model and common cosmetic detailing for both AIM variants."""
from kit import *


def blade(name, parent, a, root, tip, face, edge, thickness, stencil=None):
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

    if stencil:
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


def rivets(parent, r, y, n, color):
    for i in range(n):
        a=(i+.5)*tau/n
        cyl('Flush screw',rad(a,y,r),.0039,.0015,rad(a,0,1),color,parent,10)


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
        rivets(root,r,y+.017,18,steel)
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
        marks(root,-1.182,r,a,ink)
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
        blade('Fixed clipped wing',root,a,(r+.001,-.042,.329),(.225,.184,.392),face,edge,.013,ink)
        y=1.626
        node=hinge('Tail_'+str(i+1),rad(a,y,r+.006),direction,root,travel=14)
        cyl('Tail socket',rad(a,y,r-.001),.030,.012,direction,dark,root,24)
        cyl('Pivot cap',rad(a,y,r+.007),.023,.006,direction,steel,node,24)
        blade('Clipped tail',node,a,(r+.009,1.475,1.739),(.225,1.622,1.83),face,edge,.011,ink)
    return root
