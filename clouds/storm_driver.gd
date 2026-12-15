extends RefCounted
const Weather=preload("res://clouds/weather.gd")
var lightning := false
var bows := true
var rain := true
var cycle := false
var strength := 1.
var flash := 0.
var drops: ColorRect
var shadow: Decal
var transition := 0.
var cycle_age := 0.

func setup(parent: Node3D, ground := false):
    var canvas := CanvasLayer.new()
    parent.add_child(canvas)
    drops=ColorRect.new()
    drops.mouse_filter=Control.MOUSE_FILTER_IGNORE
    drops.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    drops.material=ShaderMaterial.new()
    drops.material.shader=preload("res://clouds/rain.gdshader")
    drops.visible=false
    canvas.add_child(drops)
    if ground:
        shadow=Decal.new()
        shadow.size=Vector3(930,530,880)
        var noise:=FastNoiseLite.new()
        noise.seed=175
        noise.frequency=.029
        noise.fractal_octaves=4
        var image=Image.create(256,256,false,Image.FORMAT_RGBA8)
        for y in 256:
            for x in 256:
                var edge=clampf(minf(minf(x,255-x),minf(y,255-y))/26.,0.,1.)
                var v=smoothstep(-.43,.32,noise.get_noise_2d(x,y))
                image.set_pixel(x,y,Color(.05,.10,.19,edge*v*.82))
        image.generate_mipmaps()
        shadow.texture_albedo=ImageTexture.create_from_image(image)
        parent.add_child(shadow)

func key(code: int):
    match code:
        KEY_L: lightning=not lightning
        KEY_P: rain=not rain
        KEY_B: bows=not bows
        KEY_T:
            cycle=not cycle
            cycle_age=0.

func tick(dt:float, elapsed:float, kind:int, mat:ShaderMaterial, eye:Vector3):
    var active:=kind>=9
    if cycle and active:
        cycle_age+=dt
        transition=.5-.5*cos(cycle_age*TAU/54.)
    strength=move_toward(strength,1.-.94*transition if active and cycle else 1.,dt*.42)
    # One local illumination pulse per 9.6 s, with no strobe or repeated strokes.
    var beat:=fposmod(elapsed,9.6)-3.6
    flash=0.
    if lightning and active and strength>.56:
        flash=smoothstep(-.115,0.,beat)*(1.-smoothstep(0.,.44,beat))*strength
    mat.set_shader_parameter("seconds",elapsed)
    mat.set_shader_parameter("bows",bows)
    mat.set_shader_parameter("maturity",strength)
    mat.set_shader_parameter("precipitation",1. if rain else 0.)
    mat.set_shader_parameter("discharge",flash)
    mat.set_shader_parameter("strike_side",1. if int(elapsed/9.6)%2==0 else -1.)
    var local_rain:=0.
    if active and rain:
        var xy:Vector2=Vector2(eye.x,eye.z)*.001+mat.get_shader_parameter("offset_km")-mat.get_shader_parameter("cell_km")-Weather.WIND[kind]*elapsed*.001
        xy+=Vector2(.33,.14)*(eye.y*.001-.5)
        var dist=minf(((xy-Vector2(-1,1.45))/Vector2(4.5,3.35)).length(),((xy-Vector2(4.2,2.1))/Vector2(1.35,1.8)).length())
        local_rain=(1.-smoothstep(.43,1.1,dist))*(1.-smoothstep(1550.,2400.,eye.y))*smoothstep(.28,.96,strength)
    drops.visible=local_rain>.01
    if drops.visible:
        drops.material.set_shader_parameter("rain",local_rain)
        drops.material.set_shader_parameter("clock_s",elapsed)
    if shadow:
        shadow.visible=active
        shadow.position=Vector3(120.*sin(elapsed*.095),40.,-105.+95.*sin(elapsed*.06))
        shadow.modulate=Color(1.,1.,1.,strength)
