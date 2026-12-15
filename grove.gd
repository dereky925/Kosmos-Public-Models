extends Node3D
const regions=preload("res://catalog.gd").regions
var cam=Camera3D.new()
var sun=DirectionalLight3D.new()
var env=Environment.new()
var beds=[]
var models={}
var names={}
var ids=[]
var specimens=[]
var first_specimen={}
const FORM_COUNTS={"saguaro":10,"cholla":6}
var rng=RandomNumberGenerator.new()
var grain=ImageTexture.new()
var solo=MeshInstance3D.new()
var args=OS.get_cmdline_user_args()
var bench="--bench" in args
var gallery="--gallery" in args
var snap="--test" in args
var film="--film" in args
var specimen=gallery
var scene=-1
var item=0
var t=0.
var zoom=1.
var paused=false
var frame=0
var last=0
var samples=[]
var wash=TextureRect.new()
var title=Label.new()
var caption=Label.new()
var guide=Label.new()
var canvas=CanvasLayer.new()

func tree(id,lod,form=0):
    var key="%s_v%d_%d"%[id,form,lod]
    if !models.has(key):
        var root=load("res://trees/"+key+".glb").instantiate()
        var mesh=root.find_children("*","MeshInstance3D",true,false)[0].mesh
        for j in mesh.get_surface_count():
            var mat=ShaderMaterial.new()
            mat.shader=preload("res://plant.gdshader")
            if j==1 and mesh.surface_get_format(j)&Mesh.ARRAY_FORMAT_TEX_UV:
                var source=mesh.surface_get_material(j) as StandardMaterial3D
                assert(source.albedo_texture!=null, key)
                mat.shader=preload("res://spray.gdshader")
                mat.set_shader_parameter("spray",source.albedo_texture)
            else:
                mat.set_shader_parameter("foliage",j==1)
            mat.set_shader_parameter("height",mesh.get_aabb().size.y)
            mat.set_shader_parameter("breeze",0. if id in ["saguaro","cholla"] else 1.)
            mesh.surface_set_material(j,mat)
        root.free()
        models[key]=mesh
    return models[key]

func batch(parent,mesh,transforms,shadow):
    var node=MultiMeshInstance3D.new()
    var data=MultiMesh.new()
    data.transform_format=MultiMesh.TRANSFORM_3D
    data.mesh=mesh
    data.instance_count=transforms.size()
    for i in transforms.size():
        data.set_instance_transform(i,transforms[i])
    node.multimesh=data
    if !shadow: node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    parent.add_child(node)

func place(x,z,h,s):
    var r=smoothstep(1.5,4.,Vector2(x,z).length())
    var y=.11*sin(x*1.42+z*.74)*cos(z*1.82)*r
    return Transform3D(Basis(Vector3.UP,rng.randf()*TAU).scaled(Vector3.ONE*s),Vector3(x,y-.001,z)*h)

func meadow(parent,h,dry):
    var st=SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    for i in 9:
        var v=Vector3(cos(i*2.4),0,sin(i*2.4))
        var p=v*rng.randf_range(.02,.18)
        var side=v.cross(Vector3.UP)*.018
        st.set_normal(Vector3.UP)
        st.set_color(Color(.045,.032,.012) if dry else Color(.019,.028,.005))
        st.add_vertex(p+side)
        st.add_vertex(p-side)
        st.set_color(Color(.45,.29,.09) if dry else Color(.16,.215,.036))
        st.add_vertex(p*1.84+Vector3.UP*rng.randf_range(.11,.4))
    var mat=StandardMaterial3D.new()
    mat.vertex_color_use_as_albedo=true
    mat.cull_mode=BaseMaterial3D.CULL_DISABLED
    st.set_material(mat)
    var grass=[]
    for i in (2400 if dry else 12500):
        var x=rng.randf_range(-1.6,1.6)
        var z=rng.randf_range(-.75,1.32)
        var scale_factor=.66+.37*sin(x*13.+z*9.)*sin(z*12.)
        grass.append(place(x,z,h,scale_factor*rng.randf_range(.35,1.95)))
    batch(parent,st.commit(),grass,false)

