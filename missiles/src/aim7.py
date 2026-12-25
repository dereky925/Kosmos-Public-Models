"""Sparrow in the grey and blue training scheme, with four animated mid wings."""
from kit import *
from aim120 import blade, lug, marks, rivets, placard, panel


def build():
    root=empty('AIM7M')
    ivory=mat('Warm ceramic','EDE9D7',.04,.33)
    skin=mat('Gull grey','B9BDC0',.12,.48)
    skin_b=mat('Collar grey','A2A6AA',.22,.42)
    skin_c=mat('Fairing grey','C3C4C3',.12,.48)
    steel=mat('Satin steel','868580',.67,.4)
    face=mat('Dark titanium','575657',.59,.37)
    edge=mat('Silvered edge','A39F97',.72,.33)
    dark=mat('Oxidized trim','474747',.34,.42)
    ink=mat('Printed graphite','2D3035',.04,.64)
    blue=mat('Exercise blue','245D8F',.08,.48)
    soot=mat('Burnished black','211F1C',.11,.72)
    r=.1015
    lathe('Porcelain nose',[(-1.83+.349*t,.0025+.0988*(1-(1-t)**1.82)) for t in [i/20 for i in range(21)]],ivory,root)
    for y,z,m in [(-1.481,-1.390,skin_b),(-1.390,-.735,skin),(-.735,-.321,skin_c),(-.321,.195,skin_b),
                  (.195,1.310,skin),(1.31,1.781,skin_c)]:
        band('Shell',.5*(y+z),z-y,r,m,root)
        band('Seam',y,.0032,r+.00025,dark,root)
        if y!=-1.39:
            rivets(root,r,y+.014,14,edge,dark)
    for y in (-.668,.279,1.148):
        band('Training band',y,.044,r+.0003,blue,root)
    lathe('Aft bezel',[(1.777,.102),(1.803,.102),(1.815,.097),(1.826,.091),
                       (1.83,.088),(1.83,.079),(1.819,.074),(1.793,.070)],steel,root)
    band('Rear shadow',1.798,.006,.0718,soot,root)
    band('Tail ring',1.785,.008,r+.0008,dark,root)
    for a in (pi/2,-pi/2):
        for s in (-1,1):
            b=a+s*.38
            box('Long stripe',rad(b,-1.052,r+.00025),(.015,.532,.00065),dark,root,rot=(0,b,0))
        label('Serial','R-72037',-1.027,r+.0006,a,.031,ink,root)
        marks(root,-.554,r,a,ink)
        placard(root,r,a,-.866,'K-07  037',skin_c,ink)
        panel(root,r,a-copysign(.365,a),.57,skin_b,steel,dark)
        label('Stencil','AIM-7M',-.438,r+.0006,a-.18*copysign(1,a),.023,ink,root)
        label('Small print','INERT',-.438,r+.0006,a+.02*copysign(1,a),.016,ink,root)
        label('Serial','K-7037',.071,r+.00065,a,.021,ink,root)
        label('Aft stencil','SPARROW',.851,r+.0006,a-.23*copysign(1,a),.018,ink,root)
        # Parallel raised strips on the rear shell, visible in the parked F-14 photo.
        for b in (a,a+copysign(.207,a)):
            fin('Rear strip',[(.118,r-.002),(.158,r+.004),(1.62,r+.004),(1.690,r-.002)],b,.014,skin_c,root,.001)
        for y in (.365,.661,.985,1.472):
            cyl('Rear screw',rad(a,y,r+.004),.0034,.0014,rad(a,0,1),steel,root,10)
    for y in (-.217,.173,.537):
        lug(root,r,y,steel,skin_b)
    for i in range(4):
        a=(i+.5)*pi/2
        direction=rad(a,0,1)
        y=-.018
        cyl('Wing seat',rad(a,y,r-.002),.045,.014,direction,dark,root)
        node=hinge('Wing_'+str(i+1),rad(a,y,r+.008),direction,root,travel=11)
        cyl('Pivot cap',rad(a,y,r+.008),.031,.007,direction,steel,node,24)
        fin('Wing fillet',[(-.104,r+.008),(-.066,r+.022),(.038,r+.022),(.059,r+.008)],a,.025,face,node,.002)
        blade('Swept wing',node,a,(r+.01,-.317,.152),(.507,.108,.174),face,edge,.019,ink,'K-07   W-0'+str(i+1))
        fin('Tail bracket',[(1.398,r-.004),(1.449,r+.009),(1.686,r+.009),(1.723,r-.004)],a,.036,steel,root,.002)
        blade('Fixed stabilizer',root,a,(r+.003,1.364,1.810),(.403,1.740,1.816),face,edge,.016,ink,'K-07   T-0'+str(i+1))
    return root
