extends "res://ridge.gd"
## Oblique alpine survey. Use --baseline for the original ridge species mix.
func species_list():
    return ["douglas","spruce","redcedar"] if "--baseline" in args else ["alpinefir","engelmann","larch"]

func elevation(x,z):
    var rise=maxf(0.,-z)
    return rise*.29+5.*sin(x*.061+z*.042)+3.5*cos(z*.088-x*.042)+1.4*sin(x*.17+z*.053)+.38*sin(z*.33+x*.27)+.001*rise*rise

func pose(u):
    cam.position=Vector3(-12.+24.*u,30.+4.*u,46.-15.*u)
    cam.look_at(Vector3(-2.+6.*u,19.+3.*u,-31.))

func _ready():
    super._ready()
    sun.look_at(Vector3(.76,-.61,.39))
    sun.light_energy=4.1
    sun.directional_shadow_max_distance=74.
    env.fog_density=.00156
    env.fog_light_color=Color(.63,.74,.78)
    env.ambient_light_energy=.82
    cam.fov=33.
    pose(0.)

func _input(e):
    if e is InputEventKey and e.pressed and e.keycode==KEY_R:
        get_tree().change_scene_to_file("res://Ridge.tscn")
    else: super._input(e)

func bed(i):
    if i!=0:return
    var cell=Node3D.new()
    add_child(cell)
    beds.append(cell)
    land(cell)
    rng.seed=110238
    var grid={}
    var kinds=species_list()
    var noise=FastNoiseLite.new()
    noise.frequency=.047
    noise.seed=1783
    for j in 90:
        for k in range(-49,50):
            var z=25.-j*2.86+rng.randf_range(-1.16,1.16)
            var x=k*2.98+rng.randf_range(-1.38,1.38)
            if abs(x)>33.-.64*z or z>18. and absf(x)<13.: continue
            var m=noise.get_noise_2d(x,z)
            var open=smoothstep(-.5,.32,noise.get_noise_2d(x+126.,z-84.))
            if rng.randf()>.99-.27*open:continue
            var r=rng.randf()
            var kind=2 if m+.52*r>.51 else (0 if r<.46 else 1)
            var form=rng.randi_range(0,2)
            var h=rng.randf_range(11.,24.)*(1.09-.36*open)
            var p=point(x,z)-Vector3.UP*.19
            var item=[p,h,kind,form,rng.randf_range(.84,1.28),rng.randf()*TAU]
            grid[Vector2i(k,j)]=item
    var groups={}
    var detail=0
    for key in grid:
        var item=grid[key]
        var p=item[0]
        var h=item[1]
        var id=kinds[item[2]]
        var form=item[3]
        var width=item[4]*(1.14 if item[2]!=2 else 1.04)
        var top=p.y+h
        var blocked=p.y
        for off in [Vector2i(-1,1),Vector2i(-1,0),Vector2i(-2,1),Vector2i(-3,2),Vector2i(-4,2)]:
            if grid.has(key+off):
                var adj=grid[key+off]
                blocked=maxf(blocked,adj[0].y+adj[1]-.65*p.distance_to(adj[0]))
        var light=clampf((top-blocked)/h+.14,.07,1.)
        var hero=p.z>6 and absf(p.x)<15. and p.z<19. and p.y+h>14. and detail<10
        var lod=0 if hero else (1 if p.z>1. and absf(p.x)<24. else 2)
        if hero: detail+=1
        var group=[id,form,lod]
        if not groups.has(group):groups[group]=[]
        var scale_factor=h/.935 if lod==2 else h/tree(id,lod,form).get_aabb().size.y
        var angle=atan2(-p.x,42.-p.z) if lod==2 else item[5]
        var basis=Basis(Vector3.UP,angle).scaled(Vector3(width,1.,width)*scale_factor)
        groups[group].append([Transform3D(basis,p),Color(light,float(item[5]>PI),0.,1.)])
    for key in groups:
        var lod=key[2]
        var mesh=canopy(key[0],key[1]) if lod==2 else tree(key[0],lod,key[1])
        var data=MultiMesh.new()
        data.transform_format=MultiMesh.TRANSFORM_3D
        data.use_custom_data=true
        data.mesh=mesh
        data.instance_count=groups[key].size()
        for n in data.instance_count:
            data.set_instance_transform(n,groups[key][n][0])
            data.set_instance_custom_data(n,groups[key][n][1])
        var node=MultiMeshInstance3D.new()
        node.multimesh=data
        if lod!=1:node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        cell.add_child(node)
    if not "--baseline" in args:
        for j in 3:
            var stems=[]
            for pos in [Vector2(-8.,-3.),Vector2(12.,-26.),Vector2(-25.,-39.),Vector2(6.,-94.),Vector2(-9.,-62.)]:
                if rng.randf()<.38:continue
                var rot=Basis(Vector3.UP,rng.randf()*TAU)
                rot=rot.rotated(Vector3.BACK,rng.randf_range(-.14,.14))
                var origin=point(pos.x+rng.randf_range(-5.,5.),pos.y+rng.randf_range(-5.,5.))
                stems.append(Transform3D(rot.scaled(Vector3.ONE*rng.randf_range(.68,1.41)),origin-Vector3.UP*.4))
            if not stems.is_empty(): batch(cell,preload("res://snag.gd").build(j),stems,true)
    print("ALPINE ",grid.size()," trees, ",detail," near")

func canopy(id,form):
    var mesh=QuadMesh.new()
    mesh.size=Vector2(.60,1.)
    mesh.center_offset=Vector3(0,.47,0)
    var mat=ShaderMaterial.new()
    mat.shader=preload("res://alpine_canopy.gdshader")
    mat.set_shader_parameter("tile",Vector2(species_list().find(id),form))
    patches[[id,form]]=mat
    mesh.material=mat
    return mesh
