extends "res://grove.gd"

var weeds=[]
var outlines=[]
var elapsed=0.

func bed(i):
    if i!=0:return
    super.bed(i)
    for j in 3:
        var model=load("res://tumbleweed/tumbleweed_v%d.glb"%j).instantiate()
        beds[0].add_child(model)
        weeds.append(model)
        var mesh=model.find_children("*","MeshInstance3D",true,false)[0].mesh
        var points=PackedVector2Array()
        for p in mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
            points.append(Vector2(p.x,p.y))
        outlines.append(Geometry2D.convex_hull(points))

func _ready():
    super._ready()
    canvas.visible=false
    sun.look_at(Vector3(.7,-.56,-.44))
    sun.shadow_contact_shadows_allow=true
    sun.directional_shadow_max_distance=14.
    cam.fov=36.
    pose(0.)

func pose(u):
    var seconds=u*6.
    for j in weeds.size():
        var size_factor=[1.,.68,.84][j]
        var s=seconds+j*.8
        var x=-4.5+1.5*seconds+.28*sin(2.6*s)+[0.,2.1,-2.7][j]
        var angle=-x/(.435*size_factor)+j
        var low=0.
        var down=Vector2(-sin(angle),-cos(angle))
        for p in outlines[j]: low=maxf(low,down.dot(p))
        var bounce=.09*pow(maxf(0.,sin(4.*s)),2.)
        weeds[j].transform=Transform3D(Basis(Vector3.BACK,angle).scaled(Vector3.ONE*size_factor),Vector3(x,(low+bounce)*size_factor,6.8-1.12*j))
    var pos=weeds[0].position
    cam.position=Vector3(lerpf(-4.4,4.4,u)+.75,.96+.22*cos(u*TAU),9.35+.40*cos(u*TAU))
    cam.look_at(Vector3(pos.x+.06,.40,6.8))

func _input(e):
    if e is InputEventKey and e.pressed:
        if e.keycode==KEY_ESCAPE: get_tree().quit()
        if e.keycode==KEY_SPACE: paused=!paused
        if e.keycode==KEY_R: get_tree().change_scene_to_file("res://Grove.tscn")

func _process(delta):
    if !background_ready:return
    if bench:
        var now=Time.get_ticks_usec()
        if frame>=120:samples.append((now-last)*.001)
        last=now
        pose(clampf((frame-120.)/359.,0.,1.))
        if frame==479:
            print("TIMES ",samples)
            get_tree().quit()
    elif film: pose(clampf((frame-12.)/359.,0.,1.))
    else:
        if !paused:elapsed+=delta
        pose(fmod(elapsed,6.)/6.)
    frame+=1

# Keep the rolling corridor clear of rooted shrubs and broad atlas grass.
func batch(parent,mesh,transforms,shadow):
    var kept=[]
    for xf in transforms:
        if xf.origin.z<3.2 or absf(xf.origin.x)>9.: kept.append(xf)
    if not kept.is_empty(): super.batch(parent,mesh,kept,shadow)

func meadow(parent,_h,_dry):
    var point=func(x,z): return Vector3(x,.88*sin(x*1.42/8.+z*.74/8.)*cos(z*1.82/8.)*smoothstep(12.,32.,Vector2(x,z).length()),z)
    var mask=func(_x,z): return 1.-smoothstep(3.1,4.35,z)
    preload("res://ground_cover.gd").new().populate(parent,point,"desert",1.4,mask)
