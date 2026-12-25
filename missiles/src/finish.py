"""Calibrate the visible envelope in rest space, then map the exterior paint."""
import math
from pathlib import Path
import bpy
from mathutils import Vector
from kit import mat

# Published nominal dimensions (inches), followed by source mesh radii (metres).
# Measured diagonally across opposed tips. For AMRAAM, wings and tails differ.
SIZES = {
    'aim9':   ((113, 5, 22),      .0635, .278),
    'aim7':   ((144, 8, 40),      .1015, .507),
    'aim120': ((144, 7, 17.6),    .089,  .225),
    'agm84':  ((151.5, 13.5, 36), .171,  .457),
    'agm65':  ((98, 12, 28),      .142,  .356),
}
BODIES = {
    'aim9': ('Body','Forebody'),
    'aim7': ('Shell','Porcelain nose'),
    'aim120': ('Casing','Ceramic nose'),
    'agm84': ('Fairing','Signal nose'),
    'agm65': ('Casing','Rounded shroud'),
}
BLADES = {
    'aim9': ('Wing','Canard'),
    'aim7': ('Swept wing','Fixed stabilizer'),
    'aim120': ('Fixed clipped wing','Clipped tail'),
    'agm84': ('Fixed wing ','Tail vane '),
    'agm65': ('Wing ','Tail plate '),
}
def kind(ob, model):
    title=ob.name.split('.')[0]
    if title in BODIES[model]:
        return 'Shell'
    for prefix in BLADES[model]:
        if title == prefix or (prefix.endswith(' ') and title.startswith(prefix) and title[len(prefix):].isdigit()):
            return 'Airfoil'
    return None

def calibrate(model,root):
    inches,body,tip=SIZES[model]
    length,diameter,span=[v*.0254 for v in inches]
    graph=bpy.context.evaluated_depsgraph_get()
    rest={o:o.matrix_world.copy() for o in root.children_recursive}
    ys=[(rest[o] @ Vector(c)).y for o in rest if o.type=='MESH'
        for c in o.evaluated_get(graph).bound_box]
    lo,hi=min(ys),max(ys)
    shell_scale=diameter/(2*body)
    def fit(p):
        x,y,z=p
        r=math.hypot(x,z)
        # Preserve roundness of small fittings. Compress only the outer span
        # on the model whose casing became appreciably wider.
        boundary=body+.022
        factor=shell_scale
        if r>boundary:
            half=span/2
            if model=='aim120' and y<1: half=17.5*.0127
            if model=="aim9" and y>1.26 and r>.24:
                # The wheel assembly retains its own circular section.
                factor=1.
            else:
                factor=(boundary*shell_scale+(r-boundary)*(half-boundary*shell_scale)/(tip-boundary))/r
        return Vector((x*factor,((y-lo)/(hi-lo)-.5)*length,z*factor))
    # All geometry and pivots remain at unit object scale. Meshes made by kit
    # have a common rest origin, including the ones under nested empties.
    for o,m in rest.items():
        if o.type=='MESH':
            inv=m.inverted()
            for v in o.data.vertices:
                v.co=inv @ fit(m @ v.co)
            o.data.update()
        elif o.type=='FONT':
            # Small labels are flat tangents. Move them with the new radius.
            m.translation=fit(m.translation)
        elif o.type=='EMPTY':
            m.translation=fit(m.translation)
    def depth(o):
        return 1+depth(o.parent) if o.parent else 0
    for o in sorted(rest,key=depth):
        o.matrix_world=rest[o]
        if o.type=='EMPTY': bpy.context.view_layer.update()
    bpy.context.view_layer.update()
    return dict(length_m=length,diameter_m=diameter,span_m=span,
                **({'wing_span_m':.4445} if model=='aim120' else {}))

def material(folder,model,surface):
    m=mat(model+' '+surface,'ffffff')
    tree=m.node_tree
    nodes=tree.nodes
    bs=nodes.get('Principled BSDF')
    def texture(channel,dy):
        path=folder/(model+'_'+surface+'_'+channel+('.jpg' if channel=='Paint' else '.png'))
        im=bpy.data.images.load(str(path))
        if channel!='Paint': im.colorspace_settings.name='Non-Color'
        im.pack()
        im.filepath='//../textures/'+path.name
        tex=nodes.new('ShaderNodeTexImage')
        tex.image=im
        tex.location=(-840,dy)
        return tex.outputs['Color']
    tree.links.new(texture('Paint',400),bs.inputs['Base Color'])
    sep=nodes.new('ShaderNodeSeparateColor')
    sep.location=(-460,20)
    tree.links.new(texture('ORM',0),sep.inputs[0])
    for col,socket in [(1,'Roughness'),(2,'Metallic')]:
        tree.links.new(sep.outputs[col],bs.inputs[socket])
    norm=nodes.new('ShaderNodeNormalMap')
    norm.location=(-460,-330)
    tree.links.new(texture('Normal',-370),norm.inputs['Color'])
    tree.links.new(norm.outputs[0],bs.inputs['Normal'])
    return m

def coat(model,root,size):
    folder=Path(__file__).resolve().parent.parent/'textures'
    mats={s:material(folder,model,s) for s in ('Shell','Airfoil')}
    for o in root.children_recursive:
        surface=kind(o,model)
        if o.type!='MESH' or not surface: continue
        me=o.data
        me.materials[0]=mats[surface]
        layer=me.uv_layers.new(name='UVMap')
        coords=[o.matrix_world@v.co for v in me.vertices]
        if surface=='Shell':
            for p in me.polygons:
                ids=p.loop_indices
                def point(i): return coords[me.loops[i].vertex_index]
                ts=[(math.atan2(point(i).x,point(i).z)/math.tau)%1 for i in ids]
                for i,t in zip(ids,ts):
                    if max(ts)-min(ts)>.5 and t<.5: t+=1
                    v=point(i)
                    layer.data[i].uv=(.5+v.y/size['length_m'],1-t)
        else:
            radii=[math.hypot(v.x,v.z) for v in coords]
            a,b=min(radii),max(radii)
            front=min(v.y for v in coords)
            length=max(v.y for v in coords)-front
            for l in me.loops:
                j=l.vertex_index
                layer.data[l.index].uv=(.008+.984*(coords[j].y-front)/length,.008+.984*(radii[j]-a)/(b-a))