func bed(i):
    rng.seed=773+i
    var b=Node3D.new()
    add_child(b)
    b.visible=false
    beds.append(b)
    var info=regions[i]
    var h=info[1]
    var keys=info[3].split(" ")
    var ground=MeshInstance3D.new()
    var plane=PlaneMesh.new()
    plane.size=Vector2.ONE*h*44
    plane.subdivide_width=280
    plane.subdivide_depth=280
    var soil=ShaderMaterial.new()
    soil.shader=preload("res://land.gdshader")
    soil.set_shader_parameter("base",Color(info[2]))
    soil.set_shader_parameter("grain",grain)
    soil.set_shader_parameter("size_m",h)
    plane.material=soil
    ground.mesh=plane
    ground.extra_cull_margin=h*6
    ground.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    b.add_child(ground)
    meadow(b,h,i<4)
    var groups={}
    for j in keys.size():
        var id=keys[j]
        first_specimen[id]=specimens.size()
        for form_index in FORM_COUNTS.get(id,3):
            specimens.append(Vector2i(ids.size(),form_index))
        ids.append(id)
        names[id]=info[4].split("|")[j]
        var x=[-.47,.47,.04,1.07][j]
        var z=[0.,-.23,.32,-.62][j]
        if i<2 and j>0: z=.47
        if j==2 and i in [7,8,9]: z=-.76
        if id=="palmetto": z=.68
        if id=="cherry": x=.14
        if id=="liveoak": x=-.58
        if id=="willow": x=1.1
        if j==3 and i>=7: x=-1.23
        var form=1 if id in ["elm","whiteoak","cherry","sugarmaple","redmaple","willow"] else 2 if id in ["blackpine","eucalyptus","joshua","ponderosa","birch"] else 0
        batch(b,tree(id,0,form),[place(x,z,h,1.)],true)
    for j in (200 if i<4 else 336):
        var x=rng.randf_range(-4.4,4.4)
        var z=rng.randf_range(-4.95,.35)
        if absf(x)<1.45 and z> -1.16: continue
        var id=keys[rng.randi()%keys.size()]
        if id in ["saguaro","joshua"] and rng.randf()<.62: continue
        if id=="cherry" and rng.randf()<.72: id="sugi"
        var level=1 if z> -2.2 and absf(x)<2.95 else 2
        if i<2 or (i==3 and z> -3.2): level=1
        var xf=place(x,z,h,rng.randf_range(.42,1.19))
        # Spend the middle mesh on larger silhouettes and keep all foreground crowns.
        if i>=2 and z < -1.4 and xf.basis.x.length() < .64:
            level=2
        var shade=level==1 and z> -1.97 and absf(x)<2.5
        # Each fixed flyby uses complete crowns on its skyline. Never enlarge individual leaves.
        if i>=2 and z < -1.04 and id not in ["palmetto","fanpalm","cabbage"]:
            level=3
            shade=false
            xf.basis=Basis(Vector3.UP,atan2(-x,1.6-z)).scaled(Vector3.ONE*xf.basis.x.length())
        var key=[id,level,(j*7+i)%FORM_COUNTS.get(id,3),shade]
        if !groups.has(key): groups[key]=[]
        groups[key].append(xf)
    for key in groups:
        if key[1]==3:
            batch(b,background_tree(key[0],key[2]),groups[key],false)
        else:
            batch(b,tree(key[0],key[1],key[2]),groups[key],key[3])
    if i in [0,1,6]:
        for id in keys:
            if tree(id,0).get_aabb().size.y>3: continue
            var pts=[]
            for k in 27:
                pts.append(place(rng.randf_range(-1.36,1.36),rng.randf_range(-.73,.92),h,rng.randf_range(.38,.94)))
            var count=FORM_COUNTS.get(id,3)
            for form in count:
                batch(b,tree(id,1,form),pts.slice(floori(27.0*form/count),floori(27.0*(form+1)/count)),true)
    bake_floor(b,soil,h)

