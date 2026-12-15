extends Node3D
const Weather = preload("res://clouds/weather.gd")
var weather = preload("res://clouds/controls.gd").new()
var storm = preload("res://clouds/storm_driver.gd").new()
var cam := Camera3D.new()
var sun := DirectionalLight3D.new()
var mat: ShaderMaterial
var elapsed := 0.0
var frozen := false
var preset := 0
var angle := Vector2.ZERO
var flight := false
var travel := 0.

func _ready():
    var world := WorldEnvironment.new()
    var env := Environment.new()
    world.environment = env
    add_child(world)
    add_child(sun)
    add_child(cam)
    cam.fov=54.
    env.tonemap_mode=Environment.TONE_MAPPER_ACES
    env.tonemap_exposure=.87
    env.tonemap_white=5.5
    sun.look_at(Vector3(-.66,-.55,.51))
    mat=preload("res://clouds/layer.gd").install(env,sun)
    mat.set_shader_parameter("landscape",true)
    storm.setup(self)
    set_view(0)

func set_view(index: int):
    flight=false
    cam.fov=62. if index==6 else 54.
    if index==6:
        if weather.kind<9: weather.kind=9
        storm.rain=true
        storm.bows=true
    preset=index
    weather.apply(mat)
    var k:int=weather.kind
    if k>=9:
        var center:Vector2=mat.get_shader_parameter("cell_km")-mat.get_shader_parameter("offset_km")+Weather.WIND[k]*elapsed*.001
        var eye:Vector3=[Vector3(0,920,23000),Vector3(0,420,21000),Vector3(-3200,12800,11700),Vector3(0,3700,3860),Vector3(0,720,9200),Vector3(-850,630,3000),Vector3(-300,550,6500)][index]
        cam.position=eye+Vector3(center.x,0,center.y)*1000.
        angle=Vector2([.211,.258,-.48,.03,.21,.065,.113][index],0.)
        mat.set_shader_parameter("to_sun",Vector3(-.73,.16,-.47) if index==1 else Vector3(.94,.4,.14))
        if index==6: mat.set_shader_parameter("to_sun",Vector3(.055,.40,.915))
    else:
        preset=mini(index,3)
        angle=Vector2([.45,.19,-.33,.02][preset],0.)
        var h=Weather.BASE[k]
        var depth=Weather.DEPTH[k]
        cam.position=Vector3(0,[0.,30.,h+depth+430.,h+depth*.44][preset],0)
        mat.set_shader_parameter("to_sun",[Vector3(.66,.55,-.51),Vector3(.43,.115,-.9),Vector3(.92,.34,-.18),Vector3(.66,.55,-.51)][preset])

func _input(event):
    if event is InputEventKey and event.pressed and not event.echo:
        var key=event.keycode
        storm.key(key)
        if weather.next(key):
            if key in [KEY_LEFT,KEY_RIGHT]: set_view(preset)
            else: weather.apply(mat)
        if key>=KEY_1 and key<=KEY_7: set_view(key-KEY_1)
        if key==KEY_SPACE: frozen=not frozen
        if key==KEY_ESCAPE: get_tree().quit()
        if key==KEY_F:
            if weather.kind<9:
                weather.kind=9
                set_view(0)
            flight=not flight
            travel=0.
        if key in [KEY_W,KEY_A,KEY_S,KEY_D,KEY_E,KEY_Q]: flight=false
    if event is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
        flight=false
        angle+=Vector2(-event.relative.y,-event.relative.x)*.003
        angle.x=clampf(angle.x,-1.5,1.5)

func flight_pose(u:float):
    # Accelerated fly-through in the moving cell's frame.
    var k:int=weather.kind
    var center:Vector2=mat.get_shader_parameter("cell_km")-mat.get_shader_parameter("offset_km")+Weather.WIND[k]*elapsed*.001
    var rise=smoothstep(.37,.90,u)
    var x=-800.+6000.*smoothstep(.62,1.,u)
    var y=880.-280.*smoothstep(.05,.33,u)+12100.*rise
    var z=22000.-19500.*smoothstep(-.12,.53,u)-13500.*smoothstep(.50,1.1,u)
    cam.position=Vector3(x+center.x*1000.,y,z+center.y*1000.)
    angle=Vector2(.24-.19*smoothstep(.08,.35,u)+.47*smoothstep(.32,.49,u)-1.04*smoothstep(.55,.88,u),-3.45*smoothstep(.53,.90,u))

func _process(dt):
    var step=0. if frozen else dt
    elapsed+=step
    if flight:
        travel+=step
        flight_pose(minf(1.,travel/45.))
        if travel>=45.: flight=false
    cam.rotation=Vector3(angle.x,angle.y,0)
    var move=Vector3(float(Input.is_key_pressed(KEY_D))-float(Input.is_key_pressed(KEY_A)),0,float(Input.is_key_pressed(KEY_S))-float(Input.is_key_pressed(KEY_W)))
    var speed=850. if Input.is_key_pressed(KEY_SHIFT) else 160.
    cam.position+=(cam.basis*move+Vector3.UP*(float(Input.is_key_pressed(KEY_E))-float(Input.is_key_pressed(KEY_Q))))*dt*speed
    storm.tick(step,elapsed,weather.kind,mat,cam.position)
