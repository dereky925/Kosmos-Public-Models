"""Rest-space revisions shared by adjacent, separately animated skins."""
import numpy as np
from mathutils import Vector

def apply(scene):
    for ob in scene.objects:
        if ob.type!='MESH' or not ob.parent.name.startswith(('Coachwork','Door_')):
            continue
        mat=ob.matrix_world
        inv=mat.inverted()
        pts=np.array([mat@v.co for v in ob.data.vertices])
        for vertex,p in zip(ob.data.vertices,adjust(pts)):
            vertex.co=inv@Vector(p)
        ob.data.update()




def adjust(coords):
    x,y,z=np.moveaxis(coords,-1,0)
    w=np.abs(x)
    def gate(t):
        t=np.clip(t,0,1)
        return t*t*(3-2*t)
    # Carry the opening outboard near the front and rear tangencies.
    arch=gate((w-.88)/.12)*gate((y+2.08)/.30)*gate((-.84-y)/.25)
    dw=arch*(.019-.017*gate((z-.49)/.22))
    dy=arch*.008
    dz=arch*.004
    # Keep the upper hood run straight around the cowl.
    t=np.clip((y+2.23)/.38,0,1)
    hood=(1-(1-t)**3)*gate((-.85-y)/.69)*(1-gate((w-.67)/.22))*gate((z-.33)/.14)
    dy-=.047*hood
    dz+=.004*hood
    dw-=.0006*hood*w
    # Increase the shoulder height where it crosses the quarter window.
    dz+=.007*gate((w-.55)/.22)*gate((z-.82)/.12)*gate((y-.37)/.44)*gate((1.33-y)/.39)
    # Raise the sill immediately behind the front wheel to meet the hem.
    dz+=.005*gate((w-.81)/.15)*gate((.54-z)/.22)*gate((y+1.27)/.25)*gate((.42-y)/.63)
    # Narrow the crown gently from the windscreen header to the roof spine.
    top=gate((z-.81)/.24)
    dz+=.004*top*gate((1.00-y)/.95)
    dw-=.018*w*top*gate((.68-y)/.68)
    return np.stack([x+np.sign(x)*dw,y+dy,z+dz],axis=-1)
