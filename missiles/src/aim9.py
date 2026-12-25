"""Sidewinder training livery, flying display configuration. Visual asset only."""
from kit import *


def build():
    root = empty("AIM9M")
    skin = mat("M9 | Pearl grey", "BDC8D1", 0.19, 0.41)
    pale = mat("M9 | Pale alloy", "CFD9DF", 0.27, 0.39)
    seam = mat("M9 | Gasket", "414A50", 0.29, 0.49)
    dark = mat("M9 | Anodized", "36474C", 0.58, 0.32)
    etched = mat("M9 | Satin titanium", "889394", 0.72, 0.38)
    stamp = mat("M9 | Impression", "606968", 0.61, 0.48)
    bright = mat("M9 | Exposed aluminum", "D5D6CD", 0.80, 0.26)
    glass = mat("M9 | Smoked amber", "69533D", 0.42, 0.13)
    blue = mat("M9 | Azure", "2086CD", 0.14, 0.38)
    ink = mat("M9 | Screen ink", "222D36", 0.02, 0.63)
    bronze = mat("M9 | Bronze", "AD7C4A", 0.72, 0.32)
    black = mat("M9 | Shadow", "11161B", 0, 0.87)
    Y = lambda t: t - 1.435
    P = lambda a, t, r: rad(a, Y(t), r)

    def turn(name, contour, color):
        lathe(name, [(Y(t), r) for t,r in contour], color, root)

    def stripe(t, width, color, r=.06382):
        band("Trim", Y(t), width, r, color, root)

    def fasteners(t, base, count=8):
        for i in range(count):
            a = (i+.5)*tau/count
            u = rad(a, 0, 1)
            cyl("Slot", P(a,t,base), .0029, .0010, u, seam, root, n=10)
            cyl("Stud", P(a,t,base+.00045), .0021, .00065, u, bright, root, n=6)

    # Dark nose glass sits inside three different brushed metal shoulders.
    turn("Dome", [(.032*(1-cos(i*pi/24)), max(.00025,.032*sin(i*pi/24))) for i in range(13)], glass)
    turn("Lens rim", [(.031,.0318),(.032,.034),(.034,.035),(.037,.035)], bright)
    turn("Bezel", [(.036,.0348),(.041,.037),(.055,.043),(.073,.0485),
                    (.091,.052),(.107,.054),(.110,.054)], etched)
    turn("Forebody", [(.109,.0539),(.134,.0566),(.216,.061),(.266,.0624),
                      (.335,.0635),(.582,.0635),(.585,.0626)], dark)
    for t,r in ((.053,.0427),(.076,.0496),(.096,.0531),(.111,.0546),(.273,.0629),(.432,.0638)):
        stripe(t,.0019, ink, r)
    turn("Body", [(.584,.063),(.588,.0635),(2.846,.0635),(2.854,.0615)], skin)
    for t in (.571,.592,.761,.921,1.266,1.289,2.103,2.264,2.82):
        stripe(t,.0023,seam)
    for t,w in ((.5,.054),(1.195,.057),(1.656,.055)):
        stripe(t,w,blue)
    for t in (.582,.762,.923,1.278):
        turn("Clamp", [(t-.011,.0634),(t-.008,.065),(t+.008,.065),(t+.011,.0634)],bright)
    for t,r in ((.253,.0621),(.424,.0635),(.560,.0635),(.602,.0635),(1.260,.0635)):
        fasteners(t,r)
    # Empty, shaded aft face. No interior components.
    turn("Terminal rim", [(2.852,.061),(2.856,.061),(2.866,.060),(2.87,.0585)], etched)
    for t,r,c in ((2.8702,.055, bright),(2.8705,.051, seam),(2.8709,.046, black)):
        stripe(t,.0006,c,r)
    # Twin mounting shoes and a small dorsal cable fairing.
    for t in (1.315,2.149):
        box("Foot", P(0,t,.063), (.043,.071,.008), skin, root,.002)
        box("Neck", P(0,t,.072), (.015,.053,.014), etched, root,.0015)
        box("Shoe", P(0,t,.079), (.034,.058,.005), bright, root,.001)
    lathe("Dorsal sleeve", [(Y(t),r) for t,r in ((.303,.003),(.324,.010),(.445,.010),
             (.460,.007),(.574,.007),(.583,.003))], seam, root,n=20,center=(0,.065))
    for t in (.341,.355,.542):
        cyl("Crimp",P(0,t,.065),.011,.007,(0,1,0),bright,root,n=16)
    box("Socket", P(0,.580,.071),(.032,.062,.024),blue,root,.004)
    box("Plate", P(0,.579,.083),(.018,.043,.002),pale,root,.0007)

    # Thin wrapped borders around the illustrated training labels.
    def stroke(t1,t2,a1,a2,steps):
        v=[P(a1+(a2-a1)*k/steps,t,.06378) for k in range(steps+1) for t in (t1,t2)]
        mesh("Rule",v,[(k,k+2,k+3,k+1) for k in range(0,steps*2,2)],ink,root)
    for side in (pi/2,3*pi/2):
        for mid,w,h,lines in [
                (1.821,.213,.625,[(-.34,"AIM-9M",.024),(0,"SIDEWINDER",.017),
                                     (.31,"TRAINING   /   KOSMOS   09",.011)]),
                (2.018,.138,.240,[(-.082,"INERT",.012),(.10,"DISPLAY MODEL",.010)])]:
            for s in (-1,1):
                edge=mid+s*w*.5
                stroke(edge-.0007,edge+.0007,side-h,side+h,12)
                d=side+s*h
                stroke(mid-w*.5,mid+w*.5,d-.011,d+.011,1)
            for ofs,txt,sz in lines:
                label("Stencil",txt,Y(mid),.06387,side+ofs*(1 if sin(side)>0 else -1),sz,ink,root)
        label("Stencil","CATM    09",Y(.365),.06392,side,.012,pale,root)
        label("Stencil","K  925   /   031",Y(1.428),.06392,side,.009,ink,root)

    for i in range(4):
        a = pi/4 + i*pi/2
        u, v = rad(a,0,1), rad(a+pi/2,0,1)
        def panel(name, outline, thick, color, parent=root, bevel=.00065):
            fin(name, [(Y(t),r) for t,r in outline], a, thick, color, parent, bevel)
        # Each canard includes a rounded hub, a bisected leading edge and a painted tip.
        b = hinge("Canard_"+str(i+1), P(a,.442,.066),u,root,travel=16)
        cyl("Seat",P(a,.442,.063),.019,.006,u,seam,root)
        cyl("Pivot",P(a,.442,.067),.015,.008,u,bright,b)
        panel("Canard",[(.340,.069),(.477,.177),(.528,.236),(.538,.237),
                       (.538,.068),(.346,.067)],.006,etched,b)
        panel("Flash",[(.485,.187),(.528,.2354),(.537,.236),(.537,.187)],.00636,blue,b,.00015)
        panel("Highlight",[(.340,.069),(.477,.177),(.486,.187),(.490,.187),
                             (.480,.175),(.347,.069)],.00615,bright,b,.0001)
        # Direction stamp and rounded relief on the canard faces.
        for face in (-1,1):
            tip=P(a,.365,.081)+v*(.00324*face)
            points=[tip+Vector((0,t,0))+u*r for t,r in
                    ((0,0),(.010,.004),(.010,.001),(.023,.001),(.023,-.001),(.010,-.001),(.010,-.004))]
            prism("Stamp", points, v*.00018, stamp,b,0)
            text=bpy.data.curves.new("Etch",'FONT')
            text.body="FWD"
            text.align_x=text.align_y='CENTER'
            text.size=.011
            text.resolution_u=2
            o=obj("Etch",text,P(a,.403,.081)+v*(.00324*face),b,stamp)
            o.rotation_euler=Matrix((Vector((0,face,0)),u,v*face)).transposed().to_euler()
        cyl("Hub",P(a,.442,.076),.009,.010,v,etched,b,n=20)
        cyl("Fastener",P(a,.442,.076),.0048,.011,v,bright,b,n=12)
        cyl("Recess",P(a,.442,.076),.0024,.0116,v,ink,b,n=6)
        # Fixed wings, with a cut-out at the trailing corner for separate moving plates.
        panel("Fairing",[(2.291,.061),(2.315,.070),(2.378,.075),(2.81,.074),
                          (2.839,.068),(2.839,.061)],.027,skin,root,.002)
        panel("Rail cap",[(2.290,.061),(2.316,.0705),(2.35,.0735),(2.35,.061)],
              .0274,blue,root,.001)
        panel("Wing",[(2.302,.067),(2.512,.278),(2.737,.278),(2.737,.263),
                       (2.697,.236),(2.697,.212),(2.839,.212),(2.839,.067)],.009,pale,root,.0009)
        panel("Leading trim",[(2.303,.067),(2.512,.2779),(2.552,.2779),(2.35,.067)],
              .00938,blue,root,.0003)
        for t in (2.395,2.493,2.612,2.71,2.789):
            cyl("Wing stud",P(a,t,.069),.002,.028,v,seam,root,n=8)
        # Plates turn about a short radial joint and carry their own rotating discs.
        blade = hinge("Rolleron_"+str(i+1),P(a,2.743,.245),u,root,travel=10)
        outline = [(2.701,.216),(2.701,.234),(2.742,.261),(2.742,.277),
                   (2.838,.277),(2.838,.216)]
        panel("Bracket",[(2.701,.216),(2.701,.234),(2.742,.261),(2.766,.261),(2.766,.237),(2.838,.237),(2.838,.216)],.0102,etched,blade,.0005)
        cyl("Pin",P(a,2.743,.267),.005,.024,u,bright,blade,n=16)
        for t,r in ((2.713,.226),(2.752,.226),(2.825,.226),(2.753,.264)):
            cyl("Rivet",P(a,t,r),.0023,.0147,v,etched,blade,n=10)
        # Raised cheek plates on both faces leave a visible channel for the wheel.
        for s in (-1,1):
            prism("Cheek", [P(a,t,r)+v*(s*.006) for t,r in outline], v*.002, bright,blade,.0004)
        hub=P(a,2.796,.266)
        cyl("Cap",hub,.009,.017,v,etched,blade,n=18)
        cyl("Axle",hub,.004,.019,v,bright,blade,n=10)
        wheel=hinge("Wheel_"+str(i+1),hub,v,blade,travel=90)
        cyl("Disc",hub,.021,.009,v,bronze,wheel,n=40)
        for j in range(16):
            t=tau*j/16
            loc=hub+.021*(u*cos(t)+Vector((0,sin(t),0)))
            rot=(Matrix.Rotation(a,3,'Y') @ Matrix.Rotation(-t+.11,3,'X')).to_euler()
            box("Tooth",loc,(.0085,.0058,.0036),bronze,wheel,0,rot)
    return root
