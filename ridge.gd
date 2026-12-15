extends "res://grove.gd"

func elevation(x,z):
    var summit=exp(-pow((x+21.)/98.,2.)-pow((z+183.)/77.,2.))
    var shoulder=exp(-pow((x-106.)/97.,2.)-pow((z+159.)/99.,2.))
    var rise=smoothstep(15.,144.,-z)
    return 80.*summit+34.*shoulder+rise*(7.+6.*sin(x*.064+z*.031)+2.4*cos(x*.19-z*.08))+.54*sin(x*.23+z*.19)+.28*sin(x*.42-z*.25)+.13*cos(x*.67+z*.82)-.028*z

func point(x,z):
    return Vector3(x,elevation(x,z),z)

func land(parent):
    var st=SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    var cols=321
    for j in 241:
        var z=40.-j*.45-j*j*.0043
        for i in cols:
            var x=(i-160)*(.61+j*.0045)
            st.add_vertex(point(x,z))
            if i>0 and j>0:
                var k=j*cols+i
                for index in [k,k-1,k-cols,k-cols,k-1,k-cols-1]:
                    st.add_index(index)
    st.generate_normals()
    var terrain=MeshInstance3D.new()
    terrain.mesh=st.commit()
    var mat=ShaderMaterial.new()
    mat.shader=preload("res://slope.gdshader")
    mat.set_shader_parameter("grain",grain)
    terrain.material_override=mat
    parent.add_child(terrain)

func turf(parent):
    var st=SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    for i in 11:
        var dir=Vector3(cos(i*2.4),0,sin(i*2.4))
        var start=dir*rng.randf_range(.015,.225)
        var halfwidth=dir.cross(Vector3.UP)*rng.randf_range(.022,.045)
        st.set_normal((Vector3.UP+dir*.35).normalized())
        st.set_color(Color(.04,.067,.015))
        st.add_vertex(start+halfwidth-Vector3.UP*.07)
        st.add_vertex(start-halfwidth-Vector3.UP*.07)
        st.set_color(Color(.163,.21,.059)*rng.randf_range(.48,1.3))
        st.add_vertex(start*1.85+Vector3.UP*rng.randf_range(.09,.235))
    var green=ShaderMaterial.new()
    green.shader=preload("res://sward.gdshader")
    st.set_material(green)
    var pts=[]
    for i in 21500:
        var z=22.-pow(rng.randf(),1.7)*46.
        var x=rng.randf_range(-1.,1.)*(32.-z)*.87
        var s=(1.+.37*cos(x*1.16+z*.52)+.15*sin(x*3.+z*4.))*rng.randf_range(.55,1.32)
        pts.append(Transform3D(Basis(Vector3.UP,TAU*rng.randf()).scaled(Vector3.ONE*s),point(x,z)))
    batch(parent,st.commit(),pts,false)
    # Preserve the seeded positions as the grass budget changes.
    for unused in 24000: rng.randf()
    var stone=SphereMesh.new()
    stone.radial_segments=7
    stone.rings=4
    var mineral=StandardMaterial3D.new()
    mineral.albedo_color=Color("#777669")
    stone.material=mineral
    var rocks=[]
    for pos in [Vector2(6.,10.),Vector2(-12.,1.),Vector2(14.,-6.),Vector2(-6.,-10.),Vector2(1.,-23.)]:
        for i in 11:
            var s=rng.randf_range(.11,.94)
            var p=point(pos.x+rng.randfn(0.,1.),pos.y+rng.randfn(0.,.52))
            var basis=Basis.from_euler(Vector3(rng.randf(),rng.randf()*6.,rng.randf())).scaled(Vector3(1.4,.72,1.)*s)
            rocks.append(Transform3D(basis,p))
    batch(parent,stone,rocks,true)

