extends "res://grove.gd"
var row=[]
func bed(i):
    for id in regions[i][3].split(" "):
        ids.append(id)
        names[id]=id
func _ready():
    specimen=true
    super._ready()
    canvas.visible=false
    solo.visible=false
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    cam.keep_aspect=Camera3D.KEEP_WIDTH
    cam.size=3.12
    cam.position=Vector3(0,.5,5)
    cam.look_at(Vector3(0,.5,0))
    sun.directional_shadow_max_distance=7.
    for j in 3:
        var s=MeshInstance3D.new()
        add_child(s)
        row.append(s)
func _process(_delta):
    for j in 3:
        var mesh=tree(ids[int(frame/3.)%ids.size()],j,frame%3)
        var a=mesh.get_aabb()
        var scale_factor=.93/maxf(a.size.y,a.size.x)
        row[j].mesh=mesh
        row[j].scale=Vector3.ONE*scale_factor
        row[j].position=Vector3((j-1)*1.04,.5,0)-a.get_center()*scale_factor
    frame+=1
