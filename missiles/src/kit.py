"""Mesh helpers. Artist coordinates are absolute at rest, even on nested parts."""
import bpy, math
from math import *
from mathutils import Vector, Matrix

def mat(name, hexcolor, metal=0.0, rough=0.45):
    rgb = bytes.fromhex(hexcolor.strip('#'))
    def lin(c):
        c /= 255.
        return c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4
    color = tuple(map(lin,rgb))+(1.,)
    m=bpy.data.materials.new(name)
    m.diffuse_color=color
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    for k,v in [('Base Color',color),('Metallic',metal),('Roughness',rough)]:
        bs.inputs[k].default_value=v
    return m

def obj(name, data, pos, parent, material=None):
    ob=bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(ob)
    ob.parent=parent
    p=Vector(pos)
    while parent:
        p-=parent.location
        parent=parent.parent
    ob.location=p
    if material: data.materials.append(material)
    return ob

def empty(name, pos=(0,0,0), parent=None):
    o=obj(name,None,pos,parent)
    o.empty_display_type='PLAIN_AXES'
    o.empty_display_size=0.025
    return o

def hinge(name, pos, axis, parent, travel=15):
    o=empty(name,pos,parent)
    x,y,z=Vector(axis).normalized()
    assert x*x+y*y+z*z>0.99
    o['axis_godot']=[x,z,-y]
    o['axis_blender']=[x,y,z]
    o['preview_degrees']=float(travel)
    return o

def mesh(name, verts, faces, material, parent, bevel=0):
    data=bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    data.update()
    import bmesh
    bm=bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    bm.to_mesh(data)
    bm.free()
    o=obj(name,data,(0,0,0),parent,material)
    if bevel:
        mod=o.modifiers.new('Edge glint','BEVEL')
        mod.width=bevel
        mod.segments=2
        mod.harden_normals=True
        mod=o.modifiers.new('Panel normals','WEIGHTED_NORMAL')
        mod.keep_sharp=True
    return o

def rad(angle, y, radius):
    return Vector((sin(angle)*radius,y,cos(angle)*radius))

def lathe(name, profile, material, parent, n=64, center=(0,0)):
    verts,faces=[],[]
    rings=[]
    for y,r in profile:
        ring=[]
        for i in range(n if r>1.e-8 else 1):
            ring.append(len(verts))
            v=rad(tau*i/n,y,r)
            verts.append((v.x+center[0],y,v.z+center[1]))
        rings.append(ring)
    for a,b in zip(rings,rings[1:]):
        for i in range(n):
            f=[a[i%len(a)],a[(i+1)%len(a)],b[(i+1)%len(b)],b[i%len(b)]]
            faces.append(list(dict.fromkeys(f)))
    smooth=len(faces)
    for ring in [rings[0],rings[-1]]:
        if len(ring)>1: faces.append(ring)
    o=mesh(name,verts,faces,material,parent)
    for i,p in enumerate(o.data.polygons): p.use_smooth=i<smooth
    for edge in o.data.edges:
        a,b=edge.vertices
        if abs(verts[a][1]-verts[b][1])<1e-8: edge.use_edge_sharp=True
    return o

def band(name,y,width,radius,material,parent):
    return lathe(name,[(y-width/2,radius),(y+width/2,radius)],material,parent)

def cyl(name,pos,radius,depth,axis,material,parent,n=32):
    w=Vector(axis).normalized()
    u=w.orthogonal().normalized()
    v=w.cross(u)
    verts=[Vector(pos)+w*(depth*j)+radius*(cos(tau*i/n)*u+sin(tau*i/n)*v) for j in (-.5,.5) for i in range(n)]
    faces=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[list(range(n)),list(range(n,2*n))]
    o=mesh(name,verts,faces,material,parent)
    for p in o.data.polygons: p.use_smooth=p.index<n
    return o

def prism(name,points,delta,material,parent,bevel):
    n=len(points)
    verts=[p+delta*j for j in (-.5,.5) for p in points]
    faces=[list(range(n)),list(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    return mesh(name,verts,faces,material,parent,bevel)

def box(name,pos,size,material,parent,bevel=0,rot=(0,0,0)):
    from mathutils import Euler
    m=Euler(rot).to_matrix()
    a,b,c=size
    points=[Vector(pos)+m@Vector((i*a/2,j*b/2,0)) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    return prism(name,points,m@Vector((0,0,c)),material,parent,bevel)

def fin(name,outline,angle,thickness,material,parent,bevel=0):
    return prism(name,[rad(angle,y,r) for y,r in outline],rad(angle+pi/2,0,thickness),material,parent,bevel)

def label(name,text,y,radius,angle,size,material,parent):
    data=bpy.data.curves.new(name,'FONT')
    data.body=text
    data.align_x='CENTER'
    data.align_y='CENTER'
    data.size=size
    data.resolution_u=3
    o=obj(name,data,rad(angle,y,radius),parent,material)
    u=Vector((0,1 if sin(angle)>=0 else -1,0))
    w=rad(angle,0,1)
    o.rotation_euler=Matrix((u,w.cross(u),w)).transposed().to_euler()
    return o
