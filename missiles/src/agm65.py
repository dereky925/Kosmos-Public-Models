"""Maverick visual study from carrier deck and museum photography."""
from kit import *


def build():
    root = empty('AGM65')
    case=mat('Maverick | Deck gray','ABB7C2',.1,.44)
    skin=mat('Maverick | Enamel','B9C4CE',.05,.44)
    panel=mat('Maverick | Patch','97A5B0',.13,.52)
    satin=mat('Maverick | Bead blast','D2D5D4',.58,.31)
    edge=mat('Maverick | Alloy','808992',.68,.30)
    red=mat('Maverick | Red trim','DC3824',.08,.33)
    yellow=mat('Maverick | Yellow trim','FFCB23',.02,.46)
    umber=mat('Maverick | Umber trim','74452C',.06,.45)
    ink=mat('Maverick | Stencil','222932',0,.65)
    seal=mat('Maverick | Seal','303742',.08,.59)
    black=mat('Maverick | Shadow','12161A',.04,.82)
    glass=mat('Maverick | Smoked optic','18212E',.35,.104)
    gold=mat('Maverick | Amber reflection','AC814C',.8,.14)
    lens=mat('Maverick | Coating','4B504F',.64,.12)
    # Two beveled rings step down into each small dark socket. The coordinates
    # are absolute at rest so details parented to moving plates stay on them.
    def socket(center, axis, r, parent):
        n=10
        w=Vector(axis).normalized()
        u=w.orthogonal().normalized()
        v=w.cross(u)
        rings=[(1,-.33),(1,.12),(.81,.26),(.51,.26),(.41,.07)]
        pts=[Vector(center)+r*(k*(cos(tau*i/n)*u+sin(tau*i/n)*v)+h*w)
             for k,h in rings for i in range(n)]
        f=[]
        for j in range(len(rings)-1):
            for i in range(n):
                x=j*n+i
                y=j*n+(i+1)%n
                f.append((x,y,y+n,x+n))
        f.extend([list(range(n)),list(range(4*n,5*n))])
        cap=mesh('Recessed fastener',pts,f,edge,parent)
        cap.data.materials.append(ink)
        for p in cap.data.polygons:
            if p.index>=3*n: p.material_index=1

    # A glossy face with concentric materials. No optical mechanism behind it.
    profile=[(-1.238,0),(-1.237,.009),(-1.234,.018),(-1.229,.026),
             (-1.222,.034),(-1.213,.042),(-1.207,.046),(-1.201,.050),
             (-1.196,.052),(-1.192,.053)]
    o=lathe('Coated front glass',profile,glass,root)
    o.data.materials.append(gold)
    o.data.materials.append(lens)
    for p in o.data.polygons:
        if p.index//64==5:p.material_index=1
        elif p.index//64 in (4,6,7):p.material_index=2
    for e in o.data.edges:e.use_edge_sharp=False
    lathe('Glass gasket',[(-1.195,.052),(-1.195,.060),(-1.191,.064),(-1.176,.066)],seal,root)
    lathe('Silver frame',[(-1.193,.063),(-1.192,.069),(-1.185,.076),(-1.173,.08)],satin,root)
    lathe('Red bezel',[(-1.185,.0765),(-1.181,.080),(-1.172,.085)],red,root)
    # Recessed trim, a thin warm edge on the glass and bolt heads around the bezel.
    lathe('Front retaining lip',[(-1.1956,.056),(-1.1956,.061),(-1.1931,.062)],edge,root)
    lathe('Reflected rim',[(-1.1967,.0518),(-1.1961,.0531),(-1.1954,.0535)],gold,root)
    for i in range(8):
        a=tau*(i+.5)/8
        socket(rad(a,-1.1924,.067),Vector((0,-1,0)),.0021,root)
    cap=lathe('Rounded shroud',[(-1.173,.084),(-1.156,.092),(-1.129,.102),
              (-1.093,.113),(-1.046,.123),(-.997,.130),(-.941,.136),(-.885,.14),
              (-.836,.141),(-.822,.1415)],skin,root)
    for e in cap.data.edges:e.use_edge_sharp=False
    lathe('Casing',[(-.822,.141),(-.814,.142),(.995,.142),(1.079,.139),
                    (1.172,.131),(1.217,.12)],case,root)
    for name,y,w,r,m in [
        ('Shroud join',-.822,.003,.1418,edge),
        ('Collar',-.445,.023,.1429,panel),('Yellow stripe',-.400,.064,.1426,yellow),
        ('Panel seam',-.292,.003,.1424,edge),('Center seam',.216,.003,.1426,edge),
        ('Panel seam',.743,.003,.1425,edge),('Tail join',.931,.005,.1428,edge),
        ('Brown stripe',.966,.064,.1427,umber),('Tail seam',1.002,.004,.1424,seal)]:
        band(name,y,w,r,m,root)
    # A single batch of low-poly fastener dots.
    def spots(name,sites,material):
        verts,faces=[],[]
        for a,y,r,s in sites:
            b=len(verts)
            for h in (-.0015,.00065):
                for k in range(8):
                    t=tau*k/8
                    verts.append(rad(a,y+s*sin(t),r+h)+rad(a+pi/2,0,s*cos(t)))
            for k in range(8):
                q=(k+1)%8
                faces.append((b+k,b+q,b+8+q,b+8+k))
            for j in (0,8): faces.append([b+j+k for k in range(8)])
        mesh(name,verts,faces,material,root)
    spots('Case hardware',[(tau*(i+.5)/n,y,r,s)
         for y,r,s,n in [(-1.154,.093,.0028,16),(-.444,.143,.0034,22),
                         (-.326,.142,.0027,26),(.225,.142,.003,24),(.748,.142,.0025,26),
                         (.915,.142,.003,24),(1.034,.141,.003,20)] for i in range(n)],seal)
    spots('Metal inserts',[(tau*(i+.5)/22,-.444,.1437,.0022) for i in range(22)],satin)
    for side in (-1,1):
        a=side*pi/2
        logo=label('Block letters','L A S E R',-.671,.1427,a-side*.295,.064,ink,root)
        logo.data.offset=.001
        logo.scale.x=.736
        for y in [-.737,-.615]:
            cyl('Flush button',rad(a,y,.1408),.0067,.004,rad(a,0,1),panel,root,12)
        for y in [.272,.302]:
            cyl('Small marker',rad(a-side*.1,y,.1414),.008,.003,rad(a-side*.1,0,1),satin,root,16)
            cyl('Center dot',rad(a-side*.1,y,.143),.0037,.001,rad(a-side*.1,0,1),ink,root,12)
        # Corner cover follows the slope of the nose.
        ang=a+side*.80
        patch=box('Service panel',(0,0,0),(.049,.083,.006),panel,root,.002)
        patch.location=rad(ang,-1.03,.123)
        patch.rotation_euler=(Matrix.Rotation(ang,3,'Y')@Matrix.Rotation(.16,3,'X')).to_euler()
        orientation=patch.rotation_euler.to_matrix()
        normal=orientation@Vector((0,0,1))
        for dx in [-.017,.017]:
            for dy in [-.033,.033]:
                socket(patch.location+orientation@Vector((dx,dy,.003)),normal,.0036,root)
        tab=box('Recessed tab',(0,0,0),(.013,.035,.002),seal,root,.00085)
        tab.location=patch.location+orientation@Vector((0,0,.003))
        tab.rotation_euler=patch.rotation_euler
        tab=box('Tab face',(0,0,0),(.009,.025,.002),edge,root,.0008)
        tab.location=patch.location+orientation@Vector((0,.003,.0034))
        tab.rotation_euler=patch.rotation_euler
        c=a+side*.35
        normal=rad(c,0,1)
        tangent=rad(c+pi/2,0,1)
        box('Cover gasket',rad(c,.54,.1409),(.046,.094,.004),seal,root,.0017,(0,c,0))
        box('Access panel',rad(c,.54,.1424),(.043,.091,.0025),panel,root,.001,(0,c,0))
        for x in [-.015,.015]:
            for y in [.503,.577]:
                socket(rad(c,y,.14365)+tangent*x,normal,.0031,root)
        for y in [.531,.549]:
            box('Cover latch',rad(c,y,.1438),(.017,.005,.0013),edge,root,.0005,(0,c,0))
        for i in range(8):
            box('Radial lettering',rad(a+side*(i-4)*.057,-1.125,.104),
                (.0029,.013 if i%3 else .008,.0015),ink,root,0,(0,a+side*(i-4)*.057,0))
        label('Aft mark','AGM-65',.821,.1427,a,.019,ink,root)
        for k in range(3):
            box('Aft lines',rad(a+side*(.1+k*.041),.821,.1426),
                (.002,.057-.01*(k==2),.00075),seal,root,0,(0,a+side*(.1+k*.041),0))
    for y in [-.307,.352]:
        box('Dorsal pad',(0,y,.141),(.057,.118,.009),panel,root,.003)
        for x in [-.019,.019]:
            for d in [-.047,.047]:
                socket((x,y+d,.1455),(0,0,1),.004,root)
        box('Carry bridge',(0,y,.169),(.015,.054,.012),edge,root,.004)
        for o in [-.021,.021]:
            box('Carry foot',(0,y+o,.155),(.015,.012,.025),edge,root,.003)
    # Long, shallow delta fins with beveled leading edges.
    for i in range(4):
        a=pi/4+i*pi/2
        axis=rad(a,0,1)
        outline=[(-.563,.140),(.606,.355),(.946,.355),(.907,.14)]
        fin('Wing '+str(i+1),outline,a,.012,skin,root,.0022)
        fin('Root fairing',[(-.548,.138),(-.464,.151),(.901,.151),(.908,.137)],
            a,.026,panel,root,.002)
        fin('Leading edge',[(-.53,.146),(.606,.355),(.626,.355),(-.446,.146)],
            a,.0126,case,root,.001)
        fin('Tip strip',[(.590,.352),(.606,.356),(.946,.356),(.944,.352)],
            a,.013,panel,root,.0009)
        for sign in [-1,1]:
            normal=rad(a+pi/2,0,sign)
            # Faceted late-chord panel with a slim visible shadow line.
            for title,dy,h,material in [('Wing access gasket',0,.0062,edge),
                                        ('Wing access face',.002,.00666,case)]:
                pts=[rad(a,y,r)+normal*h for y,r in
                     [(.688+dy,.173+dy),(.703+dy,.196-dy),(.856-dy,.196-dy),(.851-dy,.173+dy)]]
                prism(title,pts,normal*.0007,material,root,0)
            for y in [.716,.772,.833]:
                socket(rad(a,y,.1845)+normal*.007,normal,.0037,root)
            for y in [.872,.892]:
                cyl('Wing rivet',rad(a,y,.325)+rad(a+pi/2,0,.006*sign),
                    .0034,.0012,rad(a+pi/2,0,sign),edge,root,8)
        hub=rad(a,1.101,.149)
        cyl('Tail ring',rad(a,1.101,.14),.030,.013,axis,seal,root,24)
        cyl('Tail collar',hub,.021,.009,axis,satin,root,24)
        control=hinge('Tail_'+str(i+1),hub,axis,root,travel=15)
        cyl('Pivot cap',rad(a,1.101,.154),.018,.009,axis,edge,control,20)
        fin('Tail plate '+str(i+1),[(1.017,.151),(1.053,.355),(1.203,.355),(1.155,.151)],
            a,.0135,skin,control,.002)
        fin('Tail ridge',[(1.041,.151),(1.06,.245),(1.090,.265),(1.121,.246),(1.135,.151)],
            a,.019,panel,control,.0025)
        for sign in [-1,1]:
            normal=rad(a+pi/2,0,sign)
            socket(rad(a,1.092,.238)+normal*.0101,normal,.0059,control)
            for y in [1.073,1.145]:
                socket(rad(a,y,.315)+normal*.00675,normal,.0029,control)
            cyl('Tail pivot detail',rad(a,1.092,.238)+rad(a+pi/2,0,.0095*sign),
                .008,.0012,rad(a+pi/2,0,sign),edge,control,12)
    lathe('Tail rim',[(1.211,.121),(1.221,.121),(1.231,.114),(1.231,.088),
          (1.222,.081),(1.218,.079)],edge,root)
    band('Shadow',1.219,.0025,.08,black,root)
    return root
