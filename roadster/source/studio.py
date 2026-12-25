"""Cycles studio for the saved, unposed Roadster. Can also run after build.py."""
import bpy, os, math
from mathutils import Vector
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=int(os.getenv('SAMPLES','16'))
scene.cycles.use_denoising=True
scene.cycles.max_bounces=5
scene.cycles.sample_clamp_indirect=3
scene.world=bpy.data.worlds.new('Studio')
scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.009,.009,.013,1)
scene.view_settings.look='AgX - Medium High Contrast'
scene.render.resolution_x=int(os.getenv('WIDTH','1200'))
scene.render.resolution_y=int(scene.render.resolution_x*.54)
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
out=os.getenv('OUTPUT',os.path.dirname(os.path.abspath(__file__))+'/')
bpy.ops.mesh.primitive_plane_add(size=2000)
floor=bpy.data.materials.new('Velvet sweep')
floor.use_nodes=True
bs=floor.node_tree.nodes.get('Principled BSDF')
bs.inputs['Base Color'].default_value=(.014,.014,.02,1)
bs.inputs['Roughness'].default_value= .73
bs.inputs['Specular IOR Level'].default_value=.08
bpy.context.object.data.materials.append(floor)
def aim(o,pos,target=(0,0,.53)):
    o.location=pos
    o.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
def box(loc,w,h,power,color=(1,.98,.95),target=(0,0,.53),angle=0):
    bpy.ops.object.light_add(type='AREA')
    ob=bpy.context.object
    aim(ob,loc,target)
    ob.rotation_euler.rotate_axis('Z',math.radians(angle))
    ob.data.shape='RECTANGLE'
    ob.data.size=w
    ob.data.size_y=h
    ob.data.energy=power
    ob.data.color=color
    return ob
cool=(.74,.81,1)
key=box((-3,.8,4.8),5,2.7,225,(1,.92,.86),(0,-.9,.55),-17)
rim=box((.5,4,3.3),5,.65,160,cool)
sidebox=box((4,-.3,2.6),6,1.45,72,cool)
frontbox=box((-2,-5,1.9),4,1,69,cool)
box((-4,-2.1,1.6),.42,1.5,75,(1,.94,.9),(0,-1,.25))
bpy.ops.object.light_add(type='SPOT', location=(-3.5,-.2,3.9))
spot=bpy.context.object
aim(spot,spot.location,(-1.6,-1.55,0))
spot.data.energy=1700
spot.data.spot_size=.86
spot.data.spot_blend=.85
spot.data.shadow_soft_size=.06
edgebox=box((3.1,-4,.99),.63,1.9,42,(1,.95,.96),(0,-1,.44))
kick=box((2.6,3.9,1.05),1.3,1.7,38,cool,(0,1,.4))
rearbox=box((-2.8,5.5,1.7),2.7,1.3,60,(1,.88,.77),(0,2,.4))
# Wide, continuous dark cyclorama with a soft vertical falloff.
bpy.ops.mesh.primitive_cylinder_add(vertices=128,radius=21,depth=10,end_fill_type='NOTHING')
bpy.context.object.data.materials.append(floor)
wall=floor.copy()
bpy.context.object.data.materials[0]=wall
node=wall.node_tree.nodes.get('Principled BSDF')
node.inputs['Emission Color'].default_value=(.013,.013,.019,1)
node.inputs['Emission Strength'].default_value=1
bpy.context.object.visible_camera=True
bpy.context.object.visible_shadow=False
# Low ambience at infinity with a broad pool behind the car.
base=bs.inputs['Emission Color']
base.default_value=(.013,.013,.019,1)
tree=floor.node_tree
geom=tree.nodes.new('ShaderNodeNewGeometry')
radius=tree.nodes.new('ShaderNodeVectorMath')
radius.operation='LENGTH'
ramp=tree.nodes.new('ShaderNodeMapRange')
ramp.inputs[1].default_value=3.8
ramp.inputs[2].default_value=9
tree.links.new(geom.outputs['Position'],radius.inputs[0])
tree.links.new(radius.outputs['Value'],ramp.inputs[0])
tree.links.new(ramp.outputs[0],bs.inputs['Emission Strength'])
pool=box((-4,.1,2.1),1.8,1.25,190,(.88,.89,1),(-4,.1,0))
strip=box((-1.8,-5.4,.45),3.1,.72,43,cool,(0,-2,.46))
bounce=box((2,4.8,.38),2.1,.48,7,(1,.87,.74),(0,2,.32))
# Broad pearl highlight up high on the windshield.
sky=box((-3.7,4.8,2.85),3.2,1.6,194,(1,.935,.88),(0,0,1.05),20)
# Rectangular reflection flag. The horizontal feather makes the leading edge
# of the softbox fade across the glass when the camera moves past the A-pillar.
def card(name,center,target,width,height,strength,tint,rotation):
    bpy.ops.mesh.primitive_plane_add(size=2)
    ob=bpy.context.object
    ob.name=name
    aim(ob,center,target)
    ob.rotation_euler.rotate_axis('Z',math.radians(rotation))
    ob.scale=(width/2,height/2,1)
    ob.visible_camera=ob.visible_shadow=ob.visible_diffuse=False
    ob.visible_transmission=False
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    tree=mat.node_tree
    for n in list(tree.nodes):tree.nodes.remove(n)
    def add(kind):
        return tree.nodes.new('ShaderNode'+kind)
    uv=add('TexCoord')
    split=add('SeparateXYZ')
    tree.links.new(uv.outputs['UV'],split.inputs[0])
    ramp=add('ValToRGB')
    tree.links.new(split.outputs[0],ramp.inputs[0])
    ramp.color_ramp.interpolation='EASE'
    for e in ramp.color_ramp.elements:e.color=(0,0,0,1)
    for f,v in [(.48,1),(.96,.46)]:
        ramp.color_ramp.elements.new(f).color=(v,v,v,1)
    em=add('Emission')
    em.inputs[0].default_value=(*tint,1)
    em.inputs[1].default_value=strength
    mix=add('MixShader')
    tree.links.new(ramp.outputs[0],mix.inputs[0])
    tree.links.new(add('BsdfTransparent').outputs[0],mix.inputs[1])
    tree.links.new(em.outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],add('OutputMaterial').inputs[0])
    ob.data.materials.append(mat)
    return em
