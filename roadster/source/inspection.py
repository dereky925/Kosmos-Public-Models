"""Matched inspection renders, suspended above the studio floor."""
import bpy,os,math
from mathutils import Vector
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=int(os.getenv('SAMPLES',5))
scene.cycles.use_denoising=True
scene.cycles.max_bounces=4
scene.view_settings.look='AgX - Medium High Contrast'
scene.world=bpy.data.worlds.new('Sweep')
scene.world.color=(.009,.012,.020)
scene.render.resolution_percentage=100
scene.render.resolution_x=int(os.getenv('WIDTH',760))
scene.render.resolution_y=int(scene.render.resolution_x*.60)
scene.render.image_settings.color_mode='RGB'
def look(o,at):
    o.rotation_euler=(Vector(at)-o.location).to_track_quat('-Z','Y').to_euler()
for xyz,size,h,power,tint in [((2,0,4),5,2,240,(1,.97,.93)),((-3,3,-2),4,1,215,(.67,.8,1)),((1,-2,-3),4,1,195,(1,.92,.81)),((3,2,.3),2,.5,86,(.74,.85,1)),((-.5,4,.9),2,.4,70,(1,.95,.9)),((3,-3,1),3,1,80,(1,1,1))]:
    bpy.ops.object.light_add(type='AREA',location=xyz)
    l=bpy.context.object;look(l,(0,0,.2))
    l.data.shape='RECTANGLE';l.data.size=size;l.data.size_y=h;l.data.energy=power;l.data.color=tint
bpy.ops.object.camera_add()
cam=scene.camera=bpy.context.object
cam.data.lens=68
cam.data.clip_start=.01
views={
'tray':((0,0,.15),(1,0,-8),5.0),
'nose':((.88,-2.025,.206),(1,-.63,-.29),.49),
'lift':((.838,-.835,.045),(.9,-.36,-.8),.57),
'tail':((0,2.17,.435),(.24,1,.06),1.48),
'bell':((.37,2.175,.45),(.71,1,.05),.395),
'back':((.816,1.935,.12),(.99,.22,-.83),.52),
'side':((.81,-1.895,.34),(1,-.67,-.18),1.68),
'car':((0,0,.44),(1,-.62,-.45),5.14)}
for key in os.getenv('SHOTS','tray,nose,lift,bell,back').split(','):
    target,vec,w=views[key]
    cam.location=Vector(target)+Vector(vec).normalized()*w*cam.data.lens/36
    look(cam,target)
    for state in map(int,os.getenv('POSES','1').split(',')):
        for o in scene.objects:
            if o.name.startswith('SideJet_'):o.location.x=(1 if o.location.x>0 else -1)*(.820+.05*state)
            if o.name.startswith('LiftJet_'):o.location.z=(.127 if o.name[8]=='F' else .205)-.09*state
            if o.name.startswith('Nozzle_'):o.rotation_euler.x=math.radians(-7*state)
        scene.render.filepath=os.environ['OUTPUT']+key+str(state)+'.png'
        bpy.ops.render.render(write_still=True)
