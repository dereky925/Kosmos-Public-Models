"""Run in Blender background mode. Pass one or more module names after --."""
import bpy, sys, importlib, json
from pathlib import Path
from mathutils import Matrix, Vector
src=Path(__file__).resolve().parent
sys.path.insert(0,str(src))
dest=src.parent/'godot'/'models'
blends=src.parent/'blender'
blends.mkdir(exist_ok=True)
dest.mkdir(exist_ok=True)

def build(model):
    from finish import calibrate,coat
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    root=importlib.import_module(model).build()
    bpy.context.view_layer.update()
    size=calibrate(model,root)
    root["envelope_mm"]=[round(1000*size[k],2) for k in ("length_m","diameter_m","span_m")]
    coat(model,root,size)
    bpy.context.view_layer.update()
    controls=[]
    for o in bpy.context.scene.objects:
        if 'axis_godot' not in o: continue
        x,y,z=o.location
        controls.append(dict(node=o.name, parent=o.parent.name, axis=list(o['axis_godot']),
                             pivot_in_parent=[x,z,-y],preview_degrees=o['preview_degrees']))
    manifest={"nominal":size,'root':root.name,'forward':[0,0,1],'joints':controls}
    (dest/(model+'.json')).write_text(json.dumps(manifest,indent=2)+'\n')
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            v=a.spaces.active
            v.region_3d.view_distance=4.2
            v.region_3d.view_rotation=Vector((-5,2,-2)).to_track_quat('-Z','Y')
            v.overlay.show_overlays=False
            v.shading.color_type='TEXTURE'
            v.shading.show_cavity=True
            v.clip_start=.001
    bpy.ops.wm.save_as_mainfile(filepath=str(blends/(model+'.blend')),compress=True)
    # Batch decoration into the rigid part it belongs to for game use.
    bpy.ops.object.select_all(action='DESELECT')
    for o in bpy.context.scene.objects: o.select_set(o.type in ('MESH','FONT','CURVE'))
    bpy.context.view_layer.objects.active=bpy.context.selected_objects[0]
    bpy.ops.object.convert(target='MESH')
    for part in [o for o in bpy.context.scene.objects if o.type=='EMPTY']:
        children=[c for c in part.children if c.type=='MESH']
        if not children: continue
        bpy.ops.object.select_all(action='DESELECT')
        for c in children: c.select_set(True)
        ob=children[0]
        bpy.context.view_layer.objects.active=ob
        if len(children)>1: bpy.ops.object.join()
        ob.name=part.name+'_Skin'
        ob.data.transform(ob.matrix_basis)
        ob.matrix_basis=Matrix.Identity(4)
        if ob.data.uv_layers:
            ob.modifiers.new("Export triangles","TRIANGULATE")
    bpy.ops.export_scene.gltf(filepath=str(dest/(model+'.glb')),export_format="GLB",export_apply=True,
        export_extras=True,export_yup=True,export_animations=False,export_texcoords=True,export_tangents=True,
        export_cameras=False,export_lights=False)
    print('Exported',model,len(controls),'joints')

if __name__=='__main__':
    for model in sys.argv[sys.argv.index('--')+1:]: build(model)
