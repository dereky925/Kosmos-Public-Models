"""Glazed canopy, fixed front quarterlights and butterfly door frames."""
from math import sin, pi
def build(s,door,body,seq,section,roof,mix,strip,grid,line,glass,black,silver,rubber):
    toe=-1.325
    hinge=-.875
    header=-.26
    tail=.528
    tip=1.04

    # The front quarterlight extends a long way forward of the door cut.
    # Its leading silver rail is also the outside edge of the windshield.
    def rail(y):
        if y>=header:
            return section(y,s)[2]
        f=(y-toe)/(header-toe)
        p=section(toe,s)[1]
        q=section(header,s)[2]
        h=section(y,s)[3][2]
        crown0=section(toe,s)[3][2]-p[2]
        crown1=section(header,s)[3][2]-q[2]
        return (p[0]+(q[0]-p[0])*f+s*.009*sin(pi*f),y,h-crown0*(1-f)-crown1*f)

    # Swept lower corners rise slightly from the straight edge of the bonnet.
    def cowl(f):
        a=section(-1.50,s)[2]
        b=section(toe,s)[1]
        return (a[0]+(b[0]-a[0])*f,-1.50+(toe+1.50)*(f*.76+.24*f*f),a[2]+(b[2]-a[2])*f)
    grid('Cowl return',body,[[cowl(f),section(cowl(f)[1],s)[1]] for f in seq(0,1,18)],silver,s)
    line('Frit',body,[cowl(f) for f in seq(0,1,18)],rubber,.0023)
    if s==1:
        header_crown=section(header,1)[3][2]-rail(header)[2]
        toe_width=rail(toe)[0]
        def screen(u,f):
            g=abs(f)
            # Map centre and corners to the same longitudinal stations at the header.
            if g<.60:
                x0,y0,z0=roof(-1.50,1,g/.60)
            else:
                x0,y0,z0=cowl((g-.60)/.40)
            y=y0+(header-y0)*u
            width=rail(toe+(header-toe)*u)[0]
            h=section(y,1)[3][2]
            dz=section(y0,1)[3][2]-z0
            z=h-dz*(1-u)-header_crown*g*g*u
            x=g*width+(x0-g*toe_width)*(1-u)
            return (x if f>=0 else -x,y,z)
        grid('Windshield',body,[[screen(u,f) for f in seq(-1,1,80)] for u in seq(0,1,40)],glass)
        line('Windshield base',body,[roof(-1.50,1,f) for f in seq(-1,1,38)],rubber,.0023)

    def down(pt,d):
        return (pt[0],pt[1],pt[2]-d)
    # Structural arches sit underneath the glass. Thin, flush weather strips
    # delineate the two moving roof sections without a raised central ridge.
    for lo,hi,p in [(header,tail,door),(tail,tip,body),(tip,1.739,body),(1.739,2.14,body)]:
        ys=seq(lo,hi,38)
        mat=glass if hi<1.8 else silver
        if p==door:
            strip('Door glazing',p,ys,lambda y:[roof(y,s,f) for f in seq(.414,1,20)],mat,s)
            strip('Door return',p,ys,lambda y:[roof(y,s,f) for f in (.39,.414)],black,s,.014)
            if s==1:
                strip('Centre glass',body,ys,lambda y:[roof(y,1,f) for f in seq(-.39,.39,32)],glass,1)
            strip('Spine',body,ys,lambda y:[down(roof(y,s,f),.004) for f in (.344,.389)],black,s,.031)
            line('Spine seal',body,[roof(y,s,.39) for y in ys],rubber,.002)
        elif s==1:
            strip('Canopy' if mat==glass else 'Deck',body,ys,lambda y:[roof(y,1,f) for f in seq(-1,1,72)],mat,1)
        if lo>=tip:
            strip('Buttress',body,ys,lambda y:section(y,s)[2:0:-1],silver,s,.005)
            line('Sail edge',body,[section(y,s)[2] for y in ys],silver,.0027)
    for y,d in [(header,-1),(tail,1),(1.739,1)]:
        line('Header seal',body,[roof(y,s,f) for f in seq(0,1,28)],rubber,.0025)
        if y!=1.739:
            for p,f0,offset in [(door,.39,-d*.015),(body,0,d*.024)]:
                grid('Roof arch',p,[[down(roof(t,s,f),.005) for f in seq(f0,1,24)] for t in sorted((y,y+offset))],black,s,.024)

    # Each side light is a ruled surface with a low crown. The front pane
    # and aft quarter are fixed, the centre light travels with the door.
    for p,lo,hi,a,b in [(body,toe,hinge,toe,header),(door,hinge,.33,header,tail),(body,.33,tip,tail,tip)]:
        def pane(f):
            y=lo+(hi-lo)*f
            t=a+(b-a)*f
            top=rail(t)
            base=section(y,s)[1]
            if lo==.33:
                # Clip the rear tip against a swept, painted sail panel.
                base=mix(base,top,max(0,(f-.81)/.19)**1.22*.77)
            fascia=min(.033+(1-f)*.007,.56*max(0,top[2]-base[2]))
            low=(top[0]+s*fascia*.55,t,top[2]-fascia)
            bead=mix(low,base,.022)
            return [top,low,bead,base]
        rows=[pane(f) for f in seq(0,1,48)]
        for k,name,mat in [(0,'Pillar cap',silver),(1,'Glass channel',rubber),(2,'Side glazing',glass)]:
            grid(name,p,[r[k:k+2] for r in rows],mat,s)
        if lo==.33:
            grid('Quarter infill',body,[[pane(f)[-1],section(lo+(hi-lo)*f,s)[1]] for f in seq(.81,1,16)],silver,s)
        line('Polished edge',p,[r[0] for r in rows],silver,.0028)
        line('Window seal',p,[r[-1] for r in rows],rubber,.0036)
        if lo!=toe:
            line('Door cut',p,rows[0],rubber,.0031)
            line('Glass cut',p,pane(.08)[1:],rubber,.003)
        if p==door:
            for r in [rows[0],rows[-1]]:
                line('Inner sash',door,[(x-s*.012,y,z-.004) for x,y,z in r[1:]],black,.009)
        if lo==toe:
            line('Windscreen surround',body,[(r[0][0]-s*.016,r[0][1],r[0][2]-.022) for r in rows],black,.018)