flag=card('Canopy bank',(-2.94,1.41,2.80),(0,-.65,1),1.70,5.0,7.0,(1,.94,.91),-2)
sidelight=card('Quarterlight bank',(1.55,1.81,2.31),(.85,-.35,.86),1.34,1.31,4,(1,.94,.9),-18)
profile_card=card('Profile bank',(1.60,-2.4,3.54),(.7,-.52,.95),2.15,2.9,1,(1,.91,.86),28)
bpy.ops.object.camera_add()
cam=scene.camera=bpy.context.object
rest_lift=bpy.data.objects['WingLift'].location.copy()
CAMERAS={
    'side': [1.508002, 0.017398, 18.02708, 7536.22704525, 1052.18969741, 352.18413889, -0.00612673, 2080, 700],
    'front': [0.543531, 0.050549, 10.08468, 4724.68141279, 1103.63777346, 406.55266043, 0.00082741, 2020, 864],
    'head': [0.002, 0.058, 14.5, 5314.7061174, 509.53856821, 303.72528544, -0.00360187, 1000, 650],
}
for view in os.getenv('VIEWS','front').split(','):
    for s in (-1,1):
        door=bpy.data.objects['Door_'+('L' if s>0 else 'R')]
        door.rotation_euler=(math.radians(65),s*math.radians(27),0) if view in ('open','over') else (0,0,0)
    for axle in ('Steer_FL','Steer_FR'):
        bpy.data.objects[axle].rotation_euler.z=math.radians(16 if view=='tread' else 0)
    foil=view in ('open','aft','hardware')
    bpy.data.objects['WingLift'].location=rest_lift+Vector((0,.12,.165))*int(foil)
    bpy.data.objects['WingTilt'].rotation_euler.x=.245 if foil else 0
    az,el,dist,width,target={
      'pearl':(.755,.192,10.7,5.01,(0,-.14,.60)),
      'front':(.543531,.050549,10.08468,4.62,(0,-.18,.57)),
      'head':(.002,.032,14.5,3.43,(0,0,.57)),
      'side':(1.508,.0174,18.03,5.25,(0,-.07,.58)),
      'aft':(2.60,.158,9.7,4.78,(0,.46,.56)),
      'back':(3.14,.295,8.4,3.65,(0,.4,.53)),
      'open':(.92,.34,9.7,6.62,(0,-.17,.83)),
      'over':(.01,.96,10,6.7,(0,-.23,.88)),
      'hardware':(2.83,.081,4.2,2.50,(0,2.12,.62)),
      'tread':(.82,.065,3.35,1.70,(.94,-1.46,.36)),
      'wheel':(1.20,.20,3.5,1.63,(.94,-1.34,.41)),
      'deck':(3.70,.976,4.9,2.86,(0,1.82,.80)),
      'roof':(.732,.14,6.7,2.98,(.22,-.105,.93)),
      'rail':(1.502,.077,8.4,2.99,(.54,-.125,.94)),
      'canopy':(.89,.583,6.4,3.94,(0,-.16,.95)),
      'nose':(.47,.265,3.6,1.55,(.59,-2.02,.445)),
    }[view]
    flag.inputs[1].default_value=19.0 if view in ('front','roof','pearl','head') else 1.0
    sidelight.inputs[1].default_value=5.2 if view in ('front','roof','pearl') else .55
    profile_card.inputs[1].default_value=18 if view=='side' else .2
    hero=view in ('front','head','nose')
    sky.data.energy=135 if view in ('front','roof','head','rail') else 60
    bounce.data.energy=2 if hero else 10
    kick.data.energy=1.0 if hero else 13
    edgebox.data.energy=2 if hero else (45 if view in ('side','wheel') else 18)
    spot.data.energy=1650 if view in ('front','side') else 900
    spot.data.spot_size=.73
    aim(spot,(-3.5,-.2,3.9),(-1.8,-1.48,0))
    key.data.energy=105 if hero else 132
    rim.data.energy=80 if hero else 115
    rearbox.data.energy=102 if view in ('aft','back','hardware','deck') else 1
    sidebox.data.energy=115 if view in ('wheel','side','open','aft') else 50
    if view in ('front','roof','head','canopy'):
        sidebox.data.energy=128
        key.data.energy=185
        rim.data.energy=118
    if view in ('open','aft','rail','side'):
        sidebox.data.energy=165
    # A broad overhead bank for the white paint inspection angle.
    if view=='pearl':
        key.data.energy=360
        rim.data.energy=240
        sidebox.data.energy=380
        frontbox.data.energy=150
        edgebox.data.energy=47
        sky.data.energy=195
        spot.data.energy=1420
    else:
        frontbox.data.energy=69
    if view=='side':
        sky.data.energy=165
        key.data.energy=232
    if view in ('aft','hardware','back'):
        bounce.data.energy=23
        sidebox.data.energy=220
    if view=='front':
        key.data.energy=231
        edgebox.data.energy=12
        sidebox.data.energy=143
    if view in ('wheel','tread'):
        sidebox.data.energy=218
        frontbox.data.energy=180
        edgebox.data.energy=87
    cam.data.lens=36*dist/width
    aim(cam,Vector(target)+dist*Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el))),target)
    # Fixed cameras calibrated from hubs and DRL ends, in native crop pixels.
    cam.data.shift_x=0
    cam.data.shift_y=0
    if os.getenv('MATCH') and view in ('front','head','side'):
        az,el,dist,f,cx,cy,roll,w,h=CAMERAS[view]
        target=(0,0,.58)
        scene.render.resolution_x=w
        scene.render.resolution_y=h
        cam.data.lens=36*f/w
        aim(cam,Vector(target)+dist*Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el))),target)
        cam.rotation_euler.rotate_axis('Z',roll)
        cam.data.shift_x=.5-cx/w
        cam.data.shift_y=(cy-.5*h)/w
    scene.render.filepath=out+view+'.png'
    bpy.ops.render.render(write_still=True)
