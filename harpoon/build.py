"""Generate Kosmos static display art in an empty background Blender session."""
from math import pi, sin, cos, tau
from pathlib import Path
import bpy

folder = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)


def finish(name, rgb, metal=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    shader = m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*rgb, 1)
    shader.inputs['Metallic'].default_value = metal
    shader.inputs['Roughness'].default_value = .39
    return m


paint = finish('Porcelain', (.79, .78, .74))
edge = finish('Pewter', (.25, .26, .28), .65)
dark = finish('Shadow', (.038, .047, .058))
blue = finish('Marine', (.03, .23, .49))


skin = finish('Display enamel', (.8, .8, .8))
nodes = skin.node_tree.nodes
for file, socket in [('enamel.png','Base Color'), ('satin.png','Roughness')]:
    tex = nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(str(folder/file))
    if socket == 'Roughness':
        tex.image.colorspace_settings.name = 'Non-Color'
    skin.node_tree.links.new(tex.outputs['Color'], nodes.get('Principled BSDF').inputs[socket])


def mesh(name, verts, faces, material):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.materials.append(material)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    return obj


def turned(name, profile, material=paint, n=96):
    verts = [(x, r*cos(tau*j/n+pi/2), r*sin(tau*j/n+pi/2))
             for x, r in profile for j in range(n+1)]
    faces = [(i, i+1, i+n+2, i+n+1)
             for k in range(len(profile)-1) for i in range(k*(n+1), k*(n+1)+n)]
    obj = mesh(name, verts, faces, material)
    uv = obj.data.uv_layers.new()
    for p in obj.data.polygons:
        p.use_smooth = True
        for loop in p.loop_indices:
            i = obj.data.loops[loop].vertex_index
            uv.data[loop].uv = (.5+verts[i][0]/4, i%(n+1)/n)
    return obj


def blade(points, width, angle, material=paint):
    verts = [(x, y, z) for y in (-width, width) for x, z in points]
    faces = [(0,1,2,3), (7,6,5,4)]
    for i in range(4):
        j = (i+1)%4
        faces.append((i,i+4,j+4,j))
    obj = mesh('Enamel', verts, faces, material)
    obj.rotation_euler.x = angle
    mod = obj.modifiers.new('Soft rim', 'BEVEL')
    mod.width = min(.004, width*.65)
    mod.segments = 3
    obj.modifiers.new('Highlights', 'WEIGHTED_NORMAL')


# Published display dimensions in metres. See README for source precision.
length = 151.5 * .0254
diameter = 13.5 * .0254
span = 36 * .0254
radial_scale = diameter / .34
tip = span / (2 * radial_scale)

curve = [(-1.92+.48*i/32, .17*(1-(1-i/32)**2.55)) for i in range(33)]
turned('Shell', curve+[(1.81,.17),(1.836,.168),(1.874,.154),(1.888,.149)], skin)
turned('Lip', [(1.887,.149),(1.894,.149),(1.896,.145),(1.896,.13),
               (1.893,.127),(1.874,.127)], edge)
turned('Inset', [(1.874,.128),(1.874,0)], dark)
for x in [-1.41, -.835, -.21, .02, .79, 1.42, 1.81]:
    turned('Reveal', [(x-.004,.1698),(x-.002,.1708),(x+.002,.1708),(x+.004,.1698)], edge)
    turned('Binding', [(x+.003,.17),(x+.006,.172),(x+.018,.172),(x+.021,.17)])
for i in range(4):
    a = pi/4+i*pi/2
    blade([(-.055,.166),(.715,.166),(.59,tip),(.31,tip)], .009, a)
    blade([(-.073,.164),(.727,.164),(.701,.183),(-.04,.183)], .018, a)
    blade([(1.57,.162),(1.833,.162),(1.858,.403),(1.783,.403)], .006, a)
    blade([(1.54,.165),(1.84,.165),(1.82,.182),(1.58,.182)], .014, a)
    blade([(.16,.166),(1.68,.166),(1.56,.185),(.52,.185)], .012, a+.22)
for x in [-.35,.47]:
    blade([(x-.05,.166),(x+.05,.166),(x+.035,.18),(x-.035,.18)], .022, 0)
    bpy.ops.mesh.primitive_torus_add(major_radius=.026, minor_radius=.008,
                                    location=(x,0,.19),rotation=(pi/2,0,0))
    bpy.context.object.data.materials.append(edge)
for x, w in [(-.77,.052), (1.5,.033)]:
    turned('Azure', [(x,.1705),(x+w,.1705)], blue)

# Batch the static scene into a single mesh with one primitive per finish.
bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active = bpy.data.objects['Shell']
bpy.ops.object.convert(target='MESH')
bpy.ops.object.join()
bpy.context.object.name = 'Kosmos AGM-84L Display'
# Bake into vertices so importers can retain unit scale.
obj = bpy.context.object
obj.scale = (length / obj.dimensions.x, radial_scale, radial_scale)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bpy.ops.export_scene.gltf(filepath=str(folder/'harpoon.glb'), export_apply=True)
