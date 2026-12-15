extends Node3D
const Weather = preload("res://clouds/weather.gd")
var weather = preload("res://clouds/controls.gd").new()
# Optional companion to the public Kosmos tree viewer.
var ridge
var material: ShaderMaterial
var original: ShaderMaterial
var elapsed := 0.0
var paused := false
var mode := 1

func _ready():
    if not ResourceLoader.exists("res://Ridge.tscn"):
        get_tree().call_deferred("change_scene_to_file","res://clouds/CloudStudy.tscn")
        set_process(false)
        return
    ridge = load("res://Ridge.tscn").instantiate()
    add_child(ridge)
    ridge.set_process(false)
    ridge.set_process_input(false)
    original = ridge.env.sky.sky_material
    material = preload("res://clouds/layer.gd").install(ridge.env,ridge.sun)
    ridge.cam.fov = 55.0
    ridge.env.fog_sky_affect = 0.085
    change_weather(1)

func change_weather(index: int):
    mode = index
    var late := mode == 2
    ridge.env.sky.sky_material = original if mode==0 else material
    var direction := Vector3(.53,.18,-.84) if late else Vector3(.68,.58,-.44)
    ridge.sun.look_at(-direction)
    ridge.sun.light_color = Color(1.,.67,.4) if late else Color(1.,.945,.845)
    ridge.sun.light_energy = 2.36 if late else 3.78
    ridge.env.ambient_light_color = Color(.63,.66,.81) if late else Color(.76,.85,1.)
    ridge.env.fog_light_color = Color(.84,.62,.60) if late else Color(.65,.76,.87)
    ridge.env.fog_density = .00265 if late else .002
    ridge.env.fog_sun_scatter = .045 if late else .42
    material.set_shader_parameter("to_sun",direction)
    weather.apply(material)
    if mode!=0:
        ridge.sun.light_energy *= Weather.SUN[weather.kind]
        ridge.env.fog_density = Weather.FOG[weather.kind]
        ridge.env.fog_sun_scatter = .055
        ridge.env.ambient_light_energy=.71+.16*Weather.SUN[weather.kind]
    else:
        ridge.env.ambient_light_energy=.87
        DisplayServer.window_set_title("Kosmos   /   Original sky")

func _input(event):
    if event is InputEventKey and event.pressed and not event.echo and ridge:
        if weather.next(event.keycode): change_weather(maxi(mode,1))
        match event.keycode:
            KEY_1: change_weather(0)
            KEY_2: change_weather(1)
            KEY_3: change_weather(2)
            KEY_SPACE: paused = not paused
            KEY_ESCAPE: get_tree().quit()

func _process(delta):
    if not ridge or not ridge.atlas_ready: return
    if not paused: elapsed += delta
    var u := .5-.5*cos(elapsed*.32)
    ridge.cam.position=Vector3(-3.5+6.*u,6.+3.*u,32.-6.*u)
    ridge.cam.look_at(Vector3(-1.5,42.+21.*u,-69.))
    if mode!=0: material.set_shader_parameter("seconds",elapsed)