# Soft ambient contact under trunks and crown footprints, independent of the shadow map.
func bake_floor(b,soil,h):
    var field=Image.create(384,384,false,Image.FORMAT_L8)
    field.fill(Color.WHITE)
    for node in b.get_children():
        if !(node is MultiMeshInstance3D): continue
        var data=node.multimesh
        if data.instance_count>1000: continue
        var bounds=data.mesh.get_aabb().size
        for j in data.instance_count:
            var xf=data.get_instance_transform(j)
            var rad=maxf(bounds.x,bounds.z)*xf.basis.x.length()/h*36.
            var center=Vector2(xf.origin.x,xf.origin.z)*64./h+Vector2(192.,280.)
            for y in range(maxi(0,int(center.y-rad)),mini(384,int(center.y+rad+1))):
                for x in range(maxi(0,int(center.x-rad)),mini(384,int(center.x+rad+1))):
                    var d=Vector2(x,y).distance_to(center)/rad
                    if d<1.:
                        var shade=1.-.39*pow(1.-d,1.4)-.42*exp(-d*15.)
                        field.set_pixel(x,y,Color.WHITE*maxf(.13,field.get_pixel(x,y).r*shade))
    field.generate_mipmaps()
    soil.set_shader_parameter("canopy",ImageTexture.create_from_image(field))

func _ready():
    var noise=Image.create(256,256,false,Image.FORMAT_L8)
    rng.seed=987
    for y in 256:
        for x in 256: noise.set_pixel(x,y,Color.WHITE*rng.randf())
    noise.generate_mipmaps()
    grain=ImageTexture.create_from_image(noise)
    add_child(cam)
    add_child(sun)
    add_child(solo)
    add_child(canvas)
    var ramp=GradientTexture2D.new()
    ramp.gradient=Gradient.new()
    ramp.gradient.colors=PackedColorArray([Color(0.,.01,.02,0.),Color(0.,.01,.02,.64)])
    ramp.fill_to=Vector2(0,1)
    wash.texture=ramp
    wash.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    canvas.add_child(wash)
    for label in [title,caption,guide]:
        canvas.add_child(label)
        label.add_theme_constant_override("shadow_outline_size",5)
        label.add_theme_color_override("font_shadow_color",Color(0,0,0,.5))
    canvas.visible=!gallery
    guide.visible=!film and !snap and !bench
    guide.text="KOSMOS    /    FIELD ATLAS       ◀  ▶   Browse      Tab   View      R   Ridge     A   Alpine     D   Desert     Space   Pause      H   Hide"
    var sky=Sky.new()
    var sky_mat=ProceduralSkyMaterial.new()
    sky_mat.sky_top_color=Color(.22,.47,.78)
    sky_mat.sky_horizon_color=Color(.94,.93,.88)
    sky_mat.ground_horizon_color=sky_mat.sky_horizon_color
    sky.sky_material=sky_mat
    env.sky=sky
    env.background_color=Color("#dedfd7")
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color(.76,.85,1.)
    env.ambient_light_energy=.71
    env.ambient_light_sky_contribution=0
    env.tonemap_mode=Environment.TONE_MAPPER_ACES
    env.tonemap_exposure=.87
    env.tonemap_white=5.5
    env.fog_light_color=Color(.69,.77,.89)
    env.ssao_enabled=true
    env.ssao_radius=1.6
    env.ssao_intensity=2.2
    env.adjustment_contrast=1.06
    env.fog_sky_affect=.18
    env.fog_sun_scatter=.42
    env.adjustment_enabled=true
    env.adjustment_saturation=.95
    cam.environment=env
    sun.light_color=Color(1.,.875,.72)
    sun.light_energy=4.9
    sun.shadow_enabled=true
    sun.shadow_contact_shadows_allow=false
    sun.directional_shadow_mode=DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
    sun.shadow_normal_bias=1.1
    sun.shadow_bias=.025
    for i in regions.size(): bed(i)
    get_viewport().use_taa=!gallery and !snap
    select(0)
    if !specimen: pose(0.)
    if !skyline.is_empty() and !gallery and DisplayServer.get_name()!="headless":
        render_background()
    get_viewport().size_changed.connect(layout)
    layout()
    print("ATLAS ",get_viewport().size," ",RenderingServer.get_video_adapter_name())

