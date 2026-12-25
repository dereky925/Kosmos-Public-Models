"""Visual hardware study based on the Tesla flip footage and MotorTrend display photos."""
from rear import skins, joint, material, mesh, bar, loft
from math import sin,cos,tau
from mathutils import Vector

def build(root,p,dark,gray,lip,void,trim):
    alloy=material('Jet | satin titanium',(.23,.24,.255),.82,.32)
    liner=material('Jet | warm bore',(.245,.213,.18),.76,.36)
    frame=material('Tray | brushed alloy',(.28,.30,.32),.68,.39)
    tray=joint('Belly',root,(0,0,0))
    def jet(name,c,direction,radius,length,stroke):
        q=joint(name,root,c)
        q['travel_m']=stroke
        axis=Vector(direction)
        u=Vector((0,1,0) if axis.x else (1,0,0))
        v=axis.cross(u)
        def ring(label,parent,mat,profile,n=48,offset=(0,0)):
            pts=[];faces=[]
            for j,(t,r) in enumerate(profile):
                for k in range(n):
                    a=tau*k/n
                    pts.append(Vector(c)+axis*(length*t)+radius*((offset[0]+r*cos(a))*u+(offset[1]+r*sin(a))*v))
                    f=j*n;g=(j+1)%len(profile)*n;l=(k+1)%n
                    faces.append((f+k,f+l,g+l,g+k))
            return mesh(label,parent,mat,pts,faces,0,n>8)
        if axis.x:
            ring('Nose surround',p,trim,[(-.92,1.44),(.36,1.44),(.55,1.29),(.55,1.08),(-.92,1.08)])
        if axis.z:
            ring('Lift shroud',p,dark,[(-1.94,1.52),(.63,1.52),(.73,1.35),(.73,1.09),(-1.94,1.09)])
            ring('Outer register',p,gray,[(.67,1.45),(.734,1.36),(.74,1.09),(.68,1.08)])
        ring('Socket',p,dark,[(-1,1.34),(.36,1.34),(.38,1.23),(.38,1.06),(-1,1.06)])
        ring('Shadow well',p,void,[(-.4,1.08),(.32,1.08),(.32,.54),(-.4,.54)])
        # Recess the fixed back plate behind the sliding assembly.
        station=.746 if axis.z else (.556 if axis.x else .389)
        ring('Retainer',p,gray if axis.y else alloy,[(station-.06,1.32),(station,1.32),(station,1.075),(station-.06,1.075)])
        ring('Sealing land',p,lip,[(station-.01,1.11),(station+.008,1.11),(station+.008,1.07),(station-.01,1.07)])
        for k in range(8):
            a=tau*(k+.5)/8
            offset=(1.216*cos(a),1.216*sin(a))
            ring('Captive bolt',p,gray,[(station-.022,.071),(station+.022,.071),(station+.022,.033),(station-.022,.033)],6,offset)
            ring('Keyway',p,void,[(station-.01,.037),(station+.012,.037),(station+.012,.001),(station-.01,.001)],6,offset)
        ring('Flange',q,gray,[(-.13,1.02),(-.05,1.02),(-.05,.53),(-.13,.53)],6)
        ring('Neck bead',q,lip,[(.01,.652),(.015,.665),(.034,.665),(.037,.639)])
        ring('Shoulder',q,alloy,[(-.07,.66),(-.03,.68),(.07,.60),(.12,.49),(.12,.42),(-.07,.47)])
        ring('Collar',q,lip,[(.12,.44),(.125,.49),(.167,.49),(.172,.44)])
        for i in range(6):
            a=tau*i/6
            ring('Socket screw',q,void,[(-.06,.076),(-.013,.076),(-.013,.035),(-.06,.035)],6,(.811*cos(a),.811*sin(a)))
        ring('Slider',q,alloy,[(-1.1,.49),(.18,.49),(.18,.33),(-1.1,.33)])
        ring('Bell',q,alloy,[(.12,.45),(.22,.45),(.46,.64),(.95,.99),(1,1),(1,.952),(.46,.59),(.12,.37)])
        ring('Bore',q,liner,[(.16,.36),(.47,.57),(.995,.949),(.995,.96),(.16,.39)])
        ring('Core',q,void,[(.18,.39),(.285,.48),(.285,.001),(.18,.001)])
        ring('Rolled rim',q,lip,[(.98,.99),(.99,1.005),(1.002,1.002),(1.004,.949),(.991,.946)])
    for i in range(4):
        jet('Nozzle_'+str(i+1),((i-1.5)*.264,2.129,.45),(0,1,0),.047,.092,0)
    for s,lr in [(-1,'L'),(1,'R')]:
        jet('SideJet_'+lr,(s*.820,-2.035,.208),(s,0,0),.029,.066,.05)
        for end,x,y,z in [('F',.847,-.82,.127),('R',.82,1.93,.205)]:
            jet('LiftJet_'+end+lr,(s*x,y,z),(0,0,-1),.043,.095,.09)
    def rail(a,b,w,h,mat=frame,z=.066):
        delta=Vector(b)-Vector(a)
        normal=Vector((-delta.y,delta.x)).normalized()*w/2
        loft('Tray rail',tray,mat,[[(x+k*normal.x,y+k*normal.y,z+t*h/2) for k,t in [(-1,-1),(1,-1),(1,1),(-1,1)]] for x,y in (a,b)],.004)
    for x in [-.60,-.39,0,.39,.60]:
        rail((x,-1.50),(x,1.54),.043,.04)
    for y in [-1.50,-1.01,-.48,.04,.57,1.10,1.54]:
        rail((-.62,y),(.62,y),.056,.042)
    for s in (-1,1):
        for y in [-1,1]:
            rail((s*.60,y*1.31),(s*.84,y*.96),.043,.04)
        rail((s*.84,-.758),(s*.84,.96),.048,.04)
        for y in [-.48,.04,.57]:
            rail((s*.61,y),(s*.85,y),.056,.041)
    for a,b in zip([-1.50,-1.01,-.48,.04,.57,1.10],[-1.01,-.48,.04,.57,1.10,1.54]):
        for s in (-1,1):
            bar('Recessed pan',tray,gray,s*.193,(a+b)*.5,.088,.322,b-a-.09,.022,.009)
            bar('Insulator',tray,trim,s*.193,(a+b)*.5,.077,.284,b-a-.132,.012,.005)
    for s in (-1,1):
        for y in [-1.40,1.41]:
            rail((s*.43,y-.16),(s*.724,y),.034,.032,gray,.081)
            rail((s*.43,y+.16),(s*.724,y),.034,.032,gray,.081)
        rail((s*.26,-1.51),(s*.45,-1.82),.05,.03,gray,.076)
        rail((s*.26,1.51),(s*.45,1.84),.05,.03,gray,.076)
    bar('Nose guard',tray,dark,0,-1.86,.087,1.14,.644,.025,.01)
    bar('Aft guard',tray,dark,0,1.746,.088,1.165,.394,.027,.01)

    # Diagonal transitions into the front socket and a stepped tray perimeter.
    fasteners=[]
    def bolt(x,y,z,r):
        fasteners.append([[(x+rr*cos(tau*k/6),y+rr*sin(tau*k/6),h) for k in range(6)] for rr,h in [(r,z),(r,z-.004),(.78*r,z-.006)]])
    for s in (-1,1):
        rail((s*.84,-.96),(s*.84,-.88),.045,.04)
        for y in (-.82,):
            # Perimeter with an open centre for the moving bell.
            for sign in (-1,1):
                bar('Socket foot',tray,dark,s*.847,y+sign*.09,.082,.166,.05,.04,.007)
                bar('Foot return',tray,dark,s*.847+sign*.074,y,.082,.018,.137,.04,.004)
            for i in (-1,1):
                for j in (-1,1):
                    bolt(s*.843+i*.059,y+j*.076,.062,.01)
        for y in (-1.5,-1.01,-.48,.04,.57,1.1,1.54):
            for x in (.39,.6):
                bolt(s*x,y,.045,.011)
            if s==1:bolt(0,y,.045,.011)
        for y in (-1.255,-.745,-.22,.305,.835,1.32):
            bar('Channel',tray,alloy,s*.499,y,.093,.136,.342,.019,.007)
            for x in (.46,.54):
                bar('Pressing',tray,dark,s*x,y,.083,.014,.272,.01,.004)
        for y in (-1.76,1.73):
            for i in range(4):
                bar('Skid rib',tray,gray,s*(.06+i*.056),y,.073,.023,.29,.014,.006)
            for x in (.3,.53):bolt(s*x,y,.074,.01)
        for y in (-.48,.04,.57):
            bolt(s*.84,y,.045,.011)
        for y in (-.68,-.22,.305,.785):
            bar('Side gusset',tray,gray,s*.721,y,.091,.161,.318,.021,.008)
    skins('Recess bolts',tray,alloy,fasteners)
