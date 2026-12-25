"""Visual AGM-84 study. Artist-built surfaces in the S-3 reference colorway."""
from kit import *


def build():
    root = empty('AGM84')
    paint = mat('Harpoon | Gull grey', 'B7BEC3', .08, .52)
    foil = mat('Harpoon | Fin enamel', 'C8CDCF', .1, .41)
    panel = mat('Harpoon | Touchup', 'A0A9AF', .17, .48)
    red = mat('Harpoon | Signal vermilion', 'ED4624', .02, .34)
    yellow = mat('Harpoon | Yellow', 'FFD12C', .04)
    brown = mat('Harpoon | Umber', '60362A', .08)
    edge = mat('Harpoon | Brushed alloy', 'A3AAB2', .76, .31)
    recess = mat('Harpoon | Recess', '414952', .42, .51)
    ink = mat('Harpoon | Ink', '222933', 0, .6)
    dark = mat('Harpoon | Shadow', '10161D', .06, .8)
    rim = mat('Harpoon | Satin collar', 'D0CED0', .59, .36)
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

    # A softly rounded point and broad shoulder. Smooth across the profile loops.
    profile = [(-1.92,0),(-1.918,.009),(-1.913,.017),(-1.900,.031),
               (-1.876,.056),(-1.843,.085),(-1.807,.109),(-1.770,.128),
               (-1.724,.146),(-1.674,.159),(-1.623,.167),(-1.578,.170),
               (-1.557,.171)]
    nose = lathe('Signal nose', profile, red, root)
    for e in nose.data.edges: e.use_edge_sharp = False
    lathe("Tip glint", [(-1.921,0),(-1.920,.006),(-1.917,.012)], rim, root, n=24)
    lathe('Fairing', [(-1.557,.17),(-1.547,.171), (1.454,.171),
                     (1.553,.167),(1.766,.153),(1.867,.142),(1.890,.139)], paint, root)
    for y,w,r,m in [(-1.553,.008,.1715,edge),(-1.018,.005,.1714,recess),
                    (-.351,.003,.1716,recess),(-.196,.004,.1716,edge),
                    (-.119,.005,.1715,recess),(.707,.004,.1715,recess),
                    (1.303,.005,.1715,recess),(1.449,.005,.1715,recess)]:
        band('Panel line', y, w, r, m, root)
    band('Forward stripe', -1.063, .054, .17145, yellow, root)
    band('Aft stripe', 1.345, .049, .17145, brown, root)
    band('Join strap', -.154, .035, .1725, panel, root)
    band('Forward bevel', -.173, .004, .173, edge, root)
    band('Aft bevel', -.135, .004, .173, edge, root)

    # Dots are collected into one mesh to keep the runtime node count low.
    def studs(name, places, material):
        verts, faces = [], []
        for a,y,r,size in places:
            normal, transverse = rad(a,0,1), rad(a+pi/2,0,1)
            idx = len(verts)
            for h in (-.002,.00055):
                for i in range(8):
                    t = tau*i/8
                    verts.append(rad(a,y+size*cos(t),r+h) + transverse*(size*sin(t)))
            faces.extend([[idx+q+u for q in range(8)] for u in [0,8]])
            for q in range(8):
                b=(q+1)%8
                faces.append([idx+q,idx+b,idx+b+8,idx+q+8])
        mesh(name, verts, faces, material, root)
    studs('Case fasteners',[(tau*(i+.5)/n,y,r,s) for y,r,s,n in
            [(-1.004,.171,.0055,28),(-.153,.1725,.006,20),
             (-.095,.171,.004,24),(.726,.171,.0042,24),
             (1.427,.171,.0038,24)] for i in range(n)],recess)
    studs('Fastener heads',[(tau*(i+.5)/n,y,r,.0032) for y,r,n in
            [(-1.004,.17155,28),(-.153,.17305,20)] for i in range(n)],rim)

    # Fine seams flanking the nose collar.
    band('Nose seal',-1.546,.003,.1717,recess,root)
    band('Edge highlight',-1.540,.004,.1716,rim,root)
    studs('Nose screws',[(tau*(i+.5)/18,-1.524,.171,.0033) for i in range(18)],edge)
    for side in [-1,1]:
        a=side*pi/2
        for txt,y,delta,size in [('AGM-84D-1',-1.309,.00,.061),('30003',-1.309,-.235,.024),
                             ('1657  AS0100-52',-1.309,.228,.022),
                             ('HARPOON',-.627,-.434,.023),('U.S. NAVY',-.627,-.58,.018)]:
            mark = label('Case lettering',txt,y,.1717,a+side*delta,size,ink,root)
            if txt.startswith('AGM'):
                mark.data.offset=.00095
                mark.scale.x=.89
        panel_a = a-side*.76
        for y in [-1.34,-.792,.872]:
            box('Inspection cover',rad(panel_a,y,.170),(.069,.103,.006),panel,root,.0025,(0,panel_a,0))
            normal=rad(panel_a,0,1)
            tangent=rad(panel_a+pi/2,0,1)
            for dx in (-.025,.025):
                for dy in (-.04,.04):
                    socket(rad(panel_a,y+dy,.173)+tangent*dx,normal,.0046,root)
            box('Inset seal',rad(panel_a,y,.173),(.032,.067,.0016),recess,root,.00065,(0,panel_a,0))
            box('Inset panel',rad(panel_a,y,.17355),(.029,.064,.0014),paint,root,.0006,(0,panel_a,0))
            box('Cover tab',rad(panel_a,y+.02,.1743),(.016,.006,.0013),edge,root,.0005,(0,panel_a,0))
        # Low circular inspection cover with a machined lip.
        c=a+side*.31
        normal=rad(c,0,1)
        tangent=rad(c+pi/2,0,1)
        for title,r,h,d,m in [('Cover seal',.039,.169,.006,recess),('Cover rim',.036,.1715,.0028,rim),
                              ('Cover face',.032,.172,.0027,panel),('Cover center',.013,.1732,.0016,edge)]:
            cyl(title,rad(c,1.04,h),r,d,normal,m,root,32)
        for k in range(6):
            t=k*tau/6
            socket(rad(c,1.04+.025*sin(t),.17335)+tangent*(.025*cos(t)),normal,.0035,root)
        socket(rad(c,1.04,.174),normal,.008,root)
        for y in [-1.138,-1.495]:
            socket(rad(a-side*.297,y,.172),rad(a-side*.297,0,1),.0066,root)
            cyl('Circular inset',rad(a-side*.297,y,.170),.009,.004,rad(a-side*.297,0,1),recess,root,12)
        # Small registration plates and painted dashes.
        box('Data plate',rad(a,1.228,.1709),(.05,.081,.002),ink,root,.0007,(0,a,0))
        for k in range(3):
            box('Data rules',rad(a+side*(k-1)*.055,1.225,.1722),
                (.003,.06-.01*(k==2),.001),foil,root,0,(0,a,0))
        for k in range(4):
            box('Fine print',rad(a+side*(-.305+k*.05),-.627,.1716),
                (.0032,.139-.014*(k%3),.0008),recess,root,0,(0,a,0))
        box('Warning field',rad(a,.035,.1715),(.045,.077,.002),panel,root,.0008,(0,a,0))
        label('Field number','84',.035,.173,a,.034,ink,root)
    for y in [-.526,.196]:
        box('Dorsal pad',(0,y,.170),(.071,.144,.015),panel,root,.005)
        for x in [-.023,.023]:
            for d in [-.057,.057]:
                socket((x,y+d,.1775),(0,0,1),.0046,root)
        box('Lug bridge',(0,y,.202),(.019,.068,.014),edge,root,.005)
        for o in [-.03,.03]:
            box('Lug foot',(0,y+o,.187),(.019,.014,.035),edge,root,.004)
    # Rounded rectangular scoop, contrasting front mouth, and waning underside fairing.
    def scoop(name, sections, material, bevel=0):
        verts, faces = [], []
        for y,w,top,bottom in sections:
            for i in range(24):
                t = tau*i/24
                x,d = cos(t),sin(t)
                def curve(k): return copysign(abs(k)**.52,k)
                verts.append((w*curve(x),y,-(top+bottom)/2-(bottom-top)*curve(d)/2))
        for j in range(len(sections)-1):
            for k in range(24):
                a = j*24+k
                b = j*24+(k+1)%24
                faces.append((a,b,b+24,a+24))
        faces += [list(range(24)),list(range(len(verts)-24,len(verts)))]
        return mesh(name,verts,faces,material,root,bevel)
    scoop('Ventral scoop',[(-.077,.096,.13,.233),(-.065,.101,.13,.236),(.067,.102,.122,.236),
        (.528,.087,.125,.221),(.771,.066,.129,.199),(.835,.055,.136,.179),(.878,.039,.139,.165)],paint,.002)
    scoop('Inlet lip',[(-.083,.095,.133,.232),(-.076,.096,.133,.233)],edge,.0015)
    scoop('Inlet shadow',[(-.084,.085,.156,.223),(-.082,.085,.156,.223)],dark)
    box('Inlet center web',(0,-.085,-.197),(.006,.005,.055),panel,root,.001)
    for sign in (-1,1):
        # A tapered strip of trim follows the visible sides of the belly fairing.
        side=Vector((sign,0,0))
        pts=[Vector((sign*x,y,z)) for x,y,z in
                [(.101,.004,-.185),(.101,.004,-.176),(.087,.473,-.176),(.087,.473,-.185)]]
        prism('Scoop edging',pts,side*.004,panel,root,.0008)
        for y in (.032,.121,.303,.449):
            socket((sign*(.1031-.03*(y-.004)),y,-.1805),side,.0034,root)
    # Faceted wing skins with distinct highlights at both edge bevels.
    def blade(title, angle, spans, parent):
        verts, faces = [], []
        cross = [(0,-.13),(.135,-1),(.82,-1),(1,-.13),(1,.13),(.82,1),(.135,1),(0,.13)]
        for r,start,end,th in spans:
            for f,k in cross:
                verts.append(rad(angle,start+f*(end-start),r)+rad(angle+pi/2,0,k*th))
        for j in range(len(spans)-1):
            for k in range(8):
                a,b=j*8+k,j*8+(k+1)%8
                faces.append((a,b,b+8,a+8))
        faces.extend([list(range(8)),list(range(len(verts)-8,len(verts)))])
        o=mesh(title,verts,faces,foil,parent)
        o.data.materials.append(paint)
        for p in o.data.polygons:
            if p.index%8 in (0,2,4,6) or p.index>=len(faces)-2: p.material_index=1
    for i in range(4):
        a = pi/4 + i*pi/2
        axis = rad(a,0,1)
        fin('Wing foundation',[(-.119,.158),(-.065,.192),(.62,.192),(.677,.157)],a,.063,panel,root,.005)
        blade('Fixed wing '+str(i+1),a,[(.181,-.068,.646,.013),
              (.204,-.052,.633,.012),(.449,.110,.444,.0075),(.457,.12,.434,.006)],root)
        studs('Wing shoes',[(a+d,y,.19,.004) for d in [-.122,.122]
                             for y in [.003,.098,.477,.569]],recess)
        for sign in (-1,1):
            normal=rad(a+pi/2,0,sign)
            # Follow the wing skin taper. Keep the screws on the flat center facet.
            def skinpoint(y,r,h):
                return rad(a,y,r)+normal*(.012-(r-.204)*.0045/.245+h)
            for title,d,h,m in [('Wing seal',0,.00018,edge),('Wing plate',.002,.00062,paint)]:
                points=[skinpoint(y,r,h) for y,r in [(.084+d,.222+d),(.111+d,.251-d),
                                        (.461-d,.251-d),(.477-d,.222+d)]]
                prism(title,points,normal*.00066,m,root,0)
            for y in (.129,.207,.356,.442):
                socket(skinpoint(y,.236,.00095),normal,.0044,root)
        hub = rad(a,1.629,.174)
        cyl('Pivot ring',rad(a,1.629,.163),.044,.019,axis,recess,root,24)
        cyl('Pivot collar',hub,.035,.009,axis,rim,root,24)
        tail = hinge('Tail_'+str(i+1),hub,axis,root,travel=14)
        cyl('Pivot cap',rad(a,1.629,.180),.029,.009,axis,edge,tail,24)
        blade('Tail vane '+str(i+1),a,[(.179,1.458,1.794,.011),(.187,1.462,1.796,.0105),
              (.357,1.554,1.747,.006),(.365,1.563,1.74,.005)],tail)
        for sign in (-1,1):
            normal=rad(a+pi/2,0,sign)
            for y in [1.568,1.631,1.701]:
                h=.0105-(.219-.187)*.0045/.170
                socket(rad(a,y,.219)+normal*h,normal,.0042,tail)
    # Recessed, dark end face with stepped metal bezel.
    lathe('Tail bezel',[(1.889,.139),(1.905,.139),(1.920,.132),(1.92,.097),
          (1.911,.091),(1.897,.088)],edge,root)
    band('Tail shadow',1.898,.003,.0885,dark,root)
    band('Collar stripe',1.896,.005,.1396,recess,root)
    return root
