scene.cycles.samples=int(os.getenv('SAMPLES','4'))
scene.cycles.max_bounces=5
scene.world=bpy.data.worlds.new('Studio')
scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.25,.28,.35,1)
scene.view_settings.look='AgX - Medium High Contrast'
scene.render.resolution_x=int(os.getenv('WIDTH','850'))
scene.render.resolution_y=int(scene.render.resolution_x*.565)
scene.render.resolution_percentage=100
bpy.ops.mesh.primitive_plane_add(size=2000)
bpy.context.object.data.materials.append(material('Studio',(.033,.039,.051),.22,.38))
def aim(o,pos,target=(0,0,.53)):
    o.location=pos
    o.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
for loc,w,h,power,color in [
    ((-3,1,5),6,1.9,450,(.76,.84,1)),
    ((2,0,6),2,5,360,(1,.95,.91)),
    ((-1,-5,3),6,1.3,280,(1,.96,.9)),
    ((1,4,3),5,.7,485,(.72,.82,1)),
    ((5,1,1.9),1,5,65,(.84,.87,1))]:
    bpy.ops.object.light_add(type='AREA')
    ob=bpy.context.object
    aim(ob,loc)
    ob.data.shape='RECTANGLE'
    ob.data.size=w;ob.data.size_y=h;ob.data.energy=power;ob.data.color=color
bpy.ops.object.camera_add()
cam=scene.camera=bpy.context.object
cam.data.lens=61
rest_lift=bpy.data.objects['WingLift'].location.copy()
for view in os.getenv('VIEWS').split(','):
    cam.data.type='PERSP'
    if view=='side':
        cam.data.type='ORTHO'
        cam.data.ortho_scale=5
    for key in ('Door_L','Door_R','WingTilt'):
        bpy.data.objects[key].rotation_euler=(0,0,0)
    bpy.data.objects['WingLift'].location=rest_lift
    if view=='open':
        for s in [-1,1]:
            bpy.data.objects['Door_'+('L' if s>0 else 'R')].rotation_euler=(math.radians(65),s*math.radians(27),0)
    if view in ('open','aft'):
        ob=bpy.data.objects['WingLift']
        ob.location=Vector((0,.12,.165))+ob.location
        bpy.data.objects['WingTilt'].rotation_euler.x=.245
    aim(cam,dict(front=(5.05,-7.05,1.86),back=(5.3,6.8,1.8),aft=(3.8,7.6,1.5),side=(12,0,.58),open=(7.75,-6.61,4.10))[view],(0,0,.9 if view=='open' else .57))
    scene.render.filepath=os.path.join(base,view+'.png')
    bpy.ops.render.render(write_still=True)