func bed(i):
    if i!=0: return
    var b=Node3D.new()
    add_child(b)
    beds.append(b)
    rng.seed=7623
    land(b)
    var floor_layer=Node3D.new()
    b.add_child(floor_layer)
    turf(floor_layer)
    var roots=[]
    var floor_mat=b.get_child(0).material_override
    if not "--baseline" in args:
        floor_layer.queue_free()
    var groups={}

    var tree_count=0
    var conifers=["douglas","redcedar","spruce","spruce","douglas","whitepine"]
    for k in 2130:
        var z=-rng.randf_range(8.,207.)
        var x=rng.randf_range(-1.,1.)*(36.-z*.85)
        if z> -38. and absf(x)<16. and rng.randf()<.77: continue
        var id=conifers[rng.randi()%conifers.size()]
        if z> -95. and rng.randf()<.19: id="aspen"
        var form=rng.randi()%3
        var level=2
        var key=[id,level,form]
        if !groups.has(key): groups[key]=[]
        var h=rng.randf_range(9.,20.)*(.79+.21*sin(x*.17+z*.047))
        var scale_factor=h/tree(id,level,form).get_aabb().size.y if level==1 else h/.935
        var angle=rng.randf()*TAU
        if level==2: angle=atan2(-x,30.-z)
        var p=point(x,z)-Vector3.UP*.14
        if absf(x)>31.-z*.76: continue
        tree_count+=1
        groups[key].append(Transform3D(Basis(Vector3.UP,angle).scaled(Vector3.ONE*scale_factor),p))
    print("RIDGE trees ",tree_count)
    for key in groups:
        if groups[key].is_empty(): continue
        var mesh=canopy(key[0],key[2]) if key[1]==2 else tree(key[0],1,key[2])
        batch(b,mesh,groups[key],key[1]==1)
    for a in [["douglas",0,16.,5.,16.],["redcedar",2,12.,4.,12.],["spruce",0,18.,-4.,17.],["spruce",1,-16.,5.,10.],["whitepine",0,-21.,-3.,13.],["aspen",0,4.,-6.,8.],["spruce",2,-1.,-18.,11.],["aspen",2,-14.,-21.,11.],["redcedar",0,21.,-16.,13.],["aspen",1,7.,-9.,9.],["douglas",1,-7.,-10.,11.]]:
        var mesh=tree(a[0],0,a[1])
        var factor=a[4]/mesh.get_aabb().size.y
        var xf=Transform3D(Basis(Vector3.UP,rng.randf()*TAU).scaled(Vector3(factor*1.16,factor,factor*1.16)),point(a[2],a[3])-Vector3.UP*.09)
        roots.append(Vector2(a[2],a[3]))
        batch(b,mesh,[xf],false)
        batch(b,tree(a[0],1,a[1]),[xf],true)
        b.get_child(-1).cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
        tree_count+=1
    print("RIDGE total ",tree_count)
    if not "--baseline" in args:
        load("res://ground_cover.gd").new().populate(b,point,"forest",1.0,Callable(),roots)
        floor_mat.set_shader_parameter("contacts",preload("res://contact_field.gd").bake(b,roots))
        floor_mat.set_shader_parameter("detailed",true)

func _ready():
    super._ready()
    canvas.visible=false
    env.ssao_enabled=false
    var clouds=ShaderMaterial.new()
    clouds.shader=preload("res://mountain_sky.gdshader")
    clouds.set_shader_parameter("grain",grain)
    env.sky.sky_material=clouds
    sun.look_at(Vector3(-.82,-.68,-.29))
    sun.light_color=Color(1.,.945,.845)
    sun.shadow_contact_shadows_allow=not ("--baseline" in args or "--no-contact" in args)
    sun.light_energy=3.78
    sun.directional_shadow_max_distance=59.
    env.ambient_light_energy=.87
    env.fog_density=.00235
    env.fog_light_color=Color(.65,.76,.87)
    env.fog_sky_affect=.23
    cam.fov=44.
    if DisplayServer.get_name()!="headless": bake_silhouettes()

func _input(e):
    if e is InputEventKey and e.pressed:
        if e.keycode==KEY_SPACE: paused=!paused
        if e.keycode==KEY_C and not e.echo:
            sun.shadow_contact_shadows_allow=!sun.shadow_contact_shadows_allow
        if e.keycode==KEY_ESCAPE: get_tree().quit()
        if e.keycode==KEY_A: get_tree().change_scene_to_file("res://Alpine.tscn")
        if e.keycode==KEY_R: get_tree().change_scene_to_file("res://Grove.tscn")