func layout():
    var h=get_viewport().size.y
    wash.size=Vector2(get_viewport().size.x,h*.22)
    wash.position=Vector2(0.,h*.78)
    title.position=Vector2(h*.05,h*.855)
    caption.position=Vector2(h*.052,h*.92)
    guide.position=Vector2(h*.05,h*.042)
    title.add_theme_font_size_override("font_size",int(h*.043))
    caption.add_theme_font_size_override("font_size",int(h*.02))
    guide.add_theme_font_size_override("font_size",int(h*.017))

func select(i):
    if scene>=0: beds[scene].visible=false
    solo.visible=specimen
    env.fog_enabled=!specimen
    env.background_mode=Environment.BG_COLOR if specimen else Environment.BG_SKY
    t=0.
    zoom=1.
    if specimen:
        item=posmod(i,specimens.size())
        var idx=specimens[item].x
        var form=specimens[item].y
        solo.mesh=tree(ids[idx],0,form)
        sun.look_at(Vector3(.8,-.72,-.48))
        sun.light_color=Color(1.,.9,.79)
        sun.directional_shadow_max_distance=solo.mesh.get_aabb().size.length()*2.4
        title.text=names[ids[idx]]
        caption.text="FORM   %d / %d     •     SPECIES   %02d / %02d      •      Scroll to zoom"%[form+1,FORM_COUNTS.get(ids[idx],3),idx+1,ids.size()]
    else:
        scene=posmod(i,regions.size())
        var info=regions[scene]
        beds[scene].visible=true
        sun.look_at(Vector3(.89,-.43-.105*(scene%3),.48 if scene%2 else -.24))
        sun.light_color=Color(1.,.82,.61) if scene in [0,1,3,4,7] else Color(1.,.91,.79)
        sun.directional_shadow_max_distance=info[1]*3.25
        env.fog_density=(.022 if scene<4 else .033)/info[1]
        title.text=info[0]
        caption.text=info[4].replace("|","    •    ")

func pose(u):
    if specimen:
        var a=solo.mesh.get_aabb()
        var center=a.get_center()
        var radius=maxf(a.size.y,a.size.x*1.05)
        cam.fov=32
        var angle=u*TAU
        cam.position=center+Vector3(sin(angle),.097,cos(angle))*radius*2.19*zoom
        cam.look_at(center)
    else:
        var h=regions[scene][1]
        cam.fov=48.
        var side=1. if scene%2==0 else -1.
        var height=lerpf(.15,.37,u) if scene%3 else lerpf(.31,.12,u)
        var depth=lerpf(1.94,1.16 if scene in [3,4,5,7,8,9,10] else 1.44,u)
        cam.position=Vector3(side*lerpf(-.58,.54,u),height,depth)*h
        cam.look_at(Vector3(side*(.08-.16*u),.48 if scene in [0,3,4,6,7,8,10] else .42,-.035)*h)

func _input(e):
    if film or bench or gallery or snap: return
    if e is InputEventMouseButton and specimen and e.pressed:
        if e.button_index==MOUSE_BUTTON_WHEEL_UP: zoom=maxf(.28,zoom*.9)
        if e.button_index==MOUSE_BUTTON_WHEEL_DOWN: zoom=minf(2.,zoom*1.1)
    if e is InputEventKey and e.pressed and !e.echo:
        match e.keycode:
            KEY_D: get_tree().change_scene_to_file("res://Desert.tscn")
            KEY_A: get_tree().change_scene_to_file("res://Alpine.tscn")
            KEY_R: get_tree().change_scene_to_file("res://Ridge.tscn")
            KEY_TAB:
                specimen=!specimen
                select(first_specimen[regions[scene][3].split(" ")[0]] if specimen else scene)
            KEY_LEFT,KEY_RIGHT: select((item if specimen else scene)+(1 if e.keycode==KEY_RIGHT else -1))
            KEY_SPACE: paused=!paused
            KEY_H: canvas.visible=!canvas.visible
            KEY_ESCAPE: get_tree().quit()

