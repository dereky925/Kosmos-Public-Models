"""Front optical strip, recessed duct and raised centre splitter."""
import bmesh
from math import cos, sin, pi

def build(body,grid,line,seq,material,black,graphite,rubber,light,silver):
    # Match the 45 mm rake and lower valance height of the side panels.
    # Profiles run down the nose, then aft under the car.
    lens=material('Front optical glass',(.008,.016,.021),.36,.15)
    panel=material('Nose | satin carbon',(.052,.059,.072),.47,.36)
    blade=material('Front lip | ceramic graphite',(.056,.063,.075),.58,.32)
    def nose(f):
        crown=1-f*f
        # The splitter turns down and sweeps aft at the two corners.
        a=max(0.,(abs(f)-.805)/.195)
        a=a*a*(3-2*a)
        rise=.034*(1-a)
        reach=.047*(1-a)
        return [(f*x,y+min(.045,max(0.,.045*(.465-z)/.205))-(.012 if z<.2 else 0.),
                 z+(.037 if z<.20 else .013 if z>.4 else .009 if z>.30 else 0)) for x,y,z in [
            (.670,-2.230,.469+.007*crown),
            (.671,-2.232,.460+.007*crown),
            (.673,-2.231,.448+.007*crown),
            (.674,-2.230,.444+.007*crown),
            (.677,-2.228,.438+.007*crown),
            (.689,-2.219,.350+.009*crown),
            (.695,-2.212,.329+.009*crown),
            (.696,-2.208,.317+.004*crown),
            (.696,-2.198,.312+.004*crown),
            (.654,-2.080,.290),
            (.654,-2.080,.147+.010*crown),
            (.682,-2.206,.133+.029*(1-a)),
            (.717,-2.228-reach,.129+rise),
            (.723,-2.230-reach,.126+rise),
            (.723,-2.237-reach,.117+.87*rise),
            (.722,-2.235-reach,.104+.60*rise),
            (.718,-2.230-reach,.096+.40*rise),
            (.590,-2.156,.080)]]
    rows=[nose(f) for f in seq(-1,1,80)]
    def band(name,start,end,mat):
        grid(name,body,[r[start:end+1] for r in rows],mat)
    band('Daylight ribbon',0,1,light)
    band('Lens reveal',1,2,lens)
    band('Upper chamfer',2,3,graphite)
    band('Front apron',3,7,panel)
    band('Lower chamfer',7,8,black)
    band('Inlet roof',8,9,black)
    band('Radiator shadow',9,10,rubber)
    band('Inlet ramp',10,11,black)
    band('Splitter crown',11,13,blade)
    band('Splitter roll',13,16,blade)
    band('Splitter base',16,17,black)
    def close(name,edges,mat,s):
        # Weld the converging ends of triangular returns.
        data=grid(name,body,edges,mat,s).data
        bm=bmesh.new()
        bm.from_mesh(data)
        bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.000001)
        bm.to_mesh(data)
        bm.free()
    for s in (-1,1):
        r=nose(s)
        def point(x,z,y=-2.23):
            return (s*x,y,z)
        # Outer points lie directly on the side panel and rocker profiles.
        def hem(h):
            t=(.478-h)/.218
            return point(.676+t*.041,.478-t*.205,-2.23+.045*t)
        outer=[point(.676,.478)]+[hem(r[i][2]) for i in range(1,9)]
        grid('Front blade return',body,[r[:9],outer],silver,s)
        corner=[outer[-1],hem(.26),point(.70,.253,-2.185),point(.677,.170,-2.185),r[13]]
        inner=[r[8],point(.664,.267,-2.134),point(.659,.24,-2.113),r[11],r[12]]
        grid('Inlet cheeks',body,[inner,corner],black,s,0,False)
        grid('Inlet sidewall',body,[inner[:4],[r[9],point(.654,.265,-2.039),
            point(.654,.238,-2.035),r[10]]],rubber,-s)
        close('Splitter end',[[r[13],r[14],r[15],r[16]],
              [r[13],point(.7215,.142,-2.185),point(.719333,.129,-2.185),r[16]]],blade,s)
        close('Undertray corner',[[r[16],r[17]],[r[16],point(.59,.105,-2.185)]],black,s)
        close('Blade top return',[[r[0],point(.674,.480)],[r[0],outer[0]]],silver,s)
        line('Front seam',body,[outer[0],outer[-1],corner[1]],silver,.0023)
        # Two slim, set-back vertical supports as seen in the End view.
        grid('Splitter brace',body,[[point(x,z,y) for x,y in
            [(v-.0017,-2.114),(v+.0017,-2.114),(v+.0017,-2.055),(v-.0017,-2.055),(v-.0017,-2.114)]]
            for z,v in [(.168,.404),(.311,.382)]],black,s,0,False)
    # Two banks of slim, folded radiator vanes under the splitter braces.
    for h in (.208,.225,.242,.259,.276):
        grid('Inlet louvre',body,[[(x,-2.089,h-.004),(x,-2.098,h),(x,-2.097,h+.0017),(x,-2.081,h+.005)]
             for x in (-.65,.65)],graphite,-1,0,False)
    # Recessed centre camera mounted immediately below the apron.
    grid('Front camera mount',body,
         [[(x,y+.049,z) for y,z in [(-2.175,.316),(-2.202,.316),(-2.194,h),(-2.143,h)]]
          for x,h in [(-.046,.307),(-.022,.288),(0,.281),(.022,.288),(.046,.307)]],black)
    grid('Front camera lens',body,
         [[(radius*cos(t),y+.049,.304+radius*sin(t)) for t in seq(0,2*pi,21)]
          for radius,y in [(.012,-2.196),(.011,-2.201),(.008,-2.203),(.0001,-2.204)]],lens)