func pose(u):
    if "--wide" in args:
        cam.position=Vector3(-3.+6.*u,3.75+u*1.9,32.-u*8.)
        cam.look_at(Vector3(-2.,13.2,-69.))
        return
    var x=-4.0+6.0*u+1.45*sin(PI*u)
    var z=20.0-19.0*u
    var h=0.78+1.42*pow(1.-u,3.)+1.2*pow(u,6.)
    cam.position=point(x,z)+Vector3.UP*h
    cam.look_at(Vector3(1.2+3.*sin(PI*u),0.45+2.6*pow(u,5.),z-9.0))

func _process(delta):
    if !atlas_ready: return
    if bench:
        var now=Time.get_ticks_usec()
        if frame>120: samples.append((now-last)*.001)
        last=now
        pose(frame/119. if frame<120 else (frame-120)/480.)
        if frame==600:
            print("TIMES ",samples)
            get_tree().quit()
    elif film or snap: pose(.45 if snap else clampf((frame-12)/479.,0.,1.))
    else:
        if !paused: t+=delta
        pose(.5-.5*cos(t*.31))
    frame+=1

const TYPES=["douglas","redcedar","spruce","whitepine","aspen"]
func species_list():
    return TYPES

var patches={}
var atlas_ready=false
# Render the actual high-detail crowns once into a separate, transparent world.
# The restricted camera arc allows a fixed view per stem on the distant slope.
func bake_silhouettes():
    var vp=SubViewport.new()
    var kinds=species_list()
    var pixels=768 if kinds.size()==3 else 512
    vp.size=Vector2i(pixels*kinds.size(),pixels*3)
    vp.own_world_3d=true
    vp.transparent_bg=true
    vp.msaa_3d=Viewport.MSAA_2X
    vp.render_target_update_mode=SubViewport.UPDATE_ONCE
    add_child(vp)
    var eye=Camera3D.new()
    vp.add_child(eye)
    eye.position=Vector3(0,0,5)
    eye.projection=Camera3D.PROJECTION_ORTHOGONAL
    eye.size=3.
    eye.environment=env.duplicate()
    eye.environment.background_mode=Environment.BG_COLOR
    eye.environment.fog_enabled=false
    eye.environment.ssao_enabled=false
    eye.environment.tonemap_mode=Environment.TONE_MAPPER_LINEAR
    eye.environment.adjustment_enabled=false
    var keylight=DirectionalLight3D.new()
    vp.add_child(keylight)
    keylight.look_at(Vector3(-.82,-.68,-.29) if kinds.size()==5 else Vector3(.76,-.61,.39))
    keylight.light_energy=3.8
    keylight.light_color=Color(1.,.95,.84)
    for col in kinds.size():
        for row in 3:
            var model=MeshInstance3D.new()
            model.mesh=tree(kinds[col],0,row)
            var a=model.mesh.get_aabb()
            var s=.935/a.size.y
            model.scale=Vector3.ONE*s
            model.position=Vector3(col-(kinds.size()-1)*.5,1-row,0)-Vector3(0,a.get_center().y,0)*s
            vp.add_child(model)
    await RenderingServer.frame_post_draw
    var image=vp.get_texture().get_image()
    image.fix_alpha_edges()
    image.generate_mipmaps()
    var tex=ImageTexture.create_from_image(image)
    for mat in patches.values(): mat.set_shader_parameter("atlas",tex)
    vp.queue_free()
    atlas_ready=true

func canopy(id,form):
    var mesh=QuadMesh.new()
    mesh.size=Vector2(.75,1.)
    mesh.center_offset=Vector3(0,.47,0)
    var mat=ShaderMaterial.new()
    mat.shader=preload("res://canopy.gdshader")
    mat.set_shader_parameter("tile",Vector2(TYPES.find(id),form))
    patches[[id,form]]=mat
    mesh.material=mat
    return mesh