func _process(delta):
    if !background_ready: return
    if bench:
        var k=frame%300
        var now=Time.get_ticks_usec()
        if k>59: samples.append((now-last)*.001)
        last=now
        if k==0: select(int(frame/300.))
        pose(k/59. if k<60 else (k-60)/239.)
        if k==299:
            print("TIMES ",samples)
            samples.sort()
            var total=0.
            var missed=0
            for ms in samples:
                total+=ms
                if ms>1000./60.: missed+=1
            print("RESULT %s | %.1f fps | %.2f ms p95 | %d / 240 over budget"%[title.text,240000./total,samples[227],missed])
            samples.clear()
            if scene==regions.size()-1: get_tree().quit()
    elif gallery:
        select(frame)
        pose(.04)
    elif snap or film:
        var duration=1 if snap else 240
        if frame%duration==0: select(int(float(frame)/duration))
        pose(.5 if snap else (frame%240)/239.)
    else:
        if !paused: t+=delta
        if !specimen and t>8.: select(scene+1)
        pose(t/24. if specimen else t/8.)
    frame+=1

var skyline={}
var background_ready=true
const GRID=10

func background_tree(id,form):
    var key=[id,form]
    if skyline.has(key): return skyline[key]
    var a=tree(id,0,form).get_aabb()
    var dim=maxf(a.size.x,a.size.y)*1.085
    var plane=QuadMesh.new()
    plane.size=Vector2.ONE*dim
    plane.center_offset=Vector3(a.get_center().x,a.get_center().y,0.)
    var mat=ShaderMaterial.new()
    mat.shader=preload("res://canopy.gdshader")
    mat.set_shader_parameter("grid",Vector2(GRID,GRID))
    mat.set_shader_parameter("width",1.)
    plane.material=mat
    skyline[key]=plane
    return plane

# Orthographic renders of complete near meshes, cached once per run.
func render_background():
    background_ready=false
    var vp=SubViewport.new()
    vp.size=Vector2i.ONE*GRID*352
    vp.own_world_3d=true
    vp.transparent_bg=true
    vp.render_target_update_mode=SubViewport.UPDATE_ONCE
    add_child(vp)
    var eye=Camera3D.new()
    vp.add_child(eye)
    eye.position=Vector3(0,0,4)
    eye.projection=Camera3D.PROJECTION_ORTHOGONAL
    eye.size=GRID
    eye.environment=env.duplicate()
    eye.environment.background_mode=Environment.BG_COLOR
    eye.environment.fog_enabled=false
    eye.environment.ssao_enabled=false
    eye.environment.tonemap_mode=Environment.TONE_MAPPER_LINEAR
    eye.environment.adjustment_enabled=false
    var light=DirectionalLight3D.new()
    vp.add_child(light)
    light.look_at(Vector3(.86,-.68,-.17))
    light.light_energy=3.4
    light.light_color=Color(1.,.9,.76)
    var i=0
    for key in skyline:
        var node=MeshInstance3D.new()
        node.mesh=tree(key[0],0,key[1])
        var a=node.mesh.get_aabb()
        var col=i%GRID
        var row=int(i/float(GRID))
        assert(row<GRID)
        var plane=skyline[key]
        plane.material.set_shader_parameter("tile",Vector2(col,row))
        var side=plane.size.y
        node.scale=Vector3.ONE/side
        node.position=Vector3(col-(GRID-1)*.5,(GRID-1)*.5-row,0)-a.get_center()/side
        vp.add_child(node)
        i+=1
    await RenderingServer.frame_post_draw
    var image=vp.get_texture().get_image()
    image.fix_alpha_edges()
    image.generate_mipmaps()
    var tex=ImageTexture.create_from_image(image)
    for plane in skyline.values(): plane.material.set_shader_parameter("atlas",tex)
    vp.queue_free()
    background_ready=true
