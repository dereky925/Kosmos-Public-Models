extends Node3D
const Weather = preload("res://clouds/weather.gd")
var weather = preload("res://clouds/controls.gd").new()
var cam := Camera3D.new()
var sun := DirectionalLight3D.new()
var mat: ShaderMaterial
var elapsed := 0.0
var frozen := false
var preset := 0
var angle := Vector2.ZERO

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
    set_view(0)

func set_view(index: int):
    preset=index
    angle=Vector2([.45,.19,-.33,.02][index],0.)
    weather.apply(mat)
    var h = Weather.BASE[weather.kind]
    var depth = Weather.DEPTH[weather.kind]
    cam.position=Vector3(0,[0.,30.,h+depth+430.,h+depth*.44][index],0)
    mat.set_shader_parameter("to_sun",[Vector3(.66,.55,-.51),Vector3(.43,.115,-.9),Vector3(.92,.34,-.18),Vector3(.66,.55,-.51)][index])

func _input(event):
    if event is InputEventKey and event.pressed and not event.echo:
        if weather.next(event.keycode):
            var pos := cam.position

            var view := angle
            set_view(preset)
            if event.keycode not in [KEY_LEFT,KEY_RIGHT]: cam.position.y = pos.y
            cam.position.x = pos.x
            cam.position.z = pos.z
            angle = view
        if event.keycode>=KEY_1 and event.keycode<=KEY_4:
            set_view(event.keycode-KEY_1)
        if event.keycode==KEY_SPACE: frozen=not frozen
        if event.keycode==KEY_ESCAPE: get_tree().quit()
    if event is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
        angle+=Vector2(-event.relative.y,-event.relative.x)*.003
        angle.x=clampf(angle.x,-1.5,1.5)

func _process(dt):
    if not frozen: elapsed+=dt
    cam.rotation=Vector3(angle.x,angle.y,0)
    var move=Vector3(float(Input.is_key_pressed(KEY_D))-float(Input.is_key_pressed(KEY_A)),0,float(Input.is_key_pressed(KEY_S))-float(Input.is_key_pressed(KEY_W)))
    cam.position+=(cam.basis*move+Vector3.UP*(float(Input.is_key_pressed(KEY_E))-float(Input.is_key_pressed(KEY_Q))))*dt*160.
    mat.set_shader_parameter("seconds",elapsed)
