extends Node3D
## One 14-second orbit at 24 fps. Replays automatically in the editor.
var rig := preload("res://roadster.gd").new()
var camera := Camera3D.new()
var azimuth := 0.76
var elevation := 0.24
var radius := 6.3
var deployed := 0.0
var opened := 0.0
var wing := 0.0
var ready_to_pose := false

var ground: ShaderMaterial

func _ready() -> void:
    var doc := GLTFDocument.new()
    var state := GLTFState.new()
    if doc.append_from_file("res://roadster.glb", state) != OK:
        push_error("Cannot load roadster.glb")
        return
    rig.add_child(doc.generate_scene(state))
    add_child(rig)
    if not rig.missing.is_empty():
        return
    add_child(camera)
    camera.fov = 23
    get_viewport().msaa_3d = Viewport.MSAA_2X
    ground = preload("res://lighting.gd").setup(rig,camera,self)
    ready_to_pose = true

var elapsed := 0.0
func _process(delta: float) -> void:
    if not ready_to_pose: return
    var t := fmod(elapsed,14.0)
    elapsed += delta
    opened = smoothstep(2.7,4.25,t) - smoothstep(5.2,6.6,t)
    wing = smoothstep(7.3,8.9,t) - smoothstep(12.6,13.9,t)
    deployed = smoothstep(9.3,10.8,t) - smoothstep(11.4,12.8,t)
    var focus := Vector3.UP * (0.57 + opened * 0.36 + deployed * 0.37)
    azimuth = 0.556 + t * 0.345 + 0.124 * smoothstep(0.0,2.8,t) + 1.329 * smoothstep(9.1,14.0,t)
    elevation = 0.036 + 0.034*smoothstep(0.0,2.7,t) + 0.24 * smoothstep(2.9,4.5,t) - 0.20 * smoothstep(5.4,8.9,t) + 0.08 * smoothstep(10.7,14.0,t)
    radius = 5.81 + 0.31*smoothstep(0.0,2.7,t) + 1.12 * opened - 0.36 * smoothstep(6.7,8.1,t) + 0.54 * smoothstep(8.7,10.9,t)
    var turn := 13.5 * sin(PI * smoothstep(0.0,2.7,t)) - 12 * sin(PI * smoothstep(11.5,14.0,t))
    var distance := 1.45 * smoothstep(0.0,2.8,t) + 1.65 * smoothstep(11.25,14.0,t)
    rig.drive(distance,turn)
    ground.set_shader_parameter("lift",deployed * 0.37)
    rig.position.y = deployed * 0.37
    for side in ["L","R"]: rig.set_door(side,opened)
    rig.set_wing(wing,14 * smoothstep(0.24,1.0,wing))
    for corner in rig.CORNERS: rig.set_lift_jet(corner,deployed)
    for side in ["L","R"]: rig.set_side_jet(side,deployed)
    rig.set_fans(32 * smoothstep(6.5,12.9,t))
    for i in range(1,5): rig.set_nozzle(i,8 * wing,5 * sin(3*t) * wing)
    camera.position = focus + 1.36*radius * Vector3(sin(azimuth)*cos(elevation),sin(elevation),cos(azimuth)*cos(elevation))
    camera.look_at(focus)
