extends Node3D
const Weather = preload("res://clouds/weather.gd")
var weather = preload("res://clouds/controls.gd").new()
# Optional companion to the public Kosmos tree viewer.
var ridge
var storm=preload("res://clouds/storm_driver.gd").new()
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
    storm.setup(self,true)
    change_weather(1)

func change_weather(index: int):
    mode = index
    var late := mode == 2
    if mode==3:
        weather.kind=9
        storm.rain=true
        storm.bows=true
        weather.variation=0
    ridge.env.sky.sky_material = original if mode==0 else material
    var direction := Vector3(.53,.18,-.84) if late else Vector3(.68,.58,-.44)
    if mode==3: direction=Vector3(.03,.17,.985)
    ridge.sun.look_at(-direction)
    ridge.sun.light_color = Color(1.,.67,.4) if late else Color(1.,.945,.845)
    ridge.sun.light_energy = 2.36 if late else 3.78
    ridge.env.ambient_light_color = Color(.63,.66,.81) if late else Color(.76,.85,1.)
    ridge.env.fog_light_color = Color(.84,.62,.60) if late else Color(.65,.76,.87)
    ridge.env.fog_density = .00265 if late else .002
    ridge.env.fog_sun_scatter = .045 if late else .42
    material.set_shader_parameter("to_sun",direction)
    weather.apply(material)
    if weather.kind>=9:
        material.set_shader_parameter("cell_km",Vector2(0.,-6.0) if mode==3 else Vector2(0.,-12.))
        ridge.env.fog_sky_affect=.025
    else:
        ridge.env.fog_sky_affect=.085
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
        storm.key(event.keycode)
        if weather.next(event.keycode):
            change_weather(1 if mode==3 and event.keycode in [KEY_LEFT,KEY_RIGHT] else maxi(mode,1))
        match event.keycode:
            KEY_1: change_weather(0)
            KEY_2: change_weather(1)
            KEY_3: change_weather(2)
            KEY_7: change_weather(3)
            KEY_SPACE: paused = not paused
            KEY_ESCAPE: get_tree().quit()

func _process(delta):
    if not ridge or not ridge.atlas_ready: return
    if not paused: elapsed += delta
    var u := .5-.5*cos(elapsed*.32)
    ridge.cam.position=Vector3(-3.5+6.*u,6.+3.*u,32.-6.*u)
    ridge.cam.look_at(Vector3(-1.5,42.+21.*u,-69.))
    if mode==3:
        ridge.cam.look_at(Vector3(0.,56.,-69.))
        material.set_shader_parameter("cell_km",Vector2(0.,-6.)-Weather.WIND[9]*elapsed*.001)
    storm.tick(0. if paused else delta,elapsed,weather.kind if mode!=0 else 0,material,ridge.cam.position)
    if mode!=0 and weather.kind>=9:
        var light_scale:float=lerpf(1.,Weather.SUN[weather.kind],storm.strength)
        ridge.sun.light_energy=(2.36 if mode==2 else 3.78)*light_scale
        ridge.env.ambient_light_energy=.61+.18*light_scale+.32*storm.flash
        ridge.env.fog_density=lerpf(.002,Weather.FOG[weather.kind],storm.strength)
